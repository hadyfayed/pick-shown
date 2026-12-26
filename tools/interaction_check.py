#!/usr/bin/env python3
"""Static interaction gate (kit-original; Owl-Listener class, own code).

Folded from the Owl-Listener/designer-skills survey (MIT @42241ae,
references/designer-skills-adoption.md): the 24 fetched gap skills
(form-design, search-ux, error-handling-ux, data-visualization,
accessibility-audit, ...) shipped as rules only, with no gates. This
checker owns the deterministic subset a source scan can actually
decide — no upstream code, no guessing at runtime behaviour.

  FLOOR  ux.autocomplete: a known personal-data field (email, tel,
         name, address, postal code, city, country, card, one-time
         code; EN+AR name/id/label/placeholder) with no autocomplete
         token, autocomplete="off", or a token for a different field
         (WCAG 1.3.5 identify input purpose). section-*/shipping/
         billing prefixes pass. Unknown/custom fields are silent.
  REFLEX ux.input-type: known field wearing the wrong input type
         (email/tel/url/search as text loses keyboard + validation);
         escalates to FLOOR where it is a defect, not a preference:
         password not type=password (echoed secret), tel as
         type=number (spinner, strips + and leading zeros).
  FLOOR  ux.error-association: aria-invalid with no
         aria-describedby, or an error-marked element (class/id
         error/invalid, EN+AR text) that no aria-describedby
         references and that carries no role=alert / aria-live.
         Colour-only, unassociated error text is invisible to AT.
  REFLEX ux.search-form: a form containing a search input without
         role=search (or <search>) landmark and/or without a submit
         affordance (button/input type=submit; a bare <button> in a
         form submits). Labelling itself is frontend.label's Floor,
         not re-checked here. Instant-search may justify no submit —
         Reflex, recorded reason, or ux-allow.
  FLOOR  ux.chart-alt: chart-marked canvas/svg/container (class/id/
         data chart|graph|viz, recharts/chartjs) with no text
         alternative: role=img + aria-label/labelledby, <title>/
         <desc> in svg, fallback text in canvas, aria-describedby,
         or a data <table> in the same file (WCAG 1.1.1).
         Unmarked canvas/svg (signature, decoration, logo) silent.
  FLOOR  ux.live-region: loading/spinner/skeleton markup (class or
         EN+AR loading text) with no aria-live / role=status /
         role=alert / aria-busy anywhere in the file (WCAG 4.1.3
         status messages). aria-hidden spinner beside a status
         region passes via the file-level region.

Not statically decidable, deliberately NOT gated (register in
references/designer-skills-adoption.md): empty-state presence,
validation timing, error-copy quality, focus management after
submit, search relevance/facets, chart choice/axis integrity,
state-machine completeness, heuristic-evaluation findings.

Dynamic JSX is never guessed: spread props ({...props},
{...register(...)}) suppress missing-attribute findings on that
element; type={expr} / autoComplete={expr} are unknown, silent.
Escape per element/line: ux-allow: <reason> (reason required).

Usage: interaction_check.py TARGET... [--json] | --fixtures | --help
Exit 0 no floor, 1 floor findings, 2 usage/not found.
"""
import json
import re
import sys
import tempfile
from pathlib import Path

EXTS = {".html", ".htm", ".tsx", ".jsx", ".ts", ".js", ".vue",
        ".svelte"}
SKIP = {".git", "node_modules", "vendor", "__pycache__"}

