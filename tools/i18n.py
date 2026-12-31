#!/usr/bin/env python3
"""Single-source i18n out of the box: one template + locale dictionaries.

Never separate EN/AR HTML pages (they drift — Pick Shown's own AR home
sat at ٣٧/١٩٤ while EN said 38/229). One template set renders every
locale from dictionaries with identical keys.

  i18n.py init DEST [--locales en,ar]   stamp starter dictionaries+template
  i18n.py check DIR [DIR...]            parity gate (keys/placeholders/
                                        ICU syntax/template keys/
                                        separate-page drift)
  i18n.py render SRC OUT [--locales]    render {{t:key}} templates per locale
  i18n.py --fixtures                    self-test

Layout: DIR/_i18n/<locale>.json (or DIR/<locale>.json), templates are
*.tmpl / *.html with {{t:key}}, {{locale}}, {{dir}}, {{num:N}} (derived
count, Arabic-Indic digits in ar). RTL locales: ar he fa ur.
"""
import argparse, json, re, shutil, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RTL = {"ar", "he", "fa", "ur"}
AR_DIGITS = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")
KEY_RE = re.compile(r"\{\{t:([\w.-]+)\}\}")
PH_RE = re.compile(r"\{(\w+)\}")
PLURAL_CATS = {"zero", "one", "two", "few", "many", "other"}
CHOICE_TYPES = {"plural", "select", "selectordinal"}


def _icu_parse(s, i=0, nested=False):
    """Parse one ICU message (or branch body). Returns (next_i, errors,
    arg names in order). A malformed message that is equally malformed
    in every locale passes parity, so syntax itself is floored here:
    unbalanced braces, a plural/select/selectordinal without the
    required `other` branch, or an unknown plural category."""
    errs, args = [], []
    while i < len(s):
        c = s[i]
        if c == "'":
            if s[i + 1:i + 2] == "'":
                i += 2  # escaped apostrophe
            elif s[i + 1:i + 2] in "{}#|":
                j = s.find("'", i + 2)  # quoted literal
                i = len(s) if j < 0 else j + 1
            else:
                i += 1
        elif c == "}":
            if nested:
                return i + 1, errs, args
            errs.append("unbalanced '}'")
            i += 1
        elif c == "{":
            i, e, a = _icu_arg(s, i)
            errs += e; args += a
        else:
            i += 1
    if nested:
        errs.append("unbalanced '{' (missing '}')")
    return i, errs, args


def _icu_arg(s, i):
    """Parse one {arg...} starting at s[i] == '{'."""
    if s.startswith("{{", i):  # mustache-style placeholder, not ICU
        m = re.match(r"\{\{\s*([A-Za-z_]\w*)\s*\}\}", s[i:])
        if m:
            return i + m.end(), [], [m.group(1)]
    m = re.match(r"\{\s*([A-Za-z_]\w*|\d+)\s*", s[i:])
    if not m:
        return i + 1, ["'{' does not start a placeholder"], []
    name, j = m.group(1), i + m.end()
    if j < len(s) and s[j] == "}":
        return j + 1, [], [name]
    if j >= len(s) or s[j] != ",":
        return j, [f"placeholder {{{name} is not closed"], [name]
    m = re.match(r",\s*([A-Za-z]+)\s*", s[j:])
    if not m:
        return j, [f"{{{name}, ...}} has no format type"], [name]
    typ, j = m.group(1), j + m.end()
    if typ not in CHOICE_TYPES:
        # number/date/time/...: skip to the matching close brace.
        depth = 1
        while j < len(s) and depth:
            depth += (s[j] == "{") - (s[j] == "}")
            j += 1
        return j, ([] if not depth else
                   [f"{{{name}, {typ}, ...}} is not closed"]), [name]
    if j < len(s) and s[j] == ",":  # style: offset:N and/or branches
        j += 1
        m = re.match(r"\s*offset\s*:\s*\d+\s*", s[j:])
        if m:
            j += m.end()
    errs, args, selectors = [], [name], []
    while True:
        m = re.match(r"\s*(=\d+|[A-Za-z_][\w-]*)\s*\{", s[j:])
        if not m:
            if j < len(s) and s[j] == "}":
                j += 1
                break
            errs.append(f"{{{name}, {typ}, ...}} branch is malformed")
            break
        selectors.append(m.group(1))
        j, e, a = _icu_parse(s, j + m.end(), nested=True)
        errs += e; args += a
        if j > len(s):
            break
    if "other" not in selectors:
        errs.append(f"{{{name}, {typ}, ...}} has no required 'other' branch")
    if typ in ("plural", "selectordinal"):
        bad = [x for x in selectors
               if not x.startswith("=") and x not in PLURAL_CATS]
        if bad:
            errs.append(f"{{{name}, {typ}, ...}} unknown category "
                        f"{', '.join(bad)}")
    return j, errs, args


def icu_errors(value):
    return _icu_parse(str(value))[1]


def placeholders(value):
    return _icu_parse(str(value))[2]


def num(n, locale):
    s = str(n)
    return s.translate(AR_DIGITS) if locale == "ar" else s


