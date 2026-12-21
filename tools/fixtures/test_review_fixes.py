#!/usr/bin/env python3
"""Regression tests: review items 1,2,4,5,6,7,14,15,18.

Run: python3 tools/fixtures/test_review_fixes.py
Covers agent_doctor workspace/stamp roots, proof_sheet PNG+HTML,
stage_check copy approval + brief-hash, copy_check COPY.md,
detector project verdict + proof/superseded profile, brief_reset,
findings waiting-human. Temp dirs only; fixtures read-only.
Exit 0 all pass, 1 failures (each printed).
"""
import base64
import json
import subprocess
import sys
import tempfile
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent.parent
TOOLS = KIT / "tools"
FIX = TOOLS / "fixtures"
FAILURES = []


def check(name, cond, detail=""):
    print(f"{'ok  ' if cond else 'FAIL'} {name}"
          + (f" — {detail}" if detail and not cond else ""))
    if not cond:
        FAILURES.append(name)


def run(*argv, cwd=KIT):
    p = subprocess.run([sys.executable, *map(str, argv)],
                       capture_output=True, text=True, cwd=cwd)
    return p.returncode, p.stdout + p.stderr


def png_bytes():
    try:
        from PIL import Image
        import io
        buf = io.BytesIO()
        Image.new("RGB", (120, 80), (30, 90, 160)).save(buf, "PNG")
        return buf.getvalue()
    except ImportError:
        return base64.b64decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8"
            "Xw8AAwMCAO+ip1sAAAAASUVORK5CYII=")


def waived_stages(**overrides):
    stages = ["intake", "inventory", "strategy", "tone-copy",
              "identity", "design", "tokens", "imagery", "motion",
              "stack", "routing", "launch"]
    rows = []
    for st in stages:
        status, ev = overrides.get(
            st, ("waived", "fixture, not a real build"))
        rows.append(f"| {st} | {status} | {ev} |")
    return ("# Stages — fixture\n| Stage | Status | Evidence |\n"
            "|---|---|---|\n" + "\n".join(rows) + "\n")


def test_doctor(tmp):
    sys.path.insert(0, str(TOOLS))
    import agent_doctor
    root = tmp / "kit"
    (root / "tools").mkdir(parents=True)
    check("1 workspace == root passes",
          agent_doctor.workspace_ok(root, root))
    check("1 workspace descendant floors (hard gate)",
          not agent_doctor.workspace_ok(root, root / "projects" / "x"))
    check("1 session roots == root passes",
          agent_doctor.session_roots_ok(root, str(root)))
    check("1 session roots stale sibling floors",
          not agent_doctor.session_roots_ok(root, str(tmp / "v4")))
    check("1 session roots unproven floors",
          not agent_doctor.session_roots_ok(root, None))
    check("1 fingerprint match",
          agent_doctor.fingerprint_match("abc123", "abc123")
          and not agent_doctor.fingerprint_match("abc123", "zzz"))
    check("1 workspace sibling fails",
          not agent_doctor.workspace_ok(root, tmp / "other"))
    check("1 workspace parent fails",
          not agent_doctor.workspace_ok(root, tmp))
    (root / ".kit-session.json").write_text(
        json.dumps({"root": str(tmp / "elsewhere")}))
    floors = agent_doctor.stamp_wrapper_floors(root)
    check("1 stamp root mismatch floors",
          any("kit-session" in f for f in floors), str(floors))
    (root / ".kit-session.json").write_text(
        json.dumps({"root": str(root)}))
    check("1 stamp root match passes",
          agent_doctor.stamp_wrapper_floors(root) == [])


def test_proof_sheet(tmp):
    d = tmp / "option-proof"
    d.mkdir()
    (d / "1-hero.png").write_bytes(png_bytes())
    (d / "2-hero.png").write_bytes(png_bytes())
    rc, out = run(TOOLS / "proof_sheet.py",
                  "--label", f"1={d}/1-hero.png",
                  "--label", f"2={d}/2-hero.png",
                  "--out", tmp / "sheet.png",
                  "--html", tmp / "sheet.html",
                  "--title", "Fixture options")
    check("2 proof_sheet exit 0", rc == 0, out)
    check("2 checklist printed", "presentation checklist" in out
          and "recommendation only" in out)
    html = (tmp / "sheet.html").read_text()
    check("2 HTML embeds base64 + numbered options",
          "data:image/png;base64," in html
          and "Option 1" in html and "Option 2" in html)
    try:
        import PIL  # noqa: F401
        check("2 PNG sheet written (Pillow)",
              (tmp / "sheet.png").read_bytes()[:8]
              == b"\x89PNG\r\n\x1a\n")
    except ImportError:
        check("2 PNG skipped, HTML fallback written",
              (tmp / "sheet.html").exists())
    rc, out = run(TOOLS / "proof_sheet.py", "--dir", d,
                  "--out", tmp / "dir-sheet.png", "--no-pillow")
    check("2 --dir + HTML fallback",
          rc == 0 and (tmp / "dir-sheet.html").exists()
          and "Option 1" in out, out)
    rc, _ = run(TOOLS / "proof_sheet.py",
                "--label", f"1={d}/1-hero.png",
                "--label", f"1={d}/2-hero.png",
                "--out", tmp / "dup.png")
    check("2 duplicate label refused", rc == 2)
    rc, _ = run(TOOLS / "proof_sheet.py",
                "--label", "1=/nonexistent.png",
                "--out", tmp / "x.png")
    check("2 missing image refused", rc == 2)