# kind -> (autocomplete tokens, expected type or None, keyword regex)
# Keywords match name/id (word-ish) and label/placeholder/aria text.
KINDS = [
    ("one-time-code", {"one-time-code"}, None,
     r"one[-_ ]?time|otp|verification[-_ ]?code|رمز\s*(التحقق|التأكيد)"),
    ("password", {"current-password", "new-password"}, "password",
     r"password|passwd|كلمة\s*(المرور|السر)"),
    ("email", {"email"}, "email",
     r"e[-_ ]?mail|البريد\s*الإلكتروني|الايميل|الإيميل"),
    ("tel", {"tel", "tel-national", "tel-country-code", "tel-area-code",
             "tel-local"}, "tel",
     r"phone|telephone|mobile|whatsapp|هاتف|جوال|موبايل|واتساب"),
    ("cc-number", {"cc-number"}, None,
     r"card[-_ ]?number|cc[-_ ]?number|رقم\s*البطاقة"),
    ("postal-code", {"postal-code"}, None,
     r"postal|zip[-_ ]?code|الرمز\s*البريدي"),
    ("street-address", {"street-address", "address-line1",
                        "address-line2", "address-line3"}, None,
     r"street|address[-_ ]?line|الشارع|عنوان\s*(السكن|الشحن|الفوترة)"),
    ("address-level2", {"address-level2"}, None,
     r"\bcity\b|المدينة"),
    ("country-name", {"country-name", "country"}, None,
     r"\bcountry\b|الدولة|البلد"),
    ("given-name", {"given-name"}, None,
     r"first[-_ ]?name|given[-_ ]?name|الاسم\s*الأول"),
    ("family-name", {"family-name"}, None,
     r"last[-_ ]?name|family[-_ ]?name|surname|اسم\s*العائلة|اللقب"),
    ("username", {"username"}, None,
     r"user[-_ ]?name|اسم\s*المستخدم"),
    ("organization", {"organization"}, None,
     r"company|organization|organisation|الشركة|المؤسسة"),
    ("url", {"url"}, "url",
     r"website|homepage|الموقع\s*الإلكتروني"),
    # bare "name" last: only exact-ish identifiers / person labels,
    # never product/company/file/project names (company caught above)
    ("name", {"name"}, None,
     r"(?:^|[-_\s])(?:full[-_ ]?)?name(?:$|[-_\s])|الاسم\s*الكامل|"
     r"اسمك|your\s+name"),
]
NOT_PERSON_NAME = re.compile(
    r"product|project|file|brand|store|shop|domain|host|event|team|"
    r"group|category|title|المنتج|المشروع|الملف", re.I)
SEARCH_WORD = re.compile(r"search|بحث|ابحث", re.I)
ERROR_MARK = re.compile(r"(?:^|[-_\s])(?:field[-_]?)?(?:error|invalid|"
                        r"err[-_]?msg|error[-_]?message)(?:$|[-_\s])", re.I)
ERROR_TEXT = re.compile(
    r"invalid|required|must be|please enter|خطأ|غير\s*صالح|مطلوب|"
    r"يرجى\s*إدخال", re.I)
CHART_MARK = re.compile(
    r"chart|graph|data[-_]?viz|recharts|chartjs|echarts|plotly|"
    r"رسم\s*بياني|مخطط", re.I)
LOADING_MARK = re.compile(
    r"spinner|loading|skeleton|loader|جارٍ?\s*(التحميل|المعالجة)|"
    r"قيد\s*التحميل", re.I)
TAG_RE = re.compile(r"<([A-Za-z][\w.-]*)\b([^>]*?)(/?)>", re.S)


def collect(targets):
    files = []
    for t in targets:
        p = Path(t).expanduser()
        if p.is_dir():
            for f in sorted(p.rglob("*")):
                if f.is_file() and f.suffix.lower() in EXTS \
                        and not (set(f.parts) & SKIP):
                    files.append(f)
        elif p.is_file():
            files.append(p)
        else:
            return None
    return files


def attr(attrs, *names):
    """Static attribute value, '' if absent, None if dynamic {expr}."""
    for name in names:
        m = re.search(rf"""\b{name}\s*=\s*(?:"([^"]*)"|'([^']*)'|\{{)""",
                      attrs)
        if m:
            if m.group(1) is None and m.group(2) is None:
                return None  # dynamic value: unknown, never guessed
            return m.group(1) if m.group(1) is not None else m.group(2)
        if re.search(rf"\b{name}\b(?!\s*=)", attrs):
            return ""  # bare boolean-ish attribute present
    return ""


