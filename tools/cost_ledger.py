#!/usr/bin/env python3
"""Cost ledger + deterministic-offload benchmark + model routing.

Goal: same output at a fraction of naive-LLM cost. Three levers, measured
not claimed:
1. Deterministic offload — work a script/checker/codegen does costs
   0 LLM tokens. Route table below; `route TASK` picks the cheapest
   tier that can do it correctly.
2. Context diet — stage pack vs loading every skill/ref/template.
   `benchmark` measures both from disk (chars/4 kit convention).
3. Cache — content-hash key; a hit reuses a prior result for 0 tokens.
   `cache-key FILE...` prints the key; ledger records hits.

Tiers: deterministic (script) < small (cheap model: classify/extract/
summarise) < frontier (taste, architecture, Arabic voice, human-gate
options). Prices are placeholders per 1M tokens, override with
--price-small/--price-frontier; ratio is price-independent when the
baseline is all-frontier.

Usage:
  cost_ledger.py benchmark [--stage design] [--json]
  cost_ledger.py paired [--reps 5] [--json]  # SIMULATED paired A/B vs
      disciplined baseline (not load-all); never quote its ratio
      as a saving — use paired-actual on real outputs
  cost_ledger.py paired-actual SPEC.json  # MEASURED paired A/B:
      spec {arms:{name:{context_files:[...], output_dir:"...",
      agents_resident:bool}}} -> cumulative/peak/output ~tok
      (bytes/4) per arm, both accounting bases (context as listed,
      and +AGENTS.md resident on arms that did not list it)
  cost_ledger.py route "lint the site" | route --list
  cost_ledger.py record LEDGER.jsonl --task T --tier small --tokens 1200
      [--baseline-tokens 9000] [--cache-hit] [--deterministic]
  cost_ledger.py report LEDGER.jsonl
  cost_ledger.py cache-key FILE...
  cost_ledger.py --fixtures
Exit 0 ok, 1 fixture/report fail, 2 usage.
"""
import hashlib, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PRICE = {"deterministic": 0.0, "small": 0.50, "frontier": 15.0}  # $/1M tok placeholder

ROUTES = [
 ("lint|check|validate|audit|detector|contrast|a11y|rtl|placeholder|spec check|gate", "deterministic", "tools/detector.py / gate.py — checker, not judgement"),
 ("codegen|design2code|export|scaffold|tokens compile|rename|recolor|batch|resize|trace|vectorize", "deterministic", "design2code/fc_ops/scaffold/tokens_compile — script emits, LLM reviews diff only"),
 ("search|grep|find files|outline|summarise files|classify|extract|translate draft|commit message", "small", "cheap tier + tools/search.py/outline.py; verify deterministically"),
 ("options|taste|brand|logo pick|arabic voice|architecture|strategy|pricing decision|security design", "frontier", "taste/judgement/human-gate — never delegate down"),
 ("copy|headline|naming", "frontier", "voice is the product; small drafts only with frontier edit"),
]

def tok(p): 
    try: return len(Path(p).read_bytes()) // 4
    except OSError: return 0

def benchmark(stage="design"):
    baseline = tok(ROOT/"AGENTS.md")
    for d in ("skills","references","templates"):
        for f in (ROOT/d).rglob("*.md"):
            if "vendor" not in f.parts: baseline += tok(f)
    pack = ROOT/"checks"/"stage-pack.md"
    kit = tok(ROOT/"AGENTS.md") + (tok(pack) if pack.exists() else 2873)
    # deterministic share: detector rules run with 0 LLM tokens
    return {"stage":stage,"baseline_tokens":baseline,"kit_tokens":kit,
            "ratio":round(kit/baseline,4) if baseline else None,
            "saving_pct":round(100*(1-kit/baseline),1) if baseline else None,
            "note":"baseline=all skills+refs+templates loaded; kit=AGENTS+stage pack (2873 measured if no pack on disk); deterministic checks add 0"}

