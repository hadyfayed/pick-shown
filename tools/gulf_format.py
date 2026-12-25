#!/usr/bin/env python3
"""Gulf format pack: deterministic Hijri/IBAN/phone/bidi/VAT/ZATCA.

Round7: EN/AR depth was prose (calendar/digits/money "decide in
brief") with no executable formatter, so every project hand-rolled
string surgery. This is the deterministic layer (0 LLM tokens):
tabular Hijri conversion, GCC IBAN mod-97, GCC phone normalise,
bidi isolation, integer-halala VAT math, ZATCA simplified-invoice
QR TLV encode/decode + field gate, and a gallery proof page.

Honest limits: Hijri here is the arithmetic (tabular/civil)
calendar — Saudi official dates follow Umm al-Qura and can differ
by a day; legal/religious dates verify against the official
calendar. ZATCA Phase-2 clearance/reporting is a provider/
accountant integration; this tool validates fields + QR payload
only, never files anything. VAT rate is an input, not advice.

Usage:
  gulf_format.py hijri 2026-12-21 [--ar]      # Gregorian -> Hijri
  gulf_format.py gregorian 1448-07-11         # Hijri -> Gregorian
  gulf_format.py iban SA0380000000608010167519 [--mask]
  gulf_format.py phone 0551234567 [--country SA] [--ar]
  gulf_format.py bidi "اتصل على +966551234567"  # isolate LTR tokens
  gulf_format.py vat 11500 [--rate 15]        # halalas incl -> split
  gulf_format.py zatca-qr --seller NAME --vatno 300000000000003 \
      --time 2026-12-21T10:00:00+03:00 --total 115.00 --vat 15.00
  gulf_format.py zatca-check invoice.json
  gulf_format.py gallery [--out gallery/gulf-format.html]
  gulf_format.py check DIR    # GULF-FORMAT.md artefact + RTL scan
  gulf_format.py --fixtures
"""
import base64, html, json, re, sys, tempfile
from datetime import date, timedelta
from pathlib import Path

# --- Hijri (tabular/civil arithmetic calendar) ---------------------
HIJRI_MONTHS_EN = ["Muharram", "Safar", "Rabi' al-awwal", "Rabi' al-thani",
                   "Jumada al-awwal", "Jumada al-thani", "Rajab", "Sha'ban",
                   "Ramadan", "Shawwal", "Dhu al-Qa'dah", "Dhu al-Hijjah"]
HIJRI_MONTHS_AR = ["محرم", "صفر", "ربيع الأول", "ربيع الثاني",
                   "جمادى الأولى", "جمادى الثانية", "رجب", "شعبان",
                   "رمضان", "شوال", "ذو القعدة", "ذو الحجة"]
EPOCH_JDN = 1948440  # 1 Muharram 1 AH (civil epoch)

