#!/usr/bin/env python3
"""Build release archives: full zip/tar.gz + lite zip + SHA256SUMS.

Prepare-only tooling: builds local archives beside the kit folder
(or --out-dir); never publishes, pushes, or tags. Excludes .git,
vendor/, fetched skill trees, figcraft/ + apps/ installs, .env,
caches. No client/example/project data in any archive
(decontamination). Lite = no figcraft-plugins binaries; skills,
tools, tokens, tests, evals, references, docs, install scripts.

Reproducible: tracked files only (git ls-files; untracked strays
never leak in), sorted entries, normalized modes (755 if any exec
bit, else 644), fixed zip timestamps, gzip mtime 0, tar uid/gid 0.
Building the same tree twice yields byte-identical archives, so
the SHA-256 pinned into the tagged get.sh by tools/publish.sh is
verifiable by rebuilding from the pre-pin commit. The get.sh copy
written beside the archives is the release-asset copy: its
DEFAULT_ARCHIVE_SHA256 is filled with the full zip's hash. The copy
inside the archive cannot hold it (a file cannot contain the hash of
its own archive); publish.sh pins the repo copy after the build.
"""
import argparse, gzip, hashlib, io, os, re, subprocess, sys, tarfile, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT.parent
EXCLUDE_DIRS = {".git", ".kit-cache", ".kit-backup", "vendor", "figcraft", "apps", "__pycache__", "node_modules", "examples", "projects", "dist", "target", "upstream"}
EXCLUDE_FILES = {".env", ".kit-mcp.json", ".kit-session.json", ".kit-upgrade.json",
                 "COMMITS.txt", "RELEASE.txt", "SHA256SUMS.txt", "kit-upgrade.py"}
LITE_EXCLUDE_DIRS = EXCLUDE_DIRS
LITE_EXCLUDE_SUFFIXES = {".figcraft", ".png", ".wasm"}


def tracked_files():
    """Tracked paths only, so untracked strays cannot leak into a
    release archive or break reproducibility. Falls back to a tree
    walk outside a git checkout (extracted archive rebuild)."""
    r = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-z"],
                       capture_output=True)
    if r.returncode == 0 and r.stdout:
        return [Path(x.decode()) for x in r.stdout.split(b"\0") if x]
    return [p.relative_to(ROOT) for p in sorted(ROOT.rglob("*"))
            if p.is_file()]


def collect(lite=False):
    for rel in sorted(tracked_files()):
        p = ROOT / rel
        if not p.is_file():
            continue
        parts = set(rel.parts)
        if parts & (LITE_EXCLUDE_DIRS if lite else EXCLUDE_DIRS) \
                and rel.parts[:2] not in (("plugins-vcpc", "dist"),
                                          ("tools", "fixtures")):
            continue
        if "vendor" in parts or p.name in EXCLUDE_FILES:
            continue
        # Zip diet: plugin .zip duplicates shipped wasm+manifest;
        # before/after PNGs are evidence in repo, not runtime;
        # catalog.html is generated from catalog.json by catalog.py.
        if rel.parts[0]=="figcraft-plugins" and p.suffix==".zip": continue
        if p.name in {"token-binder-restyle-before.png","token-binder-restyle-after.png"}: continue
        if str(rel)=="catalog/catalog.html": continue
        # Taste benchmark: keep contact sheet/variants/results in zip;
        # per-variant shots + Playwright baselines (~1.2MB, env-sensitive)
        # stay in repo only, regenerate via benchmarks/taste/run.mjs.
        if rel.parts[:2]==("benchmarks","taste") and len(rel.parts)>2 and rel.parts[2] in ("shots","baselines"): continue
        if lite and p.suffix in LITE_EXCLUDE_SUFFIXES:
            continue
        yield rel, p


def commits_txt():
    """Archive has no .git: ship the commit list so EVIDENCE.md hashes
    are checkable from the zip (external review 2026-12-20)."""
    import subprocess
    r = subprocess.run(["git", "-C", str(ROOT), "log", "--oneline"],
                       capture_output=True, text=True)
    head = r.stdout.splitlines()[0] if r.stdout else "unknown (no git)"
    return ("pick-shown commit list (newest first)\n"
            "Archive intentionally excludes .git; hashes cited in\n"
            f"EVIDENCE.md/CHANGELOG.md refer to this list. HEAD: {head}\n\n"
            + (r.stdout or "git log unavailable\n"))

