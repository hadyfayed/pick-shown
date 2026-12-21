#!/usr/bin/env python3
"""PhotoCraft jobs the ABI v1 plug-in API cannot do in-app, packaged
beside the plug-ins and labelled external.

A PhotoCraft filter plug-in sees one active layer's pixels in bands:
no other layer/document, no file access, no colour/text params. So
OG batch export and pixel-diff QA cannot be in-app plug-ins today
(see ../references/artcraft-plugins.md). These two jobs delegate to
the kit's existing tools/pc_ops.py (exact PIL work + pinned CLI for
layered files) instead of reimplementing it.

  python3 pc_jobs.py og-batch IN... --out-dir DIR [--size 1200x630]
  python3 pc_jobs.py pixel-diff A B [--expect '#0B0F13']
"""
import argparse
import subprocess
import sys
from pathlib import Path

PC_OPS = Path(__file__).resolve().parent.parent / "tools" / "pc_ops.py"


def delegate(args):
    if not PC_OPS.exists():
        print(f"error: {PC_OPS} not found (run inside the kit)", file=sys.stderr)
        return 2
    print(f"external (not an in-app plug-in): pc_ops.py {' '.join(args)}")
    return subprocess.run([sys.executable, str(PC_OPS), *args]).returncode


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="job", required=True)
    og = sub.add_parser("og-batch", help="fit images to an OG size (external)")
    og.add_argument("inputs", nargs="+")
    og.add_argument("--out-dir", required=True)
    og.add_argument("--size", default="1200x630")
    og.add_argument("--mode", default="crop", choices=["crop", "contain", "stretch"])
    og.add_argument("--bg", default="#0B0F13")
    diff = sub.add_parser("pixel-diff", help="pixel-diff QA of two images (external)")
    diff.add_argument("a")
    diff.add_argument("b")
    diff.add_argument("--expect", default=None)
    args = ap.parse_args()
    if args.job == "og-batch":
        return delegate(["fit", *args.inputs, "--out-dir", args.out_dir,
                         "--size", args.size, "--mode", args.mode, "--bg", args.bg])
    cmd = ["diff", args.a, args.b]
    if args.expect:
        cmd += ["--expect", args.expect]
    return delegate(cmd)


if __name__ == "__main__":
    raise SystemExit(main())
