#!/usr/bin/env python3
"""Reset a project build: move build artefacts to superseded/, never delete.

Usage:
  project_reset.py PROJECT --reason "why" [--dry-run]
  project_reset.py --fixtures

Moves, when present, the build artefact trees/files:
  site/ design/ identity/ tokens/ proofs/ proof/ screenshots/
  option-proof/ consultation-boards/ DESIGN.md IDENTITY.md OPTIONS.md
plus the old STAGES.md/STATUS.md (so restamping destroys nothing),
into superseded/<date>-<reason-slug>/ preserving project-relative
paths, with MANIFEST.md (what moved, sha256 per file, reason). Own
move rather than tools/brief_reset.py subprocess: brief_reset only
accepts superseded/<date>/, this tool's contract is
superseded/<date>-<slug>/. Collisions get a -2/-3 folder suffix;
nothing is overwritten or deleted. FINDINGS.md, BRIEF.md, INTAKE.md,
INVENTORY.md, STRATEGY.md, TONE.md, COPY.md, PLACEHOLDERS.md are
continuous across a reset and are never moved.

Then restamps STAGES.md (templates/STAGES.md when present; brief-hash:
recomputed from BRIEF.md, else INTAKE.md; all stage rows blank —
old done rows must be re-evidenced) and STATUS.md (stage: reset,
reason, where the old build went). --dry-run prints the plan and
writes/moves nothing. Exit 0 done/planned, 2 usage/safety refusal.
"""
import argparse
import hashlib
import re
import shutil
import sys
import tempfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ARTEFACTS = ["site", "design", "identity", "tokens", "proofs", "proof",
             "screenshots", "option-proof", "consultation-boards",
             "DESIGN.md", "IDENTITY.md", "OPTIONS.md",
             "STAGES.md", "STATUS.md"]
KEEP = {"FINDINGS.md", "BRIEF.md", "INTAKE.md", "INVENTORY.md",
        "STRATEGY.md", "TONE.md", "COPY.md", "PLACEHOLDERS.md"}


def slugify(reason):
    slug = re.sub(r"[^a-z0-9]+", "-", reason.lower()).strip("-")
    return (slug[:48].strip("-") or "reset")


def brief_hash(project):
    for name in ("BRIEF.md", "INTAKE.md"):
        p = project / name
        if p.is_file():
            return hashlib.sha256(p.read_bytes()).hexdigest()[:8]
    return None


def plan(project, reason, today):
    """(dest_root, [(src, dst, rel)]) — no writes."""
    base = project / "superseded" / f"{today}-{slugify(reason)}"
    dest, n = base, 2
    while dest.exists() and any(dest.iterdir()):
        dest = base.with_name(f"{base.name}-{n}")
        n += 1
    moves = []
    for name in ARTEFACTS:
        src = project / name
        if name in KEEP or not src.exists():
            continue
        if src.is_symlink():
            raise ValueError(f"refusing symlink artefact: {name}")
        moves.append((src, dest / name, name))
    return dest, moves


def manifest(project, dest, moves, reason, today):
    lines = [f"# Superseded — project reset {today}", "",
             f"Reason: {reason}",
             "Moved, never deleted; detector skips superseded/. "
             "FINDINGS/BRIEF/INTAKE/INVENTORY/STRATEGY/TONE/COPY/"
             "PLACEHOLDERS stay continuous and were not moved.", "",
             "## Moved"]
    for src, dst, rel in moves:
        if src.is_dir():
            files = sorted(p for p in src.rglob("*") if p.is_file())
            lines.append(f"- `{rel}/` -> "
                         f"`{dst.relative_to(project)}/` "
                         f"({len(files)} file(s))")
            for p in files:
                digest = hashlib.sha256(p.read_bytes()).hexdigest()[:16]
                lines.append(f"  - `{p.relative_to(project)}` "
                             f"(sha256:{digest})")
        else:
            digest = hashlib.sha256(src.read_bytes()).hexdigest()[:16]
            lines.append(f"- `{rel}` -> `{dst.relative_to(project)}` "
                         f"(sha256:{digest})")
    lines += ["", "Next: re-evidence STAGES.md rows against the current "
              "brief; copy approval gate still applies before design."]
    return "\n".join(lines) + "\n"


