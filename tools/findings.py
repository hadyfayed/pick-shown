#!/usr/bin/env python3
"""Findings register writer: add/close/wait/list rows in FINDINGS.md.

Companion to findings_check.py (the gate) and templates/FINDINGS.md
(the contract). This tool only edits the register table, preserving
every other line verbatim; it refuses input the checker would floor
(generic owner, thin plan/evidence, research without an adoption
decision, waiver/waiting rows without their exact plan formats).
`waiting-human` is its own status — a named human owes a decision;
not an open defect, not a closure, not a waiver — and `list` reports
it separately from `open`.

Usage:
  findings.py [PROJECT|FINDINGS.md] add --finding TEXT --source TEXT
      --owner NAME --plan TEXT --evidence PATH
      [--kind gap|defect|research|optimization|risk]
      [--severity floor|high|medium|low] [--status open|waiting-human|...]
      [--human NAME --decision TEXT]        (status waiting-human)
      [--by HUMAN --reason TEXT --revisit TRIGGER]  (waived-human)
      [--date YYYY-MM-DD]
  findings.py [PROJECT] close F-001 --status fixed|improved|optimized
      --evidence PATH [--plan TEXT] [--date ...]
      (waived-human: --by/--reason/--revisit instead of --plan)
  findings.py [PROJECT] wait F-001 --human NAME --decision TEXT
      [--evidence PATH] [--date ...]
  findings.py [PROJECT] list [--status STATUS]
  findings.py --fixtures        self-test in a temp project
Target defaults to ./FINDINGS.md. Exit 2 on refused input.
"""
import argparse, re, subprocess, sys, tempfile
from datetime import date
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
KINDS = {"gap", "defect", "research", "optimization", "risk"}
SEVERITIES = {"floor", "high", "medium", "low"}
STATUSES = {"open", "fixed", "improved", "optimized", "waived-human",
            "waiting-human"}
CLOSED = {"fixed", "improved", "optimized"}
GENERIC = {"", "-", "tbd", "todo", "unassigned", "none", "team", "us",
           "someone", "anyone", "?", "human"}
COLUMNS = ["id", "finding", "source", "kind", "severity", "owner",
           "status", "plan", "evidence", "date"]
HEADER = ("| ID | Finding | Source | Kind | Severity | Owner | Status |"
          " Plan / adoption decision | Evidence | Date |")
SEP = "|" + "---|" * len(COLUMNS)
RESEARCH = re.compile(r"\b(research|sweep|survey|bake-?off|benchmark|"
                      r"landscape)\b", re.I)
DECISION = re.compile(r"\b(adopt|adopted|reject|rejected|defer-human|"
                      r"implemented|fold|folded|waived by)\b|action\s*:|"
                      r"waiting-human\s*:", re.I)
PLACEHOLDER = re.compile(r"\[PLACEHOLDER|\bTODO\b|\bTBD\b|\{\{", re.I)


def die(msg):
    print(f"findings: {msg}", file=sys.stderr)
    raise SystemExit(2)


def cell(text):
    return re.sub(r"\s+", " ", str(text or "")).replace("|", "/").strip()


def resolve(target):
    p = Path(target).expanduser() if target else Path.cwd()
    return p if p.suffix == ".md" else p / "FINDINGS.md"


def parse(lines):
    """(header_map, [(line_idx, row_dict)]) mirroring findings_check."""
    header, rows = None, []
    for i, line in enumerate(lines):
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip().strip("`")
                 for c in line.strip().strip("|").split("|")]
        low = [c.lower() for c in cells]
        if "id" in low and "status" in low:
            header = {}
            for j, name in enumerate(low):
                for col in COLUMNS:
                    if name.startswith(col) or (col == "plan" and
                            ("adoption" in name or "decision" in name)):
                        header[col] = j
            continue
        if header is None or set("".join(cells)) <= set("-: "):
            continue
        if max(header.values()) >= len(cells):
            continue
        rows.append((i, {c: cells[header[c]] if c in header else ""
                         for c in COLUMNS}, cells))
    return header, rows


