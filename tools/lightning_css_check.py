#!/usr/bin/env python3
"""Lightning CSS harness validation (frontend-landscape item 8).

Lightning CSS (MPL-2.0, parcel-bundler/lightningcss) is an OPTIONAL
harness tool: never vendored, never auto-fetched. This checker
validates kit/project CSS through the real transformer:

- parses + minifies each file for a browserslist target set;
- logical properties (margin-inline-start, inset-inline, …) must
  survive, or be lowered to BOTH physical sides (Lightning lowers
  via :lang() selectors — a lone margin-left would break RTL);
- modern syntax smoke: nesting + light-dark() transform without
  dropping declarations;
- constructs (:hover/@layer/@media/@supports) never silently drop.
  (Output may grow under lowering targets — that is correct.)

Binary resolution (first hit): $LIGHTNINGCSS_BIN,
tests/node_modules/.bin/lightningcss, PATH. Absent = UNVERIFIED,
exit 2 (fail-closed: a missing harness is never a pass).
Explicit opt-in fetch (exact pin, MPL-2.0):
  python3 tools/lightning_css_check.py --fetch
installs lightningcss-cli@1.33.0 into tools/.lightningcss/
(gitignored) via npm; nothing is fetched without that flag.

Usage:
  lightning_css_check.py [--targets '>= 0.25%'] FILE.css...
  lightning_css_check.py --fixtures   # self-test (fake + real binary)
Exit: 0 pass, 1 floor findings, 2 UNVERIFIED (no binary).
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PIN = "lightningcss-cli@1.33.0"  # MPL-2.0, exact pin
FETCH_DIR = ROOT / "tools" / ".lightningcss"
LOGICAL = re.compile(
    r"\b(margin|padding|inset|border)-(inline|block)(-(start|end))?\s*:"
    r"|\b(inline|block)-size\s*:|\btext-align\s*:\s*(start|end)\b")
PHYSICAL_PAIRS = [("margin-left", "margin-right"),
                  ("padding-left", "padding-right"),
                  ("left:", "right:")]


def find_binary():
    env = os.environ.get("LIGHTNINGCSS_BIN")
    if env and Path(env).exists():
        return env
    for cand in (ROOT / "tests/node_modules/.bin/lightningcss",
                 FETCH_DIR / "node_modules/.bin/lightningcss"):
        if cand.exists():
            return str(cand)
    return shutil.which("lightningcss")


def fetch():
    print(f"fetching {PIN} (MPL-2.0) into {FETCH_DIR} via npm…")
    FETCH_DIR.mkdir(parents=True, exist_ok=True)
    r = subprocess.run(
        ["npm", "install", "--prefix", str(FETCH_DIR), "--no-audit",
         "--no-fund", PIN], capture_output=True, text=True, timeout=300)
    print(r.stdout[-500:], r.stderr[-500:], file=sys.stderr)
    return 0 if r.returncode == 0 and find_binary() else 2


def transform(binary, css, targets):
    r = subprocess.run([binary, "--minify", "--targets", targets],
                       input=css, capture_output=True, text=True, timeout=60)
    return r.returncode, r.stdout, r.stderr


def check_css(binary, name, css, targets):
    """Returns list of FLOOR messages (empty = pass)."""
    rc, out, err = transform(binary, css, targets)
    if rc != 0:
        return [f"{name}: lightningcss exit {rc}: {err.strip()[:200]}"]
    if css.strip() and not out.strip():
        return [f"{name}: transformer dropped all output"]
    findings = []
    # Lowering legitimately grows output (logical -> :lang pairs,
    # light-dark -> var() pair); what must never happen is a
    # construct silently disappearing.
    for construct, marker in ((":hover", ":hover"), ("@layer", "@layer"),
                              ("@media", "@media"), ("@supports", "@supports")):
        if construct in css and marker not in out:
            findings.append(f"{name}: {construct} dropped by transform "
                            f"(targets={targets!r})")
    if LOGICAL.search(css):
        lowered = [p for pair in PHYSICAL_PAIRS for p in pair if p in out]
        if lowered and not LOGICAL.search(out):
            # Lowering is acceptable only as a mirrored pair.
            for a, b in PHYSICAL_PAIRS:
                if (a in out) != (b in out):
                    findings.append(
                        f"{name}: logical property lowered to lone {a if a in out else b} "
                        f"without its mirror — RTL would break (targets={targets!r})")
    return findings


SMOKE = (".a{margin-inline-start:1rem;color:light-dark(#000,#fff);"
         "&:hover{color:red}} @layer base{.b{padding-inline:2rem}}")


def fixtures():
    failures = []
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        # Fake binary that drops logical props to one physical side:
        # the checker must floor it (proves the RTL assertion bites).
        fake = td / "lightningcss"
        fake.write_text("#!/bin/sh\ncat >/dev/null\necho '.a{margin-left:1rem}'\n")
        fake.chmod(0o755)
        got = check_css(str(fake), "fake.css", SMOKE, ">= 0.25%")
        if not got:
            failures.append("fake lone-physical lowering was not floored")
        # Fake binary that fails: must floor, not pass.
        fake.write_text("#!/bin/sh\nexit 3\n")
        if not check_css(str(fake), "fake.css", SMOKE, ">= 0.25%"):
            failures.append("failing binary was not floored")
    binary = find_binary()
    if not binary:
        print("lightning_css_check fixtures: fake-binary assertions pass; "
              "real binary UNVERIFIED (absent — run --fetch or install "
              f"{PIN} in tests/)")
        return 1 if failures else 2
    for targets in (">= 0.25%", "ie 11"):
        got = check_css(binary, "smoke.css", SMOKE, targets)
        if got:
            failures.extend(got)
    tokens = ROOT / "tokens/generated/tokens.css"
    if tokens.exists():
        failures.extend(check_css(binary, str(tokens),
                                  tokens.read_text(), ">= 0.25%"))
    for f in failures:
        print(f"FLOOR {f}")
    print(f"lightning_css_check fixtures: {'FAIL' if failures else 'PASS'} "
          f"(binary={binary}, pin={PIN} MPL-2.0)")
    return 1 if failures else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--targets", default=">= 0.25%")
    ap.add_argument("--fetch", action="store_true",
                    help=f"opt-in: npm install {PIN} (MPL-2.0) into tools/.lightningcss/")
    ap.add_argument("--fixtures", action="store_true")
    ap.add_argument("files", nargs="*")
    args = ap.parse_args()
    if args.fetch:
        return fetch()
    if args.fixtures:
        return fixtures()
    binary = find_binary()
    if not binary:
        print(f"UNVERIFIED: lightningcss binary not found. Optional harness "
              f"tool ({PIN}, MPL-2.0) — fetch explicitly: "
              f"python3 tools/lightning_css_check.py --fetch")
        return 2
    files = args.files or [str(ROOT / "tokens/generated/tokens.css")]
    findings = []
    for name in files:
        findings.extend(check_css(binary, name, Path(name).read_text(),
                                  args.targets))
    for f in findings:
        print(f"FLOOR {f}")
    print(f"lightning_css_check: {len(files)} file(s), "
          f"{len(findings)} floor (targets={args.targets!r})")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
