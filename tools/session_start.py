#!/usr/bin/env python3
"""Kit version / stale-session banner (SessionStart hooks + manual).

Why: kit updates land mid-session (Grok Safa Works run, 2026-12-20:
options_check.py existed in the new zip, the live session's kit did
not have it, and the agent reported UNVERIFIED instead of knowing it
was stale). A session cannot see files added after it started, and
MCP/skills register at session start — so every session start stamps
the kit fingerprint it loaded, and any later check compares.

Fingerprint = sha256 over VERSION + AGENTS.md contents + every
tools/*.py|sh file's path AND bytes + every canonical
skills/*/SKILL.md path AND bytes — a content edit to any tool or
skill (not just an added/renamed file) stales the session. Still
cheap (<1MB hashed, milliseconds), deterministic, no network.
Stamp: .kit-session.json {version, fingerprint, harness, root}
(gitignored, excluded from archives; written by --stamp, which
install.sh and the SessionStart hooks run).

Usage:
  session_start.py [--harness NAME]
                   [--format text|gemini|cursor|codex]
                   [--stamp] [--check] [--json] [--root DIR]
                   [--fixtures]
Exit: 0 fresh, 1 stale/missing stamp (fingerprint changed, stamp
root != kit root, or no stamp — missing stamp floors, never fresh),
2 usage. Hook stdout contracts (vendor docs, 2026-12-21): text =
plain banner (Claude adds to context; Grok SessionStart is passive,
stdout ignored — stamp only); gemini = ONLY a JSON object
{systemMessage}; cursor = ONLY JSON {additional_context}; codex =
ONLY JSON {hookSpecificOutput:{hookEventName,additionalContext}}.
Cross-loading dedupe: Cursor also loads .claude/settings.json hooks
and Grok reads both .claude and .cursor hook files, so the same
session start can fire this script 2-3x under different --harness
labels. A --stamp run whose stamp is <90s old, same fingerprint,
different known harness prints nothing ({} for JSON formats) and
keeps the first stamp — one banner, one stamp, no harness race.
"""
import hashlib, json, sys, time
from pathlib import Path

STAMP = ".kit-session.json"


def _hash_file(h, root, path):
    """Path + length + bytes: renames and content edits both count,
    and length framing stops boundary-shifting collisions."""
    if path.is_symlink():
        # A symlinked tool/skill loads outside code: the link target
        # is part of the fingerprint, not just the bytes it points at.
        h.update(b"symlink:")
        h.update(str(path.readlink()).encode())
        h.update(b"\0")
    data = path.read_bytes()
    h.update(str(path.relative_to(root)).encode())
    h.update(b"\0")
    h.update(str(len(data)).encode())
    h.update(b"\0")
    h.update(data)
    h.update(b"\0")


def fingerprint(root):
    h = hashlib.sha256()
    version = (root / "VERSION").read_text().strip() \
        if (root / "VERSION").is_file() else "unknown"
    h.update(version.encode())
    h.update(b"\0")
    agents = root / "AGENTS.md"
    if agents.is_file():
        _hash_file(h, root, agents)
    tool_files = sorted(
        [p for p in (root / "tools").glob("*.py")]
        + [p for p in (root / "tools").glob("*.sh")],
        key=lambda p: p.name) if (root / "tools").is_dir() else []
    for p in tool_files:
        _hash_file(h, root, p)
    skill_files = sorted(
        (p / "SKILL.md" for p in (root / "skills").iterdir()
         if (p / "SKILL.md").is_file()),
        key=lambda p: p.parent.name) \
        if (root / "skills").is_dir() else []
    for p in skill_files:
        _hash_file(h, root, p)
    tools = [p.name for p in tool_files]
    skills = [p.parent.name for p in skill_files]
    return version, h.hexdigest()[:16], tools, skills



