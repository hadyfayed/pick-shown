#!/usr/bin/env python3
"""Brief reset: move superseded artefacts aside, never delete.

When the brief changes materially, artefacts built against the old
brief (copy, design, options, stage stamps) must stop counting as
current evidence — stage_check's brief-hash gate floors stale done
rows — but they are history, not trash. This moves the listed
artefacts into superseded/<date>/ preserving their project-relative
paths, writes/appends superseded/<date>/MANIFEST.md (what moved,
from where, sha256, why), and never deletes or overwrites anything
(collisions get a -2/-3 suffix). The detector skips superseded/
entirely, so moved artefacts stop firing product gates while
remaining readable.

FINDINGS.md is refused: the register is continuous across briefs
(close/waive/waiting-human its rows, never archive it away).
Paths must live inside the project; the project root itself and
anything already under superseded/ are refused.

Usage:
  brief_reset.py PROJECT ARTEFACT [ARTEFACT...]
                 [--date YYYY-MM-DD] [--reason TEXT] [--dry-run]
  brief_reset.py PROJECT --all-stage-artefacts [--dry-run] ...
--all-stage-artefacts lists the known stage artefacts present in
the project (COPY/TONE/DESIGN/IDENTITY/OPTIONS/STAGES/ROUTING +
design/ + option-proof/ + consultation-boards/).
Exit 0 moved (or dry-run plan), 2 usage/safety refusal.
"""
import argparse
import hashlib
import shutil
import sys
from datetime import date
from pathlib import Path

STAGE_ARTEFACTS = ["COPY.md", "TONE.md", "DESIGN.md", "IDENTITY.md",
                   "OPTIONS.md", "STAGES.md", "ROUTING.md",
                   "design", "option-proof", "consultation-boards"]
PROTECTED = {"FINDINGS.md"}


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def plan(project, artefacts, when):
    """[(src, dst)] or raise ValueError. No filesystem writes."""
    project = project.resolve()
    dest_root = project / "superseded" / when
    moves, taken = [], set()
    for raw in artefacts:
        src = Path(raw).expanduser()
        if not src.is_absolute():
            src = project / src
        src = src.resolve() if src.exists() else src.absolute()
        if not src.exists():
            raise ValueError(f"artefact not found: {raw}")
        try:
            rel = src.relative_to(project)
        except ValueError:
            raise ValueError(f"refusing path outside project: {raw}")
        if str(rel) == ".":
            raise ValueError("refusing to move the project root itself")
        if rel.parts[0] == "superseded":
            raise ValueError(f"already superseded: {raw}")
        if rel.name in PROTECTED and len(rel.parts) == 1:
            raise ValueError(
                f"refusing to move {rel.name}: the findings register "
                "is continuous across briefs — close/waive/"
                "waiting-human its rows instead")
        dst = dest_root / rel
        base, n = dst, 2
        while dst.exists() or dst in taken:
            dst = base.with_name(f"{base.stem}-{n}{base.suffix}")
            n += 1
        taken.add(dst)
        moves.append((src, dst, rel))
    return moves


def manifest_lines(moves, when, reason, project):
    lines = [f"\n## Brief reset {when}"]
    if reason:
        lines.append(f"Reason: {reason}")
    lines.append("Moved (never deleted; detector skips superseded/):")
    for src, dst, rel in moves:
        digest = sha256(src) if src.is_file() else "dir"
        lines.append(f"- `{rel}` -> "
                     f"`{dst.relative_to(project)}` (sha256:{digest})")
    lines.append("Next: restamp STAGES.md brief-hash "
                 "(`tools/stage_check.py --brief-hash <project>`), "
                 "re-evidence done rows against the new brief.")
    return lines


def main(argv):
    ap = argparse.ArgumentParser(
        description="Move superseded artefacts to superseded/<date>/ "
                    "with a manifest; never deletes")
    ap.add_argument("project")
    ap.add_argument("artefacts", nargs="*",
                    help="project-relative artefact paths to move")
    ap.add_argument("--all-stage-artefacts", action="store_true",
                    help="move every known stage artefact present")
    ap.add_argument("--date", default=date.today().isoformat(),
                    help="superseded/<date> folder (default today)")
    ap.add_argument("--reason", default="",
                    help="why the brief reset (recorded in manifest)")
    ap.add_argument("--dry-run", action="store_true",
                    help="print the plan, move/write nothing")
    args = ap.parse_args(argv[1:])
    try:
        date.fromisoformat(args.date)
    except ValueError:
        print(f"brief_reset: --date {args.date!r} is not YYYY-MM-DD",
              file=sys.stderr)
        return 2
    project = Path(args.project).expanduser()
    if not project.is_dir():
        print(f"brief_reset: project dir not found: {project}",
              file=sys.stderr)
        return 2
    project = project.resolve()
    artefacts = list(args.artefacts)
    if args.all_stage_artefacts:
        artefacts += [a for a in STAGE_ARTEFACTS
                      if (project / a).exists() and a not in artefacts]
    if not artefacts:
        print("brief_reset: list artefacts to move, or pass "
              "--all-stage-artefacts", file=sys.stderr)
        return 2
    try:
        moves = plan(project, artefacts, args.date)
    except ValueError as e:
        print(f"brief_reset: {e}", file=sys.stderr)
        return 2
    for src, dst, rel in moves:
        print(f"{'would move' if args.dry_run else 'move'}: "
              f"{rel} -> {dst.relative_to(project)}")
    if args.dry_run:
        print(f"brief_reset: dry-run, {len(moves)} artefact(s), "
              "nothing moved or written")
        return 0
    lines = manifest_lines(moves, args.date, args.reason, project)
    for src, dst, _rel in moves:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src), str(dst))
    manifest = project / "superseded" / args.date / "MANIFEST.md"
    if not manifest.exists():
        manifest.write_text(
            "# Superseded artefacts — brief reset manifest\n"
            "History, not trash: kept readable, excluded from "
            "detector product gates.\n", encoding="utf-8")
    with manifest.open("a", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print(f"brief_reset: {len(moves)} artefact(s) -> "
          f"superseded/{args.date}/ (manifest: "
          f"{manifest.relative_to(project)}); nothing deleted")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
