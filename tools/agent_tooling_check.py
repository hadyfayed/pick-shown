#!/usr/bin/env python3
"""Agent-tooling registry consistency (frontend-landscape item 7).

profiles.json stackProfiles <-> skills-lock.json <-> fetch script
<-> scaffolds/adapters/agent-tooling/ snippets must agree:
- every stack skill id exists in skills-lock.json, optIn, pinned;
- every pinned stack skill is fetchable (--stacks block names its pin);
- stacks with MCP have a snippet file (except react-router/uno: none);
- no snippet uses `npx -y` (unpinned latest) or a non-https URL;
- angular licence fence + svelte-mcp-feedback exclusion stay recorded.
Usage: agent_tooling_check.py [--json]  Exit 1 on floor.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SNIPPETS = {"next": "mcp.next.json", "sveltekit": "mcp.sveltekit.json",
            "nuxt": "mcp.nuxt.json", "angular": "mcp.angular.json",
            "astro": "mcp.astro.json", "panda-ark": "mcp.panda-ark.json"}


def check():
    out = []
    profiles = json.loads((ROOT / "profiles.json").read_text())
    lock = json.loads((ROOT / "skills-lock.json").read_text())
    fetch = (ROOT / "tools/fetch-third-party-skills.sh").read_text()
    entries = {e["id"]: e for e in lock["entries"]}
    stacks = profiles.get("stackProfiles", {})
    for stack in ("next", "sveltekit", "nuxt", "angular",
                  "react-router", "astro", "panda-ark", "uno"):
        if stack not in stacks:
            out.append(f"stackProfiles missing {stack}")
            continue
        for skill_id in stacks[stack].get("skills", []):
            entry = entries.get(skill_id)
            if not entry:
                out.append(f"{stack}: skill {skill_id} not in skills-lock.json")
                continue
            if not entry.get("optIn"):
                out.append(f"{stack}: {skill_id} must be optIn (stack-picked only)")
            if entry["pin"] not in fetch and skill_id != "antfu-unocss":
                out.append(f"{stack}: pin for {skill_id} not in fetch script")
        if stacks[stack].get("mcp") and stack in SNIPPETS:
            snippet = ROOT / "scaffolds/adapters/agent-tooling" / SNIPPETS[stack]
            if not snippet.exists():
                out.append(f"{stack}: MCP snippet missing {SNIPPETS[stack]}")
            else:
                text = snippet.read_text()
                try:
                    json.loads(text)
                except json.JSONDecodeError as e:
                    out.append(f"{stack}: snippet invalid JSON: {e}")
                if '"-y"' in text:
                    out.append(f"{stack}: snippet uses npx -y (unpinned latest)")
                if "http://" in text:
                    out.append(f"{stack}: snippet MCP URL not https")
    angular = entries.get("angular-official", {})
    if "NO licence" not in angular.get("licence", ""):
        out.append("angular-official licence fence missing from skills-lock.json")
    if "svelte-mcp-feedback" in fetch.split("install_rules svelte-ai-tools")[1].split("\n")[0:3].__str__():
        out.append("svelte-mcp-feedback must not be fetched")
    if "svelte-mcp-feedback deliberately NOT fetched" not in fetch:
        out.append("svelte-mcp-feedback exclusion note missing from fetch script")
    return out


def main():
    if "--help" in sys.argv or "-h" in sys.argv:
        print(__doc__); return 0
    findings = check()
    if "--json" in sys.argv:
        print(json.dumps(findings))
    else:
        for f in findings:
            print(f"FLOOR {f}")
        print(f"agent_tooling_check: {len(findings)} floor")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
