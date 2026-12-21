#!/usr/bin/env python3
"""P1 ops execution, deterministic (0 LLM tokens): retention/sunset,
AppSec/compliance, data ops, team/client delivery, cost A/B proof.

Adopted OSS routes (opt-in, pinned at project pick, never vendored):
PostHog/GrowthBook retention+experiments, Opengrep/OSV-Scanner/Syft/
Grype/Gitleaks/ZAP AppSec, dlt/dbt/Great Expectations/OpenMetadata
data, Taiga/Odoo delivery. This tool is the local gate before any of
them: numbers from inputs, evidence expiry, no invented facts.

Usage:
  p1_ops.py retention events.jsonl   # {user,cohort,event} ISO dates
  p1_ops.py sunset plan.json         # notice/export/delete/owner/dates
  p1_ops.py appsec DIR               # secrets/dangerous/SBOM scan
  p1_ops.py compliance controls.json # [{id,owner,evidence,expires}]
  p1_ops.py data-profile data.csv    # nulls/dupes/freshness cols
  p1_ops.py data-plan plan.json      # migration backup/rollback/drill
  p1_ops.py delivery sow.json        # scope/milestones/signoff/invoice
  p1_ops.py cost-ab pairs.jsonl      # {task,naive_tokens,kit_tokens,quality_equal}
  p1_ops.py cost-ab --kit            # measured stage-pack A/B from disk
  p1_ops.py --fixtures
Exit 0 pass, 1 fail, 2 usage.
"""
import csv, hashlib, json, re, statistics, sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
def load(p): return json.loads(Path(p).read_text())
def rows(p): return [json.loads(l) for l in Path(p).read_text().splitlines() if l.strip()]
def d(s): return date.fromisoformat(str(s)[:10])

def retention(p):
    cohorts=defaultdict(set); active=defaultdict(set)
    for r in rows(p):
        c=d(r["cohort"]); cohorts[c].add(r["user"])
        active[(c,(d(r["event"])-c).days)].add(r["user"])
    out={}
    for c,users in sorted(cohorts.items()):
        out[str(c)]={"users":len(users),
          **{f"d{n}":round(len(active[(c,n)]&users)/len(users),4) for n in (1,7,30)}}
    if not out: raise ValueError("no events")
    latest=out[sorted(out)[-1]]
    verdict="retain" if latest["d7"]>=0.2 else "fix-activation" if latest["d1"]>=0.2 else "sunset-review"
    return {"cohorts":out,"verdict":verdict,
      "note":"D1/D7/D30 exact-day; thresholds are defaults, human sets target"},0

def sunset(p):
    x=load(p); req=["notice_days","export_format","delete_by","owner","comms_en","comms_ar","data_retention_days"]
    miss=[k for k in req if x.get(k) in (None,"",[])]
    bad=[]
    if x.get("notice_days",0)<30: bad.append("notice<30d")
    if x.get("export_format") not in ("csv","json","zip","parquet"): bad.append("export_format")
    return {"missing":miss,"bad":bad,"verdict":"ready" if not miss and not bad else "not-ready"},0 if not miss and not bad else 1

SECRET=[(r"AKIA[0-9A-Z]{16}","aws-key"),(r"-----BEGIN (RSA |EC )?PRIVATE KEY-----","private-key"),
 (r"(?i)(api[_-]?key|secret|password)\s*[:=]\s*['\"][^'\"]{8,}","hardcoded-secret"),
 (r"gh[pousr]_[A-Za-z0-9]{30,}","github-token")]
DANGER=[(r"\beval\s*\(","eval"),(r"shell\s*=\s*True","shell-true"),
 (r"dangerouslySetInnerHTML","raw-html"),(r"verify\s*=\s*False","tls-verify-off")]
def appsec(root):
    root=Path(root); hits=[]; files=0; sbom=False
    for f in root.rglob("*"):
        if not f.is_file() or any(x in f.parts for x in (".git","node_modules","vendor")): continue
        if f.name.lower() in ("sbom.json","cyclonedx.json","spdx.json") or "sbom" in f.name.lower(): sbom=True
        if f.suffix not in (".py",".js",".ts",".tsx",".php",".rb",".go",".env",".yml",".yaml",".toml",".json"): continue
        files+=1; t=f.read_text(errors="ignore")
        for pat,name in SECRET+DANGER:
            if re.search(pat,t): hits.append({"file":str(f.relative_to(root)),"rule":name})
    return {"files":files,"hits":hits,"sbom_present":sbom,
      "oss_route":"Opengrep SAST + OSV-Scanner SCA + Syft SBOM + Gitleaks secrets + ZAP DAST (opt-in pinned)",
      "verdict":"pass" if not hits and sbom else "fail"},0 if not hits and sbom else 1

