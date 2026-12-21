#!/usr/bin/env python3
"""MCP automation-root portability check + per-folder stamp (F-005).

Grok v5 host (2026-12-20): in-session FigCraft MCP passed, but the
server's automation roots still pointed at the v4 kit folder —
configs passed --automation-*-root "." and "." resolved against a
stale server cwd. Fix: every harness config launches
tools/figcraft-mcp.sh, which derives the kit root from its own
location and passes absolute roots. install.sh regenerates a
per-folder stamp (.kit-mcp.json, gitignored, never archived)
recording the root it installed into; this checker floors when a
config reverts to "." roots / direct binary, when the wrapper
resolves to a different root, or when the stamp names another
folder (kit moved/copied, or a stale session) — rerun ./install.sh
in THIS folder, then restart the agent session.

Missing stamp floors on the installed-session path (default /
agent_doctor / CLI --check: never installed here / copied kit),
as do a symlinked stamp and any config passing its own
--automation-*-root (the wrapper alone sets roots). Coverage/CI
on a fresh clone is different: findings(root, require_stamp=False)
treats an absent stamp as a note/skip (install.sh creates it), so
detector/coverage pass pre-install — but a present stamp that is
symlinked, unreadable, or naming another folder still floors in
both modes. --fixtures runs self-tests.
Usage: mcp_roots.py [--check] [--write] [--root DIR] [--json] [--fixtures]
Exit 0 ok, 1 floor, 2 usage.
"""
import json, re, subprocess, sys
from pathlib import Path

CONFIGS = [".grok/config.toml", ".mcp.json", ".cursor/mcp.json",
           ".codex/config.toml", ".gemini/settings.json",
           "opencode.json"]
WRAPPER = "tools/figcraft-mcp.sh"
STAMP = ".kit-mcp.json"


def missing_stamp_note(root):
    """Coverage/CI note for a pre-install kit, else None.

    Only a truly absent stamp is a note: a symlinked stamp is a
    floor in findings(), never a note, so it returns None here.
    Wording avoids fail/error/missing/drift so detector's line
    parser cannot promote the note to a floor alongside a real one.
    """
    stamp = Path(root).resolve() / STAMP
    if stamp.is_symlink() or stamp.is_file():
        return None
    return (f"{STAMP}: no install stamp yet — pre-install/CI "
            "coverage note/skip (./install.sh creates it); "
            "agent_doctor still floors an absent stamp")


def findings(root, require_stamp=True):
    """Floor strings. require_stamp=False is the coverage/CI
    pre-install mode: absent stamp = note/skip (see
    missing_stamp_note), present-but-wrong stamp still floors."""
    root = Path(root).resolve()
    out = []
    for c in CONFIGS:
        f = root / c
        if not f.is_file():
            out.append(f"{c}: missing MCP config")
            continue
        text = f.read_text(errors="ignore")
        if WRAPPER not in text:
            out.append(f"{c}: figcraft server must launch {WRAPPER} "
                       "(self-locating absolute roots), not the binary")
        # Any config-supplied automation root (".", relative, or a
        # hard-coded absolute path from another folder) overrides /
        # fights the wrapper-derived root — F-005 stale roots.
        if re.search(r"[\"']--automation-(?:read|write)-root[\"']"
                     r"\s*[,=:]\s*[\"'][^\"']*[\"']"
                     r"|--automation-(?:read|write)-root(?:=|\s+)\S+",
                     text):
            out.append(f"{c}: config passes its own "
                       "--automation-*-root — only "
                       f"{WRAPPER} may set roots (F-005)")
    wrapper = root / WRAPPER
    if not wrapper.is_file():
        out.append(f"{WRAPPER}: missing")
    else:
        try:
            got = subprocess.run(["sh", str(wrapper), "--print-root"],
                                 capture_output=True, text=True,
                                 timeout=10).stdout.strip()
        except (OSError, subprocess.TimeoutExpired) as e:
            got = f"<{e}>"
        if not got or Path(got).resolve() != root:
            out.append(f"{WRAPPER} resolves root {got!r}, expected {root}")
    stamp = root / STAMP
    if stamp.is_symlink():
        out.append(f"{STAMP}: symlinked stamp refused — remove the "
                   "link, rerun ./install.sh here, then restart")
    elif not stamp.is_file():
        if require_stamp:
            out.append(f"{STAMP}: missing install stamp — kit was "
                       "never installed in this folder (or was "
                       "copied here); run ./install.sh here, then "
                       "restart the agent session. Missing stamp "
                       "floors on the doctor/session path.")
        # else: pre-install coverage/CI — note/skip, caller
        # surfaces missing_stamp_note(); install creates stamp.
    else:
        try:
            recorded = Path(json.loads(stamp.read_text())["root"]).resolve()
        except (ValueError, KeyError, OSError, TypeError) as e:
            out.append(f"{STAMP}: unreadable stamp ({e}) — rerun ./install.sh")
        else:
            if recorded != root:
                out.append(f"{STAMP} records {recorded}, current kit root "
                           f"is {root} — folder moved/copied or stale "
                           "session roots; rerun ./install.sh here, then "
                           "restart the agent session")
    return out


