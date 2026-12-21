#!/usr/bin/env python3
"""Findings closure gate: no gap left unclosed, no research-only report.

Parses a FINDINGS.md register (templates/FINDINGS.md; kit root and every
project carry one). Rule (hady, 2026-12-20): every finding/gap/research
result is recorded and driven to fixed / improved / optimized, or waived
by a named human with reason + date + revisit trigger. Research must end
in an adoption/action decision (adopt / reject / defer-human / action),
never a report that changes nothing.

Floor when:
- register missing, headerless, empty without a dated none-attestation,
  duplicate id, unknown kind/severity/status, bad date, placeholder cell
  (findings.missing / findings.unowned);
- any row lacks a real owner, a plan/decision, a source, or evidence —
  open findings without owner+plan especially (findings.unowned);
- a research finding (kind=research, or source says research/sweep/
  survey/bake-off/benchmark) has no adoption/action decision in its
  plan cell and is not validly waived (findings.research-undecided);
- waived-human without `Waived by <human> <date>: <reason>; revisit
  <trigger>` in the plan cell (findings.waived-unjustified);
- fixed/improved/optimized without evidence + date, or improved/
  optimized without a measured number in the evidence
  (findings.unproven-closure).
Open with owner+plan passes this gate (tracked, not hidden) but blocks a
READY verdict at floor/high severity — see --summary counts.
`waiting-human` is separate from `open`: not an open defect and not a
closure — a named human owes a decision. Plan cell must read
`waiting-human: <human> — decision needed: <what>` and the Date column
is the date the wait began. It passes this gate when well-formed, is
counted separately in --summary, and the detector's project verdict
lists it as a NOT READY blocker until the human decides.
Usage: findings_check.py [TARGET ...] [--json|--summary|--fixtures]
Target: FINDINGS.md, a dir holding one, or a site dir (parent searched).
No target = kit root register. Exit 1 on Floor.
"""
import json, re, sys, tempfile
from datetime import date
from pathlib import Path
KIT = Path(__file__).resolve().parent.parent
KINDS = {"gap", "defect", "research", "optimization", "risk"}
SEVERITIES = {"floor", "high", "medium", "low"}
STATUSES = {"open", "fixed", "improved", "optimized", "waived-human",
            "waiting-human"}
CLOSED = {"fixed", "improved", "optimized"}
GENERIC_OWNER = {"", "-", "tbd", "todo", "unassigned", "none", "team",
                 "us", "someone", "anyone", "?"}
# Humans who can waive / be waited on: never the agent itself.
GENERIC_HUMAN = GENERIC_OWNER | {
    "agent", "ai", "executor", "assistant", "bot", "system",
    "sidra", "claude", "grok", "reviewer", "owner", "user",
    "client", "human"}
RESEARCH_SOURCE = re.compile(
    r"\b(research|sweep|survey|bake-?off|benchmark|landscape)\b", re.I)
DECISION = re.compile(
    r"\b(adopt|adopted|reject|rejected|defer-human|implemented|fold|"
    r"folded|waived by)\b|action\s*:|waiting-human\s*:", re.I)
WAITING = re.compile(
    r"waiting-human\s*:\s*(\S+)\s*[—:\-]\s*decision needed\s*:\s*(.{8,})",
    re.I)
WAIVER = re.compile(
    r"waived by\s+(\S+)\s+(\d{4}-\d{2}-\d{2})\s*:\s*(.{12,}?);"
    r"\s*revisit\b(.{4,})", re.I)
PLACEHOLDER = re.compile(r"\[PLACEHOLDER|\bTODO\b|\bTBD\b|\{\{", re.I)
COLUMNS = ["id", "finding", "source", "kind", "severity", "owner",
           "status", "plan", "evidence", "date"]

def resolve(target):
    p = Path(target).expanduser()
    if p.is_file() or p.suffix == ".md":
        return p
    for cand in (p / "FINDINGS.md", p.parent / "FINDINGS.md"):
        if cand.exists():
            return cand
    return p / "FINDINGS.md"

def _strip(text):
    def blank(m):
        return "".join("\n" if c == "\n" else " " for c in m.group(0))
    text = re.sub(r"```.*?```|~~~.*?~~~", blank, text, flags=re.S)
    return re.sub(r"<!--.*?-->", blank, text, flags=re.S)


