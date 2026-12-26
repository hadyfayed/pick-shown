#!/usr/bin/env python3
"""Single-source standalone guard + declared permissions for core skills.

Registries may install one SKILL.md alone. Core skills are routers into
kit helpers/tools/fetched rules, so every canonical skill carries the
same guard (full-kit link; say so if pieces are missing) and an
`allowed-tools` frontmatter line (Agent Skills / Claude Code format)
declaring what it may use without prompting. No skill pre-approves
sending: network research skills declare WebSearch/WebFetch only.

Usage: python3 tools/skill_guard.py [--check] [--root DIR]
Idempotent. Run tools/generate_mirrors.py afterwards.
"""
import argparse
import re
import sys
from pathlib import Path

GUARD = ("> **Pick Shown router** — needs kit helpers/tools/fetched rules; "
         "full kit: https://github.com/hadyfayed/pick-shown. "
         "Missing pieces? Say so, don't improvise.")
BASE = ["Read", "Grep", "Glob", "Write", "Edit"]
# Skills whose work is advice/copy only: no command execution declared.
NO_BASH = {"copywriting-voice", "legal-privacy", "pricing-packaging"}
# Skills that legitimately research live sources.
WEB = {"aso", "deploy", "exa-search", "gulf-commerce", "launch",
       "legal-privacy", "naming-clearance", "pricing-packaging",
       "seo-content-ops", "stack-router"}
KNOWN_TOOLS = set(BASE) | {"Bash", "WebSearch", "WebFetch"}


def allowed_tools(name: str) -> str:
    tools = list(BASE)
    if name not in NO_BASH:
        tools.append("Bash")
    if name in WEB:
        tools += ["WebSearch", "WebFetch"]
    return ", ".join(tools)


def render(text: str, name: str) -> str:
    if not text.startswith("---\n"):
        raise ValueError(f"{name}: no frontmatter")
    end = text.find("\n---", 4)
    if end == -1:
        raise ValueError(f"{name}: unclosed frontmatter")
    fm = [l for l in text[4:end].splitlines()
          if not l.startswith("allowed-tools:")]
    fm.append(f"allowed-tools: {allowed_tools(name)}")
    body = text[end + 4:].lstrip("\n")
    # Drop any previous guard block (single line, possibly wrapped).
    body = re.sub(r"^> \*\*Pick Shown router:\*\*.*?(?:\n>.*)*\n+",
                  "", body, flags=re.M)
    return "---\n" + "\n".join(fm) + "\n---\n\n" + GUARD + "\n\n" + body


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--root", default=str(Path(__file__).resolve().parent.parent))
    args = ap.parse_args()
    root = Path(args.root)
    skills = sorted(p for p in (root / "skills").iterdir() if p.is_dir())
    drift = []
    for skill in skills:
        md = skill / "SKILL.md"
        text = md.read_text()
        new = render(text, skill.name)
        if new != text:
            drift.append(skill.name)
            if not args.check:
                md.write_text(new)
    if drift:
        print(f"{'drift' if args.check else 'updated'}: {len(drift)} skill(s): "
              + ", ".join(drift))
        return 1 if args.check else 0
    print(f"ok: standalone guard + allowed-tools on {len(skills)} skills")
    return 0


if __name__ == "__main__":
    sys.exit(main())
