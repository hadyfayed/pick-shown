#!/usr/bin/env python3
"""Release-freshness floor: site truth must be installable truth.

Floors when the release notes for the current VERSION are missing or
carry stale derived counts (detector rules / core routers / pulled-in
skills), or when the CHANGELOG Unreleased section grows past
MAX_UNRELEASED entries — merged work the site advertises but no
release ships (the 2026-12-24 v0.2.0/206-rule drift). Wired into the
detector proof checker (kit target) as release.freshness, so CI floors.

Usage: release_freshness.py [ROOT] | --fixtures | --help
"""
import json, re, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAX_UNRELEASED = 8


def _rules(root):
    det = root / "tools" / "detector.py"
    if not det.exists():
        return None
    # exec source directly: no bytecode cache (same-size edits in
    # fixtures would otherwise read a stale .pyc)
    ns = {"__file__": str(det), "__name__": "ps_detector"}
    exec(compile(det.read_text(), str(det), "exec"), ns)
    return len(ns["RULES"])


def _pulled(root):
    lock = root / "skills-lock.json"
    if not lock.exists():
        return None
    data = json.loads(lock.read_text())
    entries = data.get("entries") or data.get("skills") or []
    if isinstance(entries, dict):
        entries = list(entries.values())
    return sum(len(e.get("path") or []) for e in entries if isinstance(e, dict))


def facts(root):
    root = Path(root)
    return dict(
        version=(root / "VERSION").read_text().strip()
        if (root / "VERSION").exists() else None,
        core=len(list((root / "skills").glob("*/SKILL.md"))),
        pulled=_pulled(root),
        rules=_rules(root),
    )


def errors(root):
    root = Path(root)
    errs = []
    f = facts(root)
    ver = f["version"]
    if not ver:
        return ["VERSION missing (single source of truth)"]
    notes = root / "docs" / "releases" / f"v{ver}.md"
    if not notes.exists():
        errs.append(
            f"no release notes docs/releases/v{ver}.md for VERSION {ver} — "
            "site/main claims a kit no release ships; cut the release or "
            "state the drift")
    else:
        # historical counts labelled "at that time" are not current claims
        t = "\n".join(l for l in notes.read_text(errors="ignore").splitlines()
                      if "at that time" not in l)
        checks = [
            ("detector rules", f["rules"],
             re.findall(r"(\d+)(?:-rule|\s+detector rules|\s+rules)\b", t)),
            ("core routers", f["core"] or None,
             re.findall(r"(\d+)\s+(?:core|canonical)\b", t)),
            ("pulled-in skills", f["pulled"],
             re.findall(r"(\d+)\s+pulled-in\b", t)),
        ]
        for label, want, found in checks:
            if want is None:
                continue
            if not found:
                errs.append(f"{notes.name} states no {label} count "
                            f"(derived: {want})")
            for got in found:
                if int(got) != want:
                    errs.append(f"{notes.name} says {got} {label}, "
                                f"derived count is {want} — stale release")
    ch = root / "CHANGELOG.md"
    if ch.exists():
        m = re.search(r"^## Unreleased\s*$(.*?)(?=^## |\Z)",
                      ch.read_text(errors="ignore"), re.M | re.S)
        if m:
            n = len(re.findall(r"^- ", m.group(1), re.M))
            if n > MAX_UNRELEASED:
                errs.append(
                    f"CHANGELOG Unreleased has {n} entries "
                    f"(> {MAX_UNRELEASED}) — a release is owed; merged "
                    "work must not pile up unshipped")
    return errs


def _fixture_tree(r, rules=3, notes_rules=3, unreleased=1):
    (r / "VERSION").write_text("0.3.0\n")
    (r / "tools").mkdir(parents=True, exist_ok=True)
    (r / "tools" / "detector.py").write_text(
        f"RULES = [0] * {rules}\n")
    (r / "skills" / "a").mkdir(parents=True, exist_ok=True)
    (r / "skills" / "a" / "SKILL.md").write_text("# a\n")
    (r / "skills-lock.json").write_text(json.dumps(
        {"entries": [{"path": ["x", "y"]}]}))
    rel = r / "docs" / "releases"
    rel.mkdir(parents=True, exist_ok=True)
    (rel / "v0.3.0.md").write_text(
        f"# Pick Shown v0.3.0\n\n1 core routers, 2 pulled-in skills, "
        f"detector: {notes_rules} rules.\n")
    bullets = "".join(f"- entry {i}\n" for i in range(unreleased))
    (r / "CHANGELOG.md").write_text(
        f"# Changelog\n\n## Unreleased\n\n{bullets}\n## v0.3.0\n")


def fixtures():
    with tempfile.TemporaryDirectory() as td:
        r = Path(td)
        _fixture_tree(r)
        assert errors(r) == [], errors(r)
        # Stale release-notes count (site ahead of release) floors.
        _fixture_tree(r, rules=5, notes_rules=3)
        assert any("stale release" in e for e in errors(r)), errors(r)
        # Large Unreleased section (release owed) floors.
        _fixture_tree(r, unreleased=MAX_UNRELEASED + 1)
        assert any("release is owed" in e for e in errors(r)), errors(r)
        # Missing notes for current VERSION floors.
        _fixture_tree(r)
        (r / "docs" / "releases" / "v0.3.0.md").unlink()
        assert any("no release notes" in e for e in errors(r)), errors(r)
    print("ok: release_freshness fixtures (clean pass, stale counts / "
          "large Unreleased / missing notes floor)")
    return 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if args and args[0] in ("-h", "--help"):
        print(__doc__)
        sys.exit(0)
    if args and args[0] == "--fixtures":
        sys.exit(fixtures())
    root = Path(args[0]) if args else ROOT
    errs = errors(root)
    for e in errs:
        print(f"FLOOR release.freshness: {e}")
    if errs:
        sys.exit(1)
    f = facts(root)
    print(f"ok: release freshness v{f['version']} notes match derived "
          f"counts (core={f['core']} pulled={f['pulled']} "
          f"rules={f['rules']}), Unreleased within {MAX_UNRELEASED}")
