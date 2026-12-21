---
description: Verify kit harness integration (version, stale session, skills, MCP, CLI fallback)
---
Run `python3 tools/agent_doctor.py --harness claude` and
`python3 tools/session_start.py --harness claude --check` from the kit
root. Report verdict + next action verbatim. If STALE: tell the user
to restart the session in this folder; do not trust gates until then.
MCP absent never blocks: figcraft-cli CLI fallback.
