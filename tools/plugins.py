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
# Shipped builds with a known security problem, by SHA-256.
UNSAFE = {"46488c844f99011f4c47c4e1a841a1b43be2af30e6da78e26f4c25a122fc655c":
          "design2code 3.2.0 (KIT-131: a hostile design can inject code into exports)"}

def unsafe(root=ROOT):
    """[(path, why)] for known-unsafe plugin builds in this kit."""
    return [(str(p.relative_to(root)), UNSAFE[h])
            for p in sorted((Path(root) / "figcraft-plugins").glob("*/*.wasm"))
            for h in [hashlib.sha256(p.read_bytes()).hexdigest()] if h in UNSAFE]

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