def dict_dir(d):
    d = Path(d)
    return d / "_i18n" if (d / "_i18n").is_dir() else d


def load_dicts(d):
    dd = dict_dir(d)
    out = {}
    for f in sorted(dd.glob("*.json")):
        if re.fullmatch(r"[a-z]{2}(-[A-Z]{2})?", f.stem):
            out[f.stem] = json.loads(f.read_text())
    return out


def flatten(obj, prefix=""):
    out = {}
    for k, v in obj.items():
        key = f"{prefix}.{k}" if prefix else k
        if isinstance(v, dict):
            out.update(flatten(v, key))
        else:
            out[key] = v
    return out


def check(d):
    """Return list of FLOOR messages; empty = parity holds."""
    d = Path(d)
    dicts = load_dicts(d)
    errs = []
    if len(dicts) < 2:
        return [f"{d}: need >=2 locale dictionaries, found {sorted(dicts)}"]
    flat = {loc: flatten(v) for loc, v in dicts.items()}
    for loc, m in flat.items():
        for k in sorted(m):
            for e in icu_errors(m[k]):
                errs.append(f"{loc}: ICU syntax {k}: {e}")
    base_loc = "en" if "en" in flat else sorted(flat)[0]
    base = flat[base_loc]
    for loc, m in flat.items():
        if loc == base_loc:
            continue
        for k in sorted(set(base) - set(m)):
            errs.append(f"{loc}: missing key {k}")
        for k in sorted(set(m) - set(base)):
            errs.append(f"{loc}: extra key {k} (not in {base_loc})")
        for k in sorted(set(base) & set(m)):
            norm=lambda v:[x[:-3] if x.endswith("_ar") else x
                           for x in placeholders(v)]
            if norm(base[k]) != norm(m[k]):
                errs.append(f"{loc}: placeholder mismatch {k}: "
                            f"{placeholders(base[k])} vs {placeholders(m[k])}")
            if not str(m[k]).strip():
                errs.append(f"{loc}: empty value {k}")
    # template keys must exist in every dictionary
    for f in list(d.rglob("*.tmpl")) + list(d.rglob("*.html")):
        if "_i18n" in f.parts:
            continue
        for k in sorted(set(KEY_RE.findall(f.read_text(errors="ignore")))):
            for loc, m in flat.items():
                if k not in m:
                    errs.append(f"{f.relative_to(d)}: key {k} missing in {loc}")
    # separate-page drift: hand-maintained per-locale page trees
    for loc in flat:
        if loc != base_loc and (d / loc).is_dir() and any((d / loc).rglob("*.html")) and not (d/"_src").is_dir():
            errs.append(f"separate-page drift: {loc}/ HTML tree beside templates; "
                        f"render {loc} from the one template set instead")
    return errs


def render(src, out, locales=None):
    src, out = Path(src), Path(out)
    dicts = load_dicts(src)
    locales = locales or sorted(dicts)
    flat = {loc: flatten(dicts[loc]) for loc in locales}
    templates = [f for f in src.rglob("*") if f.is_file()
                 and "_i18n" not in f.parts and f.suffix in (".tmpl", ".html")]
    written = []
    for loc in locales:
        for f in templates:
            text = f.read_text()
            def sub(m):
                k = m.group(1)
                if k not in flat[loc]:
                    raise KeyError(f"{loc}: missing key {k} in {f}")
                return str(flat[loc][k])
            text = KEY_RE.sub(sub, text)
            text = text.replace("{{locale}}", loc)
            text = text.replace("{{dir}}", "rtl" if loc.split("-")[0] in RTL else "ltr")
            text = re.sub(r"\{\{num:(\d+)\}\}", lambda m: num(m.group(1), loc), text)
            rel = f.relative_to(src)
            if rel.suffix == ".tmpl":
                rel = rel.with_suffix("")
            dest = out / ("" if loc == "en" else loc) / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(text)
            written.append(str(dest))
    return written


def init(dest, locales):
    dest = Path(dest)
    starter = ROOT / "templates" / "i18n"
    (dest / "_i18n").mkdir(parents=True, exist_ok=True)
    for loc in locales:
        src = starter / f"{loc}.json"
        if not src.exists():
            # new locale: copy en keys, values marked for authored translation
            en = json.loads((starter / "en.json").read_text())
            data = {k: f"[PLACEHOLDER {loc}: {v}]" for k, v in en.items()}
            (dest / "_i18n" / f"{loc}.json").write_text(
                json.dumps(data, ensure_ascii=False, indent=2) + "\n")
        else:
            shutil.copy(src, dest / "_i18n" / f"{loc}.json")
    shutil.copy(starter / "page.html.tmpl", dest / "page.html.tmpl")
    # Alpine lane starter: CSP components, EN/AR from same dictionaries.
    shutil.copy(starter / "alpine-components.html.tmpl",
                dest / "alpine-components.html.tmpl")
    shutil.copy(starter / "alpine-components.js",
                dest / "alpine-components.js")
    print(f"i18n starter -> {dest} ({','.join(locales)}); render: "
          f"python3 tools/i18n.py render {dest} {dest}/dist")
    return 0


