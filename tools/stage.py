#!/usr/bin/env python3
"""Stage register writer: set/show rows in a project's STAGES.md.

Companion to stage_check.py (the gate) and templates/STAGES.md (the
contract: every stage artefact present, or waived/deferred-human +
reason; missing + unwaived = Floor). `set` updates one row in place,
preserving every other line, and stamps the brief identity exactly as
stage_check expects: `brief-hash: <hash8>` header plus
`brief:<hash8> YYYY-MM-DD` in a `done` row's evidence, hash from
`stage_check.py --brief-hash` when available (sha256(BRIEF.md), else
sha256(INTAKE.md), first 8 hex; same logic inlined as fallback).

Usage:
  stage.py PROJECT set STAGE STATUS EVIDENCE...
      STATUS: done | waived | deferred-human | in-progress | blocked
      (done/waived/deferred-human require real evidence/reason)
  stage.py PROJECT show [STAGE]
  stage.py --fixtures           self-test in a temp project
Creates STAGES.md from templates/STAGES.md when missing.
Exit 2 on refused input.
"""
import argparse, hashlib, re, subprocess, sys, tempfile
from datetime import date
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
KIT = TOOLS.parent
STATUSES = {"done", "waived", "deferred-human", "in-progress", "blocked"}
STAGES = ["intake", "inventory", "strategy", "tone-copy", "identity",
          "design", "tokens", "imagery", "motion", "stack", "routing",
          "launch", "recreate-loop"]
ROW = re.compile(r"^\|\s*([a-z][a-z0-9-]*)\s*\|([^|]*)\|([^|]*)\|\s*$")


def die(msg):
    print(f"stage: {msg}", file=sys.stderr)
    raise SystemExit(2)


def brief_hash(project):
    """(hash8, brief_name) via stage_check --brief-hash, else inline."""
    gate = TOOLS / "stage_check.py"
    if gate.exists():
        r = subprocess.run([sys.executable, str(gate), "--brief-hash",
                            str(project)], capture_output=True, text=True)
        m = re.search(r"brief-hash:\s*([0-9a-f]{8})\b", r.stdout)
        if m:
            name = "BRIEF.md" if (project / "BRIEF.md").is_file() \
                else "INTAKE.md"
            return m.group(1), name
    for name in ("BRIEF.md", "INTAKE.md"):
        f = project / name
        if f.is_file():
            return hashlib.sha256(f.read_bytes()).hexdigest()[:8], name
    return None, None


def load(project, create=False):
    f = project / "STAGES.md"
    if not f.exists():
        if not create:
            die(f"{f} missing — `set` stamps it from "
                "templates/STAGES.md")
        project.mkdir(parents=True, exist_ok=True)
        tpl = KIT / "templates" / "STAGES.md"
        if tpl.exists():
            text = tpl.read_text(encoding="utf-8", errors="ignore")
            text = text.replace("{{PROJECT}}", project.name)
        else:
            text = (f"# Stages — {project.name}\n\nbrief-hash: "
                    "{{BRIEF_HASH}}\n\n| Stage | Status | Evidence / "
                    "reason |\n|---|---|---|\n" + "".join(
                        f"| {s} |  |  |\n" for s in STAGES))
        f.write_text(text, encoding="utf-8")
    return f, f.read_text(encoding="utf-8", errors="ignore").splitlines()


def rows(lines):
    return {m.group(1): (i, m.group(2).strip().strip("`").lower(),
                         m.group(3).strip())
            for i, line in enumerate(lines) for m in [ROW.match(line)]
            if m and m.group(1) != "stage"}


def stamp_header(lines, hash8):
    """Replace/insert the `brief-hash:` header line; return lines."""
    for i, line in enumerate(lines):
        if re.match(r"\s*brief-hash:", line):
            lines[i] = f"brief-hash: {hash8}"
            return lines
    at = next((i + 1 for i, l in enumerate(lines)
               if l.startswith("# ")), 0)
    lines.insert(at, f"\nbrief-hash: {hash8}" if at else
                 f"brief-hash: {hash8}")
    return lines


