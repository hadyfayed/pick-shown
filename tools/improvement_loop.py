#!/usr/bin/env python3
"""Continuous-improvement loop: backlog scoring, ranking, cycle reports.

Backlog is a markdown table (IMPROVEMENT-BACKLOG.md) seeded from
FINDINGS.md open rows. Score = impact * evidence / cost (each 1-5).
Research items must end adopt:/reject:/defer-human:/action: — a
research-only row floors --check, same closure rule as FINDINGS.

Cycle types: daily-fix, weekly-audit, pr-review, ci-fix, release.
A cycle report cannot close without proof: tests/CI result plus
host proof or explicit UNVERIFIED. Red CI is root-caused in the
same cycle; never merge red, never mask a broken user path to
green CI (the exec-bit lesson: bash install.sh in CI hid a
non-executable install.sh for every clone).

Usage:
  improvement_loop.py seed [--findings FINDINGS.md] [--out FILE]
  improvement_loop.py add --id ID --item TEXT --source SRC
      --impact N --evidence N --cost N --owner NAME --next ACTION
      [--kind gap|research|pr-review|ci-fix|audit] [--backlog FILE]
  improvement_loop.py rank [--backlog FILE] [--top N]
  improvement_loop.py next [--backlog FILE] [--cycle TYPE]
  improvement_loop.py stale [--backlog FILE] [--days 45]
  improvement_loop.py report --cycle TYPE --theme TEXT
      [--backlog FILE] [--out FILE]
  improvement_loop.py check [TARGET] [--json]
  improvement_loop.py --fixtures
"""
import argparse, datetime, json, re, sys
from pathlib import Path

CYCLES = {"daily-fix", "weekly-audit", "pr-review", "ci-fix", "release"}
STATUSES = {"open", "in-cycle", "waiting-human", "done", "killed"}
DECISIONS = ("adopt:", "reject:", "defer-human:", "action:")
SEV_IMPACT = {"floor": 5, "high": 4, "medium": 3, "low": 2}
HEADER = ("| ID | Item | Source | Kind | Impact | Evidence | Cost | "
          "Score | Owner | Status | Next action | Updated |")
SEP = "|" + "---|" * 12

def score(impact, evidence, cost):
    return round(impact * evidence / max(cost, 1), 2)

def parse_backlog(text):
    rows = []
    for line in text.splitlines():
        if not line.startswith("|") or "---" in line or "| ID |" in line:
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) != 12:
            continue
        try:
            impact, evidence, cost = int(cells[4]), int(cells[5]), int(cells[6])
        except ValueError:
            continue
        rows.append(dict(id=cells[0], item=cells[1], source=cells[2],
                         kind=cells[3], impact=impact, evidence=evidence,
                         cost=cost, score=score(impact, evidence, cost),
                         owner=cells[8], status=cells[9], next=cells[10],
                         updated=cells[11]))
    return rows

def render(rows):
    out = ["# Improvement backlog", "",
           "Score = impact x evidence / cost (1-5 each). Seeded from",
           "FINDINGS.md open rows; edit scores as evidence changes.",
           "Loop: references/continuous-improvement.md.", "",
           HEADER, SEP]
    for r in sorted(rows, key=lambda r: -r["score"]):
        item = r["item"].replace("|", "/")[:140]
        nxt = r["next"].replace("|", "/")[:140]
        out.append(f"| {r['id']} | {item} | {r['source']} | {r['kind']} | "
                   f"{r['impact']} | {r['evidence']} | {r['cost']} | "
                   f"{r['score']} | {r['owner']} | {r['status']} | {nxt} | "
                   f"{r['updated']} |")
    return "\n".join(out) + "\n"

