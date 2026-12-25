#!/usr/bin/env python3
"""Repo-root shim: canonical upgrader is tools/kit_upgrade.py.

Single source (redundancy round v0.13.0): this file used to be a
byte-identical 39 KB copy. Release archives still ship a full
standalone kit-upgrade.py at the root — tools/make_release.py
generates it from tools/kit_upgrade.py and excludes this shim —
so the zip-alone upgrade path is unchanged. In a git clone this
shim forwards to the canonical copy; do not copy it alone.
"""
import runpy
import sys
from pathlib import Path

if __name__ == "__main__":
    target = Path(__file__).resolve().parent / "tools" / "kit_upgrade.py"
    if not target.is_file():
        sys.exit("kit-upgrade shim: tools/kit_upgrade.py missing; "
                 "use the standalone kit-upgrade.py from a release asset")
    sys.argv[0] = str(target)
    runpy.run_path(str(target), run_name="__main__")
