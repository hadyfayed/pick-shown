#!/usr/bin/env python3
"""Placeholder-services registry router (own code).

Why: agents improvised placeholders (hotlinked faces, QR APIs
leaking join URLs, Nominatim as generic geocoding) because the
kit had placeholder *copy* rules but no placeholder *services*
registry. Local-first tiers: 0 own code, 1 self-host OSS,
2 hosted free dev-only, X reject.

Usage: placeholder_services.py list|search Q|show ID|plan CAT|--fixtures
Exit 0 ok, 1 unknown, 2 usage.
"""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
REG = ROOT / "references/placeholder-services.json"

def load():
    return json.loads(REG.read_text())["entries"]

def fmt(e):
    return (f"{e['id']} [{e['category']}/{e['tier']}] {e['name']} "
            f"prod={e['prod']} licence={e['licence']} privacy={e['privacy']} "
            f"swap={e['swap_out']} {e['url']}".strip())

def plan(cat):
    rows = [e for e in load() if e["category"] == cat]
    if not rows: return None
    order = {"0-local":0,"1-self-host":1,"2-hosted-dev":2,"2-hosted":2,"X-reject":3,"X-reject-prod":3,"X-reject-commercial":3,"X-reject-sensitive":3}
    rows.sort(key=lambda e: order.get(e["tier"], 9))
    lines = [f"plan {cat}: start local, hosted only labelled dev"]
    for e in rows: lines.append("  " + fmt(e) + f" — {e['note']}")
    lines.append("record in PLACEHOLDER-SERVICES.md: service, tier, "
                 "data sent, licence, swap trigger, owner")
    return "\n".join(lines)

def fixtures():
    es = load(); cats = {e["category"] for e in es}
    need = {"images","avatars","maps","geocoding","auth","email",
            "storage","payments","qr","face-search","fake-api"}
    cases = [len(es) >= 30, need <= cats,
             all(e["licence"] and e["privacy"] and e["swap_out"] for e in es),
             "segno" in plan("qr") and "X-reject" in plan("qr"),
             plan("nope") is None,
             any(e["id"]=="nominatim" and "1 req/s" in e["licence"] for e in es)]
    ok = sum(cases)
    print(f"placeholder_services fixtures: {ok}/{len(cases)} passed")
    return 0 if ok == len(cases) else 1

def main(argv):
    if "--help" in argv or "-h" in argv: print(__doc__); return 0
    if "--fixtures" in argv: return fixtures()
    if len(argv) < 2: print(__doc__); return 2
    cmd, arg = argv[1], " ".join(argv[2:]).lower()
    es = load()
    if cmd == "list":
        for e in es: print(fmt(e))
        return 0
    if cmd == "search":
        hits = [e for e in es if arg in json.dumps(e).lower()]
        for e in hits: print(fmt(e))
        return 0 if hits else 1
    if cmd == "show":
        hits = [e for e in es if e["id"] == arg]
        for e in hits: print(fmt(e)); print(" ", e["note"])
        return 0 if hits else 1
    if cmd == "plan":
        out = plan(arg)
        print(out or f"unknown category {arg}; try list")
        return 0 if out else 1
    print(__doc__); return 2

if __name__ == "__main__": sys.exit(main(sys.argv))