def seed(findings_text, today):
    rows = []
    for line in findings_text.splitlines():
        if not line.startswith("| KIT-"):
            continue
        c = [x.strip() for x in line.strip().strip("|").split("|")]
        if len(c) < 10 or c[6] not in ("open", "waiting-human"):
            continue
        impact = SEV_IMPACT.get(c[4], 3)
        evidence = 4 if len(c[8]) > 20 else 2
        plan = c[7]
        cost = 5 if plan.startswith(("defer-human", "waiting-human")) else \
            3 if c[3] == "research" else 2
        nxt = plan if plan.startswith(DECISIONS) else "action: " + plan
        rows.append(dict(id=c[0], item=c[1], source="FINDINGS.md",
                         kind=c[3], impact=impact, evidence=evidence,
                         cost=cost, score=score(impact, evidence, cost),
                         owner=c[5], status=c[6], next=nxt, updated=today))
    return rows

def check_rows(rows, today=None, stale_days=45):
    today = today or datetime.date.today()
    errs = []
    for r in rows:
        for field in ("item", "source", "owner", "status", "next"):
            if not r[field] or r[field].lower() in ("tbd", "todo", "-"):
                errs.append(("improvement.unowned",
                             f"{r['id']}: missing {field}"))
        if r["status"] not in STATUSES:
            errs.append(("improvement.unowned",
                         f"{r['id']}: bad status {r['status']!r}"))
        if not (1 <= r["impact"] <= 5 and 1 <= r["evidence"] <= 5
                and 1 <= r["cost"] <= 5):
            errs.append(("improvement.unowned",
                         f"{r['id']}: scores must be 1-5"))
        if r["kind"] == "research" and r["status"] not in ("done", "killed") \
                and not r["next"].startswith(DECISIONS):
            errs.append(("improvement.research-undecided",
                         f"{r['id']}: research must end adopt:/reject:/"
                         "defer-human:/action:, never research-only"))
        if r["status"] in ("open", "in-cycle"):
            try:
                age = (today - datetime.date.fromisoformat(r["updated"])).days
                if age > stale_days:
                    errs.append(("improvement.stale",
                                 f"{r['id']}: open {age}d > {stale_days}d "
                                 "without update — re-score, do, or kill"))
            except ValueError:
                errs.append(("improvement.unowned",
                             f"{r['id']}: bad Updated date {r['updated']!r}"))
    return errs

def check_cycle_report(text):
    errs = []
    low = text.lower()
    if "status: closed" in low or "status: done" in low:
        for needle, label in (("tests:", "tests result"),
                              ("ci:", "CI result"),
                              ("host:", "host proof or UNVERIFIED")):
            if needle not in low:
                errs.append(("improvement.unproven-cycle",
                             f"closed cycle missing {label} ({needle})"))
        if "ci: red" in low or "ci: failing" in low:
            errs.append(("improvement.unproven-cycle",
                         "cycle closed with red CI — root-cause same "
                         "cycle, never merge red, never mask"))
    return errs

def parse_findings(text):
    out={}
    for line in text.splitlines():
        if line.startswith("| KIT-"):
            c=[x.strip() for x in line.strip().strip("|").split("|")]
            if len(c)>=10: out[c[0]]=c[6]
    return out

def drift_errors(rows, findings):
    errs=[]
    for r in rows:
        st=findings.get(r["id"])
        if st in ("fixed","waived-human") and r["status"] in ("open","in-cycle","waiting-human"):
            errs.append(("improvement.drift", f"{r['id']}: FINDINGS {st} but backlog {r['status']} — reconcile"))
        if st in ("open","waiting-human") and r["status"]=="done":
            errs.append(("improvement.drift", f"{r['id']}: backlog done but FINDINGS {st} — reconcile"))
    have={r["id"] for r in rows}
    for kid,st in findings.items():
        if st in ("open","waiting-human") and kid not in have:
            errs.append(("improvement.drift", f"{kid}: open in FINDINGS, missing from backlog — reconcile"))
    return errs

def reconcile(rows, findings_text, today):
    findings=parse_findings(findings_text); closed=added=0
    for r in rows:
        if findings.get(r["id"]) in ("fixed","waived-human") and r["status"]!="done":
            r["status"]="done"; r["updated"]=today; closed+=1
    have={r["id"] for r in rows}
    for r in seed(findings_text, today):
        if r["id"] not in have:
            rows.append(r); added+=1
    return rows, closed, added

