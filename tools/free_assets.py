#!/usr/bin/env python3
"""Free-assets registry router + licence checker (kit-original).

Registry: references/free-assets.json (primary-source checked 2026-12-21).
Manifest: <project>/assets-manifest.json  {"assets":[{file,source,licence,
attribution,source_url,mode,what_studied,similarity,ownable_mark}]}
mode: shipped | reference-only | derivative. Reference-only assets must
never ship as-is; derivatives carry attribution/share-alike labels.

Detector wiring (parent): import free_assets; findings = check_project(path)
-> list of (severity, code, message); severity 'floor' blocks.
CLI: list|search <need>|recommend <need>|manifest|check <project>|fixtures
Exit: check 1 on any floor finding, else 0. No network, stdlib only.
"""
import argparse, hashlib, json, os, re, sys, tempfile
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
REG = KIT / "references" / "free-assets.json"
IMG = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg", ".avif", ".mp4", ".woff", ".woff2", ".ttf", ".otf"}
SKIP = {"node_modules", ".git", "__pycache__", "vendor"}
HOTLINK = re.compile(r"""(?:(?:src|href)\s*=\s*["']|url\(\s*["']?)(https?://(?:images\.unsplash\.com|cdn\.pixabay\.com|images\.pexels\.com|source\.unsplash\.com)[^"')\s]*)""", re.I)
ATTR_REQUIRED = ("required", "with visible credit", "with attribution", "every use", "cc by", "odbl")
NO_REDISTRIBUTE = ("no ", "NO", "never", "only")


def load_registry(path=REG):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def by_id(reg):
    return {e["id"]: e for e in reg["entries"]}


def search(reg, need):
    need = need.lower()
    hits = [e for e in reg["entries"] if need in " ".join(e["needs"]).lower()
            or need in e["name"].lower() or need in e["id"]]
    return sorted(hits, key=lambda e: (e["rank"], e["id"]))


def recommend(reg, need):
    """Licence-safe order: own first, CC0/ISC/OFL, filtered, conditional last."""
    return [e for e in search(reg, need) if e["verdict"] != "avoid-default"]


def manifest_entry(source_id, file, reg=None, mode="shipped", **kw):
    reg = reg or load_registry()
    src = by_id(reg).get(source_id)
    if not src:
        raise KeyError(f"unknown source {source_id!r}; run: free_assets.py list")
    e = {"file": file, "source": source_id, "licence": src["licence"],
         "attribution": kw.pop("attribution", ""), "source_url": kw.pop("source_url", src["url"]),
         "licence_url": src["licence_url"], "mode": mode,
         "redistribute_in_kit_or_template": src["redistribute_in_kit_or_template"]}
    e.update(kw)
    return e


