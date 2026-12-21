#!/usr/bin/env python3
"""RTL physical-utility ban checker (kit-original, stdlib only).

EN/AR parity rule: layout must use CSS logical properties / Tailwind
logical utilities (ms-/me-/ps-/pe-/start-/end-/text-start) so one
stylesheet mirrors. Physical direction utilities silently break RTL,
so they are banned in scanned sources:

  Tailwind: ml- mr- pl- pr- left- right- text-left text-right
            float-left float-right clear-left clear-right
            border-l border-r rounded-l rounded-r space-x- divide-x-
            (space-x/divide-x need rtl:space-x-reverse gymnastics;
            use gap instead)
  CSS:      margin-left/right, padding-left/right, left:, right:,
            border-left/right, text-align:left/right, float:left/right

Escape hatch for genuinely physical things (a logo cascade that is
clockwise in both locales, a chart axis): append
  rtl-allow: <reason>
on the same line. The reason is mandatory; bare rtl-allow fails.

Arabic letter-spacing rule (rtl.arabic-letter-spacing, Floor):
letter-spacing / Tailwind tracking-* on Arabic text breaks letter
joining (cursive script) — tracking is for latin eyebrows, never AR.
Fires when a file carries Arabic script or lang=ar/dir=rtl and sets a
non-zero letter-spacing, or a [lang=ar]/[dir=rtl] selector block does.
letter-spacing:0/normal is the fix; rtl-allow: <reason> escapes.

Bidi placeholder rule (rtl.bidi-placeholder, Floor): in RTL/Arabic
markup, a bracketed placeholder mixing Arabic with a latin token
(PLACEHOLDER/UNVERIFIED/TODO/TBD) renders scrambled — brackets and
the latin run jump sides. Arabic placeholders are Arabic-only:
[مؤقت: … — بانتظار مراجعة عربية أصيلة] (copy_check floors them as
placeholder writing). A latin token that must stay is isolated:
<bdi>TOKEN</bdi>, <span dir="ltr">TOKEN</span>, or unicode isolates
\\u2066TOKEN\\u2069 (the only option in attributes/meta).

Usage: python3 tools/rtl_check.py [paths...] [--fixtures]
Default scan: tests/fixtures, tokens/generated.
Exit 1 on any banned physical utility.
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXTS = {".html", ".css", ".tsx", ".jsx", ".ts", ".js", ".vue", ".svelte"}
TAILWIND = re.compile(
    r"(?<![\w-])(?:[a-z]+:)*-?(?:ml|mr|pl|pr|left|right)-"
    r"|(?<![\w-])(?:text|float|clear)-(?:left|right)(?![\w-])"
    r"|(?<![\w-])border-(?:l|r)(?:-|\b)"
    r"|(?<![\w-])rounded-(?:l|r)(?:-|\b)"
    r"|(?<![\w-])(?:space|divide)-x-")
CSS = re.compile(
    r"\b(?:margin|padding|border)-(?:left|right)\b"
    r"|(?<![\w-])(?:left|right)\s*:"
    r"|\btext-align\s*:\s*(?:left|right)\b"
    r"|\bfloat\s*:\s*(?:left|right)\b")
ALLOW = re.compile(r"rtl-allow:\s*(\S.*)$")
ARABIC = re.compile(r"[؀-ۿ]")
LATIN_PH = re.compile(r"\b(PLACEHOLDER|UNVERIFIED|TODO|TBD)\b", re.I)
BRACKET = re.compile(r"\[[^\]\n]{0,240}\]")
ISOLATED = [
    re.compile(r"<bdi\b[^>]*>.*?</bdi>", re.I | re.S),
    re.compile(r"<span\b[^>]*\bdir=[\"']ltr[\"'][^>]*>.*?</span>", re.I | re.S),
    re.compile("\u2066[^\u2069]*\u2069"),  # unicode isolates
    re.compile(r"<!--.*?-->", re.S),
    re.compile(r"<(script|style)\b[^>]*>.*?</\1>", re.I | re.S),
]

def _blank(m):
    return "".join("\n" if c == "\n" else " " for c in m.group(0))

def bidi_placeholder_errors(path, text):
    """Mixed latin placeholder token + Arabic in one bracket, unisolated."""
    if Path(path).suffix.lower() not in {".html", ".htm", ".tsx", ".jsx",
                                         ".vue", ".svelte"}:
        return []
    if not ARABIC.search(text) and not re.search(
            r"\bdir=[\"']rtl[\"']|\blang=[\"']ar", text, re.I):
        return []
    cleaned = text
    for pat in ISOLATED:
        cleaned = pat.sub(_blank, cleaned)
    errors = []
    for m in BRACKET.finditer(cleaned):
        seg = m.group(0)
        if ARABIC.search(seg) and LATIN_PH.search(seg):
            line = cleaned.count("\n", 0, m.start()) + 1
            errors.append(
                f"{path}:{line}: mixed latin placeholder in RTL text "
                f"without bidi isolation: {seg[:60]!r} — Arabic-only "
                f"[مؤقت: … — بانتظار مراجعة عربية أصيلة], or isolate "
                f"the latin token (<bdi>/dir=ltr/U+2066…U+2069)")
    return errors


LS = re.compile(r"letter-spacing\s*:\s*(-?[\d.]+(?:px|em|rem|%)?|normal|var\([^)]*\))|letterSpacing\s*:\s*['\"]?(-?[\d.]+(?:px|em|rem|%)?|normal)|(?<![\w-])tracking-(?!normal\b)([a-z]+|\[[^\]]+\])")
AR_CONTEXT = re.compile(r"lang=[\"']ar|dir=[\"']rtl|\[lang=[\"']?ar|\[dir=[\"']?rtl", re.I)

def arabic_letter_spacing_errors(path, text):
    if not (ARABIC.search(text) or AR_CONTEXT.search(text)):
        return []
    errors = []
    for i, line in enumerate(text.splitlines(), 1):
        for m in LS.finditer(line):
            val = next((g for g in m.groups() if g), "").strip()
            if val.lower() in ("0", "0px", "0em", "0rem", "normal"):
                continue
            allow = ALLOW.search(line)
            if allow and len(allow.group(1).strip()) >= 8:
                continue
            errors.append(
                f"{path}:{i}: arabic letter-spacing {m.group(0)!r} breaks "
                "letter joining — letter-spacing:0/normal on AR text, "
                "tracking only on latin; or rtl-allow: <reason>")
    return errors


def check_file(path):
    text = Path(path).read_text(errors="replace")
    errors = bidi_placeholder_errors(path, text)
    errors += arabic_letter_spacing_errors(path, text)
    for i, line in enumerate(text.splitlines(), 1):
        hits = [m.group(0) for m in TAILWIND.finditer(line)] + \
               [m.group(0) for m in CSS.finditer(line)]
        if not hits:
            continue
        allow = ALLOW.search(line)
        if allow and len(allow.group(1).strip()) >= 8:
            continue
        if "rtl-allow" in line:
            errors.append(f"{path}:{i}: rtl-allow needs a real reason")
        else:
            errors.append(f"{path}:{i}: physical direction {hits} — "
                          "use logical properties/utilities or rtl-allow: <reason>")
    return errors


def scan(paths):
    errors, files = [], []
    for p in paths:
        p = Path(p)
        if p.is_dir():
            files += sorted(f for f in p.rglob("*") if f.suffix in EXTS)
        elif p.is_file():
            files.append(p)
        else:
            errors.append(f"{p}: not found")
    for f in files:
        errors += check_file(f)
    return errors, files


def run_fixtures():
    base = ROOT / "tools" / "fixtures" / "rtl"
    good, _ = scan([base / "good"])
    bad, _ = scan([base / "bad"])
    ok = not good and bool(bad)
    print(f"fixture rtl/good: {'PASS (clean)' if not good else 'FAIL ' + str(good)}")
    print(f"fixture rtl/bad: {'PASS (rejected ' + str(len(bad)) + ' hits)' if bad else 'FAIL (accepted)'}")
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("paths", nargs="*", help="files/dirs to scan")
    ap.add_argument("--fixtures", action="store_true", help="run checker fixture tests")
    args = ap.parse_args()
    if args.fixtures:
        return run_fixtures()
    paths = args.paths or [ROOT / "tests" / "fixtures", ROOT / "tokens" / "generated"]
    errors, files = scan(paths)
    for e in errors:
        print(f"error: {e}", file=sys.stderr)
    if errors:
        return 1
    print(f"ok: no physical direction utilities in {len(files)} file(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
