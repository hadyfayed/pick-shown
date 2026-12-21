#!/usr/bin/env python3
"""Headless proof for plugins-vcpc against the pinned apps.

  VECTORCRAFT_CLI=... PHOTOCRAFT_CLI=... python3 test_headless.py

CLIs are found via $VECTORCRAFT_CLI/$PHOTOCRAFT_CLI, kit apps/**, or
PATH. A missing app is a labelled SKIP, not a pass. Fixtures are
generated in a temp dir; nothing in the kit is modified. Pixel checks
use PIL when present, else are labelled skipped.
"""
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
KIT = HERE.parent
RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append((name, ok))
    print(f"{'PASS' if ok else 'FAIL'} {name} {detail}".rstrip())


def find_cli(env, name):
    if os.environ.get(env):
        return os.environ[env]
    hits = sorted(KIT.glob(f"apps/**/{name}"))
    if hits:
        return str(hits[0])
    return shutil.which(name)


def run(cmd, env_extra=None):
    env = {**os.environ, **(env_extra or {})}
    p = subprocess.run(cmd, capture_output=True, text=True, env=env)
    return p.returncode, p.stdout + p.stderr


def write_png(path, w, h, pixels):
    raw = b"".join(b"\x00" + b"".join(struct.pack("4B", *pixels[y * w + x]) for x in range(w))
                   for y in range(h))

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))

    path.write_bytes(b"\x89PNG\r\n\x1a\n"
                     + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
                     + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def vc_tests(vc, tmp):
    mark = tmp / "mark.svg"
    mark.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">'
        '<rect x="10" y="10" width="80" height="80" fill="#0B0F13"/>'
        '<circle cx="50" cy="50" r="20" fill="#5E9660"/>'
        '<rect x="48" y="48" width="1" height="1" fill="#5E9660"/></svg>')
    env = {"VECTORCRAFT_NO_PREFS": "1"}
    tools = str(HERE / "dist" / "vc-mark-tools.wasm")
    report = str(HERE / "dist" / "vc-mark-report.wasm")
    out_doc = tmp / "ladder.vectorcraft"
    rc, out = run([vc, "run", "--in", str(mark),
                   "--cmd", "plugin.inspect", "--params", json.dumps({"path": tools}),
                   "--cmd", "plugin.install", "--params", json.dumps({"path": tools}),
                   "--cmd", "plugin.install", "--params", json.dumps({"path": report}),
                   "--cmd", "select.all",
                   "--cmd", "plugin.dev.esegments.mark-tools.trace_qa",
                   "--params", json.dumps({"params": {"minArea": 4}}),
                   "--cmd", "plugin.dev.esegments.mark-tools.mark_ladder",
                   "--params", json.dumps({"params": {"sizes": [16, 32], "gap": 16}}),
                   "--export", str(out_doc)], env)
    check("vc install+run exit", rc == 0, f"rc={rc}")
    check("vc trace-qa notice",
          "Trace QA: 3 objects, 12 anchors, 3 subpaths (0 open), 1 tiny <4pt2, "
          "2 colours #5E9660x2 #0B0F13x1" in out)
    check("vc mark-ladder notice", "Mark ladder: 2 sizes (16/32)" in out)
    doc = out_doc.read_text(errors="replace") if out_doc.exists() else ""
    check("vc ladder copies in document", "ladder-16" in doc and "ladder-32" in doc)
    rep = tmp / "mark.markmd"
    rc, out = run([vc, "run", "--in", str(mark),
                   "--cmd", "plugin.install", "--params", json.dumps({"path": report}),
                   "--cmd", "document.export",
                   "--params", json.dumps({"format": "plugin.dev.esegments.mark-report",
                                            "path": str(rep)})], env)
    text = rep.read_text() if rep.exists() else ""
    check("vc exporter report", rc == 0 and "#0B0F13" in text and "#5E9660" in text and "#FBB03B" not in text,
          text.replace("\n", " ")[:160] if text else out[:200])


def pc_tests(pc, tmp):
    src = tmp / "in.png"
    plate, sage, white = (11, 15, 19, 255), (94, 150, 96, 255), (255, 255, 255, 255)
    write_png(src, 4, 2, [plate, sage, white, plate, sage, plate, white, sage])
    out_png = tmp / "out.png"
    params = {"id": "dev.esegments.exact-recolour",
              "params": {"fromR": 11, "fromG": 15, "fromB": 19,
                         "toR": 255, "toG": 0, "toB": 0, "tolerance": 0}}
    rc, out = run([pc, "run", str(src),
                   "--cmd", "plugin.install",
                   "--params", json.dumps({"path": str(HERE / "dist" / "pc-exact-recolour.wasm")}),
                   "--cmd", "plugin.list",
                   "--cmd", "plugin.run", "--params", json.dumps(params),
                   "--out", str(out_png)])
    check("pc install+run exit", rc == 0 and out_png.exists(), f"rc={rc} {out[:160]}")
    check("pc plugin.list shows recolour", "dev.esegments.exact-recolour" in out)
    try:
        from PIL import Image
        px = list(Image.open(out_png).convert("RGBA").getdata())
        check("pc exact recolour pixels",
              px == [(255, 0, 0, 255), sage, white, (255, 0, 0, 255),
                     sage, (255, 0, 0, 255), white, sage], str(px[:4]))
    except ImportError:
        print("SKIP pc pixel check (PIL absent)")
    # External jobs (not in-app plug-ins): OG batch + pixel-diff.
    og_dir = tmp / "og"
    rc, out = run([sys.executable, str(HERE / "pc_jobs.py"), "og-batch", str(src),
                   "--out-dir", str(og_dir), "--size", "1200x630"])
    og = list(og_dir.glob("*.png")) if og_dir.exists() else []
    ok = rc == 0 and len(og) == 1
    if ok:
        try:
            from PIL import Image
            ok = Image.open(og[0]).size == (1200, 630)
        except ImportError:
            pass
    check("pc og-batch (external pc_ops)", ok, out.strip().splitlines()[-1][:160] if out.strip() else "")
    rc, out = run([sys.executable, str(HERE / "pc_jobs.py"), "pixel-diff",
                   str(out_png), str(out_png)])
    check("pc pixel-diff identical (external pc_ops)", rc == 0, out.strip()[:160])


def main():
    vc = find_cli("VECTORCRAFT_CLI", "vectorcraft-cli")
    pc = find_cli("PHOTOCRAFT_CLI", "photocraft-cli")
    with tempfile.TemporaryDirectory(prefix="vcpc-test-") as td:
        tmp = Path(td)
        if vc:
            print(f"vectorcraft-cli: {vc}")
            vc_tests(vc, tmp)
        else:
            print("SKIP vc tests (vectorcraft-cli absent; opt-in fetch, see README)")
        if pc:
            print(f"photocraft-cli: {pc}")
            pc_tests(pc, tmp)
        else:
            print("SKIP pc tests (photocraft-cli absent; opt-in fetch, see README)")
    failed = [n for n, ok in RESULTS if not ok]
    print(f"{len(RESULTS) - len(failed)}/{len(RESULTS)} checks passed")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