def render(header, cells_by_col, width):
    cells = [""] * width
    for col, val in cells_by_col.items():
        cells[header[col]] = cell(val)
    return "| " + " | ".join(cells) + " |"


def load(path, create=False):
    if not path.exists():
        if not create:
            die(f"{path} missing — add creates it, or stamp "
                "templates/FINDINGS.md")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"# Findings register — {path.parent.name}\n\n"
                        "Closure rule: every finding driven to fixed / "
                        "improved / optimized with evidence, or "
                        "waived-human by a named human; waiting-human "
                        "listed separately. Gate: "
                        "tools/findings_check.py.\n\n"
                        f"{HEADER}\n{SEP}\n", encoding="utf-8")
    lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
    header, rows = parse(lines)
    if header is None or len(header) < len(COLUMNS):
        die(f"{path} has no complete register table header "
            f"({' | '.join(COLUMNS)}) — refusing to guess; use "
            "templates/FINDINGS.md")
    return lines, header, rows


def save(path, lines):
    path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def validate(r):
    if len(r["finding"]) < 8:
        die("finding text missing/too thin (>=8 chars, observed not vibes)")
    if len(r["source"]) < 4:
        die("source missing — where was this observed?")
    if r["kind"] not in KINDS:
        die(f"kind must be {'|'.join(sorted(KINDS))}")
    if r["severity"] not in SEVERITIES:
        die(f"severity must be {'|'.join(sorted(SEVERITIES))}")
    if r["status"] not in STATUSES:
        die(f"status must be {'|'.join(sorted(STATUSES))}")
    if r["owner"].lower() in GENERIC:
        die("owner must name the human/role driving closure "
            "(no team/TBD/unassigned)")
    if len(r["plan"]) < 12:
        die("plan/adoption decision missing or too thin (>=12 chars)")
    if len(r["evidence"]) < 4 or r["evidence"] == "-":
        die("evidence missing — link/path/commit/checker output")
    for col in COLUMNS:
        if PLACEHOLDER.search(r[col]):
            die(f"{col} is a placeholder — fill it or it is not recorded")
    try:
        date.fromisoformat(r["date"])
    except ValueError:
        die(f"date {r['date']!r} is not YYYY-MM-DD")
    if r["status"] in CLOSED and len(r["evidence"]) < 8:
        die(f"{r['status']} needs evidence (>=8 chars) proving closure")
    if r["status"] in ("improved", "optimized") and \
            not re.search(r"\d", r["evidence"]):
        die(f"{r['status']} needs a measured number in evidence "
            "(before→after), not an adjective")
    if (r["kind"] == "research" or RESEARCH.search(r["source"])) and \
            r["status"] != "waived-human" and not DECISION.search(r["plan"]):
        die("research finding needs an adoption/action decision in "
            "--plan (adopt:/reject:/defer-human:/action: …); "
            "research-only is not closure")


def plan_for(a, status, when):
    """Exact plan-cell formats findings_check floors without."""
    if status == "waiting-human":
        if not a.human or a.human.lower() in GENERIC or \
                len(a.decision or "") < 8:
            die("waiting-human needs --human NAME --decision TEXT "
                "(the decision the named human owes)")
        return f"waiting-human: {cell(a.human)} — decision needed: " \
               f"{cell(a.decision)}"
    if status == "waived-human":
        if not a.by or a.by.lower() in GENERIC or \
                len(a.reason or "") < 12 or len(a.revisit or "") < 4:
            die("waived-human needs --by HUMAN --reason TEXT(>=12) "
                "--revisit TRIGGER; agents never waive their own "
                "findings")
        return (f"Waived by {cell(a.by)} {when}: {cell(a.reason)}; "
                f"revisit {cell(a.revisit)}")
    return cell(a.plan)


