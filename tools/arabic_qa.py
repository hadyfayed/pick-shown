#!/usr/bin/env python3
"""Arabic machine-QA: deterministic string checks (NOT native review).

Native review stays a named human (references/arabic.md); no reviewer
= UNVERIFIED. This tool only proves mechanical properties of Arabic
strings in HTML/MD/JSON, reusing tools/gulf_format.py (bidi/phone/
IBAN/Hijri) and tools/rtl_check.py (letter-spacing, bidi placeholder)
when importable:

  arabic.placeholder-mixed   Arabic letters + latin PLACEHOLDER/TODO/
                             TBD/UNVERIFIED token, unisolated (scramble)
  arabic.placeholder-latin   latin placeholder inside an ar-context
                             string (JSON ar key / lang=ar element)
  arabic.unisolated-ltr      phone/IBAN/email/URL/code token in Arabic
                             text without <bdi>/dir=ltr/U+2066..U+2069
  arabic.letter-spacing      tracking on Arabic (breaks joining)
  arabic.bidi-control        U+202A-202E overrides / unbalanced isolates
  arabic.glossary            en/ar pair or MD table row contradicting
                             references/arabic.md glossary; glossary EN
                             term shipped untranslated in ar context
  arabic.numeral-mixed-run   Western + Arabic-Indic digits in one number
  arabic.numeral-system      Eastern Arabic digits (۰-۹) in Gulf Arabic
  arabic.date-ambiguous      d/m/Y slash date in Arabic text
  arabic.date-invalid        ISO/Hijri date that does not exist
  arabic.phone-invalid       GCC phone-shaped token failing
                             gulf_format.phone_normalise
  arabic.iban-invalid        GCC IBAN-shaped token failing mod-97
  arabic.lang-dir            lang=ar without dir=rtl (or vice versa)
  arabic.json-parse          unparseable JSON (strings uncheckable)
Warnings (never floor): latin word run in Arabic (brand may be a
deliberate LTR island — isolate or record it), mixed digit systems
across tokens, ASCII % / bare SAR-style currency code in Arabic,
{{TOKEN}} in Arabic, ar value with no Arabic letters, ar == en value.
Arabic-only placeholders [مؤقت: …] are counted, not floored: they are
the correct untranslated form and stay UNVERIFIED until review.

Render proof is opt-in and fail-closed: --render runs
tools/arabic_render.py --check and renders a probe of sampled Arabic
strings; no shaping-safe route = exit 2 UNVERIFIED, never a pass.

Usage:
  arabic_qa.py [paths...] [--json] [--render]
               [--glossary references/arabic.md]
  arabic_qa.py --fixtures
Default paths: gallery/ scaffolds/ templates/ (kit root).
Exit: 0 clean (warnings allowed), 1 floor findings, 2 usage/render
UNVERIFIED.
"""
import argparse, json, re, subprocess, sys, tempfile
from datetime import date
from html.parser import HTMLParser
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
try:
    import gulf_format as gf
except Exception:  # pragma: no cover - kit always ships it
    gf = None
try:
    import rtl_check as rc
except Exception:  # pragma: no cover
    rc = None

EXTS = {".html", ".htm", ".md", ".json"}
# tests/fixtures hold deliberately-broken Arabic (checker fixtures,
# snapshots); they are not shipped copy and must not floor a project.
# Exclusion is relative to the scan root: explicitly scanning the
# tests/fixtures dir itself (or a file inside it) still checks it.
SKIP_DIRS = {"node_modules", "vendor", "__pycache__", ".git", "proofs", "checks",
             "tests", "test", "__tests__", "fixtures", "fixture", "__fixtures__"}
AR_LETTER = re.compile(r"[\u0621-\u064A\u066E-\u06D3\u06FA-\u06FC\u06FF]")
AR_ANY = re.compile(r"[\u0600-\u06FF]")
LATIN_PH = re.compile(r"\b(PLACEHOLDER|UNVERIFIED|TODO|TBD)\b", re.I)
AR_PLACEHOLDER = re.compile(r"\[\s*مؤقت\s*:")
ISOLATED = [re.compile(r"<bdi\b[^>]*>.*?</bdi>", re.I | re.S),
            re.compile(r"<[^>]+dir=[\"']?ltr[\"']?[^>]*>.*?</[^>]+>", re.I | re.S),
            re.compile("\u2066[^\u2069]*\u2069"),
            re.compile("\u2067[^\u2069]*\u2069"),
            re.compile("\u2068[^\u2069]*\u2069")]
