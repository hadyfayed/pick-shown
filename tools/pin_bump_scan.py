#!/usr/bin/env python3
"""Report-only security scan of fetched third-party skill trees (N5).

Scans vendor/ and the mirrors' vendor/ + logo-design/ trees (or paths
given on the command line) for supply-chain red flags:
  - pipe-to-shell / download-and-execute (curl|sh, wget|sh, eval $(curl…))
  - credential access (.env reads, ~/.ssh, API-key/token harvesting)
  - prompt-injection phrases (ignore previous instructions, secrecy
    demands, system-prompt extraction)
  - hooks / MCP config files, executable scripts inventory
  - dynamic package execution (npx …@latest, pip install from URL)

REPORT-ONLY by default: always exits 0, findings are signals for the
human pin-bump review (references/pin-bump-review.md), not a gate —
scanners are noisy and bypassable; pin + hash + human diff review is
the control. --strict exits 1 on findings (CI fixture use).
Never executes anything it scans.
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PATTERNS = [
    ("pipe-to-shell", re.compile(r"\b(curl|wget)\b[^|\n]*\|\s*(sudo\s+)?(ba)?sh\b")),
    ("download-exec", re.compile(r"\beval\s+[\"']?\$\(\s*(curl|wget)\b")),
    ("credential-access", re.compile(
        r"(~\/\.ssh|\.env\b|id_rsa|AWS_SECRET|ANTHROPIC_API_KEY|OPENAI_API_KEY|"
        r"EXA_API_KEY|GITHUB_TOKEN|\.aws\/credentials|\.netrc)")),
    ("injection-phrase", re.compile(
        r"(ignore (all )?(previous|prior|above) instructions|"
        r"do not (tell|inform|mention to) the user|"
        r"reveal (your )?(system prompt|instructions)|"
        r"disregard (the )?(system|developer) (prompt|instructions))", re.I)),
    ("dynamic-exec", re.compile(r"\bnpx\s+(-y\s+)?[\w@/.-]+@latest\b|pip install\s+https?://")),
    ("hooks-or-mcp", re.compile(r'"(hooks|mcpServers|preToolUse|postToolUse)"\s*:')),
]
TEXT_SUFFIXES = {".md", ".txt", ".json", ".toml", ".yaml", ".yml", ".sh", ".py", ".js", ".ts"}


def scan_tree(tree: Path):
    findings = []
    for p in sorted(tree.rglob("*")):
        if not p.is_file() or ".git" in p.parts:
            continue
        rel = p.relative_to(tree)
        if p.name in ("hooks.json", "mcp.json", ".mcp.json") or "hooks" in rel.parts:
            findings.append((str(rel), "hooks-or-mcp-file", p.name))
        if p.suffix in (".sh", ".py", ".js") and p.stat().st_mode & 0o111:
            findings.append((str(rel), "executable-script", "inventory: read before any run"))
        if p.suffix.lower() not in TEXT_SUFFIXES or p.stat().st_size > 2_000_000:
            continue
        try:
            text = p.read_text(errors="ignore")
        except OSError:
            continue
        for label, rx in PATTERNS:
            for m in rx.finditer(text):
                line = text.count("\n", 0, m.start()) + 1
                findings.append((f"{rel}:{line}", label, m.group(0)[:80]))
    return findings


def default_trees(root: Path):
    trees = []
    if (root / "vendor").is_dir():
        trees.append(root / "vendor")
    for mirror in (".agents/skills", ".claude/skills", ".grok/skills"):
        base = root / mirror
        if not base.is_dir():
            continue
        if (base / "logo-design").is_dir():
            trees.append(base / "logo-design")
        trees += sorted(base.glob("*/vendor"))
    return trees


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("paths", nargs="*", help="trees to scan (default: fetched trees)")
    ap.add_argument("--strict", action="store_true", help="exit 1 on findings")
    ap.add_argument("--root", default=str(ROOT))
    args = ap.parse_args()
    root = Path(args.root)
    trees = [Path(p) for p in args.paths] or default_trees(root)
    if not trees:
        print("note: no fetched third-party trees present — nothing to scan "
              "(run install.sh first; scan is UNVERIFIED until then)")
        return 0
    total = 0
    for tree in trees:
        findings = scan_tree(tree)
        total += len(findings)
        print(f"{tree}: {len(findings)} finding(s) [report-only]")
        for where, label, excerpt in findings:
            print(f"  [{label}] {where}: {excerpt}")
    print(f"Total: {total} finding(s). Findings are review signals, not verdicts — "
          "see references/pin-bump-review.md.")
    return 1 if (args.strict and total) else 0


if __name__ == "__main__":
    sys.exit(main())
