#!/usr/bin/env python3
"""Regenerate COMMANDS.md (FigCraft cheatsheet) from the installed CLI.

Uses $FIGCRAFT_CLI if set, else `figcraft-cli` on PATH. Writes
COMMANDS.md beside this skill's SKILL.md only (single canonical copy;
mirrors are generated from it). Stdlib only.
"""
import os, shutil, subprocess, sys
from pathlib import Path

CLI = os.environ.get("FIGCRAFT_CLI") or shutil.which("figcraft-cli")
if not CLI:
    sys.exit("figcraft-cli not found: put it on PATH or set FIGCRAFT_CLI")
# command list kept in sync with COMMANDS.md header count
WANT = """node.create node.get node.set node.find object.rename select.set
page.list page.add page.rename page.select page.setBackground
variable.createCollection variable.create variable.bind variable.list
variable.export variable.suggest inspect.contrast inspect.code
component.create instance.create edit.duplicate shape.rectangle
text.create view.get plugin.import plugin.list plugin.run plugin.remove
file.rename export.add style.list icons.search icons.insert""".split()

def main():
    import json
    ver = subprocess.run([CLI, "--version"], capture_output=True, text=True).stdout.strip()
    d = json.loads(subprocess.run([CLI, "commands", "--json"], capture_output=True, text=True, check=True).stdout)
    items = d if isinstance(d, list) else d.get("commands", [])
    by = {c["id"]: c for c in items}
    lines = [f"# FigCraft command cheatsheet (generated from installed {ver}; {len(WANT)} of {len(items)} commands)",
             "Regenerate: python3 skills/figcraft-design/bin/gen-cheatsheet.py (figcraft-cli on PATH or $FIGCRAFT_CLI) — do NOT dump full `commands --json` (~300KB) into context.", ""]
    for u in WANT:
        c = by.get(u)
        if not c:
            lines.append(f"- `{u}` MISSING in this build"); continue
        par = (c.get("params") or "").replace(chr(10), " ")
        if len(par) > 220: par = par[:220] + "…"
        lines.append(f"- `{u}` {c.get('label','')} — {par}")
    text = chr(10).join(lines) + chr(10)
    here = Path(__file__).resolve().parent.parent
    (here / "COMMANDS.md").write_text(text)
    print(f"wrote COMMANDS.md ({len(text)} bytes vs full {len(json.dumps(d))})")

if __name__ == "__main__":
    main()
