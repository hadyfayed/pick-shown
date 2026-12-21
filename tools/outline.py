#!/usr/bin/env python3
"""Skeleton reads: Python signatures / Markdown headings, on demand.

Measured 2026-12-21: tools/*.py skeleton 19.7KB vs 725KB (2.7%);
detector.py 603B vs 58.8KB. Triage/routing only — never a skill
body substitute (Floor conditions live in bodies). Generated on
demand, never committed (SUMMARIES churn lesson).

Usage: outline.py FILE... | outline.py --fixtures
"""
import argparse, ast, sys
from pathlib import Path

def outline(p):
    text = Path(p).read_text(errors="ignore")
    if str(p).endswith(".py"):
        tree = ast.parse(text)
        out = []
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                kind = "class" if isinstance(node, ast.ClassDef) else "def"
                doc = (ast.get_docstring(node) or "").splitlines()
                out.append(f"{node.lineno}: {kind} {node.name}"
                           + (f" — {doc[0]}" if doc else ""))
                if isinstance(node, ast.ClassDef):
                    for sub in node.body:
                        if isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef)):
                            out.append(f"  {sub.lineno}: def {sub.name}")
        return out
    return [f"{i}: {l}" for i, l in enumerate(text.splitlines(), 1)
            if l.startswith("#")]

def fixtures():
    here = Path(__file__).resolve().parent
    det = outline(here / "detector.py")
    ok = [("detector skeleton <2KB", sum(len(x) for x in det) < 2000),
          ("finds main", any("def main" in x for x in det)),
          ("md headings", bool(outline(here.parent / "AGENTS.md")))]
    for name, passed in ok:
        print(f"{'ok  ' if passed else 'FAIL'} {name}")
    print(f"outline fixtures: {sum(p for _, p in ok)}/{len(ok)} passed")
    return 0 if all(p for _, p in ok) else 1

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("files", nargs="*"); ap.add_argument("--fixtures", action="store_true")
    a = ap.parse_args()
    if a.fixtures: sys.exit(fixtures())
    if not a.files: ap.print_help(); sys.exit(2)
    for f in a.files:
        print(f"== {f}")
        print("\n".join(outline(f)))