def restamp(project, dest, reason, today):
    h8 = brief_hash(project)
    tmpl = ROOT / "templates" / "STAGES.md"
    if tmpl.exists():
        stages = tmpl.read_text(encoding="utf-8") \
            .replace("{{PROJECT}}", project.name) \
            .replace("{{DATE}}", today) \
            .replace("{{BRIEF_HASH}}", h8 or "{{BRIEF_HASH}}")
        # blank every stage row: old evidence is superseded
        stages = re.sub(r"(?m)^(\|\s*[a-z][a-z0-9-]*\s*\|)[^|]*\|[^|]*\|",
                        r"\1  |  |", stages)
    else:
        stages = (f"# Stages — {project.name}\n\n"
                  + (f"brief-hash: {h8}\n\n" if h8 else "")
                  + "| Stage | Status | Evidence / reason |\n"
                    "|---|---|---|\n| intake |  |  |\n"
                    "| inventory |  |  |\n| strategy |  |  |\n"
                    "| tone-copy |  |  |\n")
    stages = stages.rstrip() + (
        f"\n\nReset {today}: {reason}. Previous build + STAGES/STATUS "
        f"moved to `{dest.relative_to(project)}/` (MANIFEST.md there); "
        "nothing deleted. Stage rows blank until re-evidenced"
        + (f" against brief:{h8}." if h8 else ".") + "\n")
    (project / "STAGES.md").write_text(stages, encoding="utf-8")
    (project / "STATUS.md").write_text(
        f"# STATUS — {project.name}\n\n"
        f"Stage: reset ({today}). Reason: {reason}.\n"
        f"Previous build superseded to `{dest.relative_to(project)}/` "
        "with MANIFEST.md; nothing deleted. STAGES.md rows blank until "
        "re-evidenced"
        + (f" against brief:{h8}" if h8 else "")
        + ". Next: confirm brief/copy verdict, then rebuild from "
          "inventory/strategy/copy.\n", encoding="utf-8")


def reset(project, reason, dry_run=False, today=None):
    today = today or date.today().isoformat()
    project = Path(project)
    if not project.is_dir():
        print(f"project_reset: project dir not found: {project}",
              file=sys.stderr)
        return 2
    if not reason or not reason.strip():
        print("project_reset: --reason is required (recorded in "
              "manifest + STATUS)", file=sys.stderr)
        return 2
    project = project.resolve()
    try:
        dest, moves = plan(project, reason, today)
    except ValueError as e:
        print(f"project_reset: {e}", file=sys.stderr)
        return 2
    for _src, dst, rel in moves:
        print(f"{'would move' if dry_run else 'move'}: {rel} -> "
              f"{dst.relative_to(project)}")
    print(f"{'would restamp' if dry_run else 'restamp'}: "
          "STAGES.md, STATUS.md")
    if dry_run:
        print(f"project_reset: dry-run, {len(moves)} artefact(s), "
              "nothing moved or written")
        return 0
    text = manifest(project, dest, moves, reason, today)
    dest.mkdir(parents=True, exist_ok=True)
    for src, dst, _rel in moves:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src), str(dst))
    (dest / "MANIFEST.md").write_text(text, encoding="utf-8")
    restamp(project, dest, reason, today)
    print(f"project_reset: {len(moves)} artefact(s) -> "
          f"{dest.relative_to(project)}/ (manifest: "
          f"{(dest / 'MANIFEST.md').relative_to(project)}); "
          "STAGES/STATUS restamped; nothing deleted")
    return 0