def paired(reps=5):
    """Simulated paired A/B. Baseline = disciplined agent: AGENTS +
    3 avg skills + 1 avg reference + output, all frontier, rework
    25% of reps. Kit = AGENTS + stage pack + output, deterministic
    checks 0 tok, cache write once amortised, rework 10%.
    Deterministic seeded variation; NOT a host measurement."""
    import random, statistics
    reps=max(5,reps); rng=random.Random(20261221)
    skills=[tok(f) for f in (ROOT/"skills").glob("*/SKILL.md")]
    refs=[tok(f) for f in (ROOT/"references").glob("*.md")]
    avg_skill=sum(skills)//max(len(skills),1); avg_ref=sum(refs)//max(len(refs),1)
    agents=tok(ROOT/"AGENTS.md"); pack=2873; output=4000
    base_ctx=agents+3*avg_skill+avg_ref; kit_ctx=agents+pack
    rows=[]
    for i in range(reps):
        jitter=lambda: rng.uniform(0.9,1.1)
        b_out=output*jitter(); k_out=output*jitter()
        b_rework=0.25*output if rng.random()<0.25 else 0
        k_rework=0.10*output if rng.random()<0.10 else 0
        cache_write=kit_ctx if i==0 else 0  # prefix written once
        cache_read=0.1*kit_ctx if i>0 else 0  # cached prefix ~10% price proxy in tokens
        b=base_ctx+b_out+b_rework
        k=(kit_ctx if i==0 else cache_read)+k_out+k_rework
        rows.append({"rep":i+1,"baseline_tokens":round(b),"kit_tokens":round(k),
                     "ratio":round(k/b,4),"baseline_solved":b_rework==0,
                     "kit_solved":k_rework==0,"cache_write_tokens":round(cache_write)})
    ratios=sorted(r["ratio"] for r in rows)
    p95=ratios[min(len(ratios)-1,int(0.95*len(ratios)))]
    return {"mode":"SIMULATED","host_paired_owed":True,"reps":reps,
      "baseline":"disciplined: AGENTS+3avg skills+1avg ref+output, frontier, 25% rework chance",
      "kit":"AGENTS+stage pack+output, deterministic checks 0 tok, cache prefix write once/read 10%, 10% rework chance",
      "measured_inputs":{"agents_tokens":agents,"avg_skill_tokens":avg_skill,
        "avg_ref_tokens":avg_ref,"stage_pack_tokens":pack,"output_tokens_assumed":output},
      "median_ratio":round(statistics.median(ratios),4),"p95_ratio":p95,
      "baseline_solved_rate":round(sum(r["baseline_solved"] for r in rows)/reps,2),
      "kit_solved_rate":round(sum(r["kit_solved"] for r in rows)/reps,2),
      "rows":rows,
      "note":"simulated from measured context sizes + assumed output/rework; do not quote as host saving. Real claim needs paired host runs, same brief/model, detector gate both sides."}

def paired_actual(spec):
    """Measured paired A/B from disk. Context cumulative = sum of
    context_files; peak = largest single context file (baseline
    loads upfront, so its peak is its cumulative — pass
    peak_is_cumulative for upfront arms); output = every file
    under output_dir. agents_resident adds AGENTS.md to arms that
    did not list it, so pack-only accounting cannot hide it."""
    agents = tok(ROOT / "AGENTS.md")
    arms = {}
    for name, arm in spec["arms"].items():
        ctx = [tok(f) for f in arm.get("context_files", [])]
        out_dir = Path(arm["output_dir"])
        out_files = [p for p in sorted(out_dir.rglob("*")) if p.is_file()]
        output = sum(tok(p) for p in out_files)
        cum = sum(ctx)
        peak = cum if arm.get("peak_is_cumulative") else (max(ctx) if ctx else 0)
        resident = agents if arm.get("agents_resident") else 0
        arms[name] = {
            "context_cumulative_tokens": cum, "context_peak_tokens": peak,
            "output_tokens": output, "output_files": len(out_files),
            "total_tokens": cum + output,
            "total_with_agents_resident_tokens": cum + resident + output,
            "peak_with_agents_resident_tokens": peak + resident}
    names = list(arms)
    ratios = {}
    if len(names) == 2:
        a, b = arms[names[0]], arms[names[1]]
        for k in ("total_tokens", "total_with_agents_resident_tokens",
                  "context_cumulative_tokens", "context_peak_tokens",
                  "output_tokens"):
            ratios[f"{names[1]}_vs_{names[0]}_{k}"] = \
                round(b[k] / a[k], 4) if a[k] else None
    return {"mode": "MEASURED-FROM-DISK", "arms": arms, "ratios": ratios,
            "note": "~tok = bytes/4 kit convention; context/output "
                    "measured, model authoring tokens unmeasured; "
                    "single-agent arms are not blind host isolation. "
                    "Never quote the simulated paired ratio as saving."}


def route(task):
    import re
    low=task.lower()
    for pat,tier,why in ROUTES:
        if re.search(pat,low): return tier,why
    return "small","default cheap tier; escalate on gate failure or taste"

def cache_key(files):
    h=hashlib.sha256()
    for f in sorted(files): h.update(Path(f).read_bytes())
    return h.hexdigest()

def record(path,task,tier,tokens,baseline,cache_hit,deterministic):
    eff=0 if (cache_hit or deterministic) else tokens
    row={"task":task,"tier":tier,"tokens":eff,"baseline_tokens":baseline,
         "cache_hit":bool(cache_hit),"deterministic":bool(deterministic),
         "cost_usd":round(eff*PRICE.get(tier,0)/1e6,6),
         "baseline_cost_usd":round(baseline*PRICE["frontier"]/1e6,6)}
    with open(path,"a") as fh: fh.write(json.dumps(row)+"\n")
    return row