def fixtures():
    """Content-hash self-tests on a temp kit root: editing a tool or
    a SKILL.md (same name, same size class) must stale the stamp."""
    import tempfile
    import time
    cases = []
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "VERSION").write_text("0.0.0-fixture\n")
        (root / "AGENTS.md").write_text("# fixture\n")
        (root / "tools").mkdir()
        (root / "tools" / "a.py").write_text("print('a')\n")
        (root / "tools" / "b.sh").write_text("echo b\n")
        (root / "skills" / "demo").mkdir(parents=True)
        (root / "skills" / "demo" / "SKILL.md").write_text("# demo\n")
        t0 = time.time()
        v1, fp1, tools, skills = fingerprint(root)
        cases.append(("deterministic + counts",
                      fingerprint(root)[1] == fp1
                      and tools == ["a.py", "b.sh"] and skills == ["demo"]
                      and time.time() - t0 < 2))
        (root / "tools" / "a.py").write_text("print('A')\n")  # same size
        cases.append(("tool content edit changes fingerprint",
                      fingerprint(root)[1] != fp1))
        fp2 = fingerprint(root)[1]
        (root / "skills" / "demo" / "SKILL.md").write_text("# demo!\n")
        cases.append(("SKILL.md content edit changes fingerprint",
                      fingerprint(root)[1] != fp2))
        fp3 = fingerprint(root)[1]
        (root / "tools" / "b.sh").write_text("echo B\n")
        cases.append((".sh content edit changes fingerprint",
                      fingerprint(root)[1] != fp3))
        (root / STAMP).write_text(json.dumps(
            {"version": v1, "fingerprint": fp1, "harness": "fixture",
             "root": str(root)}))
        cases.append(("stale stamp detected after content edits",
                      state(root)["stale"] is True))
        (root / "tools" / "c.py").write_text("# new tool\n")
        cases.append(("added tool changes fingerprint",
                      fingerprint(root)[1] != fp3
                      and len(fingerprint(root)[2]) == 3))
    cases.append(("cursor format is additional_context JSON",
                  json.loads(render({"version": "v", "fingerprint": "f",
                                     "skills": 1, "tools": 2,
                                     "root": "/k", "stamp": None,
                                     "stale": False},
                                    "cursor", "cursor"))
                  ["additional_context"].startswith("kit v")))
    cases.append(("codex format is hookSpecificOutput JSON",
                  json.loads(render({"version": "v", "fingerprint": "f",
                                     "skills": 1, "tools": 2,
                                     "root": "/k", "stamp": None,
                                     "stale": False},
                                    "codex", "codex"))
                  ["hookSpecificOutput"]["hookEventName"]
                  == "SessionStart"))
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / STAMP).write_text(json.dumps(
            {"version": "v", "fingerprint": "abc",
             "harness": "claude", "root": str(root)}))
        cases.append(("cross-loaded second harness deduped",
                      dedupe(root, "abc", "cursor") is True
                      and dedupe(root, "abc", "claude") is False
                      and dedupe(root, "xyz", "cursor") is False))
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "VERSION").write_text("0.0.0-fixture\n")
        (root / "AGENTS.md").write_text("# fixture\n")
        cases.append(("missing stamp is stale (floor, not fresh)",
                      state(root)["stale"] is True
                      and state(root)["missing_stamp"] is True))
        fp = fingerprint(root)[1]
        (root / STAMP).write_text(json.dumps(
            {"version": "v", "fingerprint": fp, "harness": "fixture",
             "root": str(root / "elsewhere")}))
        cases.append(("stamp root mismatch is stale",
                      state(root)["stale"] is True))
        (root / STAMP).write_text(json.dumps(
            {"version": "v", "fingerprint": fp, "harness": "fixture",
             "root": str(root.resolve())}))
        cases.append(("exact fingerprint + root stamp is fresh",
                      state(root)["stale"] is False))
        outside = root / "outside.json"
        outside.write_text("keep\n")
        (root / STAMP).unlink()
        (root / STAMP).symlink_to(outside)
        try:
            write_stamp(root, "fixture")
            refused = False
        except ValueError:
            refused = True
        cases.append(("symlinked stamp write refused, target intact",
                      refused and outside.read_text() == "keep\n"))
    ok = True
    for name, passed in cases:
        print(f"{'ok  ' if passed else 'FAIL'} {name}")
        ok = ok and passed
    print(f"session_start fixtures: "
          f"{sum(p for _, p in cases)}/{len(cases)} passed")
    return 0 if ok else 1


def state(root):
    root = Path(root).resolve()
    version, fp, tools, skills = fingerprint(root)
    stamp_file = root / STAMP
    stamp = None
    if stamp_file.is_symlink():
        stamp = {"fingerprint": "symlinked-stamp-refused"}
    elif stamp_file.is_file():
        try:
            stamp = json.loads(stamp_file.read_text())
            if not isinstance(stamp, dict):
                stamp = {"fingerprint": "unparseable"}
        except ValueError:
            stamp = {"fingerprint": "unparseable"}
    # Missing stamp floors: an unstamped session proves nothing.
    # Exact fingerprint only (no prefix match), and the stamp must
    # name THIS root — a copied kit's stamp is stale here.
    stale = (stamp is None
             or stamp.get("fingerprint") != fp
             or not stamp.get("root")
             or Path(str(stamp["root"])).resolve() != root)
    return {"version": version, "fingerprint": fp, "tools": len(tools),
            "skills": len(skills), "stamp": stamp, "stale": stale,
            "missing_stamp": stamp is None, "root": str(root)}


