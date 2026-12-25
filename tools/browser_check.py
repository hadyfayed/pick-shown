#!/usr/bin/env python3
"""Tiered browser checks: cheapest tier that can answer wins.

Tier 0 (no browser, 0 MB): stdlib DOM summary — title/lang/dir, headings,
  links, images alt, form controls. Answers nav/copy/structure questions.
Tier 1 (agent-browser CLI, Apache-2.0, opt-in fetch): interactive
  accessibility snapshot with refs (~2k tok on a full marketing page vs
  ~4.6k Playwright aria snapshot, ~7k raw HTML), click by role/ref,
  screenshot, vitals. Chrome footprint is NOT smaller (~414 MB installed);
  the saving is token output + zero MCP schema tax. Attach to existing
  Chrome (--cdp) where present instead of downloading another.
Tier 2 (Playwright + axe, existing tools/axe_perf.py + tests/): CI visual
  matrix, axe, perf budgets. Deterministic; keep for gates.

Usage:
  browser_check.py SITE_OR_FILE [--tier 0|1] [--snapshot] [--shot OUT.png]
                   [--click-role checkbox --click-name "Yearly billing"]
                   [--expect-text "$190"]
Exit 0 pass, 1 expectation failed, 2 UNVERIFIED (tier 1 tool missing).
Wired into detector as checker `browser` (tier-0 INFO signal;
structural floors stay with seo/launch/frontend). --fixtures self-test.
"""
import argparse, re, shutil, subprocess, sys, tempfile
from html.parser import HTMLParser
from pathlib import Path


class Dom(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = ""; self.lang = ""; self.dir = ""
        self.headings = []; self.links = 0; self.imgs = 0; self.no_alt = 0
        self.controls = 0; self._tag = None; self._buf = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "html":
            self.lang = a.get("lang", ""); self.dir = a.get("dir", "")
        if tag == "a" and a.get("href"):
            self.links += 1
        if tag == "img":
            self.imgs += 1
            if not a.get("alt"):
                self.no_alt += 1
        if tag in ("input", "button", "select", "textarea"):
            self.controls += 1
        if tag in ("title", "h1", "h2"):
            self._tag, self._buf = tag, []

    def handle_data(self, data):
        if self._tag:
            self._buf.append(data)

    def handle_endtag(self, tag):
        if tag == self._tag:
            text = " ".join("".join(self._buf).split())
            if tag == "title":
                self.title = text
            elif text:
                self.headings.append(f"{tag}:{text[:80]}")
            self._tag = None


def tier0(src):
    p = Path(src)
    if p.is_dir():
        p = p / "index.html"
    d = Dom(); d.feed(p.read_text(encoding="utf-8", errors="replace"))
    out = [f"title: {d.title}", f"lang/dir: {d.lang}/{d.dir or 'ltr'}",
           f"links:{d.links} imgs:{d.imgs} no-alt:{d.no_alt} controls:{d.controls}"]
    out += d.headings[:12]
    return "\n".join(out)


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    return r.returncode, (r.stdout + r.stderr).strip()


def tier1(src, args):
    exe = shutil.which("agent-browser")
    if not exe:
        print("UNVERIFIED: agent-browser not installed "
              "(npm i -g agent-browser@0.45.1 && agent-browser install; "
              "or attach existing Chrome with --cdp)")
        return 2
    url = src if re.match(r"https?://", src) else Path(src).resolve().as_uri()
    if Path(src).is_dir():
        url = (Path(src) / "index.html").resolve().as_uri()
    try:
        code, out = run([exe, "open", url])
        print(out.splitlines()[-2] if len(out.splitlines()) > 1 else out)
        if args.click_role:
            code, out = run([exe, "find", "role", args.click_role, "click",
                             "--name", args.click_name or ""])
            print(out)
            if code:
                return 1
        if args.expect_text:
            code, out = run([exe, "get", "text", "body"])
            ok = args.expect_text in out
            print(f"expect {args.expect_text!r}: {'ok' if ok else 'MISSING'}")
            if not ok:
                return 1
        if args.snapshot:
            code, out = run([exe, "snapshot", "-i"])
            print(out)
            print(f"[snapshot {len(out.encode())} bytes ~{len(out.encode())//4} tok]")
        if args.shot:
            code, out = run([exe, "screenshot", args.shot])
            print(out)
        return 0
    finally:
        run([exe, "close"])


def fixtures():
    cases = []
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "index.html"
        p.write_text('<html lang="en"><head><title>T</title></head>'
                     '<body><h1>Hi</h1><img src="a.png">'
                     '<img src="b.png" alt="b"><a href="/">x</a>'
                     '<button>go</button></body></html>')
        out = tier0(td)
        cases.append(("tier0 title/lang", "title: T" in out
                      and "lang/dir: en/ltr" in out))
        cases.append(("tier0 counts", "links:1" in out and "imgs:2" in out
                      and "no-alt:1" in out and "controls:1" in out))
        cases.append(("tier0 headings", "h1:Hi" in out))
    ok = True
    for name, passed in cases:
        print(f"{'ok  ' if passed else 'FAIL'} {name}"); ok = ok and passed
    print(f"browser_check fixtures: {sum(p for _, p in cases)}/{len(cases)}")
    return 0 if ok else 1


def main():
    if "--fixtures" in sys.argv:
        return fixtures()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("src")
    ap.add_argument("--tier", type=int, default=0, choices=[0, 1])
    ap.add_argument("--snapshot", action="store_true")
    ap.add_argument("--shot")
    ap.add_argument("--click-role")
    ap.add_argument("--click-name")
    ap.add_argument("--expect-text")
    a = ap.parse_args()
    if a.tier == 0 and not (a.snapshot or a.shot or a.click_role):
        print(tier0(a.src)); return 0
    return tier1(a.src, a)


if __name__ == "__main__":
    sys.exit(main())