def check_target(target):
    target = Path(target)
    errs = []
    backlog = target / "IMPROVEMENT-BACKLOG.md"
    if backlog.exists():
        rows = parse_backlog(backlog.read_text())
        if not rows:
            errs.append(("improvement.unowned", "backlog empty"))
        errs += check_rows(rows)
        findings = target / "FINDINGS.md"
        if findings.exists():
            errs += drift_errors(rows, parse_findings(findings.read_text()))
    for report in sorted(target.glob("IMPROVEMENT-CYCLE*.md")):
        errs += check_cycle_report(report.read_text())
    return errs

def fixtures():
    today = datetime.date(2026, 12, 23)
    cases = []
    rows = seed("| KIT-001 | a | s | gap | high | executor | open | "
                "action: fix | evidence here long enough | 2026-12-20 |\n"
                "| KIT-002 | b | s | research | low | executor | open | "
                "look into it | x | 2026-12-20 |\n"
                "| KIT-003 | c | s | gap | high | executor | fixed | "
                "action: done | ev | 2026-12-20 |", "2026-12-23")
    cases.append(("seed open only", len(rows) == 2))
    cases.append(("score formula", score(4, 4, 2) == 8.0))
    undecided = [dict(id="X-2", item="i", source="audit", kind="research",
                      impact=3, evidence=2, cost=3, score=2.0,
                      owner="sidra", status="open",
                      next="look into it", updated="2026-12-23")]
    cases.append(("research undecided floors",
                  any(r == "improvement.research-undecided"
                      for r, _ in check_rows(undecided, today))))
    good = [dict(id="X-1", item="i", source="audit", kind="ci-fix",
                 impact=5, evidence=5, cost=1, score=25.0, owner="sidra",
                 status="open", next="action: fix exec bits",
                 updated="2026-12-23")]
    cases.append(("clean row passes", check_rows(good, today) == []))
    stale = [dict(good[0], updated="2026-01-01")]
    cases.append(("stale floors", any(r == "improvement.stale"
                                      for r, _ in check_rows(stale, today))))
    unowned = [dict(good[0], owner="")]
    cases.append(("unowned floors", bool(check_rows(unowned, today))))
    cases.append(("closed cycle needs proof",
                  bool(check_cycle_report("Status: closed\n"))))
    cases.append(("closed cycle with proof passes",
                  check_cycle_report("Status: closed\nTests: 9/9\n"
                                     "CI: green\nHost: UNVERIFIED\n") == []))
    cases.append(("red CI cannot close",
                  bool(check_cycle_report("Status: closed\nTests: 9/9\n"
                                          "CI: red\nHost: UNVERIFIED\n"))))
    drift = drift_errors([dict(good[0], id="KIT-001")], {"KIT-001": "fixed"})
    cases.append(("drift floors", any(r == "improvement.drift" for r, _ in drift)))
    rec, closed, added = reconcile([dict(good[0], id="KIT-001")],
        "| KIT-001 | a | s | gap | high | executor | fixed | action: x | ev long enough here | 2026-12-20 |\n"
        "| KIT-009 | b | s | gap | high | executor | open | action: y | ev long enough here | 2026-12-20 |",
        "2026-12-24")
    cases.append(("reconcile closes+adds", closed == 1 and added == 1))
    rt = parse_backlog(render(good))
    cases.append(("render roundtrip", rt and rt[0]["id"] == "X-1"))
    for name, ok in cases:
        print(("PASS " if ok else "FAIL ") + name)
    print(f"{sum(ok for _, ok in cases)}/{len(cases)}")
    return 0 if all(ok for _, ok in cases) else 1

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--fixtures", action="store_true")
    sub = ap.add_subparsers(dest="cmd")
    for name in ("seed", "add", "rank", "next", "stale", "report", "check", "reconcile"):
        p = sub.add_parser(name)
        p.add_argument("--backlog", default="IMPROVEMENT-BACKLOG.md")
        p.add_argument("--findings", default="FINDINGS.md")
        p.add_argument("--out")
        p.add_argument("--top", type=int, default=5)
        p.add_argument("--days", type=int, default=45)
        p.add_argument("--cycle", default="daily-fix")
        p.add_argument("--theme", default="")
        p.add_argument("--json", action="store_true")
        p.add_argument("target", nargs="?", default=".")
        for f in ("id", "item", "source", "owner", "next", "kind"):
            p.add_argument(f"--{f}", default="")
        for f in ("impact", "evidence", "cost"):
            p.add_argument(f"--{f}", type=int, default=3)
    a = ap.parse_args(argv)
    if a.fixtures:
        return fixtures()
    if not a.cmd:
        ap.print_help(); return 2
    today = datetime.date.today().isoformat()
    if a.cmd == "seed":
        rows = seed(Path(a.findings).read_text(), today)
        out = a.out or a.backlog
        Path(out).write_text(render(rows))
        print(f"seeded {len(rows)} open items -> {out}")
        return 0
    if a.cmd == "check":
        errs = check_target(a.target)
        if a.json:
            print(json.dumps([{"rule": r, "severity": "FLOOR",
                               "message": m} for r, m in errs]))
        else:
            for r, m in errs:
                print(f"FLOOR {r}: {m}")
            print("PASS" if not errs else f"{len(errs)} floor")
        return 1 if errs else 0
    rows = parse_backlog(Path(a.backlog).read_text())
    if a.cmd == "reconcile":
        rows, closed, added = reconcile(rows, Path(a.findings).read_text(), today)
        Path(a.backlog).write_text(render(rows))
        print(f"reconciled closed={closed} added={added} total={len(rows)}")
        return 0
    if a.cmd == "add":
        if a.kind and a.kind not in ("gap", "research", "pr-review",
                                     "ci-fix", "audit", "defect", "risk"):
            print("bad --kind"); return 2
        rows.append(dict(id=a.id, item=a.item, source=a.source,
                         kind=a.kind or "gap", impact=a.impact,
                         evidence=a.evidence, cost=a.cost,
                         score=score(a.impact, a.evidence, a.cost),
                         owner=a.owner, status="open", next=a.next,
                         updated=today))
        Path(a.backlog).write_text(render(rows))
        print(f"added {a.id} score {rows[-1]['score']}")
        return 0
    ranked = sorted([r for r in rows if r["status"] in ("open", "in-cycle")],
                    key=lambda r: -r["score"])
    if a.cmd in ("rank", "next"):
        if a.cycle not in CYCLES:
            print(f"cycle must be one of {sorted(CYCLES)}"); return 2
        for r in ranked[:a.top]:
            print(f"{r['score']:>5} {r['id']} [{r['kind']}] {r['item'][:90]}"
                  f" -> {r['next'][:70]}")
        return 0
    if a.cmd == "stale":
        errs = [e for e in check_rows(rows, stale_days=a.days)
                if e[0] == "improvement.stale"]
        for _, m in errs:
            print(m)
        print(f"{len(errs)} stale")
        return 1 if errs else 0
    if a.cmd == "report":
        if a.cycle not in CYCLES:
            print(f"cycle must be one of {sorted(CYCLES)}"); return 2
        top = "\n".join(f"- {r['id']} ({r['score']}) {r['item'][:100]}"
                        for r in ranked[:5])
        text = (f"# Improvement cycle — {a.cycle}\n\n"
                f"Theme: {a.theme or '(pick one theme)'}\n"
                f"Date: {today}\nStatus: open\n\n"
                f"## Queue (top 5 by score)\n{top}\n\n"
                "## Proof (required to close)\n"
                "Tests: \nCI: \nHost: UNVERIFIED\n\n"
                "## Learn\nCorrection -> detector rule / fixture: \n")
        out = a.out or f"IMPROVEMENT-CYCLE-{today}.md"
        Path(out).write_text(text)
        print(out)
        return 0
    return 2

if __name__ == "__main__":
    sys.exit(main())