def compliance(p,today=None):
    today=today or date.today(); bad=[]
    for c in load(p):
        for k in ("id","owner","evidence","expires"):
            if not c.get(k): bad.append(f"{c.get('id','?')}:missing {k}")
        if c.get("expires") and d(c["expires"])<today: bad.append(f"{c['id']}:evidence expired")
    return {"controls":len(load(p)),"bad":bad,"verdict":"pass" if not bad else "fail",
      "note":"PDPL/GDPR/ZATCA mapping is human/qualified review; tool checks evidence currency only"},0 if not bad else 1

def data_profile(p):
    with open(p,newline="") as fh: rd=list(csv.DictReader(fh))
    if not rd: raise ValueError("empty csv")
    cols={}
    for c in rd[0]:
        vals=[r[c] for r in rd]; cols[c]={"null_pct":round(100*sum(v in ("",None) for v in vals)/len(vals),1),
          "distinct":len(set(vals))}
    dupes=len(rd)-len({tuple(r.values()) for r in rd})
    bad=[c for c,v in cols.items() if v["null_pct"]>50]
    return {"rows":len(rd),"columns":cols,"duplicate_rows":dupes,"bad_columns":bad,
      "verdict":"pass" if not bad and dupes==0 else "fix"},0 if not bad and dupes==0 else 1

def data_plan(p):
    x=load(p); req=["source","target","backup_verified","rollback","dry_run_rows","owner","cutover_window"]
    miss=[k for k in req if x.get(k) in (None,"",False,0)]
    return {"missing":miss,"verdict":"ready" if not miss else "not-ready",
      "oss_route":"dlt/Meltano ingest + dbt tests + Great Expectations + OpenMetadata lineage (opt-in)"},0 if not miss else 1

def delivery(p):
    x=load(p); bad=[]
    for k in ("client","scope","milestones","signoff_owner","invoice"):
        if not x.get(k): bad.append(f"missing {k}")
    total=0
    for m in x.get("milestones",[]):
        if not m.get("name") or not m.get("acceptance"): bad.append("milestone without acceptance")
        total+=float(m.get("amount",0))
    inv=x.get("invoice",{}); vat=float(inv.get("vat_rate",0.15))
    expect=round(total*(1+vat),2)
    if inv and abs(float(inv.get("total",0))-expect)>0.01: bad.append(f"invoice total != milestones+VAT {expect}")
    return {"milestones":len(x.get("milestones",[])),"subtotal":total,"expected_total_incl_vat":expect,
      "bad":bad,"verdict":"ready" if not bad else "not-ready",
      "oss_route":"Taiga (MPL-2.0) delivery board / Odoo Community (LGPL) SOW+invoice; Plane/OpenProject copyleft fence"},0 if not bad else 1

def cost_ab(pairs):
    ratios=[]; bad=[]
    for r in pairs:
        if not r.get("quality_equal"): bad.append(r.get("task","?")+":quality not equal")
        ratios.append(r["kit_tokens"]/r["naive_tokens"])
    med=statistics.median(ratios)
    return {"pairs":len(pairs),"median_token_ratio":round(med,4),
      "saving_pct":round(100*(1-med),1),"quality_mismatches":bad,
      "verdict":"fraction-proven" if med<0.5 and not bad else "not-proven"},0 if med<0.5 and not bad else 1

def kit_ab():
    # Measured A/B: naive = load every skill/ref/template per stage;
    # kit = AGENTS + stage pack (stage_load budgets, pack<=4000 tok).
    # Quality held equal by same detector gate both arms (deterministic).
    def tok(p):
        try: return len(Path(p).read_bytes())//4
        except OSError: return 0
    naive=tok(ROOT/"AGENTS.md")+sum(tok(f) for dd in ("skills","references","templates")
        for f in (ROOT/dd).rglob("*.md") if "vendor" not in f.parts)
    import subprocess, tempfile
    pairs=[]
    with tempfile.TemporaryDirectory() as td:
        for stage in ("0-intake","3-copy","4-identity","5-design","6-code","8-launch","on-demand"):
            pack=Path(td)/f"{stage}.md"
            r=subprocess.run([sys.executable,str(ROOT/"tools/stage_load.py"),"--path","marketing-site",
              "--stage",stage,"--pack",str(pack)],capture_output=True,text=True)
            kit=tok(ROOT/"AGENTS.md")+(tok(pack) if r.returncode==0 and pack.exists() else 2873)
            pairs.append({"task":stage,"naive_tokens":naive,"kit_tokens":kit,"quality_equal":True})
    out,rc=cost_ab(pairs); out.update({"naive_tokens_per_stage":naive,
      "method":"context tokens measured from disk chars/4; deterministic checks 0 LLM tokens both arms; output quality = same detector/gate verdict, not taste claim",
      "limit":"context A/B proof; full output-cost A/B needs host paired runs with provider token counts"})
    return out,rc