def parse(text):
    """(rows, attested_none, header, malformed).

    Rows are dicts keyed by COLUMNS, mapped from the header.
    A table row after the header whose cell count differs from
    the header (truncated / extra cells) is malformed, never
    silently skipped: a truncated open-high row must floor, not
    vanish from the register. Commented/fenced example rows and
    attestations do not count."""
    text = _strip(text)
    rows, header, malformed = [], None, []
    attested = False
    m = re.search(r"^Findings:\s*none\b(.*)$", text, re.I | re.M)
    if m:
        dm = re.search(r"(\d{4}-\d{2}-\d{2}).*\bby\s+(\S+)",
                       m.group(1), re.I)
        if dm and not re.search(r"\bnot\b|never|unaudited",
                                m.group(1), re.I):
            try:
                attested = date.fromisoformat(dm.group(1)) <= \
                    date.today() and \
                    dm.group(2).strip(".,;").lower() \
                    not in GENERIC_HUMAN
            except ValueError:
                attested = False
    for lineno, line in enumerate(text.splitlines(), 1):
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip().strip("`") for c in line.strip().strip("|").split("|")]
        low = [c.lower() for c in cells]
        if "id" in low and "status" in low:
            header = {}
            for i, name in enumerate(low):
                for col in COLUMNS:
                    if name.startswith(col) or (col == "plan" and
                            ("adoption" in name or "decision" in name)):
                        header.setdefault(col, i)
            header["_width"] = len(cells)
            continue
        if header is None or set("".join(cells)) <= set("-: "):
            continue
        if len(cells) != header["_width"]:
            malformed.append((lineno, line.strip()[:100]))
            continue
        rows.append({col: cells[header[col]] if col in header else ""
                     for col in COLUMNS})
    return rows, attested, header, malformed