LTR_FALLBACK = re.compile(
    r"(\+?\d[\d\s-]{6,}\d|[A-Z]{2}\d{2}[A-Z0-9 ]{10,}|"
    r"[\w.+-]+@[\w-]+\.[\w.]+|https?://\S+|\b[A-Z]{2,}[\w-]*\d[\w-]*\b)")
ISO_DATE = re.compile(r"\b([0-9]{4})-([0-9]{2})-([0-9]{2})\b")
SLASH_DATE = re.compile(r"\b[0-9]{1,2}/[0-9]{1,2}/[0-9]{2,4}\b")
HIJRI_DATE = re.compile(r"\b([0-9]{4})-([0-9]{2})-([0-9]{2})\s*هـ")
IBAN_SHAPE = re.compile(r"\b(?:SA|AE|KW|QA|BH|OM)\d{2}[A-Z0-9]{10,}\b")
PHONE_SHAPE = re.compile(r"(?<![\w-])(\+[0-9][0-9\s-]{6,}[0-9]|00[0-9][0-9\s-]{6,}[0-9]|"
                         r"0[5-9][0-9]{8}|0[5-9][0-9]{7})(?![\w-])")
CC_TO_COUNTRY = {"966": "SA", "971": "AE", "965": "KW",
                 "974": "QA", "973": "BH", "968": "OM"}
CURRENCY_CODES = re.compile(r"\b(SAR|USD|AED|KWD|QAR|BHD|OMR)\b")
TEMPLATE_TOKEN = re.compile(r"\{\{[A-Z0-9_]+\}\}|\{[a-zA-Z_][\w.]*\}")


def _strip_isolated(s):
    for pat in ISOLATED:
        s = pat.sub(" ", s)
    return s


def load_glossary(path):
    """EN -> AR from the glossary table in references/arabic.md."""
    out = {}
    p = Path(path)
    if not p.exists():
        return out
    in_glossary = False
    for line in p.read_text(errors="ignore").splitlines():
        if line.startswith("## "):
            in_glossary = "glossary" in line.lower()
            continue
        if in_glossary and line.startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) >= 2 and cells[0] and cells[0] != "EN" \
                    and not set(cells[0]) <= {"-", " "} \
                    and AR_LETTER.search(cells[1]):
                out[cells[0]] = cells[1]
    return out


class Findings:
    def __init__(self):
        self.items = []  # (severity, rule, location, message)
        self.stats = {"files": 0, "strings": 0, "arabic_strings": 0,
                      "arabic_placeholders": 0, "glossary_pairs": 0}

    def floor(self, rule, loc, msg):
        self.items.append(("FLOOR", rule, loc, msg))

    def warn(self, rule, loc, msg):
        self.items.append(("WARN", rule, loc, msg))

    @property
    def floors(self):
        return [i for i in self.items if i[0] == "FLOOR"]

    @property
    def warns(self):
        return [i for i in self.items if i[0] == "WARN"]