def cmd_add(path, a):
    when = a.date or date.today().isoformat()
    lines, header, rows = load(path, create=True)
    status = a.status
    r = {"finding": cell(a.finding), "source": cell(a.source),
         "kind": a.kind, "severity": a.severity, "owner": cell(a.owner),
         "status": status, "plan": plan_for(a, status, when),
         "evidence": cell(a.evidence), "date": when}
    # A lone placeholder row (fresh template) is replaced, keeping F-001;
    # a none-attestation is removed — it stops being true on first add.
    real = [(i, row, c) for i, row, c in rows
            if not PLACEHOLDER.search(" ".join(row.values()))]
    nums = [int(m.group(1)) for _, row, _ in real
            for m in [re.fullmatch(r"F-(\d+)", row["id"])] if m]
    r["id"] = f"F-{max(nums, default=0) + 1:03d}"
    validate(r)
    width = max(header.values()) + 1
    new = render(header, r, width)
    drop = {i for i, _, _ in rows} - {i for i, _, _ in real}
    lines = [l for i, l in enumerate(lines) if i not in drop
             and not re.match(r"\s*Findings:\s*none\b", l)]
    _, rows = parse(lines)
    at = rows[-1][0] + 1 if rows else len(lines)
    lines.insert(at, new)
    save(path, lines)
    print(f"findings: added {r['id']} [{status}/{r['severity']}] "
          f"{r['finding'][:70]} -> {path}")
    return 0


def cmd_update(path, a, waiting=False):
    when = a.date or date.today().isoformat()
    lines, header, rows = load(path)
    hit = [(i, row, c) for i, row, c in rows
           if row["id"].upper() == a.id.upper()]
    if not hit:
        die(f"{a.id} not in {path} "
            f"(have: {', '.join(r['id'] for _, r, _ in rows) or 'none'})")
    i, row, cells = hit[0]
    status = "waiting-human" if waiting else a.status
    if not waiting and status == "open":
        die("close needs --status fixed|improved|optimized|waived-human "
            "(use wait for waiting-human)")
    row = dict(row, status=status, date=when)
    if a.evidence:
        row["evidence"] = cell(a.evidence)
    if status in ("waiting-human", "waived-human") or a.plan:
        row["plan"] = plan_for(a, status, when)
    validate(row)
    lines[i] = render(header, row, len(cells))
    save(path, lines)
    print(f"findings: {row['id']} -> {status} ({when}) "
          f"evidence: {row['evidence'][:70]}")
    return 0


def cmd_list(path, a):
    _, _, rows = load(path)
    rows = [r for _, r, _ in rows
            if not PLACEHOLDER.search(" ".join(r.values()))]
    if a.status:
        rows = [r for r in rows if r["status"] == a.status]
    counts = {s: sum(1 for r in rows if r["status"] == s)
              for s in sorted(STATUSES)}
    blocking = sum(1 for r in rows if r["status"] == "open"
                   and r["severity"] in ("floor", "high"))
    for r in rows:
        if r["status"] != "waiting-human":
            print(f"{r['id']} [{r['status']}/{r['severity']}] "
                  f"{r['owner']}: {r['finding'][:76]}")
    waiting = [r for r in rows if r["status"] == "waiting-human"]
    if waiting:  # separate: not open defects, not closures
        print(f"waiting-human ({len(waiting)}, blocks READY until the "
              "named human decides):")
        for r in waiting:
            print(f"  {r['id']} [{r['severity']}] since {r['date']}: "
                  f"{r['plan'][:90]}")
    print("findings: " + ", ".join(f"{k} {v}" for k, v in counts.items())
          + f"; open floor/high {blocking} (blocks READY)")
    return 0


