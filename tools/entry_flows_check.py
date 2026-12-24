#!/usr/bin/env python3
"""Entry-flows registry gate: every door in, diagrammed, gaps ranked.

Registry: references/entry-flows.json (entries[] + missing[]).
Floors when: entry/missing ids duplicate or malformed; an entry lacks
name/trigger/first_step/flow nodes+edges/exit/error_path/owner_doc;
an edge names a node not in its flow; references/entry-flows.md or
either Flows page (docs/_src/flows.page.html, docs/_src/ar/flows.page.html)
fails to name an entry id; the markdown has <5 Mermaid blocks; a
missing gap lacks severity/status/evidence/proposed_node or names an
unknown blocks_entry. Owner docs must exist in the repo.
Usage: entry_flows_check.py [--root DIR] [--fixtures]
Exit 0 clean, 1 floor.
"""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEVERITIES = {"high", "medium", "low"}
STATUSES = {"open", "partial", "unverified", "closed"}
ID_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def check(root=ROOT):
    errs = []
    reg_path = root / "references/entry-flows.json"
    if not reg_path.is_file():
        return ["entry-flows.json missing"]
    try:
        reg = json.loads(reg_path.read_text())
    except json.JSONDecodeError as e:
        return [f"entry-flows.json invalid JSON: {e}"]
    entries, missing = reg.get("entries"), reg.get("missing")
    if not isinstance(entries, list) or not entries:
        return ["entries[] missing/empty"]
    if not isinstance(missing, list):
        errs.append("missing[] missing")
        missing = []
    ids = [e.get("id", "") for e in entries]
    for i in ids:
        if not ID_RE.match(i or ""):
            errs.append(f"bad entry id {i!r}")
    if len(set(ids)) != len(ids):
        errs.append("duplicate entry ids")
    for e in entries:
        i = e.get("id", "?")
        for field in ("name", "trigger", "first_step", "exit",
                      "error_path", "owner_doc"):
            if not str(e.get(field, "")).strip():
                errs.append(f"{i}: missing {field}")
        flow = e.get("flow") or {}
        nodes, edges = flow.get("nodes"), flow.get("edges")
        if not isinstance(nodes, list) or len(nodes) < 2:
            errs.append(f"{i}: flow needs >=2 nodes")
            nodes = nodes or []
        if not isinstance(edges, list) or not edges:
            errs.append(f"{i}: flow needs edges")
            edges = edges or []
        for edge in edges:
            if (not isinstance(edge, list) or len(edge) != 2
                    or edge[0] not in nodes or edge[1] not in nodes):
                errs.append(f"{i}: edge {edge!r} not in flow nodes")
        owner = str(e.get("owner_doc", ""))
        if owner and not (root / owner).exists():
            errs.append(f"{i}: owner_doc {owner} does not exist")
    mids = [m.get("id", "") for m in missing]
    if len(set(mids)) != len(mids):
        errs.append("duplicate missing ids")
    for m in missing:
        i = m.get("id", "?")
        if not ID_RE.match(i or ""):
            errs.append(f"bad missing id {i!r}")
        if m.get("severity") not in SEVERITIES:
            errs.append(f"{i}: severity must be one of {sorted(SEVERITIES)}")
        if m.get("status") not in STATUSES:
            errs.append(f"{i}: status must be one of {sorted(STATUSES)}")
        for field in ("title", "evidence", "proposed_node"):
            if not str(m.get(field, "")).strip():
                errs.append(f"{i}: missing {field}")
        if m.get("blocks_entry") not in ids:
            errs.append(f"{i}: blocks_entry {m.get('blocks_entry')!r} unknown")
    surfaces = {
        "references/entry-flows.md": root / "references/entry-flows.md",
        "docs/_src/flows.page.html": root / "docs/_src/flows.page.html",
        "docs/_src/ar/flows.page.html": root / "docs/_src/ar/flows.page.html",
    }
    for label, path in surfaces.items():
        if not path.is_file():
            errs.append(f"{label} missing")
            continue
        text = path.read_text()
        for i in ids + mids:
            if i not in text:
                errs.append(f"{label}: does not name {i}")
    md = surfaces["references/entry-flows.md"]
    if md.is_file() and md.read_text().count("```mermaid") < 5:
        errs.append("entry-flows.md: need >=5 mermaid blocks")
    for label in ("docs/_src/flows.page.html", "docs/_src/ar/flows.page.html"):
        path = surfaces[label]
        if path.is_file():
            text = path.read_text()
            if "<svg" not in text:
                errs.append(f"{label}: no inline SVG diagram")
            if re.search(r'src="https?://|cdn\.', text):
                errs.append(f"{label}: external CDN/resource not allowed")
    return errs