def fixtures():
    checks = []
    def ok(cond, label):
        checks.append(bool(cond))
        print(("PASS " if cond else "FAIL ") + label)
    with tempfile.TemporaryDirectory() as td:
        proj = Path(td) / "acme"
        for d, fn, body in [
                ("site", "index.html", "<h1>Old</h1>"),
                ("design", "options.png", "PNG"),
                ("identity", "mark.svg", "<svg/>"),
                ("tokens", "tokens.json", "{}"),
                ("proofs", "proof.png", "PNG"),
                ("screenshots", "home.png", "PNG")]:
            (proj / d).mkdir(parents=True)
            (proj / d / fn).write_text(body)
        (proj / "BRIEF.md").write_text("name: Acme\n")
        (proj / "COPY.md").write_text("# Copy\n\nHuman verdict: "
                                      "awaiting-approval\n")
        (proj / "FINDINGS.md").write_text("# Findings\n\n- open row\n")
        (proj / "STAGES.md").write_text(
            "# Stages\n\n| Stage | Status | Evidence |\n|---|---|---|\n"
            "| design | done | old evidence |\n")
        (proj / "STATUS.md").write_text("# STATUS\n\nStage: design.\n")
        ok(reset(proj, "new direction", dry_run=True,
                 today="2026-12-20") == 0, "dry-run exits 0")
        ok((proj / "site/index.html").exists()
           and not (proj / "superseded").exists(),
           "dry-run moved/wrote nothing")
        ok(reset(proj, "", today="2026-12-20") == 2,
           "empty reason refused")
        ok(reset(proj, "New Direction!", today="2026-12-20") == 0,
           "reset exits 0")
        dest = proj / "superseded/2026-12-20-new-direction"
        ok((dest / "site/index.html").read_text() == "<h1>Old</h1>",
           "site moved with content intact")
        ok(all((dest / d).exists() for d in
               ("design", "identity", "tokens", "proofs", "screenshots")),
           "design/identity/tokens/proofs/screenshots moved")
        ok(not (proj / "site").exists() and not (proj / "design").exists(),
           "artefacts gone from project root (moved, not copied)")
        man = (dest / "MANIFEST.md").read_text()
        ok("new direction" in man.lower() and "sha256:" in man
           and "site/index.html" in man, "manifest: reason + sha256 + paths")
        ok((proj / "FINDINGS.md").exists() and (proj / "BRIEF.md").exists()
           and (proj / "COPY.md").exists(),
           "FINDINGS/BRIEF/COPY kept continuous")
        stages = (proj / "STAGES.md").read_text()
        h8 = hashlib.sha256(b"name: Acme\n").hexdigest()[:8]
        ok(f"brief-hash: {h8}" in stages and "old evidence" not in stages,
           "STAGES restamped: brief-hash, old done rows blank")
        ok("Stage: reset" in (proj / "STATUS.md").read_text()
           and (dest / "STATUS.md").exists()
           and (dest / "STAGES.md").exists(),
           "STATUS restamped; old STAGES/STATUS preserved in superseded")
        # second reset same day/reason: collision suffix, no overwrite
        (proj / "site").mkdir()
        (proj / "site/index.html").write_text("<h1>Newer</h1>")
        ok(reset(proj, "New Direction!", today="2026-12-20") == 0,
           "second reset exits 0")
        ok((proj / "superseded/2026-12-20-new-direction-2"
            "/site/index.html").read_text() == "<h1>Newer</h1>"
           and (dest / "site/index.html").read_text() == "<h1>Old</h1>",
           "collision gets -2 folder; first reset untouched")
    print(f"project_reset fixtures: {sum(checks)}/{len(checks)} pass")
    return 0 if all(checks) else 1


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("project", nargs="?", help="project directory")
    ap.add_argument("--reason", default="",
                    help="why the reset (manifest + STATUS + folder slug)")
    ap.add_argument("--dry-run", action="store_true",
                    help="print plan, move/write nothing")
    ap.add_argument("--fixtures", action="store_true",
                    help="run self-contained fixtures and exit")
    a = ap.parse_args(argv[1:])
    if a.fixtures:
        return fixtures()
    if not a.project:
        ap.error("PROJECT is required (or --fixtures)")
    return reset(Path(a.project), a.reason, a.dry_run)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