def write_stamp(root, harness):
    root = Path(root).resolve()
    stamp_file = root / STAMP
    if stamp_file.is_symlink():
        raise ValueError(
            f"{STAMP} is a symlink — refusing to write through it; "
            "remove the link, rerun ./install.sh, restart")
    s = state(root)
    stamp_file.write_text(json.dumps(
        {"version": s["version"], "fingerprint": s["fingerprint"],
         "harness": harness or "unknown", "root": str(root)},
        indent=2) + "\n")
    return state(root)


def banner(s, harness):
    lines = [f"kit {s['version']} fingerprint {s['fingerprint']} "
             f"({s['skills']} skills, {s['tools']} tools) root {s['root']}"]
    if s.get("missing_stamp"):
        lines.append(
            "NO SESSION STAMP (FLOOR): this session proves nothing "
            "about the kit it loaded. Run ./install.sh here, then "
            "RESTART the session in this folder; do not continue "
            "intake on an unstamped session.")
    elif s["stale"]:
        lines.append(
            "STALE SESSION: kit changed since this session stamped "
            f"{(s['stamp'] or {}).get('fingerprint')} (harness "
            f"{(s['stamp'] or {}).get('harness', '?')}). Tools/skills/"
            "rules added since are NOT loaded. Re-read AGENTS.md, "
            "rerun ./install.sh if binaries changed, and RESTART the "
            "session in this folder before trusting gates. A missing "
            "tool (e.g. options_check.py) means stale kit, not "
            "UNVERIFIED-by-design.")
    else:
        lines.append("session stamp matches kit fingerprint: fresh.")
    lines.append("Presentation: options = rendered images embedded "
                 "inline, numbered, recommendation labelled only; "
                 "local PNG paths/links do not count as shown.")
    lines.append("Verify: python3 tools/agent_doctor.py"
                 + (f" --harness {harness}" if harness else ""))
    return "\n".join(lines)


KNOWN_HARNESSES = {"claude", "cursor", "codex", "grok", "gemini",
                   "opencode", "muse"}


def dedupe(root, fp, harness):
    """True when a cross-loaded hook already stamped this session
    start (<90s, same fingerprint, different known harness)."""
    stamp_file = root / STAMP
    if harness not in KNOWN_HARNESSES or stamp_file.is_symlink() \
            or not stamp_file.is_file():
        return False
    try:
        stamp = json.loads(stamp_file.read_text())
        age = time.time() - stamp_file.stat().st_mtime
    except (ValueError, OSError):
        return False
    return (stamp.get("fingerprint") == fp
            and stamp.get("harness") in KNOWN_HARNESSES
            and stamp.get("harness") != harness and age < 90)


def render(s, harness, fmt):
    text = banner(s, harness)
    if fmt == "gemini":
        return json.dumps({"systemMessage": text})
    if fmt == "cursor":
        return json.dumps({"additional_context": text})
    if fmt == "codex":
        return json.dumps({"hookSpecificOutput": {
            "hookEventName": "SessionStart",
            "additionalContext": text}})
    return text


def main(argv):
    if "--help" in argv or "-h" in argv:
        print(__doc__)
        return 0
    if "--fixtures" in argv:
        return fixtures()
    root = Path(argv[argv.index("--root") + 1]).resolve() \
        if "--root" in argv else Path(__file__).resolve().parent.parent
    harness = argv[argv.index("--harness") + 1] \
        if "--harness" in argv else ""
    fmt = argv[argv.index("--format") + 1] if "--format" in argv else "text"
    if fmt not in ("text", "gemini", "cursor", "codex"):
        print(f"unknown --format {fmt}", file=sys.stderr)
        return 2
    s = state(root)
    if "--stamp" in argv and dedupe(root, s["fingerprint"], harness):
        if fmt != "text":
            print("{}")
        return 0
    if "--stamp" in argv:
        try:
            s = write_stamp(root, harness)
        except (ValueError, OSError) as e:
            print(f"FLOOR {e}", file=sys.stderr)
            return 1
    if "--json" in argv:
        print(json.dumps(s, indent=2))
    else:
        print(render(s, harness, fmt))
    return 1 if s["stale"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