def fixtures():
    import tempfile, shutil
    tmp = Path(tempfile.mkdtemp())
    try:
        (tmp / "references").mkdir(parents=True)
        (tmp / "docs/_src/ar").mkdir(parents=True)
        (tmp / "README.md").write_text("x")
        entry = {"id": "a-entry", "name": "A", "trigger": "t",
                 "first_step": "s", "exit": "x", "error_path": "e",
                 "owner_doc": "README.md",
                 "flow": {"nodes": ["n1", "n2"], "edges": [["n1", "n2"]]}}
        gap = {"id": "missing-a", "title": "G", "severity": "high",
               "status": "open", "evidence": "ev", "proposed_node": "p",
               "blocks_entry": "a-entry"}
        reg = {"entries": [entry], "missing": [gap]}
        (tmp / "references/entry-flows.json").write_text(json.dumps(reg))
        md = "a-entry missing-a\n" + "```mermaid\nflowchart TD\n```\n" * 5
        (tmp / "references/entry-flows.md").write_text(md)
        page = "<svg></svg> a-entry missing-a"
        (tmp / "docs/_src/flows.page.html").write_text(page)
        (tmp / "docs/_src/ar/flows.page.html").write_text(page)
        assert check(tmp) == [], check(tmp)
        reg["entries"].append(dict(entry))  # duplicate id floors
        (tmp / "references/entry-flows.json").write_text(json.dumps(reg))
        assert any("duplicate" in e for e in check(tmp))
        reg["entries"] = [dict(entry, flow={"nodes": ["n1", "n2"],
                                            "edges": [["n1", "nope"]]})]
        (tmp / "references/entry-flows.json").write_text(json.dumps(reg))
        assert any("not in flow" in e for e in check(tmp))
        reg["entries"] = [entry]
        reg["missing"] = [dict(gap, status="")]
        (tmp / "references/entry-flows.json").write_text(json.dumps(reg))
        assert any("status" in e for e in check(tmp))
        reg["missing"] = [gap]
        (tmp / "references/entry-flows.json").write_text(json.dumps(reg))
        (tmp / "docs/_src/ar/flows.page.html").write_text("<svg></svg> a-entry")
        assert any("does not name missing-a" in e for e in check(tmp))
        print("ok entry_flows_check fixtures: clean, duplicate, bad edge, "
              "missing status, unnamed id")
        return 0
    finally:
        shutil.rmtree(tmp)


def main():
    if "--help" in sys.argv or "-h" in sys.argv:
        print(__doc__)
        return 0
    if "--fixtures" in sys.argv:
        return fixtures()
    root = ROOT
    if "--root" in sys.argv:
        root = Path(sys.argv[sys.argv.index("--root") + 1])
    errs = check(root)
    if errs:
        for e in errs:
            print(f"FLOOR entry-flows: {e}")
        return 1
    reg = json.loads((root / "references/entry-flows.json").read_text())
    print(f"ok entry-flows: {len(reg['entries'])} entries, "
          f"{len(reg['missing'])} missing gaps, all surfaces name every id")
    return 0


if __name__ == "__main__":
    sys.exit(main())
