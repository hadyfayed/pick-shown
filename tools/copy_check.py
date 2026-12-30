#!/usr/bin/env python3
"""Copy gate: placeholder headlines/meta, lorem, banned cadences.

Labelled fact placeholders (price, quote, rating) are allowed — they are
honesty, not missing copy. Placeholder *writing* (headline, subline,
feature copy, title, description) is a Floor: route through
copywriting-voice before build (AGENTS step 3).
Arabic placeholders are Arabic-only — [مؤقت: … — بانتظار مراجعة عربية
أصيلة] — never [PLACEHOLDER مؤقت: …؛ UNVERIFIED] (latin tokens scramble
bidi order in RTL text; rtl_check rtl.bidi-placeholder floors the mixed
form, copy_check floors the Arabic form as placeholder writing).
Markdown copy (COPY.md) is checked too — placeholder writing,
[BRAND], banned cadences, duplicate headings, placeholder
headings/meta lines — so bad copy floors at the copy stage, not
only once it reaches HTML. A directory target scans its HTML plus
COPY.md (not every .md: registers/briefs are not page copy).
Usage: copy_check.py <site-dir-or-html-or-COPY.md...> [--json]
Exit 1 on Floor findings.
"""
import json, re, sys, tempfile
from pathlib import Path

BANNED = [
    (r"\bit'?s not [^,.]{2,40}, it'?s\b", "antithesis cadence (it's not X, it's Y)"),
    # "harness" excluded: kit term for agent host (false-positive on README)
    (r"\b(supercharge|unlock|revolutioni[sz]e|game[- ]chang\w*|seamless\w*|delve|elevate|empower|leverage|streamline|cutting-edge|effortless\w*|world-class|enterprise-grade)\b", "hype verb — say what it does (references/ai-slop.md)"),
    (r"\b(all-in-one|everything you need|grow with confidence|for modern teams)\b", "generic category copy — competitor-swap test fails"),
]


def _prose_sentence(s):
    """True if s looks like short spoken copy, not CSS/code fragments."""
    words = s.split()
    if not (1 <= len(words) <= 6):
        return False
    if re.search(r"[{}:;#]|/\*|rem\b|px\b|var\(|--|[{}]", s):
        return False
    # Need at least one real word (Latin or Arabic letters)
    return bool(re.search(r"[A-Za-z\u0600-\u06FF]{2,}", s))


def _fragment_stack(prose):
    """AI-manifesto short declarative stacks (copywriting-voice ban).

    e.g. \"Show options. You pick. Then ship.\" / \"One tool. One job.\"
    Three or more consecutive prose sentences of ≤6 words in one
    paragraph. Dogfood loss 2026-12-22: agent slogan-rewrote kit README.
    Ignores CSS/code (catalog/gallery HTML false positives).
    """
    # Drop style/script so .75rem / selectors cannot look like sentences
    prose = re.sub(r"<style\b[^>]*>.*?</style>", " ", prose, flags=re.I | re.S)
    prose = re.sub(r"<script\b[^>]*>.*?</script>", " ", prose, flags=re.I | re.S)
    # Filenames/code tokens (./install.sh, quickstart.py) are not
    # sentences; their dots must not fake a fragment stack (AR card
    # "استنساخ وتثبيت ./install.sh → quickstart.py", 2026-12-22).
    prose = re.sub(r"\S*[/\\]\S*|\b\S+\.(?:sh|py|md|json|html|css|js|ts|tsx|ya?ml|toml)\b",
                   " ", prose)
    for para in re.split(r"\n\s*\n", prose):
        clean = re.sub(r"[*_`#>\[\]()]", " ", para)
        clean = re.sub(r"\s+", " ", clean).strip()
        if not clean:
            continue
        sents = [s.strip() for s in re.split(r"[.!?]+", clean) if s.strip()]
        if len(sents) < 3:
            continue
        short = [s for s in sents if _prose_sentence(s)]
        if len(short) >= 3 and len(short) >= len(sents):
            return True
    return False
# Nested markup/brackets must not hide a placeholder:
# <h1><span>[PLACEHOLDER...] and [PLACEHOLDER: hero [x] headline].
HEADLINE_PH = re.compile(
    r"<(h1|h2|title)\b[^>]*>(?:(?!</\1\s*>).){0,600}?"
    r"\[PLACEHOLDER", re.I | re.S)
# One placeholder's inside: any char but "]", or a whole nested [group].
_IN_PH = r"(?:\[[^\[\]\n<]{0,40}\]|[^\]\n<]){0,80}?"
WRITING_PH = re.compile(
    r"\[PLACEHOLDER[:\s]" + _IN_PH + r"(headline|subline|"
    r"feature copy|title|description|question|answer|posts|"
    r"service detail)", re.I)
BRAND_PH = re.compile(r"\[BRAND\]|\[PROJECT\]|\{\{PROJECT\}\}|\[العلامة[^\]]*\]")
AR_HEADLINE_PH = re.compile(
    r"<(h1|h2|title)\b[^>]*>(?:(?!</\1\s*>).){0,600}?"
    r"\[[^\n]{0,120}?(مؤقت|PLACEHOLDER)", re.I | re.S)
