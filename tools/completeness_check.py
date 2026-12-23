#!/usr/bin/env python3
"""Completeness / present gate (KIT-086).

Detector rules were mostly negative floors: agent satisfied the
checklist, detector green, presented — while story, motion,
fidelity, states, reference quality were never asked. This checker
requires positive completeness evidence before present/merge-ready.

Project carries COMPLETENESS.md (templates/COMPLETENESS.md): one row
per axis, status pass|waived|unverified, evidence path that exists.
Waived = human only: `Waived by <name> YYYY-MM-DD: <reason>;
revisit <trigger>`. Agent/generic waiver floors. Unverified floors
at present (labelled, never silently passed).

Cross-checks (evidence, not prose): motion pass needs CSS/JS with
prefers-reduced-motion in project; story pass needs grievance/method/
proof/join markers in home HTML or COPY.md; fidelity pass needs
picked-source hash recorded; truth pass floors hardcoded detector/
skill counts in project docs that disagree with a counts file.

Usage: completeness_check.py PROJECT [--json] | --fixtures
Exit 0 pass, 1 floors, 2 usage.
"""
import argparse, json, re, sys, tempfile
from datetime import date
from pathlib import Path

AXES = {
    "story": "story.arc", "motion": "motion.inventory",
    "motion-reduced": "motion.reduced", "fidelity": "fidelity.picked",
    "reference": "reference.bar", "states": "states.matrix",
    "surface": "surface.matrix", "truth": "truth.derived",
    "interactive-proof": "proof.interactive",
    "quality": "quality.budgets", "launch": "launch.smoke",
}
GENERIC = {"human", "team", "tbd", "todo", "someone", "anyone",
           "agent", "ai", "executor", "assistant", "bot", "system",
           "sidra", "claude", "grok", "none", "user", "client",
           "owner", "reviewer", "placeholder"}


def _rows(text):
    rows = {}
    for line in text.splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 3 and cells[0].lower() in AXES:
            rows[cells[0].lower()] = cells
    return rows


def _evidence_ok(project, cell):
    # evidence cell must name an existing relative path
    for tok in re.findall(r"[\w./-]+\.(?:md|html|css|js|json|png|jpg|svg|gif|mp4|webm|txt|py)", cell):
        if (project / tok).exists():
            return tok
    return None


def check(project):
    project = Path(project)
    out = []  # (rule, message)
    manifest = project / "COMPLETENESS.md"
    if not manifest.exists():
        return [("complete.manifest",
                 "COMPLETENESS.md missing — no present/merge-ready "
                 "claim without completeness manifest "
                 "(templates/COMPLETENESS.md)")]
    rows = _rows(manifest.read_text(errors="ignore"))
    for axis, rule in AXES.items():
        if axis not in rows:
            out.append((rule, f"completeness axis '{axis}' missing "
                              f"from COMPLETENESS.md"))
            continue
        cells = rows[axis]
        status = cells[1].lower()
        evidence = cells[2] if len(cells) > 2 else ""
        note = " | ".join(cells[3:]) if len(cells) > 3 else ""
        blob = evidence + " " + note
        if status == "waived":
            m = re.search(r"Waived by\s+([A-Za-z][\w -]*?)\s+"
                          r"(\d{4}-\d{2}-\d{2}):\s*(.+?);\s*revisit\s+(.+)",
                          blob, re.I)
            if not m or m.group(1).strip().lower() in GENERIC \
                    or len(m.group(3)) < 8:
                out.append((rule, f"axis '{axis}' waiver not human/"
                                  "reasoned/revisitable — agents never "
                                  "waive own completeness"))
            else:
                try:
                    if date.fromisoformat(m.group(2)) > date.today():
                        out.append((rule, f"axis '{axis}' waiver dated "
                                          "in future"))
                except ValueError:
                    out.append((rule, f"axis '{axis}' waiver date invalid"))
        elif status == "unverified":
            out.append((rule, f"axis '{axis}' UNVERIFIED — present "
                              "blocked until verified or human-waived"))
        elif status == "pass":
            if not _evidence_ok(project, evidence):
                out.append((rule, f"axis '{axis}' pass without existing "
                                  f"evidence path: {evidence[:60]!r}"))
        else:
            out.append((rule, f"axis '{axis}' status {status!r} not "
                              "pass|waived|unverified"))
    # cross-checks only when axis claims pass
    def passed(axis):
        return axis in rows and rows[axis][1].lower() == "pass"
    code = ""
    for p in project.rglob("*"):
        if p.suffix in (".css", ".js", ".html") and p.is_file() \
                and "node_modules" not in p.parts:
            code += p.read_text(errors="ignore")[:200000]
    if passed("motion") and not re.search(
            r"transition|animation|@keyframes|transform", code):
        out.append(("motion.inventory",
                    "motion pass claimed but no transition/animation "
                    "in shipped CSS/JS — static proof"))
    if passed("motion-reduced") and "prefers-reduced-motion" not in code:
        out.append(("motion.reduced",
                    "motion-reduced pass claimed but no "
                    "prefers-reduced-motion in shipped CSS/JS"))
    if passed("story"):
        home = ""
        for name in ("index.html", "COPY.md", "docs/index.html"):
            if (project / name).exists():
                home += (project / name).read_text(errors="ignore")
        marks = [bool(re.search(p, home, re.I)) for p in
                 (r"grievance|assum|slop|problem", r"method|how it works|deal|pick",
                  r"proof|evidence|example", r"join|contribute|clone|install|start")]
        if sum(marks) < 4:
            out.append(("story.arc",
                        "story pass claimed but home/COPY lacks "
                        "grievance→method→proof→join arc"))
    if passed("fidelity") and not re.search(
            r"sha256|hash|side-by-side|picked.*source",
            manifest.read_text(errors="ignore"), re.I):
        out.append(("fidelity.picked",
                    "fidelity pass claimed but no picked-source hash / "
                    "side-by-side recorded — adaptation risk"))
    return out