def test_stage_copy_and_brief(tmp):
    rc, out = run(TOOLS / "stage_check.py",
                  FIX / "stage/copy-unapproved")
    check("4 tone-copy done + design, no verdict floors",
          rc == 1 and "copy-approved" in out, out)
    proj = tmp / "approved"
    proj.mkdir()
    (proj / "COPY.md").write_text(
        "# Copy\nHero: Real words.\ncopy-approved: hady 2026-12-20\n")
    (proj / "DESIGN.md").write_text("# Design\n")
    (proj / "STAGES.md").write_text(waived_stages(
        **{"tone-copy": ("done", "COPY.md approved")}))
    rc, out = run(TOOLS / "stage_check.py", proj)
    check("4 recorded copy-approved passes", rc == 0, out)
    (proj / "COPY.md").write_text(
        "# Copy\nHero: Real words.\n"
        "copy-deferred-human: hady deferred until brand pick\n")
    rc, out = run(TOOLS / "stage_check.py", proj)
    check("4 copy-deferred-human passes", rc == 0, out)
    (proj / "COPY.md").write_text(
        "# Copy\ncopy-approved: [PLACEHOLDER human] YYYY-MM-DD\n"
        "copy-deferred-human: [PLACEHOLDER reason]\n")
    rc, out = run(TOOLS / "stage_check.py", proj)
    check("4 template placeholders do not pass", rc == 1, out)

    rc, out = run(TOOLS / "stage_check.py", FIX / "stage/brief-stale")
    check("7 stale brief hash on done row floors",
          rc == 1 and "stale" in out, out)
    proj2 = tmp / "briefed"
    proj2.mkdir()
    (proj2 / "BRIEF.md").write_text("# Brief v1\nAudience: studios.\n")
    (proj2 / "INTAKE.md").write_text("# Intake\nPath: marketing site.\n")
    rc, out = run(TOOLS / "stage_check.py", "--brief-hash", proj2)
    h = out.split("brief-hash:")[1].split()[0] if rc == 0 else ""
    check("7 --brief-hash prints hash8", rc == 0 and len(h) == 8, out)
    (proj2 / "STAGES.md").write_text(
        f"# Stages\nbrief-hash: {h}\n" + waived_stages(
            intake=("done", f"INTAKE.md brief:{h} 2026-12-20")))
    rc, out = run(TOOLS / "stage_check.py", proj2)
    check("7 matching brief hash passes", rc == 0, out)
    (proj2 / "BRIEF.md").write_text("# Brief v2\nAudience changed.\n")
    rc, out = run(TOOLS / "stage_check.py", proj2)
    check("7 brief edit stales header + done rows",
          rc == 1 and "brief-hash stale" in out, out)


def test_copy_md():
    rc, out = run(TOOLS / "copy_check.py", FIX / "copy/bad/COPY.md")
    check("5 COPY.md placeholder/brand/banned/dup floors",
          rc == 1 and "placeholder writing" in out
          and "brand placeholder" in out
          and "duplicate heading" in out, out)
    rc, out = run(TOOLS / "copy_check.py", FIX / "copy/good")
    check("5 good COPY.md passes (fact placeholder allowed)",
          rc == 0, out)
    rc, out = run(TOOLS / "detector.py", FIX / "copy/bad",
                  "--only", "copy", "--summary")
    check("5 detector copy includes COPY.md",
          rc == 1 and "copy" in out, out)


def test_project_verdict(tmp):
    rc, out = run(TOOLS / "detector.py", FIX / "detector/project-blocked",
                  "--only", "copy", "--json")
    report = json.loads(out)
    kinds = {b["kind"] for b in report["blockers"]}
    check("6 project verdict NOT READY separate from checker",
          report["project_verdict"] == "NOT READY"
          and report["checker_verdict"] == "PASS"
          and kinds == {"open-finding", "waiting-human",
                        "options-unpicked"}
          and len(report["waiting_human"]) == 1
          and rc == 1, out[:400])
    rc, out = run(TOOLS / "detector.py", FIX / "detector/project-blocked",
                  "--only", "copy", "--summary")
    check("6 terminal separate verdict lines",
          "checker verdict:" in out and "project verdict: NOT READY"
          in out and "waiting-human, listed separately" in out, out)
    proj = tmp / "ready"
    proj.mkdir()
    (proj / "FINDINGS.md").write_text(
        "# Findings\n| ID | Finding | Source | Kind | Severity | "
        "Owner | Status | Plan / adoption decision | Evidence | "
        "Date |\n|---|---|---|---|---|---|---|---|---|---|\n"
        "| F-001 | Contrast too low on links | audit | defect | "
        "high | executor | fixed | action: darkened token | "
        "detector 0 floor | 2026-12-20 |\n")
    (proj / "OPTIONS.md").write_text(
        "# Options\nstatus: picked\npick: design 2\n")
    rc, out = run(TOOLS / "detector.py", proj, "--only", "copy",
                  "--json")
    report = json.loads(out)
    check("6 closed findings + picked options = READY, exit 0",
          report["project_verdict"] == "READY"
          and report["blockers"] == [] and rc == 0, out[:400])