AR_WRITING_PH = re.compile(
    r"\[" + _IN_PH + r"(مؤقت|PLACEHOLDER)" + _IN_PH +
    r"(العنوان|النص|الوصف|السؤال|الإجابة|المقال|الخدمة|الفرعي|الرئيسي)")

MD_META_PH = re.compile(
    r"(?im)^\s*(?:[-*]\s*)?(meta|og|title|description|headline|subline|"
    r"hero[^:\n]*)\s*[:\-]\s*[^\n]*\[(?:PLACEHOLDER|[^\]]*مؤقت)")
MD_HEADING_PH = re.compile(
    r"(?m)^#{1,6}\s+[^\n]*\[(?:PLACEHOLDER|[^\]]*مؤقت)")

META_TAG = re.compile(r"<meta\b[^>]*>", re.I)
META_KIND = re.compile(
    r"""(?:name|property)\s*=\s*["'](?:description|og:title|"""
    r"""og:description|twitter:title|twitter:description)["']""",
    re.I)
META_CONTENT = re.compile(
    r"""content\s*=\s*(?:"([^"]*)"|'([^']*)')""", re.I)
TODO_LOREM = re.compile(
    r"\b(TODO|FIXME|TBD)\b|lorem\s+ipsum|dolor\s+sit\s+amet",
    re.I)


def _meta_placeholder(text):
    """Placeholder in meta content, either attribute order
    (content-before-name is the same meta tag)."""
    for m in META_TAG.finditer(text):
        tag = m.group(0)
        if not META_KIND.search(tag):
            continue
        c = META_CONTENT.search(tag)
        content = (c.group(1) or c.group(2) or "") if c else ""
        if re.search(r"\[(?:PLACEHOLDER|[^\]]*مؤقت)", content, re.I) \
                or TODO_LOREM.search(content):
            return True
    return False


def _todo_lorem(text):
    return TODO_LOREM.search(text)


def check_md(path, text):
    out = []
    # Fenced code is examples/instructions, not page copy.
    prose = re.sub(r"```.*?```", " ", text, flags=re.S)
    for m in MD_HEADING_PH.finditer(prose):
        out.append(("FLOOR", "placeholder heading in markdown copy "
                    "— copywriting-voice before build", str(path)))
    if MD_META_PH.search(prose):
        out.append(("FLOOR", "placeholder meta/headline copy in "
                    "markdown (EN/AR)", str(path)))
    for m in AR_WRITING_PH.finditer(prose):
        out.append(("FLOOR", f"placeholder writing (Arabic): "
                    f"{m.group(0)[:60]}", str(path)))
    for m in WRITING_PH.finditer(prose):
        out.append(("FLOOR", f"placeholder writing: "
                    f"{m.group(0)[:60]}", str(path)))
    if re.search(r"(?im)^copy-(approved|deferred-human):.*(PLACEHOLDER|\{\{)", prose):
        out.append(("FLOOR", "copy verdict still placeholder — human "
                    "approval/deferral not recorded", str(path)))
    if BRAND_PH.search(prose):
        out.append(("FLOOR", "scaffold brand placeholder "
                    "[BRAND]/[العلامة] left in copy — "
                    "brand-identity/copywriting-voice before build",
                    str(path)))
    heads = [re.sub(r"\s+", " ", h).strip().lower()
             for h in re.findall(r"(?m)^#{2,4}\s+(.+)$", prose)]
    dup = sorted({h for h in heads if h and heads.count(h) > 1})
    for h in dup:
        out.append(("REFLEX", f"duplicate heading in copy: {h[:60]!r} "
                    "— scaffold copy left unedited?", str(path)))
    if _todo_lorem(prose):
        out.append(("FLOOR", "TODO/FIXME/TBD or lorem ipsum left "
                    "in copy — placeholder writing ships nothing; "
                    "write it or label a fact placeholder",
                    str(path)))
    for pat, why in BANNED:
        if re.search(pat, prose, re.I):
            out.append(("REFLEX", f"banned cadence: {why}", str(path)))
    if _fragment_stack(prose):
        out.append(("FLOOR", "banned cadence: short declarative "
                    "fragment stack (AI manifesto / slogan upgrade) — "
                    "preserve real voice; light edit only "
                    "(copywriting-voice; dogfood 2026-12-22)", str(path)))
    return out

