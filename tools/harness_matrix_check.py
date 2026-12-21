#!/usr/bin/env python3
"""Harness integration drift gate: harness.json vs shipped files.

Floors when the capability matrix (harness.json, human version
references/clients.md) disagrees with what actually ships:
- a harness row is missing (grok/claude/cursor/codex/gemini/muse/opencode);
- a shipped config/hook/command path named in the matrix is absent
  (paths before any space/paren are checked on disk);
- a harness row lacks workspaceRoot/trust/restart/verify/
  presentation (the five things host runs actually failed on);
- VERSION missing, or clients.md does not name every harness +
  the stale-session rule;
- a shipped hook config registers an enforcement event
  (PreToolUse/beforeShellExecution/etc) — kit hooks are
  SessionStart stamp/banner only, doctor+detector enforce;
- claude/gemini/cursor/codex/grok lack a SessionStart hook row.
Usage: harness_matrix_check.py [--json] [--root DIR]
Exit 1 on Floor, 2 usage.
"""
import json, sys
from pathlib import Path

REQUIRED = ["grok", "claude", "cursor", "codex", "gemini", "muse",
            "opencode"]
FIELDS = ["workspaceRoot", "trust", "restart", "verify", "presentation"]


def findings(root):
    root = Path(root)
    out = []
    if not (root / "VERSION").is_file() or \
            not (root / "VERSION").read_text().strip():
        out.append("VERSION missing/empty — kit has no version stamp")
    mf = root / "harness.json"
    if not mf.is_file():
        return out + ["harness.json missing — capability matrix absent"]
    try:
        matrix = json.loads(mf.read_text())
    except ValueError as e:
        return out + [f"harness.json invalid JSON: {e}"]
    harnesses = matrix.get("harnesses", {})
    for name in REQUIRED:
        if name not in harnesses:
            out.append(f"harness.json: no row for {name}")
    for name, row in harnesses.items():
        for field in FIELDS:
            if not row.get(field):
                out.append(f"harness.json {name}: missing {field}")
        for key in ("contract", "skills", "mcp", "hooks", "commands"):
            for entry in row.get(key, []):
                path = entry.split(" ")[0].split("(")[0].strip()
                # only repo-relative shipped paths are checkable;
                # global (~) and descriptive entries are labelled so
                if "(compat" in entry or path.startswith("~") or "/" not in path and \
                        not path.endswith((".md", ".toml", ".json")):
                    continue
                if path.endswith("/"):
                    ok = (root / path).is_dir()
                else:
                    ok = (root / path).exists()
                if not ok:
                    out.append(f"harness.json {name}.{key}: {path} "
                               "named but not shipped")
    for name in ("claude", "gemini", "cursor", "codex", "grok"):
        if not harnesses.get(name, {}).get("hooks"):
            out.append(f"harness.json {name}: no SessionStart hook "
                       "row (stamp/banner required)")
    enforcement = ("PreToolUse", "PostToolUse", "preToolUse",
                   "postToolUse", "beforeShellExecution",
                   "beforeMCPExecution", "beforeSubmitPrompt",
                   "UserPromptSubmit", "PermissionRequest")
    for rel in (".claude/settings.json", ".gemini/settings.json",
                ".cursor/hooks.json", ".codex/hooks.json",
                ".grok/hooks/kit-session-start.json"):
        f = root / rel
        if not f.is_file():
            out.append(f"{rel} missing (SessionStart hook config)")
            continue
        text = f.read_text(errors="ignore")
        for event in enforcement:
            if f'"{event}"' in text:
                out.append(f"{rel}: enforcement hook {event} — kit "
                           "hooks are SessionStart-only by decision")
        if "session_start.py" not in text:
            out.append(f"{rel}: does not call tools/session_start.py")
    clients = root / "references" / "clients.md"
    text = " ".join(clients.read_text(errors="ignore").split()) if clients.is_file() else ""
    for name in REQUIRED:
        label = harnesses.get(name, {}).get("label", name)
        if label.split(" ")[0].lower() not in text.lower():
            out.append(f"references/clients.md: {label} not documented")
    for needle in ("STALE", "session_start.py", "agent_doctor.py",
                   "embedded inline"):
        if needle not in text:
            out.append(f"references/clients.md: missing {needle!r} "
                       "(stale-session/presentation rule undocumented)")
    return out


def main(argv):
    if "--help" in argv or "-h" in argv:
        print(__doc__)
        return 0
    root = Path(argv[argv.index("--root") + 1]) \
        if "--root" in argv else Path(__file__).resolve().parent.parent
    found = findings(root)
    if "--json" in argv:
        print(json.dumps({"floors": found}, indent=2))
    elif found:
        for f in found:
            print(f"FLOOR {f}")
    else:
        print("ok: harness matrix matches shipped configs "
              f"({len(REQUIRED)} harnesses)")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