def test_proof_superseded():
    rc, out = run(TOOLS / "detector.py",
                  FIX / "detector/proof-superseded",
                  "--only",
                  "frontend-lint,rtl,copy,nav,stack-lint,engineering",
                  "--json")
    report = json.loads(out)
    bad = [f for c in report["checkers"] for f in c["findings"]
           if f["path"] and ("option-proof" in f["path"]
                             or "consultation-boards" in f["path"]
                             or "superseded" in f["path"])]
    check("14/15 proof + superseded exempt from product checks",
          not bad, json.dumps(bad)[:400])
    copy_checker = [c for c in report["checkers"]
                    if c["checker"] == "copy"][0]
    check("14 copy still checks product COPY.md + index",
          copy_checker["status"] == "pass", json.dumps(copy_checker))


def test_brief_reset(tmp):
    proj = tmp / "reset"
    proj.mkdir()
    (proj / "COPY.md").write_text("# Old copy\n")
    (proj / "FINDINGS.md").write_text("# Findings\n")
    rc, out = run(TOOLS / "brief_reset.py", proj, "COPY.md",
                  "--date", "2026-12-20", "--reason", "brief v2",
                  "--dry-run")
    check("15 dry-run moves nothing",
          rc == 0 and (proj / "COPY.md").exists()
          and not (proj / "superseded").exists(), out)
    rc, out = run(TOOLS / "brief_reset.py", proj, "COPY.md",
                  "--date", "2026-12-20", "--reason", "brief v2")
    moved = proj / "superseded/2026-12-20/COPY.md"
    manifest = proj / "superseded/2026-12-20/MANIFEST.md"
    check("15 move + manifest, never deletes",
          rc == 0 and moved.read_text() == "# Old copy\n"
          and not (proj / "COPY.md").exists()
          and "brief v2" in manifest.read_text(), out)
    (proj / "COPY.md").write_text("# Newer old copy\n")
    rc, _ = run(TOOLS / "brief_reset.py", proj, "COPY.md",
                "--date", "2026-12-20")
    check("15 collision suffix, no overwrite",
          rc == 0 and moved.read_text() == "# Old copy\n"
          and (proj / "superseded/2026-12-20/COPY-2.md").exists())
    rc, _ = run(TOOLS / "brief_reset.py", proj, "FINDINGS.md")
    check("15 FINDINGS.md refused", rc == 2
          and (proj / "FINDINGS.md").exists())
    rc, _ = run(TOOLS / "brief_reset.py", proj, "../outside.md")
    check("15 outside-project path refused", rc == 2)


def test_waiting_human(tmp):
    rc, out = run(TOOLS / "findings_check.py",
                  FIX / "findings/waiting", "--summary")
    check("18 waiting-human passes, counted separately",
          rc == 0 and "waiting-human 1" in out
          and "not open defects" in out, out)
    proj = tmp / "waiting-bad"
    proj.mkdir()
    (proj / "FINDINGS.md").write_text(
        "# Findings\n| ID | Finding | Source | Kind | Severity | "
        "Owner | Status | Plan / adoption decision | Evidence | "
        "Date |\n|---|---|---|---|---|---|---|---|---|---|\n"
        "| F-001 | Decision outstanding somewhere | audit | gap | "
        "high | executor | waiting-human | plan: wait and see what "
        "happens | audit notes | 2026-12-20 |\n")
    rc, out = run(TOOLS / "findings_check.py", proj)
    check("18 waiting-human without named human/decision floors",
          rc == 1 and "waiting-human needs plan" in out, out)


def main():
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        test_doctor(tmp / "doctor")
        (tmp / "doctor").mkdir(exist_ok=True)
        test_proof_sheet(tmp)
        test_stage_copy_and_brief(tmp)
        test_copy_md()
        test_project_verdict(tmp)
        test_proof_superseded()
        test_brief_reset(tmp)
        test_waiting_human(tmp)
    print(f"review-fixes fixtures: "
          f"{'FAIL ' + str(FAILURES) if FAILURES else 'PASS'}")
    return 1 if FAILURES else 0


if __name__ == "__main__":
    sys.exit(main())
