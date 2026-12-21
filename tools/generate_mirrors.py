#!/usr/bin/env python3
"""Generate agent skill mirrors from the canonical skills/ tree.

Canonical source of truth: skills/<name>/ (kit-original skills only).
Generated mirrors (committed, never hand-edited):
  .agents/skills/   cross-client canonical (Codex/Gemini/Cursor/Muse/any)
  .claude/skills/   Claude Code relay (it does not read .agents/skills)
  .grok/skills/     Grok Build

Preserved in mirrors, never generated or deleted here:
  - <skill>/vendor/**     third-party rules fetched at install (gitignored)
  - <skill>/vendor/**     incl. logo-design/vendor/kaankiziltug fetched skill
  - any mirror skill dir without the .kit-generated marker

Usage:
  python3 tools/generate_mirrors.py [--check] [--root DIR]
  --check   report drift, write nothing, exit 1 if mirrors differ
Idempotent: a second run changes nothing.
"""
import argparse
import filecmp
import shutil
import sys
from pathlib import Path

MIRRORS = [".agents/skills", ".claude/skills", ".grok/skills"]
MARKER = ".kit-generated"
PRESERVE_DIRS = {"vendor"}
PRESERVE_SKILLS = set()  # logo-design canonical wrapper; fetched vendor/ preserved above


def canonical_skills(root: Path):
    skills = root / "skills"
    return sorted(p for p in skills.iterdir() if p.is_dir()) if skills.is_dir() else []


def rel_files(base: Path):
    out = []
    for p in sorted(base.rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts:
            out.append(p.relative_to(base))
    return out


def sync_skill(src: Path, dst: Path, check: bool, drift: list):
    src_files = {str(r) for r in rel_files(src)}
    if dst.is_dir():
        for r in rel_files(dst):
            parts = r.parts
            if parts[0] in PRESERVE_DIRS or str(r) == MARKER:
                continue
            if str(r) not in src_files:
                drift.append(f"stale: {dst}/{r}")
                if not check:
                    (dst / r).unlink()
    for r in sorted(src_files):
        s, d = src / r, dst / r
        if not d.is_file() or not filecmp.cmp(s, d, shallow=False):
            drift.append(f"{'missing/differs' if d.is_file() else 'missing'}: {d}")
            if not check:
                d.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(s, d)
    marker = dst / MARKER
    marker_text = f"Generated from skills/{src.name}/ by tools/generate_mirrors.py — do not hand-edit.\n"
    if not marker.is_file() or marker.read_text() != marker_text:
        drift.append(f"marker: {marker}")
        if not check:
            marker.parent.mkdir(parents=True, exist_ok=True)
            marker.write_text(marker_text)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true", help="report drift only")
    ap.add_argument("--root", default=str(Path(__file__).resolve().parent.parent))
    args = ap.parse_args()
    root = Path(args.root)
    skills = canonical_skills(root)
    if not skills:
        print("error: no canonical skills/ found", file=sys.stderr)
        return 2
    drift = []
    names = {s.name for s in skills}
    for mirror in MIRRORS:
        mdir = root / mirror
        if mdir.is_dir():
            for child in sorted(mdir.iterdir()):
                if not child.is_dir() or child.name in names or child.name in PRESERVE_SKILLS:
                    continue
                if (child / MARKER).is_file():
                    drift.append(f"orphan generated skill: {child}")
                    if not args.check:
                        shutil.rmtree(child)
                else:
                    print(f"note: preserving unmarked mirror dir {child}")
        for skill in skills:
            sync_skill(skill, mdir / skill.name, args.check, drift)
    if drift:
        verb = "drift" if args.check else "updated"
        print(f"{verb}: {len(drift)} path(s)")
        for d in drift:
            print(f"  {d}")
        return 1 if args.check else 0
    print(f"ok: mirrors in sync ({len(skills)} skills x {len(MIRRORS)} mirrors)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