def check_string(s, loc, f, glossary, ar_context=False, kind='html', isolated=False):
    """All per-string rules. loc = 'path:line' or 'path $.key'."""
    if not isinstance(s, str) or not s.strip():
        return
    f.stats["strings"] += 1
    has_ar = bool(AR_LETTER.search(s))
    if has_ar or ar_context:
        f.stats["arabic_strings"] += 1
    f.stats["arabic_placeholders"] += len(AR_PLACEHOLDER.findall(s))
    bare = _strip_isolated(s)

    # Bidi controls: overrides are spoofing/scramble; isolates balance.
    if re.search(r"[\u202A-\u202E]", s):
        f.floor("arabic.bidi-control", loc,
                "bidi override control U+202A-202E in string — remove; "
                "use isolates U+2066..U+2069")
    opens = len(re.findall(r"[\u2066\u2067\u2068]", s))
    closes = s.count("\u2069")
    if opens != closes:
        f.floor("arabic.bidi-control", loc,
                f"unbalanced bidi isolates ({opens} open / {closes} PDI)")

    # Placeholders.
    if LATIN_PH.search(bare):
        if has_ar:
            f.floor("arabic.placeholder-mixed", loc,
                    f"latin placeholder token mixed with Arabic, unisolated: "
                    f"{s.strip()[:70]!r} — Arabic-only "
                    "[مؤقت: … — بانتظار مراجعة عربية أصيلة], or isolate "
                    "the token (<bdi>/dir=ltr/U+2066…U+2069)")
        elif ar_context and not isolated:
            f.floor("arabic.placeholder-latin", loc,
                    f"latin placeholder in ar-context string: {s.strip()[:70]!r} "
                    "— Arabic-only placeholder required")

    if has_ar:
        # Unisolated LTR tokens (gulf_format logic when importable).
        if gf is not None:
            tokens = gf.bidi_errors(s)
        else:
            tokens = [m.group(0) for m in LTR_FALLBACK.finditer(bare)]
        for tok in tokens:
            if not re.search(r"[A-Za-z0-9]", tok):
                continue
            if ISO_DATE.fullmatch(tok.strip()):
                f.warn("arabic.date-unisolated", loc,
                       f"ISO date {tok!r} in Arabic text — isolate or use "
                       "dual-date display (gulf_format)")
                continue
            if LATIN_PH.search(tok):
                continue  # already floored above
            f.floor("arabic.unisolated-ltr", loc,
                    f"unisolated LTR token {tok[:40]!r} in Arabic text — "
                    "wrap <bdi>/dir=ltr/U+2066…U+2069")
        # Latin word runs: brand names may be deliberate LTR islands.
        latin = re.sub(r"\[[^\]]*(?:PLACEHOLDER|TODO|TBD|UNVERIFIED)[^\]]*\]",
                       " ", bare, flags=re.I)
        latin = re.sub(r"https?://\S+|[\w.+-]+@[\w-]+\.[\w.]+", " ", latin)
        latin = LATIN_PH.sub(" ", latin)
        latin = TEMPLATE_TOKEN.sub(" ", latin)
        for m in (re.finditer(r"[A-Za-z]{2,}(?: [A-Za-z]{2,})*", latin)
                  if kind in ("html", "json") else []):
            f.warn("arabic.latin-run", loc,
                   f"latin run {m.group(0)[:40]!r} in Arabic string — "
                   "isolate (<bdi>) or record as deliberate brand island")
        if TEMPLATE_TOKEN.search(bare):
            f.warn("arabic.template-token", loc,
                   "template token in Arabic string — substituted latin "
                   "value needs bidi isolation at render")
        if CURRENCY_CODES.search(bare):
            f.warn("arabic.currency-code", loc,
                   "bare currency code in Arabic string — use Arabic "
                   "symbol (ر.س) or isolate the code")
        if re.search(r"\d\s*%|%\s*\d", s):
            f.warn("arabic.percent", loc,
                   "ASCII % with digits in Arabic string — decide ٪ "
                   "placement in language brief, format mechanically")

    # Numerals.
    if re.search(r"[\u06F0-\u06F9]", s):
        f.floor("arabic.numeral-system", loc,
                "Eastern Arabic digits (۰-۹) — Gulf Arabic-Indic is "
                "٠-٩ (U+0660-0669); fix digit system")
    for m in re.finditer(r"[0-9\u0660-\u0669][0-9\u0660-\u0669.,٫٬]*", s):
        run = m.group(0)
        if re.search(r"[0-9]", run) and re.search(r"[\u0660-\u0669]", run):
            f.floor("arabic.numeral-mixed-run", loc,
                    f"mixed Western/Arabic-Indic digits in one number: {run!r}")
    if has_ar and re.search(r"[0-9]", s) and re.search(r"[\u0660-\u0669]", s) \
            and not any(i[1] == "arabic.numeral-mixed-run" and i[2] == loc
                        for i in f.items):
        f.warn("arabic.numeral-mixed-systems", loc,
               "Western and Arabic-Indic digits in one Arabic string — "
               "digit system is one recorded decision (GULF-FORMAT.md)")

    # Dates.
    if has_ar and SLASH_DATE.search(s):
        f.floor("arabic.date-ambiguous", loc,
                f"ambiguous slash date {SLASH_DATE.search(s).group(0)!r} in "
                "Arabic text — ISO or dual Gregorian/Hijri display")
    hijri_spans = []
    for m in HIJRI_DATE.finditer(s):
        hijri_spans.append(m.span())
        if gf is not None:
            try:
                gf.gregorian_from_hijri(int(m.group(1)), int(m.group(2)),
                                        int(m.group(3)))
                if int(m.group(2)) > 12 or int(m.group(3)) > 30:
                    raise ValueError
            except ValueError:
                f.floor("arabic.date-invalid", loc,
                        f"Hijri date {m.group(0)!r} does not exist")
    for m in ISO_DATE.finditer(s):
        if any(a <= m.start() < b for a, b in hijri_spans):
            continue
        try:
            date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            f.floor("arabic.date-invalid", loc,
                    f"ISO date {m.group(0)!r} does not exist")

    # Phone / IBAN shapes anywhere in the string (validity, not bidi).
    for m in IBAN_SHAPE.finditer(s):
        if gf is not None and not gf.iban_valid(m.group(0)):
            f.floor("arabic.iban-invalid", loc,
                    f"IBAN {m.group(0)[:8]}… fails mod-97/length")
    if gf is not None:
        for m in PHONE_SHAPE.finditer(s):
            tok = m.group(1)
            if ISO_DATE.search(tok):
                continue
            digits = re.sub(r"\D", "", tok)
            country = None
            if tok.startswith(("+", "00")):
                cc = digits[2:] if tok.startswith("00") else digits
                for code, ctry in CC_TO_COUNTRY.items():
                    if cc.startswith(code):
                        country = ctry
                        break
                if country is None:
                    continue  # non-GCC international: not this pack
            else:
                country = "SA"  # trunk form: SA/AE share 05 + 9 digits
            try:
                gf.phone_normalise(tok, country)
            except ValueError:
                if country == "SA" and not tok.startswith(("+", "00")):
                    try:
                        gf.phone_normalise(tok, "AE")
                        continue
                    except ValueError:
                        pass
                f.floor("arabic.phone-invalid", loc,
                        f"phone-shaped token {tok!r} fails GCC {country} "
                        "mobile normalise (gulf_format phone)")

    # Glossary: EN term shipped as-is in Arabic context.
    if ar_context and not isolated and s.strip() in glossary:
        f.floor("arabic.glossary", loc,
                f"glossary term {s.strip()!r} untranslated in ar context — "
                f"glossary AR: {glossary[s.strip()]!r} "
                "(references/arabic.md, reviewer confirms)")
    if ar_context and not isolated and not has_ar \
            and re.search(r"[A-Za-z]{3,}", s) \
            and not TEMPLATE_TOKEN.fullmatch(s.strip()) \
            and (kind != "html" or len(re.findall(r"[A-Za-z]{2,}", s)) >= 3) \
            and not LATIN_PH.search(s) \
            and not re.fullmatch(r"[\w.+-]+@[\w-]+\.[\w.]+|https?://\S+|"
                                 r"[A-Z0-9][A-Z0-9\-_ ]*", s.strip()):
        f.warn("arabic.ar-no-arabic", loc,
               f"ar-context string has no Arabic letters: {s.strip()[:60]!r} "
               "— untranslated, or record as deliberate LTR island")


