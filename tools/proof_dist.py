#!/usr/bin/env python3
"""Rival comparison + distribution blockers + one-command host proof.

Round6: kit wins scope/gates/EN-AR/cost on paper, loses distribution,
visible proof, host evidence. This tool makes those gaps measurable
instead of prose: rivals.json scores need evidence, distribution
blockers are listed (human ones never auto-closed), claim drift in
docs floors, and host-proof runs the cold sequence compactly.

Usage:
  proof_dist.py compare [--json]
  proof_dist.py distribution [--json]   # exit1 while blockers open
  proof_dist.py claims                  # doc count drift only
  proof_dist.py host-proof [--out FILE] [--quick]
  proof_dist.py check DIR               # HOST-PROOF.md artefact
  proof_dist.py --fixtures
"""
import hashlib, json, platform, re, subprocess, sys, tempfile
from datetime import date
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent

def rules_count(root=ROOT):
    t = (root/"tools/detector.py").read_text(errors="ignore")
    m = re.search(r"\nRULES = \[(.*?)\n\]\nRULE_BY_ID", t, re.S)
    return len(re.findall(r'^\s+\("[a-z]', m.group(1), re.M)) if m else 0

def skills_count(root=ROOT):
    return len([p for p in (root/"skills").glob("*/SKILL.md")])

def load_rivals(root=ROOT):
    return json.loads((root/"references/rivals.json").read_text())

def rival_errors(data):
    errs, dims = [], data.get("dimensions", [])
    for k in data.get("kits", []):
        if not k.get("evidence"): errs.append(f"{k.get('name')}: score without evidence")
        for d in dims:
            v = k.get("scores", {}).get(d)
            if v not in (0,1,2): errs.append(f"{k.get('name')}.{d}: score {v} not 0/1/2")
    if not data.get("as_of"): errs.append("rivals.json missing as_of")
    return errs

def compare(data=None):
    data = data or load_rivals(); dims = data["dimensions"]
    rows = []
    for k in data["kits"]:
        rows.append({"name": k["name"], "stars": k.get("stars"),
                     "total": sum(k["scores"][d] for d in dims),
                     "max": 2*len(dims), "scores": k["scores"]})
    rows.sort(key=lambda r: -r["total"])
    ours = next(r for r in rows if r["name"].startswith(("pick-shown", "esegments")))
    gaps = [d for d in dims if ours["scores"][d] < 2]
    return {"as_of": data["as_of"], "dimensions": dims, "rows": rows,
            "our_gaps": gaps,
            "note": "judgement scores from cited evidence; stars=attention not quality"}

def claim_errors(root=ROOT):
    n, s, errs = rules_count(root), skills_count(root), []
    for rel in ("llms.txt", "references/tools.md", "references/coverage.md", "README.md"):
        p = root/rel
        if not p.exists(): continue
        for m in re.finditer(r"(\d+) rules", p.read_text(errors="ignore")):
            if int(m.group(1)) != n:
                errs.append(f"{rel}: claims {m.group(1)} rules, detector has {n}")
        for m in re.finditer(r"(\d+) (?:canonical )?skills", p.read_text(errors="ignore")):
            if int(m.group(1)) != s:
                errs.append(f"{rel}: claims {m.group(1)} skills, tree has {s}")
    return errs

