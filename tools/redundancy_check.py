#!/usr/bin/env python3
"""Redundancy gate: exact-duplicate files + lying srcset widths.

Born in the v0.13.0 redundancy round, which measured 180 exact-dup
groups / 4,135,071 redundant bytes in the kit and removed the ones
that were neither generated nor load-bearing (gallery taste-sheet
copy 809,751 B, fake -800.webp variants byte-identical to their
base, dead picker-ar pair, root kit-upgrade.py copy -> shim).
This gate floors NEW unallowlisted exact duplicates >= 2 KB and
srcset width descriptors that disagree with the actual WebP width
(the old -1600.webp files claimed 1280w at 640-1280 px actual).

Intentional duplicates stay, each with a reason in ALLOW below:
generated skill mirrors, generated docs/site catalog, Playwright
snapshot baselines (static pages render identically across the
locale/theme matrix), benchmark evidence, standalone skill-bin
copies (drift-gated by skill_catalog_check DUPLICATE_PAIRS),
served-tree copies (brand/diagrams -> docs/assets, Pages serves
docs/ only), plugin source/shipped manifests, licence copies.

Usage: redundancy_check.py [ROOT] | --fixtures | --report
Exit 1 on FLOOR findings. Stdlib only.
"""
import argparse
import collections
import hashlib
import re
import subprocess
import sys
import tempfile
from pathlib import Path

MIN_BYTES = 2048
SKIP_DIRS = {".git", "node_modules", "vendor", "__pycache__",
             ".kit-backup", ".kit-cache"}
# path-prefix -> why a copy there is intentional, not redundancy
ALLOW_PREFIXES = {
    ".agents/": "generated skill mirror (generate_mirrors.py)",
    ".claude/": "generated skill mirror (generate_mirrors.py)",
    ".grok/": "generated skill mirror (generate_mirrors.py)",
    "docs/site/": "generated catalog; copies keep hrefs inside served docs/",
    "tests/snapshots/": "Playwright baselines; static pages identical across matrix",
    "benchmarks/": "benchmark evidence artefacts, historical record",
    "tools/fixtures/": "checker fixtures",
    "docs/assets/diagrams/": "served copy of diagrams/ (Pages serves docs/ only)",
    "docs/front-door/": "archived Round A option boards (redirect + history)",
}
# exact groups that are intentional pairs (canonical, copy)
ALLOW_GROUPS = [
    {"tools/design-lint.py", "skills/figcraft-design/bin/design-lint.py"},
    {"tools/repetition-check.py", "skills/figcraft-design/bin/repetition-check.py"},
    {"tools/fcbuild.py", "skills/figcraft-design/bin/fcbuild.py"},
    {"tools/frontend-lint.py", "skills/frontend-code-review/bin/frontend-lint.py"},
    {"brand/derived/social-preview.png", "docs/assets/social-preview.png"},
    {"brand/favicon.svg", "docs/assets/favicon.svg"},
    {"brand/logo.svg", "docs/assets/logo.svg"},
    {"brand/mark.svg", "docs/assets/mark.svg"},
    # served copy of the vendored Alpine pin: build_site.py copies
    # tools/assets -> docs/assets at build, hash-drift floors there
    {"tools/assets/alpine-csp-3.17.6.min.js", "docs/assets/alpine-csp-3.17.6.min.js"},
    {"scaffolds/marketing-site/assets/tokens.css", "tokens/generated/tokens.css"},
]


def tracked_files(root: Path):
    r = subprocess.run(["git", "-C", str(root), "ls-files", "-z"],
                       capture_output=True)
    if r.returncode == 0 and r.stdout:
        return [x.decode() for x in r.stdout.split(b"\0") if x]
    return [str(p.relative_to(root)) for p in sorted(root.rglob("*"))
            if p.is_file() and not (set(p.relative_to(root).parts) & SKIP_DIRS)]


def allowed_group(paths):
    s = set(paths)
    if any(s <= g for g in ALLOW_GROUPS):
        return True
    # plugin source vs shipped manifest copies
    if all(p.startswith("figcraft-plugins/") and p.endswith("figcraft-plugin.json")
           for p in paths):
        return True
    # licence/notice copies must travel with their component
    if all(Path(p).name.startswith(("LICENSE", "NOTICE", "COPYING"))
           for p in paths):
        return True
    rest = [p for p in paths
            if not any(p.startswith(pre) for pre in ALLOW_PREFIXES)]
    if len(rest) <= 1:
        return True
    # mirrors stripped: remaining pair may be a standalone-copy pair
    return any(set(rest) <= g for g in ALLOW_GROUPS)


def duplicate_groups(root: Path):
    by_hash = collections.defaultdict(list)
    sizes = {}
    for rel in tracked_files(root):
        p = root / rel
        if not p.is_file() or set(Path(rel).parts) & SKIP_DIRS:
            continue
        data = p.read_bytes()
        if len(data) < MIN_BYTES:
            continue
        by_hash[hashlib.sha256(data).hexdigest()].append(rel)
        sizes[rel] = len(data)
    return [(sizes[g[0]], sorted(g)) for g in by_hash.values() if len(g) > 1]


