#!/usr/bin/env python3
"""Event-media manifest checker — attendee/studio model (own code).

Corrected model (live Dikra inspection 2026-12-21): attendees join by
code/QR, browse gallery/reel, account (phone WhatsApp/SMS) gates selfie
matching; studio uploads live, roles/calendar/login. NOT disposable
camera: no guest roll, no timed reveal. Honest `not-observed` allowed
in demo, floors in production. Anchored `key: value` lines only.
Usage: event_media_check.py PATH|--fixtures. Exit 0/1/2.
"""
import re, sys
from pathlib import Path

def fields(text):
    out={}
    for line in text.splitlines():
        m=re.match(r"^\s*([a-z][a-z0-9-]*)\s*:\s*(\S.*?)\s*$",line)
        if m: out[m.group(1)]=m.group(2).strip().lower()
    return out

REQ={
 "model":("attendee-studio",),"deployment":("demo","production"),
 "join":("code","qr","link","code+qr","qr+code"),
 "guest-browse":("without-account","account-required"),
 "identity":("account","guest"),"auth":("phone-whatsapp","phone-sms","phone-whatsapp-or-sms","email","none"),
 "find-me":("selfie","none"),"matching-access":("account-gated","guest","none"),
 "surfaces":None,"uploads":("live","batch"),"studio-roles":None,
 "privacy":("account-gated","matched-only","guests-only","public"),
 "retention":None,"deletion":None,"archive":None,
}
RULE={"join":"event.join","guest-browse":"event.join","identity":"event.join","auth":"event.join",
 "find-me":"event.biometric","matching-access":"event.biometric","surfaces":"event.surfaces",
 "uploads":"event.studio","studio-roles":"event.studio","privacy":"event.privacy",
 "retention":"event.privacy","deletion":"event.privacy","archive":"event.privacy",
 "model":"event.join","deployment":"event.join"}

def check(text):
    f=fields(text); out=[]
    for k,vals in REQ.items():
        v=f.get(k)
        if not v: out.append((RULE[k],f"missing {k} in EVENT-MEDIA.md")); continue
        if vals and v not in vals: out.append((RULE[k],f"invalid {k}: {v} (want {'|'.join(vals)})"))
    surf=f.get("surfaces","")
    for s in ("attendee","gallery","reel","profile","studio"):
        if s not in surf: out.append(("event.surfaces",f"surfaces missing {s}"))
    if "owner" not in f.get("studio-roles",""):
        out.append(("event.studio","studio-roles must name owner (+photographer if any)"))
    if f.get("find-me")=="selfie":
        if f.get("matching-access")!="account-gated":
            out.append(("event.biometric","selfie matching must be account-gated"))
        if f.get("biometric-consent") not in ("explicit","opt-in","not-observed"):
            out.append(("event.biometric","selfie without biometric-consent explicit|opt-in"))
        if f.get("selfie-retention") not in ("delete-after-match","none-stored","enrolled-once-revocable","not-observed"):
            out.append(("event.biometric","selfie without selfie-retention rule"))
        if f.get("fallback") not in ("browse-gallery","code-time","host-help"):
            out.append(("event.biometric","selfie without non-biometric fallback"))
    if f.get("privacy")=="public" and f.get("public-warning")!="shown":
        out.append(("event.privacy","public without public-warning: shown"))
    if f.get("deployment")=="production":
        for k in ("retention","deletion","archive","biometric-consent","selfie-retention"):
            if f.get(k) in (None,"not-observed","[placeholder]"):
                out.append((RULE.get(k,"event.privacy"),f"production {k} not-observed/placeholder"))
    # wrong-model fields are a defect, not decoration
    for k in ("shots-per-guest","reveal"):
        if k in f: out.append(("event.join",f"wrong-model field {k} (disposable-camera model)"))
    return out

GOOD="""model: attendee-studio
deployment: demo
join: code+qr
guest-browse: without-account
identity: account
auth: phone-whatsapp-or-sms
find-me: selfie
matching-access: account-gated
biometric-consent: not-observed
selfie-retention: not-observed
fallback: browse-gallery
surfaces: attendee, auth, event, gallery, lightbox, reel, profile, studio, studio-login
uploads: live
studio-roles: owner, photographer
privacy: account-gated
retention: not-observed
deletion: not-observed
archive: not-observed
"""
def fixtures():
    cases=[(GOOD,0),(GOOD.replace("deployment: demo","deployment: production"),1),
      (GOOD.replace("matching-access: account-gated","matching-access: guest"),1),
      (GOOD+"shots-per-guest: 12\n",1),
      (GOOD.replace("surfaces: attendee, auth, event, gallery, lightbox, reel, profile, studio, studio-login","surfaces: attendee"),1),
      (GOOD.replace("fallback: browse-gallery\n",""),1),
      (GOOD.replace("join: code+qr","join: email"),1),
      ("prose join: code identity: account\n",1)]
    ok=sum((1 if check(t) else 0)==w for t,w in cases)
    print(f"event_media fixtures: {ok}/{len(cases)} passed")
    return 0 if ok==len(cases) else 1

def main(a):
    if "--help" in a or "-h" in a: print(__doc__); return 0
    if "--fixtures" in a: return fixtures()
    if len(a)!=2: print(__doc__); return 2
    p=Path(a[1]); f=p/"EVENT-MEDIA.md" if p.is_dir() else p
    if not f.exists(): print(f"FLOOR event.join EVENT-MEDIA.md missing at {f}"); return 1
    findings=check(f.read_text(errors="ignore"))
    for r,m in findings: print(f"FLOOR {r} {m}")
    print(f"event_media_check: {len(findings)} floor")
    return 1 if findings else 0
if __name__=="__main__": sys.exit(main(sys.argv))