def check(path):
    text = path.read_text(errors="ignore")
    if path.suffix.lower() in (".md", ".markdown", ".txt"):
        return check_md(path, text)
    out = []
    for m in HEADLINE_PH.finditer(text):
        out.append(("FLOOR", f"placeholder {m.group(1)} — copywriting-voice before build", str(path)))
    if _meta_placeholder(text):
        out.append(("FLOOR", "placeholder meta/og copy (EN/AR)", str(path)))
    for m in AR_HEADLINE_PH.finditer(text):
        if not HEADLINE_PH.search(m.group(0)):
            out.append(("FLOOR", f"placeholder {m.group(1)} (Arabic) — copywriting-voice before build", str(path)))
    for m in AR_WRITING_PH.finditer(text):
        out.append(("FLOOR", f"placeholder writing (Arabic): {m.group(0)[:60]}", str(path)))
    for m in WRITING_PH.finditer(text):
        out.append(("FLOOR", f"placeholder writing: {m.group(0)[:60]}", str(path)))
    if BRAND_PH.search(text):
        out.append(("FLOOR", "scaffold brand placeholder [BRAND]/[العلامة] left in page — brand-identity/copywriting-voice before build", str(path)))
    heads = [re.sub(r"<[^>]+>", "", h).strip().lower() for h in re.findall(r"<(?:h2|h3|summary)[^>]*>.*?</(?:h2|h3|summary)>", text, re.I|re.S)]
    dup = sorted({h for h in heads if h and heads.count(h) > 1})
    for h in dup:
        out.append(("REFLEX", f"duplicate heading/summary on page: {h[:60]!r} — scaffold copy left unedited?", str(path)))
    plain = re.sub(r"<[^>]+>", " ",
                   re.sub(r"<!--.*?-->", " ", text, flags=re.S))
    if _todo_lorem(plain):
        out.append(("FLOOR", "TODO/FIXME/TBD or lorem ipsum left "
                    "in page copy — placeholder writing ships "
                    "nothing", str(path)))
    for pat, why in BANNED:
        if re.search(pat, plain, re.I):
            out.append(("REFLEX", f"banned cadence: {why}", str(path)))
    if _fragment_stack(plain):
        out.append(("FLOOR", "banned cadence: short declarative "
                    "fragment stack (AI manifesto / slogan upgrade) — "
                    "preserve real voice; light edit only "
                    "(copywriting-voice; dogfood 2026-12-22)", str(path)))
    return out

def fixtures():
    cases = []
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        def run(name, body, want_floor):
            f = root / name
            f.write_text(body)
            found = check(f)
            cases.append((name, any(s == "FLOOR" for s, _, _ in found)
                          == want_floor))
        run("nested.html",
            "<h1><span>[PLACEHOLDER: headline]</span></h1>", True)
        run("nested2.html",
            "<p>[PLACEHOLDER: hero [draft] headline here]</p>", True)
        run("nested-ar.html",
            "<p>[مؤقت: نص [مسودة] العنوان هنا]</p>", True)
        run("fact-then-word.html",
            "<p>[PLACEHOLDER: price [SAR]] shown under the title</p>",
            False)
        run("filename-card.html",
            "<p>استنساخ وتثبيت ./install.sh \u2192 quickstart.py</p>", False)
        run("fragment-stack.html",
            "<p>Show options. You pick. Then ship.</p>", True)
        run("meta-order.html",
            '<meta content="[PLACEHOLDER: description]" '
            'name="description"><h1>Real headline</h1>', True)
        run("meta-single.html",
            "<meta property='og:title' "
            "content='[PLACEHOLDER title]'>", True)
        run("todo.html", "<h1>Real</h1><p>TODO write this section</p>",
            True)
        run("lorem.html", "<p>Lorem ipsum dolor sit amet.</p>", True)
        run("COPY.md", "# Copy\nHero: TBD\n", True)
        run("good.html",
            "<h1>Segments that ship</h1>"
            '<meta name="description" content="Real description.">'
            "<p>[PLACEHOLDER: price — labelled fact]</p>", False)
        run("comment.html",
            "<!-- TODO: internal note --><h1>Real headline</h1>",
            False)
        run("slogan.md",
            "# Kit\n\n**Show options. You pick. Then ship.**\n\n"
            "A longer sentence that is real product voice stays.\n", True)
        run("voice.md",
            "# Kit\n\n**Vision: aid users from idea to product, "
            "end-to-end, everything between** — discovery, naming, "
            "identity, copy EN/AR, design, code.\n", False)
    ok = True
    for name, passed in cases:
        print(f"{'ok  ' if passed else 'FAIL'} {name}")
        ok = ok and passed
    print(f"copy_check fixtures: "
          f"{sum(p for _, p in cases)}/{len(cases)}")
    return 0 if ok else 1


def main():
    if "--fixtures" in sys.argv:
        return fixtures()
    if "--help" in sys.argv or "-h" in sys.argv:
        print(__doc__); return 0
    args = [a for a in sys.argv[1:] if a != "--json"]
    files = []
    for a in args:
        p = Path(a)
        if p.is_dir():
            files += sorted(f for f in p.rglob("*") if f.is_file()
                            and (f.suffix.lower() in (".html", ".htm")
                                 or f.name == "COPY.md"))
        else:
            files.append(p)
    findings = [f for f in files for f in check(f)]
    if "--json" in sys.argv:
        print(json.dumps([{"severity": s, "message": m, "file": f} for s, m, f in findings]))
    else:
        for s, m, f in findings:
            print(f"{s} {f}: {m}")
        print(f"copy_check: {len(files)} files, {sum(1 for s,_,_ in findings if s=='FLOOR')} floor, "
              f"{sum(1 for s,_,_ in findings if s=='REFLEX')} reflex")
    return 1 if any(s == "FLOOR" for s, _, _ in findings) else 0

if __name__ == "__main__":
    sys.exit(main())