def has_attr(attrs, *names):
    return any(re.search(rf"\b{n}\b", attrs) for n in names)


def allowed(text):
    for m in re.finditer(r"ux-allow:[ \t]*(\S[^\n\r]*)", text):
        reason = re.sub(r"(-->|\*/)$", "", m.group(1)).strip()
        if len(reason) >= 8 and not re.search(
                r"PLACEHOLDER|\{\{|\b(TODO|TBD)\b", reason, re.I):
            return True
    return False


def _strip_comments(text):
    """Blank HTML/JS comments (ux-allow comments kept): an
    aria-live mentioned in a comment is not a live region, and
    commented-out markup is not markup."""
    def blank(m):
        if "ux-allow:" in m.group(0):
            return m.group(0)
        return "".join("\n" if c == "\n" else " "
                       for c in m.group(0))
    text = re.sub(r"<!--.*?-->", blank, text, flags=re.S)
    text = re.sub(r"/\*.*?\*/", blank, text, flags=re.S)
    return text


def strip_tags(s):
    return " ".join(re.sub(r"<[^>]+>", " ", s).split())


def labels_by_for(text):
    out = {}
    for m in re.finditer(r"<label\b([^>]*)>(.*?)</label\s*>",
                         text, re.S | re.I):
        target = attr(m.group(1), "for", "htmlFor")
        if target:
            out[target] = strip_tags(m.group(2))
    return out


def field_kind(hay):
    if NOT_PERSON_NAME.search(hay):
        # company/organization still wins via its own keyword below
        if not re.search(r"company|organization|organisation|الشركة",
                         hay, re.I):
            return None
    for kind, tokens, typ, pat in KINDS:
        if re.search(pat, hay, re.I):
            return kind, tokens, typ
    return None


def _aria_targets(attrs, ids, emit, pos, spread):
    if spread:
        return
    for aria_attr in ("aria-describedby", "aria-errormessage",
                      "aria-labelledby", "aria-controls"):
        target = attr(attrs, aria_attr)
        if target:
            for tid in target.split():
                if tid not in ids:
                    emit("FLOOR", "ux.error-association", pos,
                         f"{aria_attr}={tid!r} points at no "
                         "element id in the scanned files — the "
                         "association is dangling, invisible to AT")


def is_honeypot(text, m):
    raw = m.group(0)
    if re.search(r"honeypot|bot[-_]?(?:field|trap)|gotcha", raw, re.I):
        return True
    ctx = text[max(0, m.start()-200):m.start()] + raw
    return bool(re.search(r'aria-hidden\s*=\s*(?:"true"|\{true\}|true)', ctx)) and bool(re.search(r'tabIndex\s*=\s*\{-1\}|tabindex\s*=\s*"-1"', raw))

