#!/usr/bin/env python3
"""Fail if public identity files still use the old kit name."""
from pathlib import Path
import argparse
import sys

ROOT = Path(__file__).resolve().parent.parent
FILES = [
    "README.md", "AGENTS.md", "llms.txt", "LICENSE", "LICENSES.md", "NOTICE",
    "get.sh", "install.sh", "tools/publish.sh", "tools/make_release.py",
    "tools/catalog.py", "tools/docs_site.py",
    ".claude-plugin/plugin.json", ".claude-plugin/marketplace.json",
    "evals/evals.schema.json", "references/rivals.json",
    "tests/package.json", "plugins-vcpc/README.md",
]
FORBIDDEN = ("E-Segments design kit", "E-Segments Kit", "esegments-design-kit")
REQUIRED = {
    "README.md": "Pick Shown",
    "LICENSE": "Copyright (c) 2026 Pick Shown",
    "NOTICE": "Pick Shown",
    "tools/publish.sh": "pick-shown",
    "get.sh": "pick-shown",
}

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.parse_args(argv)
    floors = []
    for rel in FILES:
        text = (ROOT / rel).read_text()
        for bad in FORBIDDEN:
            if bad in text:
                floors.append(f"{rel}: still contains {bad!r}")
    for rel, needle in REQUIRED.items():
        if needle not in (ROOT / rel).read_text():
            floors.append(f"{rel}: missing {needle!r}")
    if floors:
        print("PUBLIC IDENTITY FLOOR")
        print("\n".join(floors))
        return 1
    print("PUBLIC IDENTITY PASS")
    return 0

if __name__ == "__main__":
    sys.exit(main())