def fixtures():
    ok = True
    def check(name, cond):
        nonlocal ok
        print(f"  {'ok' if cond else 'FAIL'}: {name}")
        ok &= bool(cond)
    with tempfile.TemporaryDirectory() as td:
        proj = Path(td) / "proj"
        proj.mkdir()
        ns = lambda **kw: argparse.Namespace(**{
            "date": None, "human": None, "decision": None, "by": None,
            "reason": None, "revisit": None, "plan": None,
            "evidence": None, **kw})
        cmd_add(proj / "FINDINGS.md", ns(
            finding="Arabic copy unreviewed on hero", source="rtl audit",
            kind="gap", severity="high", owner="hady",
            plan="adopt: native review pass, proof in checks/rtl.txt",
            evidence="audit/INVENTORY.md", status="open"))
        cmd_add(proj / "FINDINGS.md", ns(
            finding="Palette direction undecided", source="options gate",
            kind="risk", severity="floor", owner="sidra",
            evidence="OPTIONS.md sheet", status="waiting-human",
            human="hady", decision="pick palette number 1 or 2"))
        cmd_wait = ns(id="F-001", human="hady",
                      decision="approve Arabic reviewer budget")
        cmd_update(proj / "FINDINGS.md", cmd_wait, waiting=True)
        cmd_update(proj / "FINDINGS.md", ns(
            id="F-001", status="fixed",
            evidence="checks/rtl.txt reviewer sign-off 2026-12-20"))
        text = (proj / "FINDINGS.md").read_text()
        _, rows = parse(text.splitlines())
        by_id = {r["id"]: r for _, r, _ in rows}
        check("sequential ids F-001/F-002",
              set(by_id) == {"F-001", "F-002"})
        check("close recorded fixed + evidence",
              by_id["F-001"]["status"] == "fixed")
        check("waiting-human separate status + exact plan format",
              by_id["F-002"]["status"] == "waiting-human" and
              by_id["F-002"]["plan"].startswith(
                  "waiting-human: hady — decision needed:"))
        check("table width preserved",
              all(len(c) == len(COLUMNS) for _, _, c in rows))
        gate = TOOLS / "findings_check.py"
        if gate.exists():
            r = subprocess.run([sys.executable, str(gate), "--summary",
                                str(proj)], capture_output=True, text=True)
            print(" ", r.stdout.strip())
            check("findings_check passes written register",
                  r.returncode == 0)
        try:
            cmd_add(proj / "FINDINGS.md", ns(
                finding="research thing observed", source="research sweep",
                kind="research", severity="low", owner="sidra",
                plan="look into it later somehow",
                evidence="notes.md", status="open"))
            check("research without decision refused", False)
        except SystemExit as e:
            check("research without decision refused", e.code == 2)
    print("findings fixtures:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--fixtures" in argv:
        return fixtures()
    target = None
    if argv and argv[0] not in ("add", "close", "wait", "list",
                                "-h", "--help"):
        target, argv = argv[0], argv[1:]
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--date", help="YYYY-MM-DD (default today)")
    common.add_argument("--human", help="waiting-human: who owes it")
    common.add_argument("--decision", help="waiting-human: decision owed")
    common.add_argument("--by", help="waived-human: waiving human")
    common.add_argument("--reason", help="waived-human: reason")
    common.add_argument("--revisit", help="waived-human: revisit trigger")
    p = sub.add_parser("add", parents=[common])
    p.add_argument("--finding", required=True)
    p.add_argument("--source", required=True)
    p.add_argument("--owner", required=True)
    p.add_argument("--plan")
    p.add_argument("--evidence", required=True)
    p.add_argument("--kind", default="gap", choices=sorted(KINDS))
    p.add_argument("--severity", default="medium",
                   choices=sorted(SEVERITIES))
    p.add_argument("--status", default="open", choices=sorted(STATUSES))
    p = sub.add_parser("close", parents=[common])
    p.add_argument("id")
    p.add_argument("--status", default="fixed",
                   choices=sorted(CLOSED | {"waived-human"}))
    p.add_argument("--evidence")
    p.add_argument("--plan", help="what was actually done")
    p = sub.add_parser("wait", parents=[common])
    p.add_argument("id")
    p.add_argument("--evidence")
    p.add_argument("--plan", help=argparse.SUPPRESS)
    p = sub.add_parser("list")
    p.add_argument("--status", choices=sorted(STATUSES))
    a = ap.parse_args(argv)
    path = resolve(target)
    if a.cmd == "add":
        if a.status not in ("waiting-human", "waived-human") and not a.plan:
            die("add needs --plan (next action + how closure is proven)")
        return cmd_add(path, a)
    if a.cmd == "close":
        return cmd_update(path, a)
    if a.cmd == "wait":
        a.status = "waiting-human"
        return cmd_update(path, a, waiting=True)
    return cmd_list(path, a)


if __name__ == "__main__":
    sys.exit(main())