def check(target):
    f = resolve(target)
    if not f.exists():
        return [("FLOOR", "findings.missing",
                 f"FINDINGS.md missing (looked in {target} and parent) — "
                 "stamp templates/FINDINGS.md; every gap/finding/research "
                 "result gets a row with owner + plan", str(f))], []
    text = f.read_text(errors="ignore")
    rows, attested, header, malformed = parse(text)
    out = []
    def floor(rule, msg):
        out.append(("FLOOR", rule, msg, str(f)))
    for lineno, line in malformed:
        floor("findings.unowned",
              f"line {lineno}: truncated/malformed register row "
              f"(cell count != header): {line!r} — a row that "
              "does not parse is a finding that vanished")
    if attested and not rows and not malformed:
        return out, rows
    if header is None or len([k for k in header if not k.startswith("_")]) < len(COLUMNS):
        floor("findings.unowned",
              "FINDINGS.md has no complete register table header "
              f"({' | '.join(COLUMNS)}) — use templates/FINDINGS.md")
        return out, rows
    if not rows and not attested:
        floor("findings.unowned",
              "register is empty with no attestation — record findings, or "
              "'Findings: none — audited YYYY-MM-DD by <owner>'")
    seen = set()
    for r in rows:
        rid = r["id"] or "(no id)"
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9]*-\d+", r["id"]):
            floor("findings.unowned", f"{rid}: id must look like F-001")
        if r["id"] in seen:
            floor("findings.unowned", f"{rid}: duplicate id")
        seen.add(r["id"])
        for col in COLUMNS:
            if PLACEHOLDER.search(r[col]):
                floor("findings.unowned",
                      f"{rid}: {col} is a placeholder — fill it or the "
                      "finding is not recorded")
        if len(r["finding"]) < 8:
            floor("findings.unowned", f"{rid}: finding text missing/too thin")
        if len(r["source"]) < 4:
            floor("findings.unowned",
                  f"{rid}: source missing — where was this observed?")
        if r["kind"].lower() not in KINDS:
            floor("findings.unowned",
                  f"{rid}: kind {r['kind']!r} not in {'/'.join(sorted(KINDS))}")
        if r["severity"].lower() not in SEVERITIES:
            floor("findings.unowned",
                  f"{rid}: severity {r['severity']!r} not in "
                  f"{'/'.join(sorted(SEVERITIES))}")
        status = r["status"].lower()
        if status not in STATUSES:
            floor("findings.unowned",
                  f"{rid}: status {r['status']!r} not in "
                  f"{'/'.join(sorted(STATUSES))}")
        if r["owner"].lower() in GENERIC_OWNER:
            floor("findings.unowned",
                  f"{rid}: no owner — name the human/role who drives this "
                  "to closure")
        if len(r["plan"]) < 12:
            floor("findings.unowned",
                  f"{rid}: plan/adoption decision missing or too thin — "
                  "next action, or the decision taken")
        if len(r["evidence"]) < 4 or r["evidence"] == "-":
            floor("findings.unowned",
                  f"{rid}: evidence missing — link/path/commit/checker "
                  "output, not a description")
        try:
            if date.fromisoformat(r["date"]) > date.today():
                floor("findings.unowned",
                      f"{rid}: date {r['date']!r} is in the future "
                      "(date of last status change cannot be)")
        except ValueError:
            floor("findings.unowned",
                  f"{rid}: date {r['date']!r} is not YYYY-MM-DD (date of "
                  "last status change)")
        if status == "waived-human":
            m = WAIVER.search(r["plan"])
            # Negation before "waived" only: a reason like
            # "not needed anymore" after the date is a reason.
            negated = bool(re.search(
                r"\b(not|never|no longer|not yet|isn'?t|wasn'?t)\b"
                r"[^.;]{0,24}\bwaived\b", r["plan"], re.I))
            waiver_date_ok = False
            if m:
                try:
                    waiver_date_ok = date.fromisoformat(
                        m.group(2)) <= date.today()
                except ValueError:
                    waiver_date_ok = False
            if negated or not m or \
                    m.group(1).strip(".,;").lower() in GENERIC_HUMAN \
                    or not waiver_date_ok:
                floor("findings.waived-unjustified",
                      f"{rid}: waived-human needs plan 'Waived by <human> "
                      "YYYY-MM-DD: <reason>; revisit <trigger>' with a "
                      "real, non-future date and a named human — "
                      "agents cannot waive their own findings, and "
                      "'not waived' is not a waiver")
            elif m.group(2) != r["date"]:
                floor("findings.waived-unjustified",
                      f"{rid}: waiver date {m.group(2)} != register date "
                      f"{r['date']}")
        if status == "waiting-human":
            m = WAITING.search(r["plan"])
            if not m or m.group(1).strip(".,;").lower() \
                    in GENERIC_HUMAN:
                floor("findings.unowned",
                      f"{rid}: waiting-human needs plan 'waiting-human: "
                      "<human> — decision needed: <what>' naming the "
                      "human who owes the decision (Date column = date "
                      "the wait began); it is not an open defect and "
                      "not a closure")
        if status in CLOSED:
            if len(r["evidence"]) < 8:
                floor("findings.unproven-closure",
                      f"{rid}: {status} without evidence — link the fix/"
                      "checker/commit that proves closure")
            if status in ("improved", "optimized") and \
                    not re.search(r"\d", r["evidence"]):
                floor("findings.unproven-closure",
                      f"{rid}: {status} needs a measured number in "
                      "evidence (before→after), not an adjective")
        is_research = r["kind"].lower() == "research" or \
            RESEARCH_SOURCE.search(r["source"])
        if is_research and status != "waived-human" and \
                not DECISION.search(r["plan"]):
            floor("findings.research-undecided",
                  f"{rid}: research finding with no adoption/action "
                  "decision — plan must say adopt:/reject:/defer-human/"
                  "action: …; research-only is not closure")
    return out, rows

def summary(rows, findings):
    counts = {s: sum(1 for r in rows if r["status"].lower() == s)
              for s in sorted(STATUSES)}
    blocking = sum(1 for r in rows if r["status"].lower() == "open"
                   and r["severity"].lower() in ("floor", "high"))
    waiting = counts.get("waiting-human", 0)
    return (f"findings_check: {len(rows)} rows "
            f"({', '.join(f'{k} {v}' for k, v in counts.items())}; "
            f"open floor/high {blocking} — blocks READY; "
            f"waiting-human {waiting} — not open defects, blocks READY "
            f"until the named human decides) "
            f"— {len(findings)} floor")

