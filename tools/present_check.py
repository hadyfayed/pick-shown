#!/usr/bin/env python3
"""Before-present completeness gate (kit-original, stdlib).

Why: the owner kept reminding the agent of small things a design-led
kit should never ship without — story-first home (counts/catalog
instead of grievance/method/proof/join), motion/transitions absent
or declared-but-dead, an adaptation presented as the picked design,
no reference comparison, no completeness pass before presenting.
Each reminder is now a mechanical floor, not a memory.

Site target checks (index.html home + its CSS):
  present.story        grievance/problem, method/how, proof,
                       join/CTA, FAQ/limits sections on home
  present.motion       transition/animation present AND
                       prefers-reduced-motion honoured, or a
                       named waiver in PRESENT-WAIVERS.md
  present.fidelity     picked design declared => FIDELITY.md
                       side-by-side evidence vs the picked source
  present.reference    PRESENT.md names reference(s) compared,
                       what was taken (structure) / not taken
                       (text/assets), or none + reason
  present.completeness PRESENT.md checklist: story, motion,
                       fidelity, reference, screenshots,
                       axe-or-UNVERIFIED, crawl, detector —
                       each [x] or waived with reason

Usage: present_check.py [--json] SITE_DIR... | --fixtures
"""
import json, re, sys, tempfile
from pathlib import Path

STORY = {
    "grievance/problem": r"grievance|problem|المشكلة|الشكوى",
    "method/how": r"method|how it works|الطريقة|كيف يعمل",
    "proof": r"proof|evidence|الإثبات|إثبات",
    "join/cta": r"join|get started|install|انضم|التثبيت|ابدأ",
    "faq/limits": r"faq|honest limits|questions|أسئلة|حدود",
}
CHECKLIST = ["story", "motion", "fidelity", "reference",
             "screenshots", "axe", "crawl", "detector"]

def read(p):
    try: return p.read_text(errors="ignore")
    except OSError: return ""

def check_site(site):
    site = Path(site); out = []
    def add(rule, sev, msg):
        out.append({"rule": rule, "severity": sev,
                    "message": f"{site}: {msg}", "file": str(site)})
    home = next((site / n for n in ("index.html", "index.htm")
                 if (site / n).is_file()), None)
    if home is None:
        return out
    html = read(home); low = html.lower()
    # story-first home
    missing = [k for k, pat in STORY.items()
               if not re.search(pat, low)]
    if len(missing) >= 2:
        add("present.story", "FLOOR",
            f"home is not story-first, missing {missing} — grievance/"
            "method/proof/join/faq before counts/catalog")
    elif missing:
        add("present.story", "REFLEX",
            f"home story missing {missing}")
    # motion present + reduced-motion, or named waiver
    css = "\n".join(read(p) for p in site.rglob("*.css")
                    if "site" not in p.parts[-2:-1])
    css += "\n".join(re.findall(r"<style[^>]*>(.*?)</style>", html, re.S | re.I))
    waivers = read(site / "PRESENT-WAIVERS.md") + read(site.parent / "PRESENT-WAIVERS.md")
    motion_waived = bool(re.search(r"motion\s*:\s*\S.{9,}", waivers, re.I))
    has_motion = bool(re.search(r"transition\s*:|animation\s*:|@keyframes|view-transition", css))
    # declared-but-dead: keyframes defined, never applied
    dead = [name for name in re.findall(r"@keyframes\s+([\w-]+)", css)
            if not re.search(r"animation\s*:[^;}]*\b" + re.escape(name) + r"\b", css)]
    if dead:
        add("present.motion", "FLOOR",
            f"motion declared but dead: @keyframes {dead} never applied")
    if not has_motion and not motion_waived:
        add("present.motion", "FLOOR",
            "no motion/transitions and no PRESENT-WAIVERS.md motion: "
            "<reason> — motion required or human waiver")
    elif has_motion and "prefers-reduced-motion" not in css:
        add("present.motion", "FLOOR",
            "motion without prefers-reduced-motion — honour it")
    # PRESENT.md: reference + completeness + fidelity declaration
    present = read(site / "PRESENT.md") or read(site.parent / "PRESENT.md")
    if not present:
        add("present.completeness", "FLOOR",
            "no PRESENT.md before-present checklist (story/motion/"
            "fidelity/reference/screenshots/axe/crawl/detector)")
        add("present.reference", "FLOOR",
            "no reference comparison recorded (PRESENT.md)")
    else:
        plow = present.lower()
        if "reference" not in plow or not re.search(
                r"taken|structure|not taken|none\s*[:—-]\s*\S", plow):
            add("present.reference", "FLOOR",
                "PRESENT.md must name reference(s) compared, what was "
                "taken (structure) and not taken (text/assets), or "
                "none + reason")
        unchecked = []
        for item in CHECKLIST:
            line = next((l for l in present.splitlines()
                         if re.search(r"[-*]\s*\[[ x]\]\s*" + item + r"\b",
                                      l, re.I)), "")
            if not re.search(r"\[x\]|waived\s*[:—-]\s*\S|unverified", line, re.I):
                unchecked.append(item)
        if unchecked:
            add("present.completeness", "FLOOR",
                f"PRESENT.md checklist unchecked: {unchecked} — "
                "[x] with evidence, waived + reason, or UNVERIFIED")
        if re.search(r"picked[ \t]*(design|source)[ \t]*[:—-][ \t]*\S", plow):
            fid = read(site / "FIDELITY.md") or read(site.parent / "FIDELITY.md")
            if not fid or "side-by-side" not in fid.lower():
                add("present.fidelity", "FLOOR",
                    "picked design declared but no FIDELITY.md "
                    "side-by-side vs picked source — adaptation "
                    "presented as picked is a floor")
    return out