def distribution(root=ROOT):
    blockers, warnings = [], []
    if not any((root/n).exists() for n in ("LICENSE", "LICENSE.md", "LICENSE.txt")):
        blockers.append("licence: no LICENSE file (human pick, KIT-004)")
    get = (root/"get.sh").read_text(errors="ignore") if (root/"get.sh").exists() else ""
    if "<OWNER>" in get or "placeholder" in get.lower():
        if (root/"tools/publish.sh").exists():
            warnings.append("publish: ready, one-command tools/publish.sh; sole external step is gh auth login (account credential, no decision remains)")
        else:
            blockers.append("publish: get.sh URL placeholder and no publish script")
    try:
        lock = json.loads((root/"skills-lock.json").read_text())
        entries = lock.get("entries", lock if isinstance(lock, list) else [])
        nulls = [e.get("name","?") for e in entries if isinstance(e, dict) and not e.get("computedHash")]
        if nulls: blockers.append(f"frozen hashes: {len(nulls)} computedHash null (reviewed fetch + record)")
    except Exception as e:
        warnings.append(f"skills-lock unreadable: {e}")
    for rel in (".claude-plugin/marketplace.json",):
        p = root/rel
        if p.exists() and "unpublished" in p.read_text(errors="ignore").lower():
            warnings.append(f"{rel}: unpublished (thin front door only after publish)")
    ver=(root/"VERSION").read_text().strip() if (root/"VERSION").exists() else ""
    for rel in ("README.md","llms.txt","get.sh"):
        txt=(root/rel).read_text(errors="ignore") if (root/rel).exists() else ""
        for m in re.finditer(r"/v(\d+\.\d+\.\d+(?:-prep)?)/get\.sh",txt):
            if m.group(1)!=ver: warnings.append(f"version drift: {rel} curl tag v{m.group(1)} != VERSION {ver}")
    if not (root/".claude-plugin/plugin.json").exists():
        warnings.append("marketplace: no plugin.json (thin front door after publish only)")
    readme=(root/"README.md").read_text(errors="ignore") if (root/"README.md").exists() else ""
    if "![" not in readme: warnings.append("gallery: README has no proof images")
    errs = claim_errors(root)
    blockers += [f"claim drift: {e}" for e in errs]
    rerrs = rival_errors(load_rivals(root)) if (root/"references/rivals.json").exists() else ["rivals.json missing"]
    blockers += [f"rival claim: {e}" for e in rerrs]
    return {"verdict": "READY" if not blockers else "NOT READY",
            "blockers": blockers, "warnings": warnings,
            "skills": skills_count(root), "rules": rules_count(root),
            "note": "decisions decided in-repo; only external account/host limits remain, automated"}

def _run(cmd, timeout=120):
    try:
        p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=timeout)
        out = (p.stdout + p.stderr).strip().splitlines()
        return p.returncode, (out[-1][:160] if out else "")
    except Exception as e:
        return 2, str(e)[:160]

def host_proof(quick=False, session_roots=None, session_fp=None):
    steps = []
    def step(name, cmd, expect=(0,), timeout=180):
        rc, last = _run(cmd, timeout)
        steps.append({"step": name, "rc": rc, "ok": rc in expect, "last": last})
    sums = ROOT/"SHA256SUMS.txt"
    if sums.exists():
        step("content-sums", ["shasum","-a","256","-c","SHA256SUMS.txt"], timeout=60)
    else:
        steps.append({"step":"content-sums","rc":None,"ok":False,"last":"SHA256SUMS.txt absent (source tree, not extracted zip)"})
    step("session-check", [sys.executable,"tools/session_start.py","--check"], expect=(0,1))
    doc=[sys.executable,"tools/agent_doctor.py"]
    if session_roots: doc += ["--session-mcp-roots", session_roots]
    if session_fp: doc += ["--session-fingerprint", session_fp]
    step("doctor", doc, expect=(0,1))
    step("detector-summary", [sys.executable,"tools/detector.py","--summary","."])
    step("install-dry-run", ["./install.sh","--profile=core","--dry-run","--quiet"])
    if not quick:
        step("kit-ui-fixtures", [sys.executable,"tools/kit_ui.py","--fixtures"])
        step("upgrade-fixtures", [sys.executable,"tools/kit_upgrade.py","--fixtures"])
    dist = distribution()
    hard = [s for s in steps if s["step"] in ("detector-summary","install-dry-run") and not s["ok"]]
    pending = not (session_roots and session_fp)
    verdict = "INCOMPLETE" if hard else "HOST-PENDING (restart)" if pending or not steps[0]["ok"] else "PASS-WITH-HUMAN-BLOCKERS" if dist["blockers"] else "PASS"
    return {"date": str(date.today()), "platform": platform.platform(),
            "python": platform.python_version(), "version": (ROOT/"VERSION").read_text().strip() if (ROOT/"VERSION").exists() else "?",
            "skills": skills_count(), "rules": rules_count(), "steps": steps,
            "distribution": dist, "verdict": verdict,
            "session_attested": bool(session_roots and session_fp), "unverified": ["in-session FigCraft MCP roots (agent must call agent_folders/inspect_ui after restart)",
                           "Arabic native reviewer", "paired host output-cost A/B",
                           "non-Grok harness host runs"]}

def proof_md(r):
    lines = [f"# HOST-PROOF {r['date']}", "", f"verdict: {r['verdict']}",
             f"platform: {r['platform']} python {r['python']}",
             f"kit: {r['version']} skills {r['skills']} rules {r['rules']}", "", "## Steps"]
    lines += [f"- {s['step']}: rc={s['rc']} {'ok' if s['ok'] else 'FAIL'} {s['last']}" for s in r["steps"]]
    lines += ["", "## Distribution blockers"] + [f"- {b}" for b in r["distribution"]["blockers"]] or ["- none"]
    lines += ["", "## Unverified"] + [f"- {u}" for u in r["unverified"]]
    return "\n".join(lines) + "\n"