def webp_width(data: bytes):
    """Actual pixel width from a WebP header, or None."""
    if len(data) < 30 or data[:4] != b"RIFF" or data[8:12] != b"WEBP":
        return None
    kind = data[12:16]
    if kind == b"VP8X":
        return 1 + int.from_bytes(data[24:27], "little")
    if kind == b"VP8L":
        if data[20] != 0x2F:
            return None
        bits = int.from_bytes(data[21:25], "little")
        return 1 + (bits & 0x3FFF)
    if kind == b"VP8 ":
        if data[23:26] != b"\x9d\x01\x2a":
            return None
        return int.from_bytes(data[26:28], "little") & 0x3FFF
    return None


def srcset_findings(root: Path):
    out = []
    src = root / "docs" / "_src"
    if not src.is_dir():
        return out
    for page in sorted(src.rglob("*.html")):
        # _src/ar/x.page.html renders to docs/ar/x.html: assets live
        # at docs/assets, referenced as ../assets from AR pages.
        rendered_dir = root / "docs" / page.relative_to(src).parent
        for m in re.finditer(r'srcset="([^"]+)"', page.read_text(errors="ignore")):
            for entry in m.group(1).split(","):
                parts = entry.strip().split()
                if len(parts) != 2 or not parts[1].endswith("w"):
                    continue
                url, desc = parts[0], int(parts[1][:-1])
                if not url.endswith(".webp") or "://" in url:
                    continue
                asset = (rendered_dir / url).resolve()
                if not asset.is_file():
                    out.append(f"srcset asset missing: {url} in {page.name}")
                    continue
                actual = webp_width(asset.read_bytes()[:64])
                if actual is not None and actual != desc:
                    out.append(f"srcset {url} claims {desc}w, actual {actual}px "
                               f"in {page.relative_to(root)}")
    return out


def check(root: Path, report=False):
    findings = []
    groups = duplicate_groups(root)
    redundant = sum(size * (len(g) - 1) for size, g in groups)
    for size, g in sorted(groups, reverse=True):
        if allowed_group(g):
            if report:
                print(f"allow {size}B x{len(g)}: {', '.join(g)}")
        else:
            findings.append(
                f"FLOOR redundancy.exact-duplicate {size}B x{len(g)}: "
                + ", ".join(g)
                + " — single-source it, point at the canonical, or "
                  "allowlist with a reason in tools/redundancy_check.py")
    for f in srcset_findings(root):
        findings.append(f"FLOOR redundancy.srcset-truth {f}")
    print(f"redundancy: {len(groups)} dup groups >= {MIN_BYTES}B, "
          f"{redundant} redundant bytes (allowlisted incl.), "
          f"{len(findings)} floor finding(s)")
    for f in findings:
        print(f)
    return 1 if findings else 0


def fixtures():
    ok = True
    def expect(name, cond):
        nonlocal ok
        print(("PASS " if cond else "FAIL ") + name)
        ok = ok and cond
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        blob = b"x" * 4096
        (root / "a.bin").write_bytes(blob)
        (root / "b.bin").write_bytes(blob)
        expect("unallowlisted duplicate floors", check(root) == 1)
        (root / "b.bin").unlink()
        (root / ".agents").mkdir()
        (root / ".agents" / "a.bin").write_bytes(blob)
        expect("generated mirror copy allowed", check(root) == 0)
        # srcset descriptor lying about a real WebP header (VP8X 800px)
        hdr = (b"RIFF" + (30).to_bytes(4, "little") + b"WEBP" + b"VP8X"
               + (10).to_bytes(4, "little") + b"\0\0\0\0"
               + (799).to_bytes(3, "little") + (499).to_bytes(3, "little"))
        expect("webp_width VP8X", webp_width(hdr) == 800)
        assets = root / "docs" / "assets"; assets.mkdir(parents=True)
        (assets / "x.webp").write_bytes(hdr)
        src = root / "docs" / "_src"; src.mkdir(parents=True)
        (src / "index.page.html").write_text(
            '<img src="assets/x.webp" srcset="assets/x.webp 1280w">')
        expect("lying srcset floors", check(root) == 1)
        (src / "index.page.html").write_text(
            '<img src="assets/x.webp" srcset="assets/x.webp 800w">')
        expect("truthful srcset passes", check(root) == 0)
    print("redundancy fixtures:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("root", nargs="?", default=".")
    ap.add_argument("--fixtures", action="store_true")
    ap.add_argument("--report", action="store_true",
                    help="also list allowlisted duplicate groups")
    args = ap.parse_args(argv[1:])
    if args.fixtures:
        return fixtures()
    return check(Path(args.root).resolve(), report=args.report)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
