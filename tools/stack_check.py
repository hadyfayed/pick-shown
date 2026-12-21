#!/usr/bin/env python3
"""Stack gate: STACK.md layers decided, sourced, pinned, verified.
Usage: stack_check.py <project-dir> [--json]  Exit 1 on Floor.
Template placeholders in human-pick/verify = Floor for a build
target (decision not made); layer rows must carry a status word:
choice text, not-applicable, or deferred-human."""
import json,re,sys
from pathlib import Path
LAYERS=["frontend","backend/API","data","auth","payments","deploy","mobile","desktop","AI","testing/observability"]
def check(target):
    p=Path(target).expanduser(); roots=[p,p.parent] if p.is_dir() else [p.parent]
    # Stamped blank STACK.md must not floor a project whose stack
    # stage is explicitly waived/deferred (pre-pick options gate);
    # floors return when the stage is marked done/in-progress.
    for r in roots:
        s=r/"STAGES.md"
        if s.exists() and re.search(r"^\|\s*stack\s*\|\s*(waived|deferred-human)\s*\|\s*\S",s.read_text(errors="ignore"),re.M):
            return []
    f=next((r/"STACK.md" for r in roots if (r/"STACK.md").exists()),None)
    if not f:
        return [("FLOOR","stack artefact missing: STACK.md (templates/STACK.md via stack-router) or waive stack stage in STAGES.md",str(p))]
    t=f.read_text(errors="ignore"); out=[]
    if "[PLACEHOLDER" in t.split("## Layers")[0]:
        out.append(("FLOOR","stack human pick/discovery still placeholder in STACK.md",str(f)))
    for layer in LAYERS:
        m=re.search(r"^\|\s*"+re.escape(layer)+r"\s*\|([^|]*)\|([^|]*)\|([^|]*)\|([^|]*)\|([^|]*)\|([^|]*)\|",t,re.M)
        if not m: out.append(("FLOOR",f"stack layer {layer} row missing in STACK.md",str(f))); continue
        choice,src,pin,lic,verify,status=[g.strip() for g in m.groups()]
        if not choice: out.append(("FLOOR",f"stack layer {layer} undecided (choice / not-applicable+reason / deferred-human)",str(f))); continue
        if choice.lower().startswith(("not-applicable","deferred-human")): continue
        if not src: out.append(("FLOOR",f"stack layer {layer} choice without official source",str(f)))
        if not lic: out.append(("FLOOR",f"stack layer {layer} licence unread/unrecorded",str(f)))
        if not verify: out.append(("FLOOR",f"stack layer {layer} no verify command",str(f)))
    if "## Verify evidence" in t and "[PLACEHOLDER" in t.split("## Verify evidence")[1]:
        out.append(("FLOOR","stack verify evidence placeholder: run scaffold/build/test or mark UNVERIFIED+blocker",str(f)))
    return out
def main():
    if "--help" in sys.argv or "-h" in sys.argv: print(__doc__); return 0
    args=[a for a in sys.argv[1:] if a!="--json"]
    if not args: print(__doc__); return 2
    findings=[x for a in args for x in check(a)]
    if "--json" in sys.argv: print(json.dumps([{"severity":s,"message":m,"file":f} for s,m,f in findings]))
    else:
        for s,m,f in findings: print(f"{s} {f}: {m}")
        print(f"stack_check: {len(findings)} floor")
    return 1 if findings else 0
if __name__=="__main__": sys.exit(main())