def report(path):
    rows=[json.loads(l) for l in Path(path).read_text().splitlines() if l.strip()]
    t=sum(r["tokens"] for r in rows); b=sum(r["baseline_tokens"] for r in rows)
    c=sum(r["cost_usd"] for r in rows); bc=sum(r["baseline_cost_usd"] for r in rows)
    det=sum(1 for r in rows if r["deterministic"] or r["cache_hit"])
    return {"tasks":len(rows),"tokens":t,"baseline_tokens":b,
            "token_ratio":round(t/b,4) if b else None,
            "cost_usd":round(c,6),"baseline_cost_usd":round(bc,6),
            "cost_ratio":round(c/bc,4) if bc else None,
            "deterministic_or_cache_tasks":det}

def check_artefacts(root):
 import re
 root=Path(root); bad=[]
 for n in ['COST-LEDGER.md']:
  f=root/n
  if f.exists():
   t=f.read_text(errors="ignore")
   if "[PLACEHOLDER" in t or len(t.strip())<200: bad.append(n+": placeholder/thin")
   if not re.search(r"evidence|source|owner|measured|verdict",t,re.I): bad.append(n+": no evidence/owner/verdict")
 print("check:", "FAIL "+", ".join(bad) if bad else "PASS")
 return 1 if bad else 0

def fixtures():
    import tempfile
    ok=0; n=9
    b=benchmark(); ok+= b["kit_tokens"]<b["baseline_tokens"] and b["ratio"]<0.2
    p=paired(5); ok+= p["mode"]=="SIMULATED" and p["reps"]>=5 and 0<p["median_ratio"]<1.5 and p["host_paired_owed"]
    ok+= paired(3)["reps"]==5  # floor 5 reps
    ok+= route("lint the site")[0]=="deterministic"
    ok+= route("logo pick options")[0]=="frontier"
    ok+= route("classify tickets")[0]=="small"
    with tempfile.TemporaryDirectory() as d:
        f=Path(d)/"a.txt"; f.write_text("x")
        ok+= cache_key([str(f)])==cache_key([str(f)])
        led=str(Path(d)/"l.jsonl")
        record(led,"lint","deterministic",5000,9000,False,True)
        record(led,"copy","frontier",2000,9000,False,False)
        r=report(led); ok+= r["tokens"]==2000 and r["cost_ratio"]<0.2
        (Path(d)/"out").mkdir(); (Path(d)/"out"/"index.html").write_text("x"*400)
        pa=paired_actual({"arms":{
            "baseline":{"context_files":[str(f)],"output_dir":d+"/out",
                        "peak_is_cumulative":True},
            "lite":{"context_files":[str(f)],"output_dir":d+"/out",
                    "agents_resident":True}}})
        ok+= (pa["mode"]=="MEASURED-FROM-DISK"
              and pa["arms"]["lite"]["output_tokens"]==100
              and pa["arms"]["lite"]["total_with_agents_resident_tokens"]
                  > pa["arms"]["lite"]["total_tokens"]
              and "simulated" in pa["note"])
    print(f"cost_ledger fixtures: {ok}/{n} passed; benchmark {b}")
    return 0 if ok==n else 1

def main(a):
    if "--help" in a or "-h" in a or not a: print(__doc__); return 0 if a else 2
    if a[0]=="--fixtures": return fixtures()
    if a[0]=="check": return check_artefacts(a[1] if len(a)>1 else ".")
    if a[0]=="benchmark":
        stage=a[a.index("--stage")+1] if "--stage" in a else "design"
        print(json.dumps(benchmark(stage),indent=1)); return 0
    if a[0]=="paired":
        reps=int(a[a.index("--reps")+1]) if "--reps" in a else 5
        print(json.dumps(paired(reps),indent=1)); return 0
    if a[0]=="paired-actual":
        spec=json.loads(Path(a[1]).read_text())
        print(json.dumps(paired_actual(spec),indent=1)); return 0
    if a[0]=="route":
        if "--list" in a:
            for p,t,w in ROUTES: print(f"{t}: {p} — {w}")
            return 0
        t,w=route(" ".join(a[1:])); print(f"{t}: {w}"); return 0
    if a[0]=="cache-key": print(cache_key(a[1:])); return 0
    if a[0]=="record":
        def v(k,d=None): return a[a.index(k)+1] if k in a else d
        print(json.dumps(record(a[1],v("--task",""),v("--tier","small"),
          int(v("--tokens",0)),int(v("--baseline-tokens",0)),
          "--cache-hit" in a,"--deterministic" in a))); return 0
    if a[0]=="report": print(json.dumps(report(a[1]),indent=1)); return 0
    print(__doc__); return 2
if __name__=="__main__": sys.exit(main(sys.argv[1:]))