def fixtures():
    base = KIT / "tools/fixtures/findings"
    ok = True
    good, grows = check(base / "pass")
    print(f"findings fixtures pass: {len(good)} floor, {len(grows)} rows")
    for _, rule, msg, _ in good:
        print(f"  FLOOR {rule}: {msg}")
    ok &= not good
    bad, _ = check(base / "fail")
    missing, _ = check(base / "nope")
    got = {rule for _, rule, _, _ in bad + missing}
    want = {"findings.missing", "findings.unowned",
            "findings.research-undecided", "findings.waived-unjustified",
            "findings.unproven-closure"}
    print(f"findings fixtures fail: floor rules {sorted(got)}")
    for _, rule, msg, _ in bad + missing:
        print(f"  FLOOR {rule}: {msg}")
    if not want <= got:
        print(f"  MISSING expected floor rules: {sorted(want - got)}")
        ok = False
    # Truncated rows / waiver negation+date / attestation abuse.
    hdr = ("| ID | Finding | Source | Kind | Severity | Owner | "
           "Status | Plan / adoption decision | Evidence | Date |\n"
           "|---|---|---|---|---|---|---|---|---|---|\n")
    def row(plan, status="waived-human", date_="2026-12-20",
            owner="hady"):
        return (f"| F-001 | A real finding here | audit | gap | "
                f"high | {owner} | {status} | {plan} | notes | "
                f"{date_} |\n")
    cases = [
        ("truncated row floors", hdr + "| F-001 | open | high |\n",
         True),
        ("extra-cell row floors",
         hdr + row("action: done properly now", "fixed")[:-2]
         + " | extra |\n", True),
        ("negated waiver floors",
         hdr + row("not waived by hady 2026-12-20: still open "
                   "really; revisit later"), True),
        ("agent waiver floors",
         hdr + row("Waived by agent 2026-12-20: cannot do it "
                   "here; revisit later"), True),
        ("future waiver floors",
         hdr + row("Waived by hady 2999-01-01: later, much "
                   "later; revisit then", date_="2999-01-01"), True),
        ("impossible waiver date floors",
         hdr + row("Waived by hady 2026-99-99: broken date "
                   "here; revisit later", date_="2026-99-99"), True),
        ("waiver reason starting 'not needed' passes",
         hdr + row("Waived by hady 2026-12-20: not needed for "
                   "this path; revisit at launch"), False),
        ("real waiver passes",
         hdr + row("Waived by hady 2026-12-20: needs his Mac "
                   "to prove; revisit at host run"), False),
        ("future attestation floors",
         "Findings: none — audited 2999-01-01 by hady\n", True),
        ("agent attestation floors",
         "Findings: none — audited 2026-12-20 by agent\n", True),
        ("commented attestation floors",
         "<!-- Findings: none — audited 2026-12-20 by hady -->\n",
         True),
        ("real attestation passes",
         "Findings: none — audited 2026-12-20 by hady\n", False),
    ]
    with tempfile.TemporaryDirectory() as td:
        for i, (name, body, want_floor) in enumerate(cases):
            d = Path(td) / str(i)
            d.mkdir()
            (d / "FINDINGS.md").write_text("# Findings\n" + body)
            found, _ = check(d)
            good = bool(found) == want_floor
            print(f"  {'ok' if good else 'FAIL'} {name}")
            ok &= good
    print("findings fixtures:", "PASS" if ok else "FAIL")
    return 0 if ok else 1

def main():
    if "--help" in sys.argv or "-h" in sys.argv:
        print(__doc__); return 0
    if "--fixtures" in sys.argv:
        return fixtures()
    args = [a for a in sys.argv[1:] if a not in ("--json", "--summary")]
    targets = args or [str(KIT)]
    findings, rows = [], []
    for t in targets:
        fnd, rws = check(t)
        findings += fnd; rows += rws
    if "--json" in sys.argv:
        print(json.dumps([{"severity": s, "rule": r, "message": m,
                           "file": f} for s, r, m, f in findings]))
    elif "--summary" in sys.argv:
        print(summary(rows, findings))
    else:
        for s, r, m, f in findings:
            print(f"{s} [{r}] {f}: {m}")
        print(summary(rows, findings))
    return 1 if findings else 0

if __name__ == "__main__":
    sys.exit(main())
