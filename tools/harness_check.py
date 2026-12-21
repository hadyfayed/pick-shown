#!/usr/bin/env python3
"""Deterministic harness validation (kit-original, stdlib only).

Runs WITHOUT Playwright/axe installed — this is the gate that can run
anywhere, including CI before npm install:
  - tests/matrix.json: EN+AR (dir ltr/rtl), light+dark, >=2 viewports,
    project count = locales x themes x viewports
  - tests/package.json: devDependencies pinned EXACT (no ^ ~ ranges),
    @playwright/test + @axe-core/playwright present
  - playwright.config.ts consumes matrix.json; specs exist for
    visual/a11y/rtl and use toHaveScreenshot / AxeBuilder / dir checks
  - static fixture: lang/dir/theme hooks, data-en+data-ar pairs,
    every var(--es-*) it references exists in tokens/generated/tokens.css
  - contrast: ink-on-ground and pale-on-dark from generated CSS >= 7:1,
    accent/secondary text on ground >= 4.5:1 (AA)
Playwright/axe execution itself is a separate, pinned-env step
(tests/README.md); this checker never claims it ran.

Usage: python3 tools/harness_check.py
Exit 1 on any failure.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def luminance(hexv):
    h = hexv.lstrip("#")
    rgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    rgb = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]


def contrast(a, b):
    la, lb = luminance(a), luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def main():
    if "--help" in sys.argv or "-h" in sys.argv:
        print(__doc__); return 0
    import sys as _sys
    summary = "--summary" in _sys.argv
    def info(*a):
        if not summary: print(*a)
    errors = []
    matrix = json.loads((ROOT / "tests/matrix.json").read_text())
    locales = {l["id"]: l for l in matrix["locales"]}
    if locales.get("en", {}).get("dir") != "ltr" or locales.get("ar", {}).get("dir") != "rtl":
        errors.append("matrix: need en/ltr and ar/rtl locales")
    if set(matrix["themes"]) != {"light", "dark"}:
        errors.append("matrix: themes must be light+dark")
    if len(matrix["viewports"]) < 2:
        errors.append("matrix: need >=2 viewports")
    projects = len(matrix["locales"]) * len(matrix["themes"]) * len(matrix["viewports"])
    info(f"matrix: {len(matrix['locales'])} locales x {len(matrix['themes'])} themes "
          f"x {len(matrix['viewports'])} viewports = {projects} projects")

    pkg = json.loads((ROOT / "tests/package.json").read_text())
    deps = pkg.get("devDependencies", {})
    for name in ("@playwright/test", "@axe-core/playwright"):
        v = deps.get(name, "")
        if not re.fullmatch(r"\d+\.\d+\.\d+", v):
            errors.append(f"package.json: {name} must be exact-pinned, got {v!r}")
        else:
            info(f"pin: {name}@{v} (exact)")
    for name, v in deps.items():
        if any(c in v for c in "^~*x"):
            errors.append(f"package.json: {name}@{v} is a range, not a pin")

    config = (ROOT / "tests/playwright.config.ts").read_text()
    if "matrix.json" not in config or "toHaveScreenshot" not in config:
        errors.append("playwright.config.ts: must consume matrix.json + set screenshot defaults")
    for spec, needle in [("visual.spec.ts", "toHaveScreenshot"),
                         ("a11y.spec.ts", "AxeBuilder"),
                         ("rtl.spec.ts", "borderLeftWidth")]:
        text = (ROOT / "tests/specs" / spec).read_text()
        if needle not in text:
            errors.append(f"specs/{spec}: missing {needle}")

    fixture = (ROOT / matrix["fixture"]).read_text()
    for hook in ('lang="en"', 'dir="ltr"', "data-theme", "data-en=", "data-ar=",
                 "ltr-island", "tokens/generated/tokens.css"):
        if hook not in fixture:
            errors.append(f"fixture: missing hook {hook}")
    if len(re.findall(r"data-en=", fixture)) != len(re.findall(r"data-ar=", fixture)):
        errors.append("fixture: data-en/data-ar pairs unbalanced (EN/AR parity)")
    arabic = len(re.findall(r"[\u0600-\u06FF]", fixture))
    if arabic < 20:
        errors.append(f"fixture: only {arabic} Arabic chars — AR side is a stub")
    else:
        info(f"fixture: EN/AR pairs balanced, {arabic} Arabic chars")

    css = (ROOT / "tokens/generated/tokens.css").read_text()
    defined = set(re.findall(r"(--es-[a-z0-9-]+)\s*:", css))
    used = set(re.findall(r"var\((--es-[a-z0-9-]+)\)", fixture))
    missing = used - defined
    if missing:
        errors.append(f"fixture: undefined token vars {sorted(missing)}")
    else:
        info(f"fixture: all {len(used)} token vars defined in generated CSS")

    vals = dict(re.findall(r"(--es-[a-z0-9-]+)\s*:\s*(#[0-9A-Fa-f]{6})", css))
    pairs = [("--es-color-neutral-ink", "--es-color-neutral-ground", 7.0),
             ("--es-color-neutral-pale", "--es-color-neutral-dark", 7.0),
             ("--es-color-accent-primary-text", "--es-color-neutral-ground", 4.5),
             ("--es-color-neutral-secondary", "--es-color-neutral-ground", 4.5)]
    for fg, bg, floor in pairs:
        if fg not in vals or bg not in vals:
            errors.append(f"contrast: missing {fg} or {bg}")
            continue
        ratio = contrast(vals[fg], vals[bg])
        info(f"contrast: {fg} on {bg} = {ratio:.2f}:1 (floor {floor})")
        if ratio < floor:
            errors.append(f"contrast: {fg} on {bg} {ratio:.2f} < {floor}")

    for e in errors:
        print(f"error: {e}", file=sys.stderr)
    if errors:
        return 1
    print("ok: harness config + fixture + contrast valid "
          "(Playwright/axe execution NOT claimed — see tests/README.md)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