def fixtures():
    ok = tot = 0
    def check_case(name, cond):
        nonlocal ok, tot
        tot += 1
        ok += bool(cond)
        print(f"{'ok' if cond else 'FAIL'} {name}")
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        init(d, ["en", "ar"])
        check_case("starter parity clean", check(d) == [])
        written = render(d, d / "dist")
        en = (d / "dist/page.html").read_text()
        ar = (d / "dist/ar/page.html").read_text()
        check_case("en rendered ltr", 'lang="en" dir="ltr"' in en and "{{t:" not in en)
        check_case("ar rendered rtl + Arabic-Indic count",
                   'lang="ar" dir="rtl"' in ar and "٣٨" in ar)
        check_case("hreflang pair present", 'hreflang="ar"' in en and 'hreflang="en"' in ar)
        alp_en = (d / "dist/alpine-components.html").read_text()
        alp_ar = (d / "dist/ar/alpine-components.html").read_text()
        check_case("alpine starter EN/AR single-source",
                   'x-data="drawer"' in alp_en and 'dir="rtl"' in alp_ar
                   and "{{t:" not in alp_en + alp_ar
                   and (d / "alpine-components.js").exists())
        # drift fixture: drop an AR key + separate page tree
        arj = json.loads((d / "_i18n/ar.json").read_text())
        arj.pop("nav.home")
        (d / "_i18n/ar.json").write_text(json.dumps(arj, ensure_ascii=False))
        (d / "ar").mkdir(); (d / "ar/index.html").write_text("<p>stale</p>")
        errs = check(d)
        check_case("missing key floors", any("missing key nav.home" in e for e in errs))
        check_case("separate-page drift floors",
                   any("separate-page drift" in e for e in errs))
        # placeholder mismatch
        init(d, ["en", "ar"])
        arj = json.loads((d / "_i18n/ar.json").read_text())
        arj["hero.count"] = "بدون رقم"
        (d / "_i18n/ar.json").write_text(json.dumps(arj, ensure_ascii=False))
        check_case("placeholder mismatch floors",
                   any("placeholder mismatch" in e for e in check(d)))
        # ICU syntax: valid plural passes, broken syntax floors even
        # when every locale is broken the same way (parity-blind)
        shutil.rmtree(d / "ar", ignore_errors=True)
        shutil.rmtree(d / "dist", ignore_errors=True)
        init(d, ["en", "ar"])
        enj = json.loads((d / "_i18n/en.json").read_text())
        arj = json.loads((d / "_i18n/ar.json").read_text())
        enj["hero.count"] = "{count, plural, one {# thing} other {# things}}"
        arj["hero.count"] = ("{count, plural, zero {لا شيء} one {شيء} "
                             "two {شيئان} few {# أشياء} many {# شيئًا} "
                             "other {# شيء}}")
        (d / "_i18n/en.json").write_text(json.dumps(enj, ensure_ascii=False))
        (d / "_i18n/ar.json").write_text(json.dumps(arj, ensure_ascii=False))
        check_case("valid ICU plural EN/AR passes", check(d) == [])
        enj["hero.count"] = "{count, plural, one {# thing}}"
        arj["hero.count"] = "{count, plural, one {شيء}}"
        (d / "_i18n/en.json").write_text(json.dumps(enj, ensure_ascii=False))
        (d / "_i18n/ar.json").write_text(json.dumps(arj, ensure_ascii=False))
        check_case("ICU plural without other floors",
                   any("no required 'other'" in e for e in check(d)))
        check_case("unbalanced ICU floors",
                   icu_errors("{count, plural, other {# things}") != [])
        check_case("unknown plural category floors",
                   any("unknown category" in e for e in
                       icu_errors("{n, plural, couple {x} other {y}}")))
        check_case("ICU arg name is a placeholder",
                   placeholders("{count, plural, other {#}}") == ["count"])
    print(f"i18n fixtures {ok}/{tot}")
    return 0 if ok == tot else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--fixtures", action="store_true")
    sub = ap.add_subparsers(dest="cmd")
    p = sub.add_parser("init"); p.add_argument("dest")
    p.add_argument("--locales", default="en,ar")
    p = sub.add_parser("check"); p.add_argument("dirs", nargs="+")
    p = sub.add_parser("render"); p.add_argument("src"); p.add_argument("out")
    p.add_argument("--locales")
    a = ap.parse_args(argv)
    if a.fixtures:
        return fixtures()
    if a.cmd == "init":
        return init(a.dest, a.locales.split(","))
    if a.cmd == "check":
        errs = [e for d in a.dirs for e in check(d)]
        for e in errs:
            print(f"FLOOR i18n.parity {e}")
        print(f"i18n check: {len(errs)} floor(s)")
        return 1 if errs else 0
    if a.cmd == "render":
        try:
            w = render(a.src, a.out, a.locales.split(",") if a.locales else None)
        except KeyError as e:
            print(f"FLOOR i18n.render {e}", file=sys.stderr); return 1
        print(f"rendered {len(w)} page(s)"); return 0
    ap.print_help(); return 2


if __name__ == "__main__":
    sys.exit(main())