def check_file(f, text, referenced_ids, out, all_ids=None):
    text = _strip_comments(text)
    labels = labels_by_for(text)
    ids = {m.group(1) or m.group(2) for m in re.finditer(
        r"""\bid\s*=\s*(?:"([^"]+)"|'([^']+)')""", text)}
    if all_ids:
        ids |= all_ids  # component composition across scanned files
    has_table = bool(re.search(r"<table\b", text, re.I))
    has_live = bool(re.search(
        r"aria-live|role\s*=\s*[\"'](?:status|alert|log)[\"']|"
        r"aria-busy", text, re.I))
    loading_hits = []

    def emit(sev, rule, pos, msg):
        line = text[:pos].count("\n") + 1
        out.append((sev, rule, f"{f.name}:{line} {msg}", str(f)))

    def suppressed(attrs, pos):
        return allowed(attrs) or \
            allowed(text[max(0, pos - 200):pos])

    # --- forms: search landmark / submit affordance -----------------
    for m in re.finditer(r"<(form|search)\b([^>]*)>(.*?)</\1\s*>",
                         text, re.S | re.I):
        tag, attrs, inner = m.group(1).lower(), m.group(2), m.group(3)
        if suppressed(attrs, m.start()):
            continue
        is_search = tag == "search" or \
            (attr(attrs, "role") or "").lower() == "search" or \
            bool(SEARCH_WORD.search(
                " ".join(str(attr(attrs, a) or "") for a in
                         ("action", "id", "class", "className",
                          "aria-label")))) or \
            bool(re.search(r"<input\b[^>]*\btype\s*=\s*[\"']search[\"']",
                           inner, re.I)) or \
            bool(re.search(r"<input\b[^>]*\b(?:name|id)\s*=\s*"
                           r"[\"'](?:q|query|search|keyword)[\"']",
                           inner, re.I))
        if not is_search:
            continue
        missing = []
        if tag != "search" and \
                (attr(attrs, "role") or "").lower() != "search":
            missing.append("role=search landmark")
        submit = bool(re.search(
            r"<(?:button|input)\b[^>]*\btype\s*=\s*"
            r"[\"'](?:submit|image)[\"']", inner, re.I)) or \
            any(not has_attr(b.group(1), "type")
                for b in re.finditer(r"<button\b([^>]*)>", inner, re.I))
        if not submit:
            missing.append("submit affordance")
        if missing:
            emit("REFLEX", "ux.search-form", m.start(),
                 "search form missing " + " + ".join(missing) +
                 " — role=search (or <search>) and a submit button; "
                 "instant-search records its reason / ux-allow")

    # --- element scan ----------------------------------------------
    for m in TAG_RE.finditer(text):
        tag, attrs = m.group(1), m.group(2)
        low = tag.lower()
        if suppressed(attrs, m.start()):
            continue
        spread = "{..." in attrs
        _aria_targets(attrs, ids, emit, m.start(), spread)
        cls = " ".join(str(attr(attrs, a) or "")
                       for a in ("class", "className"))
        ident = " ".join(str(attr(attrs, a) or "")
                         for a in ("id", "name", "data-testid"))
        inner_end = text.find(f"</{tag}", m.end())
        inner = text[m.end():inner_end] if inner_end != -1 else ""

        # inputs: autocomplete + type + error association
        if low in ("input", "textarea", "select") or \
                tag in ("Input", "TextInput", "TextField"):
            typ = attr(attrs, "type")
            if is_honeypot(text, m):  # issue #39
                pass
            elif typ and typ.lower() in ("hidden", "checkbox", "radio",
                                       "submit", "button", "file",
                                       "range", "color", "image",
                                       "reset"):
                pass
            else:
                hay = " ".join(x for x in (
                    ident, attr(attrs, "placeholder") or "",
                    attr(attrs, "aria-label") or "",
                    labels.get(attr(attrs, "id") or "", "")) if x)
                found = field_kind(hay) if hay.strip() else None
                # Missing type defaults to text in HTML: a
                # password field with no type echoes the secret.
                eff_typ = typ
                if low == "input" and typ == "" and not spread:
                    eff_typ = "text"
                # search input type: known field, no autocomplete due
                if SEARCH_WORD.search(hay) and not found:
                    if eff_typ == "text":
                        emit("REFLEX", "ux.input-type", m.start(),
                             "search field type=text — type=search "
                             "gets the clear affordance + semantics")
                if found:
                    kind, tokens, want_type = found
                    ac = attr(attrs, "autocomplete", "autoComplete")
                    if not spread and ac is not None:
                        got = ac.strip().lower().split()
                        token = got[-1] if got else ""
                        if not ac.strip() or token == "off":
                            emit("FLOOR", "ux.autocomplete", m.start(),
                                 f"{kind} field has no autocomplete "
                                 f"token — autocomplete=\"{kind}\" "
                                 "(WCAG 1.3.5); autofill is the "
                                 "fastest form filler there is")
                        elif token not in tokens:
                            emit("FLOOR", "ux.autocomplete", m.start(),
                                 f"{kind} field autocomplete="
                                 f"\"{ac}\" names a different field "
                                 f"— expected \"{kind}\" (prefixes "
                                 "section-*/shipping/billing ok)")
                    if want_type and eff_typ is not None and \
                            eff_typ != "" and \
                            eff_typ.lower() != want_type:
                        if kind == "password" or \
                                (kind == "tel" and
                                 eff_typ.lower() == "number"):
                            emit("FLOOR", "ux.input-type", m.start(),
                                 f"{kind} field type={eff_typ}"
                                 + (" (missing type defaults to "
                                    "text)" if typ == "" else "")
                                 + f" — must be type={want_type} "
                                 + ("(echoed secret)" if kind ==
                                    "password" else
                                    "(number strips +/leading zeros, "
                                    "adds a spinner)"))
                        elif eff_typ.lower() == "text":
                            emit("REFLEX", "ux.input-type", m.start(),
                                 f"{kind} field type=text — "
                                 f"type={want_type} gets the right "
                                 "keyboard + native validation")
            invalid = attr(attrs, "aria-invalid")
            if invalid and invalid.lower() in ("true", "grammar",
                                               "spelling") and \
                    not spread and \
                    not has_attr(attrs, "aria-describedby",
                                 "aria-errormessage"):
                emit("FLOOR", "ux.error-association", m.start(),
                     "aria-invalid with no aria-describedby — the "
                     "error text is not programmatically associated "
                     "with the field")

        # error-marked element: referenced or announced, else floor
        if low in ("p", "span", "div", "small", "li") and \
                (ERROR_MARK.search(cls + " " + ident) or
                 (re.search(r"error|invalid", cls + ident, re.I) and
                  ERROR_TEXT.search(strip_tags(inner)))):
            eid = attr(attrs, "id") or ""
            announced = has_attr(attrs, "aria-live") or \
                (attr(attrs, "role") or "").lower() in ("alert",
                                                        "status")
            if not announced and eid not in referenced_ids:
                emit("FLOOR", "ux.error-association", m.start(),
                     "error text not associated: give it an id and "
                     "point the field's aria-describedby at it (or "
                     "role=alert for a form-level summary)")

        # chart-marked viz: text alternative required
        if low in ("canvas", "svg", "div", "figure") and \
                CHART_MARK.search(cls + " " + ident + " " +
                                  str(attr(attrs, "data-chart")
                                      or "")):
            alt = (attr(attrs, "aria-label") or "").strip() or \
                has_attr(attrs, "aria-labelledby",
                         "aria-describedby") or \
                (low == "svg" and bool(re.search(
                    r"<(?:title|desc)\b", inner, re.I))) or \
                (low == "canvas" and bool(strip_tags(inner))) or \
                has_table
            if not alt and not spread:
                emit("FLOOR", "ux.chart-alt", m.start(),
                     f"chart <{low}> has no text alternative — "
                     "role=img + aria-label summary, <title>/<desc>, "
                     "canvas fallback text, or a data <table> "
                     "(WCAG 1.1.1)")

        # loading markup: needs a live region somewhere in file
        if LOADING_MARK.search(cls + " " + ident) or \
                (low in ("p", "span", "div", "button") and
                 re.search(r"^\s*(loading|جارٍ?\s*التحميل)",
                           strip_tags(inner), re.I)):
            if (attr(attrs, "aria-hidden") or "").lower() != "true":
                loading_hits.append(m.start())

    if loading_hits and not has_live:
        emit("FLOOR", "ux.live-region", loading_hits[0],
             "loading/spinner markup with no aria-live / role=status "
             "/ aria-busy in file — async state is never announced "
             "(WCAG 4.1.3)")