def _sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def check_project(project, reg=None, template=False):
    """Return [(severity, code, message)]. Floor = must fix before ship."""
    reg = reg or load_registry(); sources = by_id(reg)
    root = Path(project); findings = []
    mpath = root / "assets-manifest.json"
    entries = []
    if mpath.is_file():
        try:
            entries = json.loads(mpath.read_text(encoding="utf-8")).get("assets", [])
        except Exception as ex:
            findings.append(("floor", "manifest-unparseable", f"assets-manifest.json: {ex}"))
    recorded = {}
    for e in entries:
        f = e.get("file", ""); recorded[f] = e
        src = sources.get(e.get("source", ""))
        if not src:
            findings.append(("floor", "unknown-source", f"{f}: source {e.get('source')!r} not in registry"))
            continue
        if not e.get("licence"):
            findings.append(("floor", "missing-licence", f"{f}: no licence recorded"))
        attr = (src["attribution"] + " " + src["commercial"]).lower()
        if any(k in attr for k in ATTR_REQUIRED) and not e.get("attribution"):
            findings.append(("floor", "missing-attribution", f"{f}: {src['name']} requires attribution, none recorded"))
        if src["verdict"] == "avoid-default" and e.get("mode", "shipped") == "shipped":
            findings.append(("floor", "avoid-default-shipped", f"{f}: {src['name']} is avoid-default; per-item proof required"))
        if template and e.get("mode", "shipped") == "shipped" and \
                src["redistribute_in_kit_or_template"].strip().lower().startswith(("no", "never")):
            findings.append(("floor", "redistribution-banned", f"{f}: {src['name']} may not be redistributed in kit/template"))
        # reference-board discipline
        if e.get("mode") == "reference-only":
            if not e.get("what_studied"):
                findings.append(("floor", "reference-missing-record", f"{f}: reference-only needs what_studied (composition/anatomy/palette/lighting/style)"))
            shipped = root / f
            # reference file present in a shipped tree (not under reference/ or refs/)
            if shipped.is_file() and not any(part in ("reference", "refs", "reference-board") for part in Path(f).parts):
                findings.append(("floor", "reference-shipped-as-is", f"{f}: reference-only asset sits in shipped tree; move under reference/ or remove"))
            if e.get("sha256") and shipped.is_file() and _sha(shipped) == e["sha256"] and e.get("also_shipped_as"):
                findings.append(("floor", "reference-shipped-as-is", f"{f}: shipped copy is byte-identical to reference"))
        if e.get("mode") == "derivative" and not (e.get("attribution") or e.get("share_alike")):
            findings.append(("floor", "derivative-unlabelled", f"{f}: derivative needs attribution and/or share_alike label"))
        sim = e.get("similarity")
        if isinstance(sim, (int, float)):
            if e.get("ownable_mark") and sim >= 0.85:
                findings.append(("floor", "too-close-ownable-mark", f"{f}: similarity {sim:.3f} >= 0.85 vs reference; not ownable as a mark"))
            elif sim >= 0.92:
                findings.append(("floor", "too-close-derivative", f"{f}: similarity {sim:.3f} >= 0.92; treat as derivative, label + licence it"))
    # unrecorded asset files
    for p in sorted(root.rglob("*")):
        if any(part in SKIP for part in p.parts) or not p.is_file() or p.suffix.lower() not in IMG:
            continue
        rel = str(p.relative_to(root))
        if rel not in recorded and not any(part in ("reference", "refs", "reference-board") for part in Path(rel).parts):
            findings.append(("floor", "unlicensed-asset", f"{rel}: asset file with no manifest record"))
    # permanent hotlinks banned by Pixabay / deprecated Unsplash Source
    for p in sorted(root.rglob("*")):
        # skip non-files: a directory (or broken symlink) named e.g.
        # index.md / page.html is not a readable source file
        if any(part in SKIP for part in p.parts) or not p.is_file() or p.suffix.lower() not in {".html", ".css", ".md", ".jsx", ".tsx", ".vue"}:
            continue
        for m in HOTLINK.finditer(p.read_text(encoding="utf-8", errors="ignore")):
            findings.append(("floor", "permanent-hotlink", f"{p.relative_to(root)}: hotlinked stock URL {m.group(1)[:80]}; download+self-host with record (Unsplash API hotlink+attribution is the only exception, record it)"))
    return findings


def similarity_iou(a_mask, b_mask):
    """IoU of two boolean masks (lists/sets of (x,y) or flat bools)."""
    A, B = set(a_mask), set(b_mask)
    return len(A & B) / len(A | B) if (A | B) else 1.0