def release_txt(name):
    return (f"{name} release — SELF-CONTAINED zip\n"
            "Everything needed to verify contents and upgrade a live kit\n"
            "is inside this archive; no sidecar download is required:\n"
            "  kit-upgrade.py   standalone upgrader at the kit root\n"
            "  SHA256SUMS.txt   SHA-256 of every extracted file (itself\n"
            "                   excluded — a file cannot hash itself;\n"
            "                   verify: shasum -a 256 -c SHA256SUMS.txt)\n"
            "  tools/kit_upgrade.py  same upgrader, in-folder form\n"
            "The containing zip's own hash cannot live inside it; get it\n"
            "from the download page / sidecar SHA256SUMS beside the\n"
            "archives when available, and compare with `check` output.\n"
            "Upgrade from the zip alone (terminal, never unzip-over-live,\n"
            "never inside a running agent session):\n"
            "  unzip pick-shown.zip -d /tmp/kit-candidate\n"
            f"  cd /tmp/kit-candidate/{name} && shasum -a 256 -c SHA256SUMS.txt\n"
            "  # --sha256 is OUT-OF-BAND only (download page / sidecar\n"
            "  # hash); hashing the zip itself proves nothing.\n"
            "  python3 kit-upgrade.py check --archive ~/Downloads/pick-shown.zip --sha256 <out-of-band-hash> --target <live-kit-folder>\n"
            "  python3 kit-upgrade.py apply --archive ~/Downloads/pick-shown.zip --sha256 <out-of-band-hash> --target <live-kit-folder> --dry-run\n"
            "  # repeat apply without --dry-run, then in the live folder:\n"
            "  ./install.sh --profile=<your profile>  # RESTART agent session\n"
            "in the live folder (MCP/skills register at session start;\n"
            "a session opened on an old sibling folder keeps stale MCP\n"
            "roots until restarted on the upgraded folder). Then call a\n"
            "read-only FigCraft tool in-session and prove it:\n"
            "  python3 tools/agent_doctor.py --session-mcp-roots <returned-root> --session-fingerprint <stamp-fingerprint>\n"
            "Doctor floors (no intake) unless workspace, in-session MCP\n"
            "roots and session fingerprint all match this kit root.\n")


def entries(lite, name):
    """(rel, bytes, mode) for every archive member, incl. generated
    self-contained bootstrap files. SHA256SUMS.txt hashes every other
    member so the extracted folder verifies without any sidecar."""
    out = [(str(rel), p.read_bytes(),
            0o755 if p.stat().st_mode & 0o111 else 0o644)
           for rel, p in collect(lite)]
    out.append(("COMMITS.txt", commits_txt().encode(), 0o644))
    out.append(("RELEASE.txt", release_txt(name).encode(), 0o644))
    out.append(("kit-upgrade.py",
                (ROOT / "tools/kit_upgrade.py").read_bytes(), 0o755))
    out.sort(key=lambda e: e[0])
    sums = "".join(f"{hashlib.sha256(data).hexdigest()}  {rel}\n"
                   for rel, data, _ in out)
    out.append(("SHA256SUMS.txt", sums.encode(), 0o644))
    return out


def write_zip(zpath, name, ents):
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for rel, data, mode in ents:
            info = zipfile.ZipInfo(f"{name}/{rel}",
                                   date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = (mode & 0xFFFF) << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, data)


def write_tar(tpath, name, ents, mode="w:gz"):
    raw = open(tpath, "wb")
    sink = (gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0)
            if mode == "w:gz" else raw)
    with tarfile.open(fileobj=sink, mode="w") as t:
        for rel, data, m in ents:
            info = tarfile.TarInfo(f"{name}/{rel}")
            info.size = len(data); info.mode = m
            info.mtime = 0; info.uid = info.gid = 0
            info.uname = info.gname = ""
            t.addfile(info, io.BytesIO(data))
    if sink is not raw:
        sink.close()
    raw.close()


def fixtures():
    """Self-tests must also run from an extracted archive, so no tracked
    fixture may be dropped for sharing a name with an install folder."""
    shipped = {rel for rel, _ in collect()}
    lost = [str(r) for r in tracked_files() if r.parts[:2] == ("tools", "fixtures")
            and (ROOT / r).is_file() and r not in shipped]
    leaked = [str(r) for r in shipped if r.parts[0] in EXCLUDE_DIRS]
    print(f"make_release fixtures: {len(lost)} fixture files lost {lost[:3]}, "
          f"{len(leaked)} install-owned files leaked {leaked[:3]}")
    return 1 if lost or leaked else 0


