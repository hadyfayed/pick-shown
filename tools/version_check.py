#!/usr/bin/env python3
"""Version drift check: VERSION is the single source of truth.

Floors when get.sh KIT_VERSION / default URL, plugin manifests, or
README/llms vX.Y.Z release references disagree with VERSION, when
VERSION is not semver, or when CHANGELOG.md has no Unreleased
section. Policy: references/versioning.md (Sidra owns versioning).
Wired into the detector proof checker (kit target), so CI floors.

Usage: version_check.py [ROOT] | --fixtures | --help
"""
import json, re, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEMVER = re.compile(r"^\d+\.\d+\.\d+$")


def errors(root):
    root = Path(root)
    errs = []
    vfile = root / "VERSION"
    if not vfile.exists():
        return ["VERSION missing (single source of truth)"]
    ver = vfile.read_text().strip()
    if not SEMVER.match(ver):
        errs.append(f"VERSION {ver!r} is not MAJOR.MINOR.PATCH semver")
        return errs
    get = root / "get.sh"
    if get.exists():
        t = get.read_text(errors="ignore")
        m = re.search(r'KIT_VERSION="([^"]*)"', t)
        if not m or m.group(1) != ver:
            errs.append(f"get.sh KIT_VERSION {m.group(1) if m else 'missing'} != VERSION {ver}")
        for m in re.finditer(r"releases/download/v(\d+\.\d+\.\d+)/", t):
            if m.group(1) != ver:
                errs.append(f"get.sh default URL v{m.group(1)} != VERSION {ver}")
    for rel in (".claude-plugin/plugin.json", ".claude-plugin/marketplace.json"):
        p = root / rel
        if not p.exists():
            continue
        try:
            data = json.loads(p.read_text())
        except Exception as e:
            errs.append(f"{rel} unreadable: {e}")
            continue
        found = []
        def walk(x):
            if isinstance(x, dict):
                if isinstance(x.get("version"), str):
                    found.append(x["version"])
                for v in x.values():
                    walk(v)
            elif isinstance(x, list):
                for v in x:
                    walk(v)
        walk(data)
        for v in found:
            if v != ver:
                errs.append(f"{rel} version {v} != VERSION {ver}")
    for rel in ("README.md", "llms.txt"):
        p = root / rel
        if not p.exists():
            continue
        for m in re.finditer(r"\bv(\d+\.\d+\.\d+)\b", p.read_text(errors="ignore")):
            if m.group(1) != ver:
                errs.append(f"{rel} references v{m.group(1)} != VERSION {ver}")
    # Count truth: home pulled-in count must match skills-lock sum.
    lock = root / "skills-lock.json"
    if lock.exists():
        try:
            data = json.loads(lock.read_text())
            entries = data.get("skills", data) if isinstance(data, dict) else data
            total = sum(len(e.get("path", [])) if isinstance(e, dict) else 0
                        for e in (entries.values() if isinstance(entries, dict) else entries))
            for rel in ("docs/index.html", "docs/ar/index.html"):
                hp = root / rel
                if hp.exists() and total:
                    if f"<b>{total}</b>" not in hp.read_text(errors="ignore"):
                        errs.append(f"{rel} pulled-in count != skills-lock total {total}")
        except Exception as e:
            errs.append(f"skills-lock.json unreadable: {e}")
    ch = root / "CHANGELOG.md"
    if not ch.exists() or not re.search(r"^## Unreleased\s*$", ch.read_text(errors="ignore"), re.M):
        errs.append("CHANGELOG.md has no ## Unreleased section (per-PR entries land there)")
    return errs


def fixtures():
    with tempfile.TemporaryDirectory() as td:
        r = Path(td)
        (r / "VERSION").write_text("0.2.0\n")
        (r / "get.sh").write_text('KIT_VERSION="0.2.0"\nU="https://x/releases/download/v0.2.0/a.zip"\n')
        (r / "README.md").write_text("install v0.2.0\n")
        (r / "llms.txt").write_text("v0.2.0\n")
        (r / "CHANGELOG.md").write_text("# Changelog\n\n## Unreleased\n")
        assert errors(r) == [], errors(r)
        (r / "README.md").write_text("install v0.1.0\n")
        assert any("README" in e for e in errors(r)), errors(r)
        (r / "README.md").write_text("install v0.2.0\n")
        (r / "get.sh").write_text('KIT_VERSION="0.1.0"\n')
        assert any("KIT_VERSION" in e for e in errors(r))
        (r / "VERSION").write_text("0.2\n")
        assert any("semver" in e for e in errors(r))
    print("ok: version_check fixtures (clean pass, drift floors)")
    return 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if args and args[0] in ("-h", "--help"):
        print(__doc__)
        sys.exit(0)
    if args and args[0] == "--fixtures":
        sys.exit(fixtures())
    errs = errors(args[0] if args else ROOT)
    for e in errs:
        print(f"FLOOR version drift: {e}")
    if errs:
        sys.exit(1)
    print(f"ok: VERSION {(Path(args[0]) if args else ROOT) / 'VERSION'} consistent "
          "(get.sh, plugin manifests, README, llms.txt, CHANGELOG Unreleased)")
