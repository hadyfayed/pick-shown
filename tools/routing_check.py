#!/usr/bin/env python3
"""Routing gate: no applicable kit skill silently skipped.

Parses a project's ROUTING.md (templates/ROUTING.md, stamped by
project_init/scaffold). Floor when: file missing, a canonical skill
row is missing/duplicated/unknown, status blank or not one of
used/not-applicable/deferred-human, or evidence/reason empty.
Labelled not-applicable/deferred-human with a reason passes — the
gate forces a decision, not busywork.
Usage: routing_check.py <project-or-site-dir|ROUTING.md> [--json]
Site dirs resolve ROUTING.md in the dir or its parent (project root).
Exit 1 on Floor findings.
"""
import json, re, sys
from pathlib import Path
KIT = Path(__file__).resolve().parent.parent
ALLOWED = {"used", "not-applicable", "deferred-human"}

def canonical():
    d = KIT / "skills"
    names = sorted(p.name for p in d.iterdir() if (p / "SKILL.md").exists()) if d.is_dir() else []
    return names or ["analytics","artcraft-production","brand-assets","brand-identity",
        "copywriting-voice","css-frameworks","deck-production","deploy","design-review",
        "exa-search","figcraft-design","frontend-code-review","launch","motion-design",
        "quality-gates","recreate-loop","svg-icon-logo"]

def resolve(target):
    p = Path(target).expanduser()
    if p.is_file():
        return p
    for cand in (p / "ROUTING.md", p.parent / "ROUTING.md"):
        if cand.exists():
            return cand
    return p / "ROUTING.md"

def check(target):
    f = resolve(target)
    if not f.exists():
        return [("FLOOR", f"ROUTING.md missing (looked in {target} and parent) — stamp templates/ROUTING.md and route every skill before build", str(f))]
    rows = {}
    out = []
    for line in f.read_text(errors="ignore").splitlines():
        m = re.match(r"\|\s*`?([a-z][a-z0-9-]*)`?\s*\|([^|]*)\|([^|]*)\|", line)
        if not m or m.group(1) == "skill":
            continue
        name, status, evidence = m.group(1), m.group(2).strip().strip("`").lower(), m.group(3).strip()
        if name in rows:
            out.append(("FLOOR", f"routing: duplicate row for {name}", str(f)))
        rows[name] = (status, evidence)
    canon = canonical()
    for name in canon:
        if name not in rows:
            out.append(("FLOOR", f"routing: no row for skill {name} — used, not-applicable+reason, or deferred-human+decision", str(f)))
            continue
        status, evidence = rows[name]
        if status not in ALLOWED:
            out.append(("FLOOR", f"routing: {name} status {status!r} blank/invalid — used | not-applicable | deferred-human", str(f)))
        elif len(evidence) < 8 or evidence.upper().startswith(("TODO", "TBD", "[PLACEHOLDER")):
            out.append(("FLOOR", f"routing: {name} is {status} but evidence/reason is empty — name the file/output or the reason", str(f)))
    for name in rows:
        if name not in canon:
            out.append(("FLOOR", f"routing: unknown skill row {name} (not canonical)", str(f)))
    return out

def main():
    if "--help" in sys.argv or "-h" in sys.argv:
        print(__doc__); return 0
    args = [a for a in sys.argv[1:] if a != "--json"]
    if not args:
        print(__doc__); return 2
    findings = [x for a in args for x in check(a)]
    if "--json" in sys.argv:
        print(json.dumps([{"severity": s, "message": m, "file": f} for s, m, f in findings]))
    else:
        for s, m, f in findings:
            print(f"{s} {f}: {m}")
        print(f"routing_check: {len(findings)} floor")
    return 1 if findings else 0

if __name__ == "__main__":
    sys.exit(main())
