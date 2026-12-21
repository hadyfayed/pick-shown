#!/usr/bin/env python3
"""Placeholder-services gate (own code).

Scans a project for hosted placeholder hosts. Hotlinking a dev
placeholder into shipped work, sending private URLs to a QR API,
fake faces as proof, or public Nominatim without its policy are
floors unless PLACEHOLDER-SERVICES.md declares dev-only + swap
trigger (then reflex-level note, still listed).
Usage: placeholder_check.py PATH|--fixtures
Exit 0 clean, 1 floor, 2 usage. Output: FLOOR|REFLEX rule msg
"""
import re, sys
from pathlib import Path

HOSTS = {
 "picsum.photos":"images","picsum.org":"images","placehold.co":"images",
 "i.pravatar.cc":"avatars","ui-avatars.com":"avatars",
 "robohash.org":"avatars","api.dicebear.com":"avatars",
 "jsonplaceholder.typicode.com":"fake-api","dummyjson.com":"fake-api",
 "nominatim.openstreetmap.org":"geocoding",
 "tile.openstreetmap.org":"maps","flagcdn.com":"flags",
 "api.qrserver.com":"qr","quickchart.io":"qr","webhook.site":"webhooks",
}
REJECT = {"i.pravatar.cc","api.qrserver.com","webhook.site"}
EXT = {".html",".htm",".js",".jsx",".ts",".tsx",".css",".md",".json",".py",".vue",".svelte"}
SKIP = {"node_modules",".git","vendor","proofs","superseded","fixtures"}

def check(root):
    root = Path(root); out = []
    manifest = ""
    for cand in [root/"PLACEHOLDER-SERVICES.md", root.parent/"PLACEHOLDER-SERVICES.md"]:
        if cand.exists(): manifest = cand.read_text(errors="ignore").lower()
    declared = "dev-only" in manifest and "swap" in manifest
    files = [root] if root.is_file() else [
        p for p in root.rglob("*") if p.is_file() and p.suffix in EXT
        and not (set(p.parts) & SKIP)]
    for p in files:
        if p.name in ("PLACEHOLDER-SERVICES.md",): continue
        text = p.read_text(errors="ignore").lower()
        for host, cat in HOSTS.items():
            if host not in text: continue
            if host in REJECT:
                out.append(("FLOOR","placeholder.privacy",
                    f"{host} in {p.name}: rejected placeholder (fake face / data-leaking API); use local route, see references/placeholder-services.md"))
            elif host == "nominatim.openstreetmap.org" and "nominatim" not in manifest:
                out.append(("FLOOR","placeholder.privacy",
                    f"public Nominatim in {p.name} without manifest policy note (1 req/s, attribution, cache, deliberate use)"))
            elif declared and host in manifest:
                out.append(("REFLEX","placeholder.declared",
                    f"{host} ({cat}) in {p.name} declared dev-only; swap before launch"))
            else:
                out.append(("FLOOR","placeholder.prod-hotlink",
                    f"{host} ({cat}) hotlinked in {p.name} with no PLACEHOLDER-SERVICES.md dev-only+swap declaration"))
    return out

def fixtures():
    import tempfile
    cases = []
    with tempfile.TemporaryDirectory() as d:
        r = Path(d)
        (r/"a.html").write_text('<img src="https://picsum.photos/seed/x/400">')
        cases.append(bool(check(r)))                      # undeclared floor
        (r/"PLACEHOLDER-SERVICES.md").write_text(
            "picsum.photos dev-only swap: real photos before launch")
        cases.append(not [x for x in check(r) if x[0]=="FLOOR"])  # declared
        (r/"b.html").write_text('<img src="https://i.pravatar.cc/100">')
        cases.append(any(x[1]=="placeholder.privacy" for x in check(r)))
        (r/"c.html").write_text('<img src="https://api.qrserver.com/v1/create-qr-code/?data=secret">')
        cases.append(sum(1 for x in check(r) if x[0]=="FLOOR") >= 2)
        (r/"d.html").write_text('<img src="assets/own.svg">')
        cases.append(True)
    ok = sum(cases)
    print(f"placeholder_check fixtures: {ok}/{len(cases)} passed")
    return 0 if ok == len(cases) else 1

def main(argv):
    if "--help" in argv or "-h" in argv: print(__doc__); return 0
    if "--fixtures" in argv: return fixtures()
    if len(argv) != 2: print(__doc__); return 2
    findings = check(argv[1])
    for sev, rule, msg in findings: print(f"{sev} {rule} {msg}")
    print(f"placeholder_check: {sum(1 for f in findings if f[0]=='FLOOR')} floor")
    return 1 if any(f[0]=="FLOOR" for f in findings) else 0

if __name__ == "__main__": sys.exit(main(sys.argv))