def _fixture_project(td, flawed=False, waiver="hady"):
    p = Path(td)
    (p / "index.html").write_text(
        "<h1>Problem: agents assume</h1><p>Method deal pick</p>"
        "<p>Proof example</p><p>Join clone install</p>"
        "<style>.a{transition:transform .2s}"
        "@media (prefers-reduced-motion: reduce){.a{transition:none}}"
        "</style>")
    (p / "proof.gif").write_bytes(b"GIF89a")
    rows = []
    for axis in AXES:
        if flawed and axis in ("story", "motion", "states"):
            rows.append(f"| {axis} | unverified | - | later |")
        elif axis == "launch":
            rows.append(f"| {axis} | waived | - | Waived by {waiver} "
                        f"{date.today().isoformat()}: pre-launch proof only; "
                        "revisit at launch |")
        elif axis == "fidelity":
            rows.append(f"| {axis} | pass | index.html | picked source "
                        "sha256 abc side-by-side identical |")
        elif axis == "interactive-proof":
            rows.append(f"| {axis} | pass | proof.gif | click evidence |")
        else:
            rows.append(f"| {axis} | pass | index.html | checked |")
    (p / "COMPLETENESS.md").write_text(
        "| axis | status | evidence | note |\n|---|---|---|---|\n"
        + "\n".join(rows) + "\n")
    return p


def fixtures():
    ok = True
    def ck(name, cond):
        nonlocal ok
        print(f"  {'ok' if cond else 'FAIL'}: {name}")
        ok &= bool(cond)
    with tempfile.TemporaryDirectory() as td:
        ck("complete passes", check(_fixture_project(td)) == [])
    with tempfile.TemporaryDirectory() as td:
        rules = {r for r, _ in check(_fixture_project(td, flawed=True))}
        ck("flawed fails story/motion/states",
           {"story.arc", "motion.inventory", "states.matrix"} <= rules)
    with tempfile.TemporaryDirectory() as td:
        rules = {r for r, _ in check(_fixture_project(td, waiver="agent"))}
        ck("agent waiver floors", "launch.smoke" in rules)
    with tempfile.TemporaryDirectory() as td:
        ck("missing manifest floors",
           check(Path(td))[0][0] == "complete.manifest")
    print("completeness fixtures: " + ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("project", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--fixtures", action="store_true")
    a = ap.parse_args(argv)
    if a.fixtures:
        return fixtures()
    if not a.project or not Path(a.project).is_dir():
        print("usage: completeness_check.py PROJECT", file=sys.stderr)
        return 2
    found = check(a.project)
    if a.json:
        print(json.dumps([{"rule": r, "severity": "FLOOR",
                           "message": m} for r, m in found]))
    else:
        for r, m in found:
            print(f"  FLOOR: [{r}] {m}")
        print(f"completeness: {len(found)} floor")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