def fixtures():
    reg = load_registry(); ok = []
    assert len(reg["entries"]) >= 20; ok.append(f"registry {len(reg['entries'])} entries")
    for e in reg["entries"]:
        for k in reg["fields"]:
            assert k in e, (e["id"], k)
    ok.append("all entries carry all fields")
    rec = recommend(reg, "illustration")
    assert rec[0]["id"].startswith("own-"), rec[0]["id"]
    assert all(e["verdict"] != "avoid-default" for e in rec)
    ok.append(f"recommend illustration: own first ({rec[0]['id']}), {len(rec)} options")
    assert search(reg, "photo") and search(reg, "font") and search(reg, "icon")
    ok.append("search photo/font/icon non-empty")
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "hero.svg").write_text("<svg/>")
        (root / "index.html").write_text('<img src="https://cdn.pixabay.com/photo/x.jpg">')
        f = check_project(root, reg)
        codes = {c for _, c, _ in f}
        assert "unlicensed-asset" in codes and "permanent-hotlink" in codes, codes
        ok.append(f"dirty project floored: {sorted(codes)}")
        # clean project: own asset + attributed storyset + reference board
        (root / "index.html").write_text("<p>hi</p>")
        (root / "reference").mkdir(); (root / "reference" / "ref.svg").write_text("<svg/>")
        entries = [manifest_entry("own-vc-pc", "hero.svg", reg),
                   manifest_entry("storyset", "scene.svg", reg, attribution="Illustration by Storyset"),
                   manifest_entry("undraw", "reference/ref.svg", reg, mode="reference-only",
                                  what_studied="composition,palette", similarity=0.31)]
        (root / "scene.svg").write_text("<svg/>")
        (root / "assets-manifest.json").write_text(json.dumps({"assets": entries}))
        # non-files with source/asset suffixes must be skipped, not crash
        (root / "index.md").mkdir(); (root / "page.html").mkdir()
        (root / "img.svg").mkdir()
        try:
            (root / "broken.md").symlink_to(root / "nope.md")
        except OSError:
            pass
        f = check_project(root, reg)
        assert not f, f
        ok.append("clean project (own+attributed+reference) passes")
        ok.append("directories/broken symlink named index.md/page.html/img.svg skipped, no crash")
        # reference shipped as-is + too-close mark + missing attribution
        entries[1]["attribution"] = ""
        entries.append(manifest_entry("pixabay", "copy.jpg", reg, mode="reference-only"))
        entries.append(manifest_entry("own-vc-pc", "mark.svg", reg, similarity=0.91, ownable_mark=True))
        (root / "copy.jpg").write_bytes(b"x"); (root / "mark.svg").write_text("<svg/>")
        (root / "assets-manifest.json").write_text(json.dumps({"assets": entries}))
        codes = {c for _, c, _ in check_project(root, reg)}
        assert {"missing-attribution", "reference-shipped-as-is", "reference-missing-record", "too-close-ownable-mark"} <= codes, codes
        ok.append(f"reference/attribution/similarity floors fire: {sorted(codes)}")
        # template redistribution
        entries = [manifest_entry("undraw", "scene.svg", reg)]
        (root / "assets-manifest.json").write_text(json.dumps({"assets": entries}))
        codes = {c for _, c, _ in check_project(root, reg, template=True)}
        assert "redistribution-banned" in codes, codes
        ok.append("template redistribution floor fires (unDraw in template)")
    with tempfile.TemporaryDirectory() as td:
        root = Path(td); (root / "assets-manifest.json").mkdir()
        (root / "index.md").mkdir()
        assert check_project(root, reg) == []
        ok.append("assets-manifest.json as directory skipped, no crash")
    assert abs(similarity_iou({(0, 0), (1, 0)}, {(0, 0), (2, 0)}) - 1/3) < 1e-9
    ok.append("similarity_iou exact on known masks")
    for line in ok:
        print("ok -", line)
    print(f"fixtures: {len(ok)}/{len(ok)} pass")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    if "--fixtures" in (argv if argv is not None else sys.argv[1:]): return fixtures()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list"); sub.add_parser("fixtures")
    for name in ("search", "recommend"):
        p = sub.add_parser(name); p.add_argument("need")
    p = sub.add_parser("manifest"); p.add_argument("source"); p.add_argument("file")
    p.add_argument("--mode", default="shipped", choices=["shipped", "reference-only", "derivative"])
    p.add_argument("--attribution", default=""); p.add_argument("--source-url", default="")
    p.add_argument("--what-studied", default="")
    p = sub.add_parser("check"); p.add_argument("project"); p.add_argument("--template", action="store_true")
    a = ap.parse_args(argv); reg = load_registry()
    if a.cmd == "fixtures":
        return fixtures()
    if a.cmd in ("list", "search", "recommend"):
        rows = reg["entries"] if a.cmd == "list" else (search if a.cmd == "search" else recommend)(reg, a.need)
        for e in sorted(rows, key=lambda x: (x["rank"], x["id"])):
            print(f"[{e['rank']}] {e['id']:<24} {e['verdict']:<16} {e['licence'][:52]:<52} attr:{e['attribution'][:34]}")
        print(f"{len(rows)} sources")
        return 0
    if a.cmd == "manifest":
        kw = {"attribution": a.attribution}
        if a.source_url: kw["source_url"] = a.source_url
        if a.what_studied: kw["what_studied"] = a.what_studied
        print(json.dumps(manifest_entry(a.source, a.file, reg, mode=a.mode, **kw), indent=1, ensure_ascii=False))
        return 0
    if a.cmd == "check":
        findings = check_project(a.project, reg, template=a.template)
        for sev, code, msg in findings:
            print(f"{sev}: {code}: {msg}")
        print(f"check: {len(findings)} floor finding(s)")
        return 1 if findings else 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