def check_pair(en, ar, loc, f, glossary):
    """en/ar sibling pair: glossary consistency + identical-value warn."""
    if not (isinstance(en, str) and isinstance(ar, str)):
        return
    f.stats["glossary_pairs"] += 1
    if en.strip() in glossary and AR_LETTER.search(ar) \
            and not AR_PLACEHOLDER.search(ar) \
            and ar.strip() != glossary[en.strip()]:
        f.floor("arabic.glossary", loc,
                f"en {en.strip()!r} -> ar {ar.strip()[:40]!r} contradicts "
                f"glossary {glossary[en.strip()]!r} (references/arabic.md)")
    if en.strip() and en.strip() == ar.strip() and re.search(r"[A-Za-z]{3,}", en):
        f.warn("arabic.ar-equals-en", loc,
               f"ar value identical to en: {en.strip()[:60]!r}")


class _HTMLStrings(HTMLParser):
    """Text nodes + user-visible attributes, with lang/dir context.
    strings: (text, line, ar_context, isolated). Nearest lang wins
    (hreflang=en switcher is not ar content); <bdi>/dir=ltr = isolated."""

    ATTRS = {"title", "alt", "aria-label", "placeholder"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []       # (tag, lang, dir)
        self.strings = []
        self.html_attrs = {}
        self.tel_links = []

    def _ctx(self, attrs=None, tag=None):
        attrs = attrs or {}
        chain = [(tag, attrs.get("lang") or attrs.get("hreflang"),
                  attrs.get("dir"))] + list(reversed(self.stack))
        isolated = any(t == "bdi" or d == "ltr" for t, _l, d in chain)
        for _t, lang, dirv in chain:
            if lang:
                return lang.lower().startswith("ar"), isolated
            if dirv:
                return dirv == "rtl", isolated
        return False, isolated

    def handle_starttag(self, tag, attrs_list):
        attrs = dict(attrs_list)
        line = self.getpos()[0]
        if tag == "html":
            self.html_attrs = attrs
        ar_ctx, isolated = self._ctx(attrs, tag)
        for name in self.ATTRS:
            if attrs.get(name):
                self.strings.append((attrs[name], line, ar_ctx, isolated))
        if tag == "meta" and attrs.get("content") and (
                attrs.get("name") == "description"
                or attrs.get("property") in ("og:title", "og:description",
                                             "twitter:title",
                                             "twitter:description")):
            self.strings.append((attrs["content"], line, ar_ctx, isolated))
        if tag == "a" and (attrs.get("href") or "").startswith("tel:"):
            self.tel_links.append((attrs["href"][4:], line))
        if tag not in ("meta", "link", "br", "img", "input", "hr",
                       "source", "area", "base", "col", "embed",
                       "track", "wbr"):
            self.stack.append((tag, attrs.get("lang") or attrs.get("hreflang"),
                               attrs.get("dir")))

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                break

    def handle_data(self, data):
        if any(t in ("script", "style") for t, _l, _d in self.stack):
            return
        if data.strip():
            ar_ctx, isolated = self._ctx()
            self.strings.append((data.strip(), self.getpos()[0],
                                 ar_ctx, isolated))


def check_html(path, text, f, glossary):
    parser = _HTMLStrings()
    try:
        parser.feed(text)
    except Exception as e:
        f.floor("arabic.html-parse", str(path), f"HTML parse failed: {e}")
        return
    lang = (parser.html_attrs.get("lang") or "").lower()
    dirv = parser.html_attrs.get("dir")
    if lang.startswith("ar") and dirv != "rtl":
        f.floor("arabic.lang-dir", f"{path}:1",
                '<html lang="ar"> without dir="rtl"')
    if dirv == "rtl" and not lang.startswith("ar"):
        f.floor("arabic.lang-dir", f"{path}:1",
                '<html dir="rtl"> without lang="ar"')
    for s, line, ar_ctx, isolated in parser.strings:
        check_string(s, f"{path}:{line}", f, glossary, ar_context=ar_ctx,
                     kind="html", isolated=isolated)
    for href, line in parser.tel_links:
        check_string(f"tel {href}", f"{path}:{line}", f, glossary)
    # rtl_check reuse: letter-spacing + bracket placeholder floors.
    if rc is not None:
        for msg in rc.arabic_letter_spacing_errors(str(path), text):
            f.floor("arabic.letter-spacing", msg.split(": ", 1)[0]
                    if ": " in msg else str(path), msg)
        for msg in rc.bidi_placeholder_errors(str(path), text):
            loc = msg.split(": mixed", 1)[0]
            if not any(i[1] == "arabic.placeholder-mixed" and i[2] == loc
                       for i in f.floors):
                f.floor("arabic.placeholder-mixed", loc, msg)


def check_md(path, text, f, glossary):
    for i, line in enumerate(text.splitlines(), 1):
        loc = f"{path}:{i}"
        # MD table glossary rows: | EN | AR | contradicting the glossary.
        if line.strip().startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) >= 2 and cells[0] in glossary \
                    and AR_LETTER.search(cells[1]) \
                    and cells[1] != glossary[cells[0]]:
                f.floor("arabic.glossary", loc,
                        f"table row {cells[0]!r} -> {cells[1]!r} contradicts "
                        f"glossary {glossary[cells[0]]!r}")
        s = re.sub(r"\]\([^)]*\)", "]", line)  # link destinations render LTR-safe
        check_string(s, loc, f, glossary, kind="md")
    if rc is not None:
        for msg in rc.arabic_letter_spacing_errors(str(path), text):
            f.floor("arabic.letter-spacing", str(path), msg)