def build(version, out_dir=None):
    out = Path(out_dir).resolve() if out_dir else OUT
    out.mkdir(parents=True, exist_ok=True)
    name = f"pick-shown-{version}"
    targets = []
    for lite, suffix in [(False, ""), (True, "-lite")]:
        zpath = out / f"{name}{suffix}.zip"
        write_zip(zpath, name, entries(lite, name))
        targets.append(zpath)
    tpath = out / f"{name}.tar.gz"
    write_tar(tpath, name, entries(False, name))
    targets.append(tpath)
    # Optional tar.zst (measured -39% vs zip; macOS has no zstd binary,
    # so zip/tar.gz stay the compatibility floor; skip if CLI absent)
    import shutil as _sh, subprocess as _sp
    if _sh.which("zstd"):
        zst = out / f"{name}.tar.zst"
        raw = out / f"{name}.tar"
        write_tar(raw, name, entries(False, name), mode="w")
        _sp.run(["zstd", "-10", "-f", "-q", str(raw), "-o", str(zst)], check=True)
        raw.unlink(); targets.append(zst)
    else:
        print("zstd CLI absent: .tar.zst skipped (zip/tar.gz shipped)")
    # Unversioned convenience copies (full) + front-door script beside
    # the archives so its hash lands in SHA256SUMS (inspect/verify get.sh).
    import shutil
    shutil.copy(targets[0], out / "pick-shown.zip")
    shutil.copy(tpath, out / "pick-shown.tar.gz")
    # Release-asset get.sh: pin filled with the full zip's hash.
    # publish.sh writes the same pin into the repo copy (see header).
    zip_sha = hashlib.sha256(targets[0].read_bytes()).hexdigest()
    getsh = out / "get.sh"
    src = (ROOT / "get.sh").read_text()
    pinned, n = re.subn(r'DEFAULT_ARCHIVE_SHA256="[^"]*"',
                        f'DEFAULT_ARCHIVE_SHA256="{zip_sha}"', src, count=1)
    if n != 1:
        print("error: get.sh has no DEFAULT_ARCHIVE_SHA256 line to pin",
              file=sys.stderr)
        return 1
    getsh.write_text(pinned)
    getsh.chmod(0o755)
    targets.append(getsh)
    # Standalone upgrade bootstrap beside archives: a live kit older
    # than kit_upgrade.py can run this copy with --target <live>.
    upg = out / "kit-upgrade.py"
    shutil.copy(ROOT / "tools/kit_upgrade.py", upg)
    targets.append(upg)
    # Plugin pack asset: shipped FigCraft plugins + install guide,
    # so release users get them without cloning (plugins.json registry).
    sys.path.insert(0, str(ROOT / "tools")); import plugins as _pl
    pack = out / f"{name}-plugins.zip"; _pl.package(pack, ROOT); targets.append(pack)
    targets += [out / "pick-shown.zip",
                out / "pick-shown.tar.gz"]
    lines = []
    seen = set()
    for t in targets:
        if t.name in seen:
            continue
        seen.add(t.name)
        h = hashlib.sha256(t.read_bytes()).hexdigest()
        lines.append(f"{h}  {t.name}")
        print(f"{t.name}: {t.stat().st_size/1e6:.1f}MB sha256={h[:12]}…")
    # Sidecar beside archives, two names: versioned + plain, hashing
    # the archive files themselves. The zip is ALSO self-contained:
    # in-zip SHA256SUMS.txt hashes extracted contents and in-zip
    # kit-upgrade.py bootstraps with no sidecar download.
    for sums in (out / f"{name}-SHA256SUMS.txt", out / "SHA256SUMS.txt"):
        sums.write_text("\n".join(lines) + "\n")
        print(f"{sums.name} written")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--version", default=(ROOT / "VERSION").read_text().strip())
    ap.add_argument("--out-dir", default=None,
                    help="output directory (default: beside the kit folder)")
    ap.add_argument("--fixtures", action="store_true",
                    help="check archive contents, build nothing")
    a = ap.parse_args()
    if a.fixtures:
        sys.exit(fixtures())
    sys.exit(build(a.version, a.out_dir))
