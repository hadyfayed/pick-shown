#!/usr/bin/env python3
"""Browse the kit component vocabulary before inventing controls.

Local equivalent of a registry MCP loop (list -> usage -> real props):
  vocabulary.py list [--kind agentic]
  vocabulary.py search QUERY
  vocabulary.py show NAME
  vocabulary.py check [--fixtures]   (--fixtures also works alone)
Manifest: references/vocabulary.json (own patterns; external libraries
are recorded per project in STACK.md, licence/telemetry gated).
Exit 0 ok, 1 check floor / not found, 2 usage.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "references" / "vocabulary.json"
REQUIRED = {"name", "aliases", "kind", "source", "props", "states",
            "a11y", "rtl", "example"}
AGENTIC = {"Composer", "ComposerAttachments", "AgentThinking",
           "TaskList", "AgentProgress", "AgentLimits", "Questionnaire",
           "ResearchTrail", "PermissionMode", "GenerationFrame"}


def load(path=MANIFEST):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def check(data):
    floors = []
    entries = data.get("entries", [])
    names = [e.get("name") for e in entries]
    if len(names) != len(set(names)):
        floors.append("duplicate component names")
    for e in entries:
        missing = REQUIRED - set(e)
        if missing:
            floors.append(f"{e.get('name', '?')}: missing {sorted(missing)}")
        for field in ("props", "states"):
            if not e.get(field):
                floors.append(f"{e.get('name', '?')}: empty {field}")
    missing_agentic = AGENTIC - set(names)
    if missing_agentic:
        floors.append(f"agentic vocabulary missing {sorted(missing_agentic)}")
    return floors


def fixtures():
    good = load()
    cases = [
        ("manifest complete", check(good) == []),
        ("duplicate floors", bool(check({"entries": good["entries"] * 2}))),
        ("missing agentic floors",
         bool(check({"entries": [e for e in good["entries"]
                                 if e["kind"] != "agentic"]}))),
        ("missing field floors",
         bool(check({"entries": [{k: v for k, v in e.items() if k != "a11y"}
                                 for e in good["entries"]]}))),
    ]
    for label, ok in cases:
        print(("ok   " if ok else "FAIL ") + label)
    print(f"vocabulary fixtures: {sum(ok for _, ok in cases)}/{len(cases)} passed")
    return 0 if all(ok for _, ok in cases) else 1


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__.strip())
        return 0
    if argv[0] == "--fixtures":
        return fixtures()
    cmd, rest = argv[0], argv[1:]
    if cmd == "check":
        if "--fixtures" in rest:
            return fixtures()
        floors = check(load())
        for f in floors:
            print("FLOOR " + f)
        print(f"vocabulary: {len(load()['entries'])} entries, {len(floors)} floor")
        return 1 if floors else 0
    entries = load()["entries"]
    if cmd == "list":
        kind = rest[rest.index("--kind") + 1] if "--kind" in rest else None
        for e in entries:
            if kind is None or e["kind"] == kind:
                print(f"{e['name']}\t{e['kind']}\t{','.join(e['aliases'])}")
        return 0
    if cmd == "search" and rest:
        q = " ".join(rest).lower()
        hits = [e for e in entries if q in e["name"].lower()
                or any(q in a for a in e["aliases"])
                or q in e["kind"]]
        for e in hits:
            print(f"{e['name']}\t{e['kind']}\tprops={','.join(e['props'])}")
        return 0 if hits else 1
    if cmd == "show" and rest:
        q = rest[0].lower()
        for e in entries:
            if q == e["name"].lower() or q in e["aliases"]:
                print(json.dumps(e, ensure_ascii=False, indent=1))
                return 0
        print(f"not in vocabulary: {rest[0]} — justify hand-rolling or add entry")
        return 1
    print(__doc__.strip())
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
