#!/usr/bin/env python3
"""P1 router artefact gate: present artefact must be complete.

Artefacts are opt-in by routing (ROUTING.md forces the decision);
when one exists it must carry human decisions, evidence ledger and
verdict, with no unlabelled placeholder/TODO. Usage:
router_check.py [--json] DIR...  Exit 1 on Floor.
"""
import json, re, sys
from pathlib import Path
ARTEFACTS = ["ONBOARDING.md", "LIFECYCLE-EMAIL.md", "EXPERIMENTS.md",
             "OBSERVABILITY.md", "SEO-CONTENT.md", "DOCS-HELP.md",
             # conditional routers (intake-triggered; gated when present)
             "AI-EVALS.md", "I18N-QA.md", "ADMIN-BACKOFFICE.md", "DISCOVERY.md", "NAMING.md", "SUPPORT-ITERATION.md",
             "API-DATA.md", "ASO.md",
             # spec kernel (references/bundles.md; sections gated by
             # tools/bundle_check.py --project)
             "SPEC-KERNEL.md"]
REQUIRED = [("human", r"human|decision"), ("evidence", r"evidence|observed|source"),
            ("verdict", r"READY|UNVERIFIED|NOT READY")]

def check(root):
    out = []
    for name in ARTEFACTS:
        p = Path(root) / name
        if not p.exists():
            continue
        text = p.read_text(errors="ignore")
        for label, pat in REQUIRED:
            if not re.search(pat, text, re.I):
                out.append({"severity": "FLOOR", "file": str(p),
                            "message": f"router.artefact {name} missing {label} section"})
        if re.search(r"\bTODO\b|Lorem ipsum", text):
            out.append({"severity": "FLOOR", "file": str(p),
                        "message": f"router.artefact {name} unlabelled TODO/placeholder"})
    return out

def main():
    if "--help" in sys.argv or "-h" in sys.argv:
        print(__doc__); return 0
    args = [a for a in sys.argv[1:] if a != "--json"]
    findings = [f for d in args for f in check(d)]
    if "--json" in sys.argv:
        print(json.dumps(findings))
    else:
        for f in findings:
            print(f"{f['severity']} {f['file']}: {f['message']}")
        print(f"router_check: {len(findings)} floor")
    return 1 if findings else 0

if __name__ == "__main__":
    sys.exit(main())