def check_json(path, text, f, glossary):
    schema_mode = str(path).endswith(".schema.json")
    try:
        data = json.loads(text)
    except ValueError as e:
        f.floor("arabic.json-parse", str(path), f"invalid JSON: {e}")
        return

    def walk(node, keypath, ar_ctx=False):
        if isinstance(node, dict):
            if not schema_mode and isinstance(node.get("en"), str) \
                    and isinstance(node.get("ar"), str):
                check_pair(node["en"], node["ar"], f"{path} {keypath}", f, glossary)
            for k, v in node.items():
                if k.endswith("_en") and isinstance(v, str) \
                        and isinstance(node.get(k[:-3] + "_ar"), str):
                    check_pair(v, node[k[:-3] + "_ar"],
                               f"{path} {keypath}.{k}", f, glossary)
                walk(v, f"{keypath}.{k}",
                     ar_ctx or (not schema_mode and (
                         k == "ar" or k.endswith("_ar")
                         or k.startswith("ar_") or k == "ar-SA")))
        elif isinstance(node, list):
            for idx, v in enumerate(node):
                walk(v, f"{keypath}[{idx}]", ar_ctx)
        elif isinstance(node, str):
            check_string(node, f"{path} {keypath}", f, glossary,
                         ar_context=ar_ctx, kind="json")

    walk(data, "$")
    if rc is not None:
        for msg in rc.arabic_letter_spacing_errors(str(path), text):
            f.floor("arabic.letter-spacing", str(path), msg)