def check(files):
    texts = {f: _strip_comments(f.read_text(errors="ignore"))
             for f in files}
    referenced = set()
    for text in texts.values():
        for m in re.finditer(r"aria-describedby\s*=\s*[\"']([^\"']+)",
                             text):
            referenced.update(m.group(1).split())
        for m in re.finditer(r"aria-errormessage\s*=\s*[\"']([^\"']+)",
                             text):
            referenced.update(m.group(1).split())
    all_ids = set()
    for text in texts.values():
        all_ids |= {m.group(1) or m.group(2) for m in re.finditer(
            r"""\bid\s*=\s*(?:"([^"]+)"|'([^']+)')""", text)}
    out = []
    for f in files:
        if f.suffix.lower() in EXTS:
            check_file(f, texts[f], referenced, out, all_ids)
    seen, dedup = set(), []
    for item in out:
        if item not in seen:
            seen.add(item)
            dedup.append(item)
    return dedup


GOOD = """<form role="search" action="/search">
<label for="q">Search</label>
<input id="q" name="q" type="search">
<button type="submit">Search</button></form>
<form>
<label for="em">Email</label>
<input id="em" name="email" type="email" autocomplete="email"
 aria-invalid="true" aria-describedby="em-err">
<p class="field-error" id="em-err">Enter a valid email</p>
<label for="ph">Phone</label>
<input id="ph" name="phone" type="tel" autocomplete="shipping tel">
<label for="pw">Password</label>
<input id="pw" name="password" type="password"
 autocomplete="current-password">
<label for="fn">Full name</label>
<input id="fn" name="full_name" type="text" autocomplete="name">
<div aria-hidden="true"><input name="website" type="text" tabIndex={-1} autoComplete="off"></div>
<label for="pn">Product name</label>
<input id="pn" name="product_name" type="text">
<input name="email" type="email" {...register("email")}>
</form>
<figure><canvas class="revenue-chart" role="img"
 aria-label="Revenue rose 12% in Q3">Revenue table below</canvas>
</figure>
<svg class="sales-graph" role="img"><title>Sales by month</title>
<rect width="10" height="10"/></svg>
<div role="status" aria-live="polite"><span class="spinner"
 aria-hidden="true"></span>Loading…</div>
"""
BAD = """<form action="/search">
<label for="q">Search</label>
<input id="q" name="q" type="text">
</form>
<form>
<label for="em">Email</label>
<input id="em" name="email" type="text" aria-invalid="true">
<p class="field-error">Invalid email</p>
<label for="ph">Phone</label>
<input id="ph" name="phone" type="number" autocomplete="off">
<label for="pw">Password</label>
<input id="pw" name="password" type="text"
 autocomplete="current-password">
<label for="ad">Street address</label>
<input id="ad" name="street" type="text" autocomplete="email">
</form>
<canvas id="revenue-chart"></canvas>
<div class="spinner"></div><p>Loading results</p>
"""
AR_BAD = """<form>
<label for="em">البريد الإلكتروني</label>
<input id="em" name="contact" type="text">
<label for="pw">كلمة المرور</label>
<input id="pw" name="secret" type="text"
 autocomplete="current-password">
<p class="error">خطأ: هذا الحقل مطلوب</p>
<div class="loading">جارٍ التحميل</div>
</form>
"""
ALLOW = """<!-- ux-allow: admin-only lookup, autofill breaks shared device -->
<input name="email" type="email">
<input name="phone" type="tel" data-note="ux-allow: kiosk, no autofill profile exists">
"""