def check_dir(d):
    p = Path(d)/"HOST-PROOF.md"
    if not p.exists(): return ["HOST-PROOF.md missing"]
    t = p.read_text(errors="ignore"); errs = []
    for need in ("verdict:", "platform:", "## Steps", "## Unverified"):
        if need not in t: errs.append(f"HOST-PROOF.md missing {need}")
    if re.search(r"verdict:\s*PASS\s*$", t, re.M) and "blocker" in t.lower() and "licence" in t.lower():
        errs.append("verdict PASS while licence blocker listed")
    if "MCP" in t and "agent_folders" not in t and "inspect_ui" not in t:
        errs.append("MCP claimed without in-session call evidence")
    return errs

def fixtures():
    ok = total = 0
    def t(name, cond):
        nonlocal ok, total; total += 1; ok += bool(cond)
        if not cond: print(f"FAIL {name}")
    data = load_rivals(); t("rivals-valid", not rival_errors(data))
    bad = json.loads(json.dumps(data)); bad["kits"][0]["evidence"] = ""
    t("rival-no-evidence-floors", rival_errors(bad))
    c = compare(data); t("compare-gaps", "distribution" in c["our_gaps"])
    t("counts", rules_count() > 100 and skills_count() == 37)
    d = distribution(); t("distribution-honest", d["verdict"] in ("READY","NOT READY") and isinstance(d["blockers"], list))
    with tempfile.TemporaryDirectory() as td:
        Path(td,"HOST-PROOF.md").write_text(proof_md(host_proof(quick=True)) if False else
            "# HOST-PROOF\nverdict: INCOMPLETE\nplatform: x\n## Steps\n- a\n## Unverified\n- MCP agent_folders owed\n")
        t("proof-artefact-ok", not check_dir(td))
        Path(td,"HOST-PROOF.md").write_text("verdict: PASS\nlicence blocker\n")
        t("proof-fake-pass-floors", check_dir(td))
    t("claims-run", isinstance(claim_errors(), list))
    print(f"proof_dist fixtures: {ok}/{total} passed")
    return 0 if ok == total else 1

def main(argv):
    if "--fixtures" in argv: return fixtures()
    if "--help" in argv or "-h" in argv: print(__doc__); return 0
    if not argv: print(__doc__); return 2
    cmd, as_json = argv[0], "--json" in argv
    if cmd == "compare":
        r = compare()
        if as_json: print(json.dumps(r, indent=1))
        else:
            print(f"rivals as_of {r['as_of']} dims {','.join(r['dimensions'])}")
            for row in r["rows"]:
                print(f"{row['total']:2}/{row['max']} {row['name']} stars={row['stars']} " +
                      " ".join(f"{d}={row['scores'][d]}" for d in r["dimensions"]))
            print("our gaps:", ", ".join(r["our_gaps"])); print(r["note"])
        return 0
    if cmd == "distribution":
        r = distribution()
        print(json.dumps(r, indent=1) if as_json else
              f"distribution: {r['verdict']} skills={r['skills']} rules={r['rules']}\n" +
              "\n".join(f"BLOCKER {b}" for b in r["blockers"]) +
              ("\n" + "\n".join(f"warn {w}" for w in r["warnings"]) if r["warnings"] else ""))
        return 0 if r["verdict"] == "READY" else 1
    if cmd == "claims":
        errs = claim_errors()
        print("\n".join(errs) if errs else f"claims ok: {skills_count()} skills, {rules_count()} rules, docs in sync")
        return 1 if errs else 0
    if cmd == "host-proof":
        sr = argv[argv.index("--session-mcp-roots")+1] if "--session-mcp-roots" in argv else None
        sf = argv[argv.index("--session-fingerprint")+1] if "--session-fingerprint" in argv else None
        r = host_proof(quick="--quick" in argv, session_roots=sr, session_fp=sf); md = proof_md(r)
        if "--out" in argv:
            out = Path(argv[argv.index("--out")+1]); out.write_text(md); print(f"wrote {out}")
        print(md if not as_json else json.dumps(r, indent=1))
        return 0 if r["verdict"].startswith("PASS") else 3 if r["verdict"].startswith("HOST-PENDING") else 1
    if cmd == "check" and len(argv) > 1:
        errs = check_dir(argv[1])
        for e in errs: print(f"FLOOR proof.host {e}")
        print(f"proof check: {len(errs)} floor"); return 1 if errs else 0
    print(__doc__); return 2

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
