#!/usr/bin/env python3
"""Finance + GTM + validation execution, deterministic (0 LLM tokens).

Adopted patterns (own code): solo-founder unit-economics/GTM sequence,
Wilson-interval experiment sizing, max-viable-CAC reverse solve.
Numbers are inputs, never invented: missing/zero inputs floor verdicts.

Usage:
  finance_gtm.py unit --price 49 --margin 0.8 --churn 0.05 --cac 120 [--customers 100]
  finance_gtm.py runway --cash 50000 --burn 8000 [--growth 0.1]
  finance_gtm.py tam --buyers 10000 --price-year 588 --share 0.02
  finance_gtm.py experiment --baseline 0.05 --target 0.08 [--visitors 1000 --conversions 80]
  finance_gtm.py interview --notes notes.jsonl   # {segment,pain,quote,wtp} rows
  finance_gtm.py --fixtures
Exit 0 ok/pass, 1 fail/unclear economics, 2 usage.
"""
import json, math, sys
from pathlib import Path
def args(a):
 d={}
 i=0
 while i<len(a):
  if a[i].startswith("--"): d[a[i][2:]]=a[i+1] if i+1<len(a) else "1"; i+=2
  else: i+=1
 return d
def f(d,k,req=True):
 if k not in d:
  if req: raise ValueError(f"--{k} required (no invented numbers)")
  return None
 return float(d[k])
def unit(d):
 price,margin,churn,cac=f(d,"price"),f(d,"margin"),f(d,"churn"),f(d,"cac")
 if not(0<margin<=1 and 0<churn<1 and price>0 and cac>=0): raise ValueError("margin/churn in (0,1), price>0, cac>=0")
 ltv=price*margin/churn; payback=cac/(price*margin) if price*margin else None
 ratio=ltv/cac if cac else None; maxcac=ltv/3
 verdict="healthy" if ratio and ratio>=3 and payback<=12 else "watch" if ratio and ratio>=1 else "losing"
 out={"ltv":round(ltv,2),"ltv_cac":round(ratio,2) if ratio else None,"payback_months":round(payback,2),
      "max_viable_cac_for_3x":round(maxcac,2),"mrr":round(price*f(d,"customers",False),2) if "customers" in d else None,
      "verdict":verdict,"note":"gross-margin LTV, constant churn; placeholder inputs stay labelled"}
 return out, 0 if verdict!="losing" else 1
def runway(d):
 cash,burn=f(d,"cash"),f(d,"burn"); g=f(d,"growth",False) or 0
 if burn<=0: raise ValueError("burn>0")
 months=cash/burn; downside=cash/(burn*1.2)
 return {"runway_months":round(months,1),"downside_+20pct_burn":round(downside,1),
         "verdict":"raise-or-cut" if months<6 else "watch" if months<12 else "ok"}, 0 if months>=6 else 1
def tam(d):
 b,p,s=f(d,"buyers"),f(d,"price-year"),f(d,"share")
 if not(0<s<=1): raise ValueError("share in (0,1]")
 return {"tam_year":round(b*p,2),"som_year_at_share":round(b*p*s,2),
         "note":"bottom-up only; top-down % of big number rejected"},0
def wilson(k,n,z=1.96):
 if n<=0: return (0,0)
 p=k/n; den=1+z*z/n; c=(p+z*z/(2*n))/den; h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
 return (max(0,c-h),min(1,c+h))
def experiment(d):
 base,target=f(d,"baseline"),f(d,"target")
 if not(0<base<1 and 0<target<1): raise ValueError("rates in (0,1)")
 # approx n per arm, two-proportion, 80% power
 p=(base+target)/2; n=math.ceil(2*(1.96+0.84)**2*p*(1-p)/max((target-base)**2,1e-9))
 out={"n_per_arm_approx":n,"baseline":base,"target":target}
 if "visitors" in d and "conversions" in d:
  v,c=int(f(d,"visitors")),int(f(d,"conversions")); lo,hi=wilson(c,v)
  out.update({"observed":round(c/v,4) if v else None,"wilson95":[round(lo,4),round(hi,4)],
    "verdict":"pass" if lo>=target else "fail" if hi<target else "unclear-keep-running"})
  return out,0 if out["verdict"]=="pass" else 1
 return out,0
def interview(path):
 rows=[json.loads(l) for l in Path(path).read_text().splitlines() if l.strip()]
 pains={}
 for r in rows: pains[r.get("pain","?")]=pains.get(r.get("pain","?"),0)+1
 wtp=sum(1 for r in rows if r.get("wtp"))
 return {"interviews":len(rows),"pains":dict(sorted(pains.items(),key=lambda x:-x[1])),
  "willing_to_pay":wtp,"verdict":"evidence" if len(rows)>=5 and wtp>=2 else "thin-keep-interviewing",
  "note":"synthesis counts only; quotes stay in notes, never invented"},0 if len(rows)>=5 else 1
def check_artefacts(root):
 import re
 root=Path(root); bad=[]
 for n in ['FINANCE-GTM.md', 'VALIDATION.md']:
  f=root/n
  if f.exists():
   t=f.read_text(errors="ignore")
   if "[PLACEHOLDER" in t or len(t.strip())<200: bad.append(n+": placeholder/thin")
   if not re.search(r"evidence|source|owner|measured|verdict",t,re.I): bad.append(n+": no evidence/owner/verdict")
 print("check:", "FAIL "+", ".join(bad) if bad else "PASS")
 return 1 if bad else 0

def fixtures():
 import tempfile
 ok=0;n=8
 u,rc=unit({"price":"49","margin":"0.8","churn":"0.05","cac":"120","customers":"100"}); ok+=rc==0 and u["ltv_cac"]>3
 u,rc=unit({"price":"10","margin":"0.5","churn":"0.2","cac":"500"}); ok+=rc==1 and u["verdict"]=="losing"
 ok+=runway({"cash":"48000","burn":"8000"})[0]["runway_months"]==6
 ok+=tam({"buyers":"1000","price-year":"588","share":"0.02"})[0]["som_year_at_share"]==11760
 e,_=experiment({"baseline":"0.05","target":"0.08"}); ok+=e["n_per_arm_approx"]>500
 e,rc=experiment({"baseline":"0.05","target":"0.08","visitors":"2000","conversions":"220"}); ok+=e["verdict"]=="pass"
 e,rc=experiment({"baseline":"0.05","target":"0.08","visitors":"100","conversions":"6"}); ok+=e["verdict"].startswith("unclear")
 with tempfile.TemporaryDirectory() as td:
  p=Path(td)/"n.jsonl"; p.write_text("\n".join(json.dumps({"segment":"ops","pain":"manual","quote":"x","wtp":i<3}) for i in range(6)))
  ok+=interview(str(p))[0]["verdict"]=="evidence"
 print(f"finance_gtm fixtures: {ok}/{n} passed"); return 0 if ok==n else 1
def main(a):
 if "--help" in a or "-h" in a or not a: print(__doc__); return 0 if a else 2
 if a[0]=="--fixtures": return fixtures()
 if a[0]=="check": return check_artefacts(a[1] if len(a)>1 else ".")
 try:
  d=args(a[1:])
  out,rc={"unit":lambda:unit(d),"runway":lambda:runway(d),"tam":lambda:tam(d),
          "experiment":lambda:experiment(d),"interview":lambda:interview(d["notes"])}[a[0]]()
 except (ValueError,KeyError,FileNotFoundError) as e: print(f"error: {e}",file=sys.stderr); return 2
 print(json.dumps(out,indent=1)); return rc
if __name__=="__main__": sys.exit(main(sys.argv[1:]))