def fixtures():
    cases = []
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        for name, body in (("good.html", GOOD), ("bad.html", BAD),
                           ("ar.html", AR_BAD), ("allow.html", ALLOW)):
            (root / name).write_text(body)
        good = check([root / "good.html"])
        bad = check([root / "bad.html"])
        ar = check([root / "ar.html"])
        allow = check([root / "allow.html"])

        def n(findings, rule, sev=None):
            return sum(r == rule and (sev is None or s == sev)
                       for s, r, _, _ in findings)

        cases.append(("good page clean (search/autocomplete/error/"
                      "chart/live/spread/product-name)", good == []))
        cases.append(("bad: autocomplete missing+off+wrong-token "
                      "floored x3",
                      n(bad, "ux.autocomplete", "FLOOR") == 3))
        cases.append(("bad: input-type password+tel-number floor, "
                      "email+search text reflex",
                      n(bad, "ux.input-type", "FLOOR") == 2 and
                      n(bad, "ux.input-type", "REFLEX") == 2))
        cases.append(("bad: error unassociated floored (invalid + "
                      "orphan error text)",
                      n(bad, "ux.error-association", "FLOOR") == 2))
        cases.append(("bad: search form reflex (no landmark/submit)",
                      n(bad, "ux.search-form", "REFLEX") == 1))
        cases.append(("bad: chart canvas no alt floored",
                      n(bad, "ux.chart-alt", "FLOOR") == 1))
        cases.append(("bad: loading no live region floored once",
                      n(bad, "ux.live-region", "FLOOR") == 1))
        cases.append(("arabic: email autocomplete + password type + "
                      "error + loading floored",
                      n(ar, "ux.autocomplete", "FLOOR") >= 1 and
                      n(ar, "ux.input-type", "FLOOR") == 1 and
                      n(ar, "ux.error-association", "FLOOR") == 1 and
                      n(ar, "ux.live-region", "FLOOR") == 1))
        cases.append(("ux-allow escape hatch honoured", allow == []))
        extra = {
            "notype.html": (
                '<label for="pw">Password</label>'
                '<input id="pw" name="password" '
                'autocomplete="current-password">'),
            "acon.html": (
                '<input name="email" type="email" '
                'autocomplete="on">'),
            "dangling.html": (
                '<input name="email" type="email" '
                'autocomplete="email" aria-invalid="true" '
                'aria-describedby="no-such-error">'),
            "commentlive.html": (
                "<!-- aria-live=polite role=status -->"
                '<div class="spinner"></div>'),
            "commentinput.html": (
                '<!-- <input name="password" type="text"> -->'
                "<p>Real content</p>"),
        }
        for name, body in extra.items():
            (root / name).write_text(body)
        cases.append(("missing type on password floors (defaults text)",
                      n(check([root / "notype.html"]),
                        "ux.input-type", "FLOOR") == 1))
        cases.append(("autocomplete=on floors (names no field)",
                      n(check([root / "acon.html"]),
                        "ux.autocomplete", "FLOOR") == 1))
        cases.append(("dangling aria-describedby target floors",
                      n(check([root / "dangling.html"]),
                        "ux.error-association", "FLOOR") == 1))
        cases.append(("aria-live in a comment is not a live region",
                      n(check([root / "commentlive.html"]),
                        "ux.live-region", "FLOOR") == 1))
        cases.append(("commented-out input is not markup",
                      check([root / "commentinput.html"]) == []))
    ok = True
    for name, passed in cases:
        print(("ok  " if passed else "FAIL"), name)
        ok = ok and passed
    print(f"interaction_check fixtures: "
          f"{sum(p for _, p in cases)}/{len(cases)}")
    return 0 if ok else 1


def main(argv):
    if "--help" in argv or "-h" in argv:
        print(__doc__)
        return 0
    if "--fixtures" in argv:
        return fixtures()
    targets = [a for a in argv if not a.startswith("--")]
    if not targets:
        print(__doc__)
        return 2
    files = collect(targets)
    if files is None:
        print("interaction_check: target not found", file=sys.stderr)
        return 2
    findings = check(files)
    if "--json" in argv:
        print(json.dumps([{"severity": s, "rule": r, "message": m,
                           "file": f} for s, r, m, f in findings]))
    else:
        for sev, rule, msg, _f in findings:
            print(f"{sev} {rule} {msg}")
        floors = sum(s == "FLOOR" for s, *_ in findings)
        print(f"interaction_check: {len(files)} file(s), {floors} "
              f"floor, {len(findings) - floors} reflex (static scan; "
              "runtime behaviour = harness/review territory)")
    return 1 if any(s == "FLOOR" for s, *_ in findings) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
