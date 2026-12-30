#!/usr/bin/env python3
"""Plugin publishing/distribution: plugins.json is the registry of every
plugin Pick Shown users should get (FigCraft design-lint, token-binder,
design2code, redraw, Tidy, Swatch; VectorCraft/PhotoCraft WASM).
  plugins.py list      registry with shipped/build-required status
  plugins.py verify    shipped => binary+manifest exist, versions agree; build-required
                       must NOT be claimed shipped anywhere in docs
  plugins.py package OUT.zip   deterministic plugin-pack zip (shipped
                       binaries+manifests+install guide) for releases
  plugins.py --fixtures
"""
import hashlib, json, sys, zipfile
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
# Builds with a known security problem (KIT-131), by SHA-256: the one
# file every release up to v0.18.0 carried, then unreleased commits.
UNSAFE = {
    "46488c844f99011f4c47c4e1a841a1b43be2af30e6da78e26f4c25a122fc655c":
        "design2code 3.2.0 (a hostile design can inject code into exports)",
    "1f04c8e8d3b0e4605a098bbc88101a2fc47687db9a29384b2d506355b8ba8fa4":
        "an unreleased design2code 3.3.0 build with the fix incomplete (17ca9c6)",
    "db4d836a29004bc24b6d21ef46fc587d1688c79cffa1c4852f2ea93af056d68c":
        "an unreleased design2code 3.3.0 build with the fix incomplete (203302f)",
    "45981eb1a4471069f825a9ded5b21ead2ccbf10052f28b3c6b84242ace13dd16":
        "an unreleased design2code 3.3.0 build with the fix incomplete (1b2e4f3)",
}
# Lowest safe version by plugin id: catches builds from old source.
SAFE_FROM = {"dev.hady.design2code": (3, 3, 0)}

def _too_old(manifest):
    """Why this manifest is below its safe version, or None. A version
    that cannot be read counts as unsafe."""
    try: m = json.loads(manifest.read_text())
    except (OSError, ValueError): return None
    need = SAFE_FROM.get(m.get("id")) if isinstance(m, dict) else None
    if not need: return None
    try: have = tuple(int(x) for x in str(m.get("version")).split("."))
    except ValueError: have = ()
    return None if have >= need else (
        f"{m['id']} {m.get('version')}, below the safe version {'.'.join(map(str, need))}")

def unsafe(root=ROOT):
    """[(path, why)] for known-unsafe plugin builds in this kit."""
    out = []
    for p in sorted((Path(root) / "figcraft-plugins").glob("*/*.wasm")):
        why = UNSAFE.get(hashlib.sha256(p.read_bytes()).hexdigest()) \
            or _too_old(p.parent / "figcraft-plugin.json")
        if why: out.append((str(p.relative_to(root)), why))
    return out

def load(root=ROOT): return json.loads((root / "plugins.json").read_text())["plugins"]

def verify(root=ROOT):
    errs = []
    for p in load(root):
        if p["status"] == "shipped":
            if not (root / p["binary"]).exists(): errs.append(f"{p['id']}: shipped but binary missing {p['binary']}")
            if not (root / p["manifest"]).exists(): errs.append(f"{p['id']}: manifest missing"); continue
            built = json.loads((root / p["manifest"]).read_text()).get("version")
            if built != p["version"]: errs.append(f"{p['id']}: plugins.json says {p['version']}, shipped manifest says {built}")
        elif p["status"] != "build-required": errs.append(f"{p['id']}: unknown status {p['status']}")
    return errs + [f"{path}: unsafe build, {why}" for path, why in unsafe(root)]

def package(out, root=ROOT):
    out = Path(out); entries = []
    for p in load(root):
        if p["status"] != "shipped": continue
        for rel in (p["manifest"], p["binary"]):
            entries.append((rel, (root / rel).read_bytes()))
    guide = ["Pick Shown plugin pack — install", ""]
    for p in load(root):
        guide.append(f"- {p['name']} {p['version']} ({p['host']}, {p['status']}): {p['install']}")
    entries.append(("INSTALL-PLUGINS.txt", ("\n".join(guide) + "\n").encode()))
    entries.append(("plugins.json", (root / "plugins.json").read_bytes()))
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for rel, data in sorted(entries):
            info = zipfile.ZipInfo(rel, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3; info.external_attr = 0o644 << 16
            info.compress_type = zipfile.ZIP_DEFLATED; z.writestr(info, data)
    return hashlib.sha256(out.read_bytes()).hexdigest()

def main():
    if "--help" in sys.argv or "-h" in sys.argv: print(__doc__); return 0
    if "--fixtures" in sys.argv:
        assert not verify(), verify()
        import tempfile
        with tempfile.TemporaryDirectory() as t:
            h1 = package(Path(t) / "a.zip"); h2 = package(Path(t) / "b.zip")
            assert h1 == h2  # deterministic
            names = zipfile.ZipFile(Path(t) / "a.zip").namelist()
            assert any(n.endswith(".wasm") for n in names) and "INSTALL-PLUGINS.txt" in names
            r = Path(t) / "kit"; (r / "d").mkdir(parents=True)
            (r / "d/x.wasm").write_bytes(b"w")
            (r / "d/m.json").write_text('{"version": "1.0.0"}')
            def drift(version, manifest="d/m.json"):
                (r / "plugins.json").write_text(json.dumps({"plugins": [{
                    "id": "x", "status": "shipped", "version": version,
                    "binary": "d/x.wasm", "manifest": manifest}]}))
                return verify(r)
            assert drift("1.0.0") == []
            assert drift("1.1.0"), "registry/manifest version drift must floor"
            assert "manifest missing" in drift("1.0.0", "d/none.json")[0]
            d = r / "figcraft-plugins/d2c"; d.mkdir(parents=True)
            (d / "own.wasm").write_bytes(b"built from old source")
            def built(version, id="dev.hady.design2code"):
                (d / "figcraft-plugin.json").write_text(json.dumps({"id": id, "version": version}))
                return unsafe(r)
            assert built("3.2.0") and built("3.2"), "old source builds are unsafe too"
            assert built("garbage"), "an unreadable version is not proof of safety"
            assert not built("3.3.0") and not built("3.10.0") and not built("1.0.0", "someone.else")
        shipped = [p for p in load() if p["status"] == "shipped"]
        print(f"ok plugins fixtures: {len(load())} registered, {len(shipped)} shipped, pack deterministic")
        return 0
    if "package" in sys.argv:
        out = sys.argv[sys.argv.index("package") + 1]
        print(out, package(out)); return 0
    if "list" in sys.argv:
        for p in load(): print(f"{p['name']} {p['version']} {p['host']} {p['status']} {p['binary']}")
        return 0
    errs = verify()
    for e in errs: print("FLOOR plugins.published:", e)
    print(f"plugins {len(load())} registered, {len(errs)} floor(s)")
    return 1 if errs else 0
if __name__ == "__main__": sys.exit(main())
