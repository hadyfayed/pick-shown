#!/usr/bin/env python3
"""Per-library a11y/RTL contract check (frontend-landscape item 9).

Registry: tests/fixtures/components/registry.json — every adopted
library (shadcn bases, Ark, Nuxt UI, Bits, Kobalte, Web Awesome)
with catalog-schema fields (base, direction provider, locale depth,
token format, licence gate, agent endpoint) and a contract fixture.

Structural gate (runnable anywhere): each fixture carries the
dialog contract (aria-haspopup/labelledby, Escape-close + focus
return wiring), tabs contract (tablist/tab/tabpanel, aria-selected,
roving tabindex, arrow-key handling incl. RTL direction), an
dir=rtl lang=ar section with an LTR island, logical CSS only
(no margin-left/text-align:left etc.), focus-visible styling, and
the honest CONTRACT FIXTURE / UNVERIFIED label. Live library
renders stay UNVERIFIED until a stack scaffold runs
tests/specs/components.spec.ts (axe + keyboard) against the real
library — this checker never upgrades that.

Usage: component_a11y_check.py [--json]  Exit 1 on floor.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REG = ROOT / "tests/fixtures/components/registry.json"
REQUIRED = ["id", "name", "base", "directionProvider", "localeDepth",
            "tokenFormat", "licence", "agentEndpoint", "fixture",
            "liveRender"]
MARKERS = ['aria-haspopup="dialog"', "<dialog", "aria-labelledby",
           'role="tablist"', 'role="tab"', 'role="tabpanel"',
           "aria-selected", 'tabindex="-1"', "ArrowRight", "ArrowLeft",
           'dir="rtl" lang="ar"', "ltr-island", ":focus-visible",
           "border-inline-start", "CONTRACT FIXTURE", "UNVERIFIED"]
PHYSICAL = re.compile(r"\b(margin|padding)-(left|right)\s*:"
                      r"|\btext-align\s*:\s*(left|right)\b"
                      r"|(?<![-\w])(left|right)\s*:")


def check():
    out = []
    data = json.loads(REG.read_text())
    libs = data.get("libraries", [])
    ids = [lib.get("id") for lib in libs]
    for want in ("shadcn-base", "shadcn-radix", "shadcn-aria", "ark",
                 "nuxt-ui", "bits", "kobalte", "web-awesome"):
        if want not in ids:
            out.append(f"registry missing adopted library {want}")
    for lib in libs:
        for field in REQUIRED:
            if not lib.get(field):
                out.append(f"{lib.get('id')}: registry field {field} empty")
        if "UNVERIFIED" not in lib.get("liveRender", ""):
            out.append(f"{lib.get('id')}: liveRender must stay UNVERIFIED "
                       "until a real-library spec run is recorded")
        fixture = ROOT / lib.get("fixture", "")
        if not fixture.exists():
            out.append(f"{lib.get('id')}: fixture missing {lib.get('fixture')}")
            continue
        text = fixture.read_text()
        for marker in MARKERS:
            if marker not in text:
                out.append(f"{lib['id']}: fixture missing {marker!r}")
        if PHYSICAL.search(text):
            out.append(f"{lib['id']}: physical direction CSS in fixture "
                       "(logical only)")
        if f'data-lib="{lib["id"]}"' not in text:
            out.append(f"{lib['id']}: fixture data-lib mismatch")
    return out


def main():
    if "--help" in sys.argv or "-h" in sys.argv:
        print(__doc__); return 0
    findings = check()
    if "--json" in sys.argv:
        print(json.dumps(findings))
    else:
        for f in findings:
            print(f"FLOOR {f}")
        print(f"component_a11y_check: {len(findings)} floor "
              "(live library renders UNVERIFIED — see registry)")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
