#!/usr/bin/env python3
"""Run every kit tool's own self-tests in parallel; exit 1 if any fail.

Why: tools ship `--fixtures`, but CI only ran the ones it named, so
five broken suites sat behind a green check (2026-12-30). Suites are
discovered from source, never listed: a new tool with `--fixtures` is
covered the day it lands.

Discovered: tools/*.py and skills/*/bin/*.py mentioning `--fixtures`
or `--selftest`, plus the tools whose verb is `selftest`.
UNVERIFIED = an optional binary or Pillow is absent; it is printed by
name and does not fail the run.

Usage: selftest_all.py [--jobs N] [--timeout SECONDS] [--list] [--fixtures]
Exit: 0 all pass (UNVERIFIED named), 1 any failure or timeout, 2 usage.
"""
import argparse, os, re, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# Only these may answer "UNVERIFIED"; from any other suite exit 2 is a
# usage error, i.e. a self-test that no longer runs at all.
OPTIONAL_BINARY = {"lightning_css_check.py"}


def discover(root):
    """[(relative path, args)] for every script that has a self-test."""
    found = []
    for p in sorted([*root.glob("tools/*.py"), *root.glob("skills/*/bin/*.py")]):
        if p.name == Path(__file__).name:
            continue
        # A skill may carry a byte-identical copy of a tool (its
        # fixtures live under tools/): one run covers both.
        twin = root / "tools" / p.name
        if p != twin and twin.is_file() and twin.read_bytes() == p.read_bytes():
            continue
        text = p.read_text(encoding="utf-8", errors="replace")
        if "--fixtures" in text:
            args = ["--fixtures"]
        elif "--selftest" in text:
            args = ["--selftest"]
        elif re.search(r"add_parser\(\s*[\"']selftest[\"']", text):
            args = ["selftest"]
        else:
            continue
        found.append((str(p.relative_to(root)), args))
    return found


def classify(rel, code, out):
    if code == 0:
        return "pass"
    if code == 2 and Path(rel).name in OPTIONAL_BINARY:
        return "unverified"
    # Pillow is an opt-in proof dep (install.sh --with-deps); CI has it.
    if re.search(r"No module named '(PIL)(\.\w+)?'", out):
        return "unverified"
    return "FAIL"


def run_one(root, suite, timeout):
    rel, args = suite
    start = time.monotonic()
    try:
        r = subprocess.run([sys.executable, rel, *args], cwd=root, text=True,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           stdin=subprocess.DEVNULL, timeout=timeout)
        code, out = r.returncode, r.stdout
    except subprocess.TimeoutExpired:
        code, out = 1, f"timed out after {timeout}s"
    return rel, classify(rel, code, out), code, out, time.monotonic() - start


def run_all(root, jobs, timeout):
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        return list(pool.map(lambda s: run_one(root, s, timeout), discover(root)))


def report(results):
    for rel, status, code, out, _ in results:
        if status == "FAIL":
            print(f"FAIL {rel} (exit {code})")
            lines = out.strip().splitlines()
            marked = [l for l in lines if re.search(r"\bFAIL|Error\b", l)]
            for line in (marked[:8] or lines[-8:]):
                print(f"    {line[:200]}")
        elif status == "unverified":
            print(f"UNVERIFIED {rel}: {(out.strip().splitlines() or [''])[-1][:160]}")
    count = lambda s: sum(r[1] == s for r in results)
    slow = max(results, key=lambda r: r[4], default=None)
    print(f"selftest_all: {count('pass')} passed, {count('FAIL')} failed, "
          f"{count('unverified')} unverified of {len(results)}"
          + (f" (slowest {slow[0]} {slow[4]:.1f}s)" if slow else ""))
    return 1 if count("FAIL") or not results else 0


def fixtures():
    import contextlib, io
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "tools").mkdir()
        (root / "skills/a/bin").mkdir(parents=True)
        body = "import sys, time\n# --fixtures\n"
        for name, code in (("good", "sys.exit(0)"), ("bad", "print('FAIL x'); sys.exit(1)"),
                           ("usage", "sys.exit(2)"), ("hang", "time.sleep(30)"),
                           ("lightning_css_check", "print('no binary'); sys.exit(2)")):
            (root / f"tools/{name}.py").write_text(body + code + "\n")
        (root / "tools/needs_pillow.py").write_text(body + "import PIL_absent as PIL\n")
        (root / "skills/a/bin/good.py").write_bytes(
            (root / "tools/good.py").read_bytes())
        (root / "tools/untested.py").write_text("print('no self-test')\n")
        (root / "skills/a/bin/lint.py").write_text(
            "import sys\nsys.exit(sys.argv[1] != '--selftest')\n")
        results = run_all(root, 4, 2)
        got = {Path(r[0]).stem: r[1] for r in results}
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = report(results)
            green = report([r for r in results if r[1] != "FAIL"])
            empty = report([])
        checks = {
            "statuses": got == {"good": "pass", "bad": "FAIL", "usage": "FAIL",
                                "hang": "FAIL", "lightning_css_check": "unverified",
                                "lint": "pass", "needs_pillow": "FAIL"},
            "identical skill copy runs once":
                [r[0] for r in results if r[0].endswith("good.py")] == ["tools/good.py"],
            "missing Pillow is unverified, other modules fail":
                classify("x.py", 1, "ModuleNotFoundError: No module named 'PIL'") == "unverified"
                and classify("x.py", 1, "ModuleNotFoundError: No module named 'yaml'") == "FAIL",
            "any failure exits 1": code == 1,
            "unverified alone exits 0": green == 0,
            "nothing discovered is not a pass": empty == 1,
            "failure output shown": "FAIL x" in out.getvalue(),
        }
    for name, ok in checks.items():
        print(("ok   " if ok else "FAIL ") + name)
    print(f"selftest_all fixtures: {sum(checks.values())}/{len(checks)} passed")
    return 0 if all(checks.values()) else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--jobs", type=int, default=min(4, os.cpu_count() or 1))
    ap.add_argument("--timeout", type=int, default=120, help="seconds per suite")
    ap.add_argument("--list", action="store_true", help="print suites, run nothing")
    ap.add_argument("--fixtures", action="store_true", help="test this runner")
    a = ap.parse_args()
    if a.fixtures:
        return fixtures()
    if a.list:
        for rel, args in discover(ROOT):
            print(rel, *args)
        return 0
    return report(run_all(ROOT, max(1, a.jobs), a.timeout))


if __name__ == "__main__":
    sys.exit(main())