def fixtures():
    cases = []
    def site(files):
        d = Path(tempfile.mkdtemp())
        for name, body in files.items():
            p = d / name; p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(body)
        return d
    good_home = ("<h1>x</h1> grievance method proof join faq "
                 "<link rel=stylesheet href=s.css>")
    good_css = (".a{transition:opacity .3s} "
                "@media (prefers-reduced-motion:reduce){.a{transition:none}}")
    good_present = ("reference: example.com — taken: structure; "
                    "not taken: text/assets\n" +
                    "\n".join(f"- [x] {i}: evidence" for i in CHECKLIST))
    cases.append(("good passes", site({"index.html": good_home,
        "s.css": good_css, "PRESENT.md": good_present}), []))
    cases.append(("counts home floors story", site(
        {"index.html": "<h1>37 skills catalog</h1>", "s.css": good_css,
         "PRESENT.md": good_present}), ["present.story"]))
    cases.append(("no motion floors", site({"index.html": good_home,
        "s.css": ".a{color:red}", "PRESENT.md": good_present}),
        ["present.motion"]))
    cases.append(("motion waiver passes", site({"index.html": good_home,
        "s.css": ".a{color:red}", "PRESENT.md": good_present,
        "PRESENT-WAIVERS.md": "motion: print-first client, human waived"}), []))
    cases.append(("dead keyframes floor", site({"index.html": good_home,
        "s.css": "@keyframes tick{to{opacity:0}} "
                 "@media (prefers-reduced-motion:reduce){}",
        "PRESENT.md": good_present}), ["present.motion"]))
    cases.append(("no PRESENT floors", site({"index.html": good_home,
        "s.css": good_css}), ["present.completeness", "present.reference"]))
    cases.append(("picked without fidelity floors", site(
        {"index.html": good_home, "s.css": good_css,
         "PRESENT.md": good_present + "\npicked design: mix-v1"}),
        ["present.fidelity"]))
    ok = True
    for name, d, want in cases:
        got = sorted({f["rule"] for f in check_site(d)
                      if f["severity"] == "FLOOR"})
        good = got == sorted(want)
        ok &= good
        print(f"{'PASS' if good else 'FAIL'} {name}: floors={got}")
    print(f"present fixtures {'PASS' if ok else 'FAIL'} {len(cases)}/{len(cases)}")
    return 0 if ok else 1

if __name__ == "__main__":
    args = sys.argv[1:]
    if "--help" in args or "-h" in args:
        print(__doc__); sys.exit(0)
    if "--fixtures" in args:
        sys.exit(fixtures())
    as_json = "--json" in args
    targets = [a for a in args if not a.startswith("--")]
    findings = [f for t in targets for f in check_site(t)]
    if as_json:
        print(json.dumps(findings))
    else:
        for f in findings:
            print(f"{f['severity']} {f['rule']} {f['message']}")
        print(f"present: {len(findings)} finding(s)")
    sys.exit(1 if any(f["severity"] == "FLOOR" for f in findings) else 0)
