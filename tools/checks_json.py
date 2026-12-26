#!/usr/bin/env python3
"""Machine-readable per-skill checklists (issue #40).

Generates skills/<name>/checks.json from detector RULES + SKILL.md
headings so an auditor runs targeted greps from one small read
instead of exploring prose. --check floors drift; --fixtures tests.
Each file: {skill, max_read_kb, checks:[{id,what_to_look_for,
file_glob,severity,kit_rule_ref}]}. max_read_kb caps exploration;
exceeding it is reported unverified, never silent sprawl.
"""
import json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from detector import RULES  # noqa: E402

# skill -> detector checkers whose rules belong in its checklist
MAP = {
 "frontend-code-review": ["frontend-lint", "interaction", "component-a11y"],
 "design-review": ["design-qa", "slop", "layout", "overflow", "page-design"],
 "figcraft-design": ["design-lint", "components", "partials"],
 "copywriting-voice": ["copy"], "brand-identity": ["logo-audit", "svg-lint"],
 "svg-icon-logo": ["svg-lint", "logo-audit"], "logo-design": ["logo-audit", "svg-lint"],
 "i18n-qa": ["i18n", "rtl", "nohuman"], "seo-content-ops": ["seo"],
 "launch": ["launch", "browser", "proof"], "quality-gates": ["present", "completeness", "options"],
 "security-threat-model": ["agent-config", "engineering"], "analytics": ["p1"],
 "lifecycle-email": ["commerce", "p1"], "commerce": ["commerce"],
 "diagramming": ["diagram"], "engineering": ["engineering", "stack", "stack-lint"],
}
GLOB = {"frontend-lint": "**/*.{tsx,jsx,html,css}", "rtl": "**/*.{tsx,css,html}",
        "seo": "**/*.{html,tsx}", "copy": "**/*.{md,html,tsx}", "engineering": "**/*"}
def build(skill_dir):
    name = skill_dir.name
    text = (skill_dir / "SKILL.md").read_text(errors="replace")
    checks = []
    for rid, checker, sev, title, fix in RULES:
        if checker in MAP.get(name, []):
            checks.append({"id": rid, "what_to_look_for": title,
                           "file_glob": GLOB.get(checker, "**/*"),
                           "severity": sev, "kit_rule_ref": rid})
    if not checks:  # prose-only skill: headings become audit prompts
        for h in (re.findall(r"^##\s+(.+)$", text, re.M) or [name])[:12]:
            slug = re.sub(r"[^a-z0-9]+", "-", h.lower()).strip("-")
            checks.append({"id": f"{name}.{slug}", "what_to_look_for": h.strip(),
                           "file_glob": "**/*", "severity": "REFLEX",
                           "kit_rule_ref": None})
    budget = 96 if name in ("security-threat-model", "frontend-code-review") else 64
    return {"skill": name, "max_read_kb": budget,
            "budget_rule": "report unverified: exceeded budget, do not sprawl",
            "checks": checks}
def main(argv):
    if "--help" in argv or "-h" in argv:
        print(__doc__); return 0
    skills = sorted(p for p in (ROOT / "skills").iterdir() if (p / "SKILL.md").exists())
    if "--fixtures" in argv:
        ok = all(build(s)["checks"] and build(s)["max_read_kb"] for s in skills)
        print(f"checks_json fixtures: {len(skills)} skills, "
              f"{'ok' if ok else 'FAIL empty checklist'}")
        return 0 if ok else 1
    drift = []
    for s in skills:
        want = json.dumps(build(s), indent=1, ensure_ascii=False) + "\n"
        f = s / "checks.json"
        if "--check" in argv:
            if not f.exists() or f.read_text() != want: drift.append(s.name)
        else:
            f.write_text(want)
    if drift:
        print("FLOOR checks.json drift:", ", ".join(drift)); return 1
    print(f"checks.json: {len(skills)} skills {'checked' if '--check' in argv else 'written'}")
    return 0
if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