def _greg_to_jdn(d):
    a = (14 - d.month) // 12; y = d.year + 4800 - a; m = d.month + 12 * a - 3
    return (d.day + (153 * m + 2) // 5 + 365 * y + y // 4
            - y // 100 + y // 400 - 32045)

def _jdn_to_greg(j):
    a = j + 32044; b = (4 * a + 3) // 146097; c = a - 146097 * b // 4
    d_ = (4 * c + 3) // 1461; e = c - 1461 * d_ // 4; m = (5 * e + 2) // 153
    day = e - (153 * m + 2) // 5 + 1
    month = m + 3 - 12 * (m // 10); year = 100 * b + d_ - 4800 + m // 10
    return date(year, month, day)

def hijri_from_gregorian(d):
    days = _greg_to_jdn(d) - EPOCH_JDN
    year = (30 * days) // 10631 + 1
    # correct year boundary (leap cycle 10631 days / 30 years)
    def year_start(y): return (y - 1) * 354 + (3 + 11 * y) // 30
    while days < year_start(year): year -= 1
    while days >= year_start(year + 1): year += 1
    rem = days - year_start(year)
    month = min(12, rem // 29 + 1)
    def month_start(m): return (m - 1) * 29 + m // 2
    while rem < month_start(month): month -= 1
    while month < 12 and rem >= month_start(month + 1): month += 1
    return year, month, rem - month_start(month) + 1

def gregorian_from_hijri(y, m, d):
    if not (1 <= m <= 12 and 1 <= d <= 30):
        raise ValueError("Hijri month 1-12, day 1-30")
    days = (y - 1) * 354 + (3 + 11 * y) // 30 + (m - 1) * 29 + m // 2 + d - 1
    return _jdn_to_greg(EPOCH_JDN + days)

def hijri_str(d, ar=False):
    y, m, dd = hijri_from_gregorian(d)
    if ar: return f"{dd} {HIJRI_MONTHS_AR[m-1]} {y} هـ"
    return f"{dd} {HIJRI_MONTHS_EN[m-1]} {y} AH"

# --- IBAN (GCC) ----------------------------------------------------
IBAN_LEN = {"SA": 24, "AE": 23, "KW": 30, "QA": 29, "BH": 22, "OM": 23}
def iban_normalise(s): return re.sub(r"[\s-]", "", s).upper()
def iban_valid(s):
    s = iban_normalise(s)
    if not re.fullmatch(r"[A-Z]{2}\d{2}[A-Z0-9]+", s): return False
    if s[:2] in IBAN_LEN and len(s) != IBAN_LEN[s[:2]]: return False
    rearranged = s[4:] + s[:4]
    num = "".join(str(int(c, 36)) for c in rearranged)
    return int(num) % 97 == 1
def iban_format(s): 
    s = iban_normalise(s)
    return " ".join(s[i:i+4] for i in range(0, len(s), 4))
def iban_mask(s):
    s = iban_normalise(s)
    return iban_format(s[:4] + "•" * max(0, len(s) - 8) + s[-4:])

# --- Phone (GCC mobile) --------------------------------------------
PHONE = {  # cc: (calling code, national length, mobile first digits)
    "SA": ("966", 9, "5"), "AE": ("971", 9, "5"), "KW": ("965", 8, "569"),
    "QA": ("974", 8, "3567"), "BH": ("973", 8, "36"), "OM": ("968", 8, "79")}
def phone_normalise(raw, country="SA"):
    """Return dict e164/national/display/tel or raise ValueError."""
    s = re.sub(r"[\s\-()]", "", raw.strip())
    country = country.upper()
    if country not in PHONE: raise ValueError(f"country {country} not in GCC pack")
    cc, nlen, firsts = PHONE[country]
    if s.startswith("+"): digits = s[1:]
    elif s.startswith("00"): digits = s[2:]
    elif s.startswith(cc) and len(s) == len(cc) + nlen: digits = s
    else:
        nat = s[1:] if s.startswith("0") else s  # trunk 0
        digits = cc + nat
    if not digits.isdigit() or not digits.startswith(cc) \
            or len(digits) != len(cc) + nlen:
        raise ValueError(f"not a {country} number: {raw!r}")
    nat = digits[len(cc):]
    if nat[0] not in firsts:
        raise ValueError(f"not a {country} mobile prefix: {raw!r}")
    grouped = " ".join([nat[:2], nat[2:5], nat[5:]]) if nlen == 9 \
        else " ".join([nat[:4], nat[4:]])
    return {"country": country, "e164": "+" + digits,
            "national": "0" + nat, "display": f"+{cc} {grouped}",
            "tel": "tel:+" + digits}

# --- Bidi ----------------------------------------------------------
LRI, PDI = "⁦", "⁩"  # U+2066 / U+2069
LTR_TOKEN = re.compile(
    r"(\+?\d[\d\s\-]{6,}\d|[A-Z]{2}\d{2}[A-Z0-9 ]{10,}|"
    r"[\w.+-]+@[\w-]+\.[\w.]+|https?://\S+|\b[A-Z]{2,}[\w-]*\d[\w-]*\b)")
ARABIC = re.compile(r"[؀-ۿ]")
def bidi_isolate(text):
    """Wrap LTR tokens (phone/IBAN/email/URL/code) in isolates when
    the surrounding text is Arabic. Already-isolated stays."""
    if not ARABIC.search(text): return text
    def wrap(m):
        tok = m.group(0)
        return tok if tok.startswith(LRI) else LRI + tok + PDI
    return LTR_TOKEN.sub(wrap, text)
def bidi_errors(text):
    """Arabic text with unisolated LTR token = scramble risk."""
    if not ARABIC.search(text): return []
    stripped = re.sub(LRI + r"[^" + PDI + r"]*" + PDI, "", text)
    stripped = re.sub(r"<bdi>.*?</bdi>|<[^>]+dir=[\"']?ltr[\"']?[^>]*>.*?</[^>]+>",
                      "", stripped, flags=re.S)
    return [m.group(0) for m in LTR_TOKEN.finditer(stripped)]

AR_DIGITS = str.maketrans("0123456789.,", "٠١٢٣٤٥٦٧٨٩٫٬")
def digits(s, ar=False):
    return str(s).translate(AR_DIGITS) if ar else str(s)

# --- Money / VAT (integer halalas) ---------------------------------
def vat_split(incl_halalas, rate=15):
    """VAT-inclusive total -> (net, vat) halalas, exact sum."""
    net = round(incl_halalas * 100 / (100 + rate))
    return net, incl_halalas - net
def money(halalas, ar=False, currency="SAR"):
    sign = "-" if halalas < 0 else ""
    whole, frac = divmod(abs(halalas), 100)
    num = f"{whole:,}.{frac:02d}"
    if ar: return f"{sign}{digits(num, True)} ر.س"
    return f"{sign}{currency} {num}"

# --- ZATCA simplified invoice QR (TLV) -----------------------------
def zatca_qr_payload(seller, vatno, timestamp, total, vat):
    fields = [(1, seller), (2, vatno), (3, timestamp),
              (4, f"{float(total):.2f}"), (5, f"{float(vat):.2f}")]
    raw = b"".join(bytes([tag, len(v.encode())]) + v.encode()
                   for tag, v in fields)
    return base64.b64encode(raw).decode()
def zatca_qr_decode(payload):
    raw = base64.b64decode(payload, validate=True)
    out, i = {}, 0
    while i < len(raw):
        tag, ln = raw[i], raw[i+1]
        out[tag] = raw[i+2:i+2+ln].decode()
        i += 2 + ln
    return out
def zatca_errors(inv):
    """Field gate for a simplified tax invoice dict. Phase-2
    clearance/reporting stays provider/accountant (not checked)."""
    errs = []
    for k in ("seller", "vatno", "timestamp", "total", "vat", "lines"):
        if not inv.get(k): errs.append(f"missing {k}")
    vatno = str(inv.get("vatno", ""))
    if vatno and not re.fullmatch(r"3\d{13}3", vatno):
        errs.append("VAT number not 15 digits starting/ending 3")
    try:
        total, vat = float(inv["total"]), float(inv["vat"])
        rate = float(inv.get("rate", 15))
        expect = round(total * rate / (100 + rate), 2)
        if abs(vat - expect) > 0.01:
            errs.append(f"VAT {vat} != inclusive split {expect} at {rate}%")
        lines = inv.get("lines") or []
        if lines and abs(sum(float(l["total"]) for l in lines) - total) > 0.01:
            errs.append("line totals do not sum to invoice total")
    except (KeyError, TypeError, ValueError):
        if inv.get("total") is not None: errs.append("total/vat not numeric")
    if inv.get("qr"):
        try:
            dec = zatca_qr_decode(inv["qr"])
            if dec.get(2) != vatno: errs.append("QR VAT number != invoice VAT number")
            if abs(float(dec.get(4, -1)) - float(inv["total"])) > 0.01:
                errs.append("QR total != invoice total")
        except Exception:
            errs.append("QR payload not valid ZATCA TLV base64")
    return errs

# --- Artefact check -------------------------------------------------
def _visible_text(markup):
    """Text a reader sees: drop script/style/comments, keep element
    text (incl. SVG <text>) + alt/title/aria-label. Tag attributes
    (SVG path d, viewBox, href, class, inline style) are not prose —
    scanning them floored 125 false gulf.phone-bidi on the Musifolio
    recreate (path data read as phone tokens). Supersedes dropping
    whole <svg> blocks, which also hid visible SVG <text> phones."""
    t = re.sub(r"<!--.*?-->|<script.*?</script>|<style.*?</style>",
               " ", markup, flags=re.S | re.I)
    attrs = re.findall(
        r"""(?:alt|title|aria-label)\s*=\s*(?:"([^"]*)"|'([^']*)')""",
        t, flags=re.I)
    # Isolated islands stay isolated after tag strip (bidi_errors
    # honours U+2066…U+2069), else <bdi> content would false-floor.
    t = re.sub(r"<bdi[^>]*>(.*?)</bdi>|<[^>]+dir=[\"']?ltr[\"']?[^>]*>(.*?)</[^>]+>",
               lambda m: LRI + (m.group(1) or m.group(2) or "") + PDI,
               t, flags=re.S | re.I)
    t = re.sub(r"<[^>]+>", " ", t)
    return html.unescape(t + " " + " ".join(a or b for a, b in attrs))

def check_dir(d):
    d = Path(d); errs = []  # (rule, message)
    art = d / "GULF-FORMAT.md"
    if art.exists():
        t = art.read_text(errors="ignore")
        for need, rule in (("calendar", "gulf.hijri"), ("digits", "gulf.artefact"),
                           ("phone", "gulf.phone-bidi"), ("iban", "gulf.iban"),
                           ("vat", "gulf.money-vat"), ("zatca", "gulf.zatca-qr")):
            if need not in t.lower():
                errs.append((rule, f"GULF-FORMAT.md missing {need} decision"))
        if "[PLACEHOLDER" in t:
            errs.append(("gulf.artefact", "GULF-FORMAT.md placeholder unfilled"))
    # RTL scan: Arabic HTML with unisolated phone/IBAN/code tokens
    for p in sorted(d.rglob("*.html")):
        if any(part in ("node_modules", "vendor", "proofs", "checks")
               for part in p.parts): continue
        text = p.read_text(errors="ignore")
        if 'dir="rtl"' in text or "dir='rtl'" in text or ARABIC.search(text):
            for tok in bidi_errors(_visible_text(text)):
                if re.search(r"\d{7,}", tok.replace(" ", "")):
                    errs.append(("gulf.phone-bidi",
                                 f"{p.name}: unisolated LTR token in RTL: {tok[:40]!r} "
                                 "(<bdi>/dir=ltr/U+2066…U+2069)"))
        for m in re.finditer(r"\b(?:SA|AE|KW|QA|BH|OM)\d{2}[A-Z0-9]{10,}\b", text):
            if not iban_valid(m.group(0)):
                errs.append(("gulf.iban", f"{p.name}: IBAN fails mod-97/length: {m.group(0)[:8]}…"))
    return errs

# --- Gallery proof ---------------------------------------------------
def gallery_html(today=None):
    today = today or date.today()
    iban = "SA0380000000608010167519"
    phone = phone_normalise("0551234567", "SA")
    net, vat = vat_split(11500)
    qr = zatca_qr_payload("Example Studio", "300000000000003",
                          "2026-12-21T10:00:00+03:00", "115.00", "15.00")
    rows = [
        ("Hijri (tabular)", hijri_str(today), hijri_str(today, ar=True)),
        ("Dual date", f"{today.isoformat()} · {hijri_str(today)}",
         f"{digits(today.isoformat(), True)} · {hijri_str(today, ar=True)}"),
        ("IBAN", iban_format(iban), iban_mask(iban)),
        ("Phone", phone["display"], bidi_isolate(f"اتصل على {phone['display']}")),
        ("Money incl. VAT", money(11500), money(11500, ar=True)),
        ("VAT split", f"net {money(net)} + VAT {money(vat)}",
         f"الصافي {money(net, ar=True)} + الضريبة {money(vat, ar=True)}"),
        ("ZATCA QR TLV", qr[:44] + "…", "حمولة QR للفاتورة المبسطة"),
    ]
    trs = "\n".join(
        f"<tr><th scope='row'>{html.escape(a)}</th>"
        f"<td dir='ltr'>{html.escape(b)}</td>"
        f"<td lang='ar' dir='rtl'>{html.escape(c)}</td></tr>"
        for a, b, c in rows)
    # Specimen chrome reuses the shipped front-door identity
    # (paper/ink/green, docs/assets/front-door.css) — gallery proof
    # must not invent a second brand (navy+amber was a banned default).
    return f"""<!DOCTYPE html>
<html lang="en" dir="ltr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Gulf format pack — gallery proof</title>
<style>
:root{{--ink:#111418;--paper:#f2f3f1;--mute:#4c5751;--line:#c5ccc6;--accent:#0a5842}}
*{{box-sizing:border-box}}
body{{font-family:ui-sans-serif,system-ui,sans-serif;margin:0;background:var(--paper);color:var(--ink);line-height:1.55}}
main{{max-width:72rem;margin:0 auto;padding:2rem clamp(1rem,4vw,2.5rem) 2.5rem}}
.kicker{{font-family:ui-monospace,monospace;font-size:.8rem;color:var(--accent);margin:0 0 .5rem}}
h1{{font-size:clamp(1.7rem,3.4vw,2.4rem);line-height:1.12;margin:0 0 .75rem;max-width:22ch}}
.claim{{font-size:1.08rem;max-width:62ch;margin:0 0 1.5rem}}
.wrap{{overflow-x:auto;background:#fff;border:1px solid var(--line);border-radius:6px}}
table{{border-collapse:collapse;width:100%;min-width:42rem}}
caption{{text-align:start;font-weight:650;padding:.9rem 1rem .2rem}}
th,td{{padding:.75rem 1rem;border-block-end:1px solid var(--line);text-align:start;vertical-align:top}}
thead th{{color:var(--mute);font-size:.85rem}}
tbody th{{font-weight:650;white-space:nowrap}}
td[dir=ltr]{{font-family:ui-monospace,monospace;font-size:.92rem;font-variant-numeric:tabular-nums;overflow-wrap:anywhere}}
td[lang=ar]{{font-size:1.02rem}}
tbody tr:last-child th,tbody tr:last-child td{{border-block-end:0}}
.meta{{display:grid;grid-template-columns:repeat(auto-fit,minmax(16rem,1fr));gap:1rem 2rem;margin-top:1.5rem;font-size:.92rem}}
.meta h2{{font-size:.85rem;margin:0 0 .3rem;color:var(--accent)}}
.meta p{{margin:0;color:var(--mute)}}
code{{font-family:ui-monospace,monospace;font-size:.88em}}
:focus-visible{{outline:3px solid var(--accent);outline-offset:2px}}
</style></head><body><main>
<p class="kicker">pick shown · gallery specimen · deterministic tool output</p>
<h1>Gulf format pack, in English and Arabic</h1>
<p class="claim">Dates, money, IBAN, phone and the ZATCA QR payload
formatted by code — the same values in both languages, with Arabic
bidi-isolated where Latin digits sit inside it. No model wrote
these strings.</p>
<div class="wrap"><table>
<caption>EN/AR Gulf formats for {today.isoformat()} (example values are fixtures)</caption>
<thead><tr><th scope="col">Format</th><th scope="col">EN</th>
<th scope="col" lang="ar" dir="rtl">العربية</th></tr></thead>
<tbody>{trs}</tbody></table></div>
<section class="meta" aria-label="Method and limits">
<div><h2>Method</h2><p>Generated by <code>tools/gulf_format.py gallery</code>
(0 LLM tokens); fixtures cover Hijri round-trip, IBAN mod-97,
VAT split and QR decode.</p></div>
<div><h2>Limits</h2><p>Hijri is tabular/civil arithmetic — official
Saudi dates follow Umm al-Qura; verify legal/religious dates.
ZATCA QR is the simplified-invoice TLV payload; Phase-2 clearance
is a provider/accountant integration.</p></div>
<div><h2>Regenerate</h2><p><code>python3 tools/gulf_format.py gallery</code>
then re-shoot <code>gallery/gulf-format.png</code> at 1280px wide.</p></div>
</section>
</main></body></html>
"""

def _markup_fixtures(t, d):
    # Markup is not prose: SVG path/style/attrs must not floor
    # (Musifolio recreate: 125 false phone-bidi), visible phone must.
    (d / "index.html").write_text(
        '<html lang="ar" dir="rtl"><head><style>.a{margin:10px 20px 30px}'
        '</style></head><body>مرحبا '
        '<svg viewBox="0 0 100 100"><path d="M10 10 0 0 0-8 12 2 34 56 78 90"/>'
        '</svg><a href="tel:+966551234567" class="x12345678">اتصل</a>'
        '<span dir="ltr">+966 55 123 4567</span></body></html>')
    t("check-markup-not-prose", not check_dir(d))
    (d / "index.html").write_text(
        '<html lang="ar" dir="rtl"><body>مرحبا '
        '<svg><text>+966551234567</text></svg></body></html>')
    t("check-svg-text-still-floors",
      any(r == "gulf.phone-bidi" for r, _ in check_dir(d)))

def fixtures():
    ok = total = 0
    def t(name, cond):
        nonlocal ok, total; total += 1; ok += bool(cond)
        if not cond: print(f"FAIL {name}")
    # Hijri round-trip + anchors (tabular)
    for iso in ("2025-03-01", "2026-12-21", "2024-02-29"):
        d = date.fromisoformat(iso)
        t(f"hijri-roundtrip-{iso}",
          gregorian_from_hijri(*hijri_from_gregorian(d)) == d)
    t("hijri-ramadan-anchor", hijri_from_gregorian(date(2025, 3, 1))[1:] == (9, 1))
    t("hijri-ar", "هـ" in hijri_str(date(2026, 12, 21), ar=True))
    # IBAN
    t("iban-sa-valid", iban_valid("SA0380000000608010167519"))
    t("iban-spaced-valid", iban_valid("SA03 8000 0000 6080 1016 7519"))
    t("iban-bad-checksum", not iban_valid("SA0380000000608010167518"))
    t("iban-bad-length", not iban_valid("SA038000000060801016751"))
    t("iban-mask", "•" in iban_mask("SA0380000000608010167519")
      and iban_mask("SA0380000000608010167519").endswith("7519"))
    # Phone
    p = phone_normalise("0551234567", "SA")
    t("phone-sa", p["e164"] == "+966551234567" and p["tel"].startswith("tel:+966"))
    t("phone-intl-same", phone_normalise("+966 55 123 4567")["e164"] == p["e164"])
    t("phone-ae", phone_normalise("0501234567", "AE")["e164"] == "+971501234567")
    try:
        phone_normalise("0112345678", "SA"); t("phone-landline-rejected", False)
    except ValueError: t("phone-landline-rejected", True)
    # Bidi
    iso = bidi_isolate("اتصل على +966551234567 الآن")
    t("bidi-isolates", LRI in iso and PDI in iso and not bidi_errors(iso))
    t("bidi-errors-raw", bool(bidi_errors("اتصل على +966551234567 الآن")))
    t("bidi-latin-untouched", bidi_isolate("call +966551234567") == "call +966551234567")
    t("digits-ar", digits("115", ar=True) == "١١٥")
    # VAT/money
    t("vat-split", vat_split(11500) == (10000, 1500))
    t("vat-split-exact-sum", sum(vat_split(9999)) == 9999)
    t("money-ar", "ر.س" in money(11500, ar=True))
    # ZATCA
    qr = zatca_qr_payload("Example", "300000000000003",
                          "2026-12-21T10:00:00+03:00", "115.00", "15.00")
    dec = zatca_qr_decode(qr)
    t("zatca-qr-roundtrip", dec[2] == "300000000000003" and dec[4] == "115.00")
    good = {"seller": "Example", "vatno": "300000000000003",
            "timestamp": "2026-12-21T10:00:00+03:00", "total": 115.0,
            "vat": 15.0, "lines": [{"total": 115.0}], "qr": qr}
    t("zatca-good", not zatca_errors(good))
    bad = dict(good, vat=10.0)
    t("zatca-bad-vat-floors", bool(zatca_errors(bad)))
    t("zatca-bad-vatno-floors", bool(zatca_errors(dict(good, vatno="123"))))
    # Gallery + artefact check
    g = gallery_html(date(2026, 12, 21))
    t("gallery", "Gulf format pack" in g and "SA03" in g and 'dir=\'rtl\'' in g)
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        (d / "index.html").write_text(
            '<html lang="ar" dir="rtl"><body>اتصل على +966551234567</body></html>')
        t("check-bidi-floors", any(r == "gulf.phone-bidi" for r, _ in check_dir(d)))
        (d / "index.html").write_text(
            '<html lang="ar" dir="rtl"><body>اتصل على <bdi>+966551234567</bdi></body></html>')
        t("check-bidi-clean", not check_dir(d))
        (d / "index.html").write_text(
            '<html lang="ar" dir="rtl"><body>'
            '<svg viewBox="0 0 480 210"></svg> أدوات داخلية</body></html>')
        t("check-viewbox-not-phone",
          not any(r == "gulf.phone-bidi" for r, _ in check_dir(d)))
        (d / "GULF-FORMAT.md").write_text("calendar digits phone iban vat zatca\n")
        t("check-artefact-ok", not check_dir(d))
        _markup_fixtures(t, d)
    print(f"gulf_format fixtures: {ok}/{total} passed")
    return 0 if ok == total else 1

def main(argv):
    if "--fixtures" in argv: return fixtures()
    if not argv or argv[0] in ("-h", "--help"): print(__doc__); return 0 if argv else 2
    cmd, args = argv[0], argv[1:]
    try:
        if cmd == "hijri":
            d = date.fromisoformat(args[0])
            print(json.dumps({"gregorian": str(d), "hijri": hijri_str(d),
                              "hijri_ar": hijri_str(d, ar=True),
                              "calendar": "tabular/civil; official Umm al-Qura may differ by a day"},
                             ensure_ascii=False))
        elif cmd == "gregorian":
            y, m, dd = (int(x) for x in args[0].split("-"))
            print(gregorian_from_hijri(y, m, dd))
        elif cmd == "iban":
            s = args[0]
            print(json.dumps({"valid": iban_valid(s), "formatted": iban_format(s),
                              "masked": iban_mask(s)}))
            return 0 if iban_valid(s) else 1
        elif cmd == "phone":
            country = args[args.index("--country") + 1] if "--country" in args else "SA"
            p = phone_normalise(args[0], country)
            if "--ar" in args: p["display_ar"] = bidi_isolate(f"اتصل على {p['display']}")
            print(json.dumps(p, ensure_ascii=False))
        elif cmd == "bidi":
            print(bidi_isolate(" ".join(args)))
        elif cmd == "vat":
            incl = int(args[0]); rate = float(args[args.index("--rate") + 1]) if "--rate" in args else 15
            net, vat = vat_split(incl, rate)
            print(json.dumps({"incl_halalas": incl, "net_halalas": net,
                              "vat_halalas": vat, "rate": rate,
                              "display": money(incl), "display_ar": money(incl, ar=True)},
                             ensure_ascii=False))
        elif cmd == "zatca-qr":
            kw = {args[i][2:]: args[i+1] for i in range(0, len(args) - 1, 2)}
            print(zatca_qr_payload(kw["seller"], kw["vatno"], kw["time"],
                                   kw["total"], kw["vat"]))
        elif cmd == "zatca-check":
            inv = json.loads(Path(args[0]).read_text())
            errs = zatca_errors(inv)
            print("\n".join(errs) if errs else "zatca-check: 0 floor "
                  "(fields+QR only; Phase-2 clearance provider/accountant)")
            return 1 if errs else 0
        elif cmd == "gallery":
            out = Path(args[args.index("--out") + 1]) if "--out" in args \
                else Path("gallery/gulf-format.html")
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(gallery_html())
            print(f"wrote {out}")
        elif cmd == "check":
            errs = check_dir(args[0])
            for rule, msg in errs: print(f"FLOOR {rule} {msg}")
            print(f"gulf check: {len(errs)} floor")
            return 1 if errs else 0
        else:
            print(__doc__); return 2
    except (ValueError, IndexError, KeyError) as e:
        print(f"error: {e}", file=sys.stderr); return 2
    return 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