def cmd_set(project, stage, status, evidence):
    stage, status = stage.lower(), status.lower()
    evidence = re.sub(r"\s+", " ", evidence).replace("|", "/").strip()
    if status not in STATUSES:
        die(f"status must be {'|'.join(sorted(STATUSES))}")
    if status in ("done", "waived", "deferred-human") and \
            (len(evidence) < 8 or evidence.upper().startswith(
                ("TODO", "TBD", "[PLACEHOLDER", "{{"))):
        die(f"{status} needs evidence/reason (>=8 chars, no placeholder) "
            "— the gate forces a decision, not busywork")
    f, lines = load(project, create=True)
    hash8, brief = brief_hash(project)
    if status == "done" and hash8:
        stamp = f"brief:{hash8} {date.today().isoformat()}"
        if not re.search(rf"brief:{hash8}\b", evidence):
            evidence = f"{evidence} [{stamp}]" if evidence else stamp
    if hash8:
        lines = stamp_header(lines, hash8)
    found = rows(lines)
    new = f"| {stage} | {status} | {evidence} |"
    if stage in found:
        lines[found[stage][0]] = new
    else:
        at = max((i for i, _, _ in found.values()), default=len(lines) - 1)
        lines.insert(at + 1, new)
    f.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    extra = f" brief:{hash8} ({brief})" if hash8 else \
        " (no BRIEF.md/INTAKE.md — hash gate unarmed)"
    print(f"stage: {stage} -> {status}{extra}")
    print(f"  evidence: {evidence[:100]}")
    return 0


def cmd_show(project, only=None):
    _, lines = load(project)
    found = rows(lines)
    hash8, brief = brief_hash(project)
    header = next((m.group(1) for l in lines
                   for m in [re.match(r"\s*brief-hash:\s*(\S+)", l)]
                   if m), None)
    stale = bool(hash8 and header and header != hash8)
    print(f"stages: {project} brief-hash header={header or '-'} "
          f"current={hash8 or '-'}"
          + (f" ({brief})" if brief else "")
          + (" STALE — re-evidence done rows" if stale else ""))
    for stage in STAGES + [s for s in found if s not in STAGES]:
        if only and stage != only.lower():
            continue
        _, status, evidence = found.get(stage, (None, "", ""))
        print(f"  {stage:14} {status or '(blank)':15} "
              f"{evidence[:72]}")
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
        (proj / "INTAKE.md").write_text("# Intake\nPath pick: web.\n")
        cmd_set(proj, "intake", "done", "INTAKE.md path pick recorded")
        cmd_set(proj, "motion", "waived",
                "static page, no motion by design decision")
        text = (proj / "STAGES.md").read_text()
        hash8, _ = brief_hash(proj)
        check("brief-hash header stamped",
              f"brief-hash: {hash8}" in text)
        check("done row carries brief:<hash> date",
              re.search(rf"\| intake \| done \|.*brief:{hash8} "
                        r"\d{4}-\d{2}-\d{2}", text) is not None)
        check("waived row + reason recorded",
              "| motion | waived | static page" in text)
        check("template rows preserved", "| launch |" in text)
        gate = TOOLS / "stage_check.py"
        if gate.exists():
            r = subprocess.run([sys.executable, str(gate), str(proj)],
                               capture_output=True, text=True)
            check("stage_check: no brief-hash/copy floor on stamped rows",
                  "brief-hash stale" not in r.stdout and
                  "done evidence is stale" not in r.stdout and
                  "copy has no recorded" not in r.stdout)
        try:
            cmd_set(proj, "design", "done", "TODO")
            check("placeholder evidence refused", False)
        except SystemExit as e:
            check("placeholder evidence refused", e.code == 2)
        cmd_show(proj, "intake")
    print("stage fixtures:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--fixtures" in argv:
        return fixtures()
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("set")
    p.add_argument("stage")
    p.add_argument("status", choices=sorted(STATUSES))
    p.add_argument("evidence", nargs="+")
    p = sub.add_parser("show")
    p.add_argument("stage", nargs="?")
    a = ap.parse_args(argv)
    project = Path(a.project).expanduser()
    if a.cmd == "set":
        return cmd_set(project, a.stage, a.status, " ".join(a.evidence))
    return cmd_show(project, a.stage)


if __name__ == "__main__":
    sys.exit(main())