def write_stamp(root):
    root = Path(root).resolve()
    if (root / STAMP).is_symlink():
        raise ValueError(
            f"{STAMP} is a symlink — refusing to write through it; "
            "remove the link and rerun ./install.sh")
    (root / STAMP).write_text(json.dumps({
        "root": str(root),
        "launcher": WRAPPER,
        "configs": CONFIGS,
        "note": "Per-folder install stamp (gitignored). If the kit "
                "folder moves, rerun ./install.sh and restart the "
                "agent session; MCP roots derive from the wrapper "
                "location, never from '.'."}, indent=2) + "\n")
    return root / STAMP


def fixtures():
    import tempfile
    cases = []
    with tempfile.TemporaryDirectory() as td:
        root = Path(td).resolve()
        for c in CONFIGS:
            f = root / c
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(f'command = "{WRAPPER}"\n')
        (root / "tools").mkdir(exist_ok=True)
        (root / WRAPPER).write_text(
            '#!/bin/sh\n[ "$1" = "--print-root" ] && '
            f'echo "{root}"\n')
        cases.append(("missing stamp floors (doctor/default)",
                      any("missing install stamp" in f
                          for f in findings(root))))
        cases.append(("missing stamp note/skip (coverage/CI)",
                      findings(root, require_stamp=False) == []
                      and missing_stamp_note(root) is not None))
        write_stamp(root)
        cases.append(("stamped root passes", findings(root) == []
                      and findings(root, require_stamp=False) == []
                      and missing_stamp_note(root) is None))
        (root / STAMP).write_text(json.dumps(
            {"root": str(root / "elsewhere")}))
        cases.append(("mismatched stamp floors (coverage too)",
                      any("records" in f for f in
                          findings(root, require_stamp=False))
                      and missing_stamp_note(root) is None))
        write_stamp(root)
        (root / ".mcp.json").write_text(
            '{"args": ["' + WRAPPER + '", '
            '"--automation-write-root", "."]}\n')
        cases.append(("config-supplied automation root floors",
                      any("automation" in f for f in findings(root))))
        (root / ".mcp.json").write_text(f'command = "{WRAPPER}"\n')
        outside = root / "outside.json"
        outside.write_text("keep\n")
        (root / STAMP).unlink()
        (root / STAMP).symlink_to(outside)
        cases.append(("symlinked stamp floors (both modes)",
                      any("symlinked stamp" in f
                          for f in findings(root))
                      and any("symlinked stamp" in f for f in
                              findings(root, require_stamp=False))
                      and missing_stamp_note(root) is None))
        try:
            write_stamp(root)
            refused = False
        except ValueError:
            refused = True
        cases.append(("symlinked stamp write refused, target intact",
                      refused and outside.read_text() == "keep\n"))
    for name, passed in cases:
        print(f"{'ok  ' if passed else 'FAIL'} {name}")
    print(f"mcp_roots fixtures: "
          f"{sum(p for _, p in cases)}/{len(cases)} passed")
    return 0 if all(p for _, p in cases) else 1


def main(argv):
    if "--help" in argv or "-h" in argv:
        print(__doc__)
        return 0
    if "--fixtures" in argv:
        return fixtures()
    root = Path.cwd()
    if "--root" in argv:
        root = Path(argv[argv.index("--root") + 1])
    if "--write" in argv:
        try:
            print(f"ok: MCP root stamp written: {write_stamp(root)} "
                  f"(root={Path(root).resolve()})")
        except (ValueError, OSError) as e:
            print(f"FLOOR {e}")
            return 1
    bad = findings(root)
    if "--json" in argv:
        print(json.dumps({"root": str(Path(root).resolve()),
                          "floors": bad}, indent=2))
    elif bad:
        for b in bad:
            print(f"FLOOR {b}")
        print(f"mcp_roots: {len(bad)} floor")
    else:
        print(f"ok: MCP configs launch {WRAPPER}; automation roots = "
              f"{Path(root).resolve()} (absolute, wrapper-derived)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