def scan(paths, glossary):
    f = Findings()
    files = []
    for p in paths:
        p = Path(p)
        if p.is_dir():
            files += sorted(x for x in p.rglob("*")
                            if x.is_file() and x.suffix.lower() in EXTS
                            and not (set(x.relative_to(p).parts[:-1]) & SKIP_DIRS))
        elif p.is_file():
            files.append(p)
        else:
            f.floor("arabic.path", str(p), "path not found")
    for path in files:
        f.stats["files"] += 1
        text = path.read_text(errors="ignore")
        ext = path.suffix.lower()
        if ext in (".html", ".htm"):
            check_html(path, text, f, glossary)
        elif ext == ".md":
            check_md(path, text, f, glossary)
        elif ext == ".json":
            check_json(path, text, f, glossary)
    return f


def render_check(samples, runner=None):
    """Fail-closed shaping proof. Returns (ok, message).
    runner(argv) -> (rc, output); injectable for fixtures."""
    if runner is None:
        def runner(argv):
            r = subprocess.run(argv, capture_output=True, text=True,
                               timeout=180)
            return r.returncode, (r.stdout + r.stderr).strip()
    rc_code, out = runner([sys.executable, str(HERE / "arabic_render.py"),
                           "--check"])
    if rc_code != 0:
        return False, ("UNVERIFIED: no shaping-safe Arabic render route "
                       f"(arabic_render --check rc={rc_code}: "
                       f"{out.splitlines()[-1] if out else 'no output'})")
    probe = " · ".join(samples[:12])[:600] or "سلام بالعالم"
    with tempfile.TemporaryDirectory() as td:
        png = str(Path(td) / "arabic-qa-probe.png")
        rc_code, out = runner([sys.executable,
                               str(HERE / "arabic_render.py"),
                               probe, "--out", png])
        ok = rc_code == 0 and Path(png).exists() \
            and Path(png).read_bytes()[:4] == b"\x89PNG"
        if not ok:
            return False, f"UNVERIFIED: Arabic probe render failed rc={rc_code}: {out[:200]}"
    return True, ("render probe ok (shaping route available; visual "
                  "judgement + native review still human)")


