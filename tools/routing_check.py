#!/usr/bin/env python3
"""Routing gate: no applicable kit skill silently skipped.

Parses a project's ROUTING.md (templates/ROUTING.md, stamped by
project_init/scaffold). Floor when: file missing, a canonical skill
row is missing/duplicated/unknown, status blank or not one of
used/not-applicable/deferred-human, or evidence/reason empty.
Labelled not-applicable/deferred-human with a reason passes — the
gate forces a decision, not busywork.

Census cross-check (KIT-081 A2): a `used` row is forgeable typed
evidence ("used | see output"), so it must bind to SKILL-CENSUS.json
beside ROUTING.md (or its parent): a census decision for that skill
(use-existing/use-kit/pull-missing — never waived/conflict/missing)
AND the evidence must cite that decision's source hash (kit_hash or
existing_hash, first 8+ hex chars). Backfilled `used` with no census
entry, or evidence citing no census hash, floors.
Usage: routing_check.py <project-or-site-dir|ROUTING.md> [--json|--fixtures]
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
    # Census cross-check for every `used` row.
    census_file = next((c for c in (f.parent / "SKILL-CENSUS.json",
                                    f.parent.parent /
                                    "SKILL-CENSUS.json")
                        if c.exists()), None)
    decisions = {}
    if census_file is not None:
        try:
            decisions = {d["skill"]: d for d in
                         json.loads(census_file.read_text())
                         .get("decisions", [])}
        except (ValueError, KeyError, TypeError, AttributeError):
            decisions = {}
    for name, (status, evidence) in rows.items():
        if status != "used" or name not in canon:
            continue
        d = decisions.get(name)
        if d is None:
            out.append(("FLOOR",
                        f"routing: {name} used but no SKILL-CENSUS.json "
                        "decision — census before use "
                        "(tools/skill_census.py PROJECT --stage S "
                        "--write); backfilled used floors", str(f)))
            continue
        if d.get("decision") not in ("use-existing", "use-kit",
                                     "pull-missing"):
            out.append(("FLOOR",
                        f"routing: {name} used but census decision is "
                        f"{d.get('decision')!r} — waived/conflict "
                        "cannot be used", str(f)))
            continue
        hashes = [str(d.get(k) or "") for k in
                  ("existing_hash", "kit_hash")]
        if not any(len(h) >= 8 and h[:8] in evidence
                   for h in hashes):
            out.append(("FLOOR",
                        f"routing: {name} used evidence cites no census "
                        "source hash — cite kit_hash/existing_hash "
                        f"({(hashes[0] or hashes[1])[:8]}…) from "
                        "SKILL-CENSUS.json beside the output", str(f)))
    return out

def fixtures():
    import tempfile
    ok = True
    def ck(name, cond):
        nonlocal ok
        print(f"  {'ok' if cond else 'FAIL'}: {name}")
        ok = ok and bool(cond)
    canon = canonical()
    target = "copywriting-voice" if "copywriting-voice" in canon \
        else canon[0]
    def routing(used_evidence):
        lines = ["# Routing", "| Skill | Status | Evidence |",
                 "|---|---|---|"]
        for sk in canon:
            if sk == target:
                lines.append(f"| `{sk}` | used | {used_evidence} |")
            else:
                lines.append(f"| `{sk}` | not-applicable | fixture reason |")
        return "\n".join(lines) + "\n"
    with tempfile.TemporaryDirectory() as td:
        proj = Path(td)
        (proj / "ROUTING.md").write_text(routing("see output"))
        ck("used without census floors (backfill)",
           any("no SKILL-CENSUS" in m for _, m, _ in check(proj)))
        (proj / "SKILL-CENSUS.json").write_text(json.dumps(
            {"decisions": [{"skill": target,
                            "decision": "use-existing",
                            "kit_hash": "abcdef0123456789",
                            "existing_hash": "abcdef0123456789",
                            "existing_path": "/x/SKILL.md"}]}))
        ck("used evidence without census hash floors",
           any("cites no census" in m for _, m, _ in check(proj)))
        (proj / "ROUTING.md").write_text(
            routing("COPY.md via census abcdef01 use-existing"))
        ck("used bound to census hash passes", check(proj) == [])
        (proj / "SKILL-CENSUS.json").write_text(json.dumps(
            {"decisions": [{"skill": target, "decision": "waived",
                            "kit_hash": "abcdef0123456789"}]}))
        ck("used with waived census floors",
           any("waived/conflict" in m for _, m, _ in check(proj)))
    print(f"routing_check fixtures: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1

def main():
    if "--fixtures" in sys.argv:
        return fixtures()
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