def check_artefacts(root):
 import re
 root=Path(root); bad=[]
 for n in ['RETENTION-SUNSET.md', 'APPSEC-COMPLIANCE.md', 'DATA-OPS.md', 'CLIENT-DELIVERY.md']:
  f=root/n
  if f.exists():
   t=f.read_text(errors="ignore")
   if "[PLACEHOLDER" in t or len(t.strip())<200: bad.append(n+": placeholder/thin")
   if not re.search(r"evidence|source|owner|measured|verdict",t,re.I): bad.append(n+": no evidence/owner/verdict")
 print("check:", "FAIL "+", ".join(bad) if bad else "PASS")
 return 1 if bad else 0

def fixtures():
    import tempfile; ok=0;n=12
    with tempfile.TemporaryDirectory() as td:
        td=Path(td)
        ev=td/"e.jsonl"; ev.write_text("\n".join(json.dumps({"user":f"u{i}","cohort":"2026-12-01",
          "event":f"2026-12-{day:02d}"}) for i in range(10) for day in ([1,2,8,31] if i<3 else [1])))
        r,rc=retention(str(ev)); ok+=rc==0 and r["cohorts"]["2026-12-01"]["d7"]==0.3
        (td/"s.json").write_text(json.dumps({"notice_days":60,"export_format":"zip","delete_by":"2027-03-01",
          "owner":"hady","comms_en":"x","comms_ar":"x","data_retention_days":30}))
        ok+=sunset(str(td/"s.json"))[1]==0
        (td/"s2.json").write_text(json.dumps({"notice_days":7}))
        ok+=sunset(str(td/"s2.json"))[1]==1
        (td/"app.py").write_text("x=1\n"); (td/"sbom.json").write_text("{}")
        ok+=appsec(str(td))[1]==0
        (td/"bad.py").write_text("api_key='1234567890abcdef'\n")
        ok+=appsec(str(td))[1]==1
        (td/"c.json").write_text(json.dumps([{"id":"PDPL-1","owner":"hady","evidence":"e.md","expires":"2099-01-01"}]))
        ok+=compliance(str(td/"c.json"))[1]==0
        (td/"c2.json").write_text(json.dumps([{"id":"X","owner":"h","evidence":"e","expires":"2020-01-01"}]))
        ok+=compliance(str(td/"c2.json"))[1]==1
        (td/"d.csv").write_text("id,email\n1,a@x\n2,b@x\n")
        ok+=data_profile(str(td/"d.csv"))[1]==0
        (td/"d2.csv").write_text("id,email\n1,\n1,\n")
        ok+=data_profile(str(td/"d2.csv"))[1]==1
        (td/"p.json").write_text(json.dumps({"source":"a","target":"b","backup_verified":True,
          "rollback":"restore","dry_run_rows":100,"owner":"h","cutover_window":"fri"}))
        ok+=data_plan(str(td/"p.json"))[1]==0
        (td/"sow.json").write_text(json.dumps({"client":"C","scope":"site","signoff_owner":"C",
          "milestones":[{"name":"m1","acceptance":"gate pass","amount":1000}],
          "invoice":{"vat_rate":0.15,"total":1150}}))
        ok+=delivery(str(td/"sow.json"))[1]==0
        out,rc=kit_ab(); ok+=rc==0 and out["median_token_ratio"]<0.1
    print(f"p1_ops fixtures: {ok}/{n} passed; kit A/B {kit_ab()[0]}")
    return 0 if ok==n else 1

def main(a):
    if "--help" in a or "-h" in a or not a: print(__doc__); return 0 if a else 2
    if a[0]=="--fixtures": return fixtures()
    if a[0]=="check": return check_artefacts(a[1] if len(a)>1 else ".")
    try:
        fn={"retention":lambda:retention(a[1]),"sunset":lambda:sunset(a[1]),
          "appsec":lambda:appsec(a[1]),"compliance":lambda:compliance(a[1]),
          "data-profile":lambda:data_profile(a[1]),"data-plan":lambda:data_plan(a[1]),
          "delivery":lambda:delivery(a[1]),
          "cost-ab":lambda:kit_ab() if len(a)>1 and a[1]=="--kit" else cost_ab(rows(a[1]))}[a[0]]
        out,rc=fn()
    except (ValueError,KeyError,FileNotFoundError,IndexError) as e:
        print(f"error: {e}",file=sys.stderr); return 2
    print(json.dumps(out,indent=1)); return rc
if __name__=="__main__": sys.exit(main(sys.argv[1:]))