def collect_arabic_samples(paths, limit=12):
    samples = []
    for p in paths:
        p = Path(p)
        files = sorted(x for x in p.rglob("*.html")
                       if not (set(x.relative_to(p).parts[:-1]) & SKIP_DIRS)) \
            if p.is_dir() else [p]
        for path in files:
            parser = _HTMLStrings()
            try:
                parser.feed(path.read_text(errors="ignore"))
            except Exception:
                continue
            for s, _line, _ctx, _iso in parser.strings:
                if AR_LETTER.search(s) and len(s) > 3:
                    samples.append(s)
                    if len(samples) >= limit:
                        return samples
    return samples


def fixtures():
    glossary = load_glossary(ROOT / "references" / "arabic.md")
    ok = total = 0

    def t(name, cond):
        nonlocal ok, total
        total += 1
        ok += bool(cond)
        if not cond:
            print(f"FAIL {name}")

    t("glossary-loaded", len(glossary) >= 20 and glossary.get("Home") == "الرئيسية")
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        (d / "good.html").write_text(
            '<html lang="ar" dir="rtl"><head><title>المتجر</title></head>'
            "<body><h1>الرئيسية</h1>"
            "<p>اتصل على <bdi>+966 55 123 4567</bdi> أو راسلنا "
            "<bdi>hi@example.com</bdi></p>"
            "<p>[مؤقت: العنوان — بانتظار مراجعة عربية أصيلة]</p>"
            "<p>السعر ١١٥٫٠٠ ر.س</p></body></html>", encoding="utf-8")
        (d / "good.json").write_text(json.dumps(
            {"name": {"en": "Home", "ar": "الرئيسية"},
             "price_ar": "١١٥ ر.س"}, ensure_ascii=False), encoding="utf-8")
        (d / "tests").mkdir(); (d / "fixtures").mkdir()
        (d / "tests" / "bad.html").write_text(
            '<html lang="ar"><body><p>[PLACEHOLDER] مرحبا</p></body></html>',
            encoding="utf-8")
        (d / "fixtures" / "bad.json").write_text(
            json.dumps({"x_ar": "[TODO] مرحبا"}, ensure_ascii=False),
            encoding="utf-8")
        (d / "good.md").write_text(
            "# دليل\n\n| EN | AR |\n|---|---|\n| Home | الرئيسية |\n",
            encoding="utf-8")
        f = scan([d], glossary)
        t("good-clean", not f.floors)
        if f.floors:
            print(f.floors)
        t("good-placeholder-counted", f.stats["arabic_placeholders"] == 1)
        t("good-glossary-pair", f.stats["glossary_pairs"] >= 1)
        t("tests-fixtures-excluded", not f.floors)
        t("tests-explicit-scan-still-floors",
          bool(scan([d / "tests"], glossary).floors)
          and bool(scan([d / "fixtures" / "bad.json"], glossary).floors))

        bad = d / "bad"
        bad.mkdir()
        cases = {
            "placeholder-mixed.html":
                '<html lang="ar" dir="rtl"><body>'
                "<p>[PLACEHOLDER: AR pending] سماعات لاسلكية</p></body></html>",
            "unisolated.html":
                '<html lang="ar" dir="rtl"><body>'
                "<p>اتصل على +966551234567 الآن</p></body></html>",
            "letter-spacing.html":
                '<html lang="ar" dir="rtl"><head><style>'
                "h1{letter-spacing:.2em}</style></head>"
                "<body><h1>عنوان</h1></body></html>",
            "lang-dir.html":
                '<html lang="ar"><body><p>مرحبا</p></body></html>',
            "bidi-control.html":
                '<html lang="ar" dir="rtl"><body><p>مرحبا\u202ex</p></body></html>',
            "glossary.json": json.dumps(
                {"nav": {"en": "Home", "ar": "البيت"},
                 "cta": {"en": "Get started", "ar": "Get started"}},
                ensure_ascii=False),
            "numerals.json": json.dumps(
                {"a_ar": "السعر ١2٥", "b_ar": "العدد ۱۲۳"},
                ensure_ascii=False),
            "dates.md": "# مواعيد\n\nالموعد 21/12/2026 والتسليم 2026-02-30\n",
            "phone-iban.md":
                "# تواصل\n\nاتصل على ⁦+966 11 123 4567⁩ "
                "والآيبان SA0380000000608010167518\n",
            "broken.json": "{not json",
        }
        for name, content in cases.items():
            (bad / name).write_text(content, encoding="utf-8")
        f = scan([bad], glossary)
        rules = {i[1] for i in f.floors}
        for rule in ("arabic.placeholder-mixed", "arabic.unisolated-ltr",
                     "arabic.letter-spacing", "arabic.lang-dir",
                     "arabic.bidi-control", "arabic.glossary",
                     "arabic.numeral-mixed-run", "arabic.numeral-system",
                     "arabic.date-ambiguous", "arabic.date-invalid",
                     "arabic.phone-invalid", "arabic.iban-invalid",
                     "arabic.json-parse"):
            t(f"bad-floors-{rule}", rule in rules)
        t("bad-ar-equals-en-warns",
          any(i[1] == "arabic.ar-equals-en" for i in f.warns))
        # Isolated latin placeholder in Arabic is the sanctioned escape.
        iso = d / "iso.html"
        iso.write_text('<html lang="ar" dir="rtl"><body><p>الحالة '
                       "<bdi>UNVERIFIED</bdi> الآن</p></body></html>",
                       encoding="utf-8")
        t("isolated-placeholder-clean", not scan([iso], glossary).floors)
    # Render fail-closed: no route -> UNVERIFIED, never pass.
    ok_r, msg = render_check(["سلام"], runner=lambda argv: (2, "UNVERIFIED"))
    t("render-fail-closed", not ok_r and "UNVERIFIED" in msg)
    print(f"arabic_qa fixtures: {ok}/{total} passed")
    return 0 if ok == total else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("paths", nargs="*", help="files/dirs (default gallery scaffolds templates)")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--render", action="store_true",
                    help="fail-closed shaping render proof (exit 2 if no route)")
    ap.add_argument("--glossary", default=str(ROOT / "references" / "arabic.md"))
    ap.add_argument("--fixtures", action="store_true")
    a = ap.parse_args(argv)
    if a.fixtures:
        return fixtures()
    paths = a.paths or [str(ROOT / "gallery"), str(ROOT / "scaffolds"),
                        str(ROOT / "templates")]
    glossary = load_glossary(a.glossary)
    if not glossary:
        print(f"UNVERIFIED: glossary not loaded from {a.glossary}",
              file=sys.stderr)
        return 2
    f = scan(paths, glossary)
    render_msg = None
    if a.render:
        ok_r, render_msg = render_check(collect_arabic_samples(paths))
        if not ok_r:
            print(render_msg, file=sys.stderr)
            return 2
    if a.json:
        print(json.dumps({
            "stats": f.stats, "glossary_terms": len(glossary),
            "floors": [{"rule": r, "location": loc, "message": m}
                       for _s, r, loc, m in f.floors],
            "warnings": [{"rule": r, "location": loc, "message": m}
                         for _s, r, loc, m in f.warns],
            "render": render_msg,
            "note": "machine-QA only; native review UNVERIFIED until named reviewer",
        }, ensure_ascii=False, indent=1))
    else:
        for sev, rule, loc, msg in f.items:
            print(f"{sev} {rule} {loc}: {msg}")
        if render_msg:
            print(render_msg)
        print(f"arabic_qa: {f.stats['files']} files, {f.stats['strings']} strings, "
              f"{f.stats['arabic_strings']} arabic, "
              f"{f.stats['arabic_placeholders']} arabic placeholders (UNVERIFIED), "
              f"{f.stats['glossary_pairs']} en/ar pairs vs {len(glossary)} glossary terms; "
              f"{len(f.floors)} floor, {len(f.warns)} warn "
              "(machine-QA only; native review still required)")
    return 1 if f.floors else 0


if __name__ == "__main__":
    sys.exit(main())
