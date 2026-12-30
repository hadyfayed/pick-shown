#!/usr/bin/env python3
"""Receiving-agent bootstrap self-check (first run, any harness).

Why: Grok host v4 (2026-12-20) — workspace/install/inspect/doctor
all passed, in-session FigCraft MCP absent. MCP tools register when
the agent session STARTS; installing inside a live session cannot
add tools to it. This script tells the receiving agent, in one
call, what the LIVE session can actually call and what to do next.

HARD GATE (host review 2026-12-21): doctor floors unless ALL of
(1) session workspace == kit root exactly (--workspace, else
$KIT_WORKSPACE, else cwd; descendant/sibling/parent all floor),
(2) in-session FigCraft MCP roots == kit root — the agent calls a
read-only tool in-session (agent_folders/inspect_ui) and passes
the returned roots via --session-mcp-roots (or
$KIT_SESSION_MCP_ROOTS, comma-separated), (3) session fingerprint
== current kit (--session-fingerprint/$KIT_SESSION_FINGERPRINT or
matching .kit-session.json stamp). Any fail: ONLY next step is
restart in the kit root; do not continue intake. A CLI stdio
handshake proves the binary starts, never that this live session
loaded FigCraft; CLI fallback is terminal-only, UNVERIFIED.
Checks: kit root, session workspace, skill mirrors, duplicate
loaded skill roots (census: identical skill in >1 root the named
harness loads = WARN row, load one root; mirrors are per-harness
delivery by design, never delete a mirror to silence it), MCP config
files per harness
(Grok .grok/config.toml, Claude/Grok-compat .mcp.json, Cursor
.cursor/mcp.json, Codex .codex/config.toml, Gemini
.gemini/settings.json, OpenCode opencode.json), figcraft binary + --version, live MCP
stdio handshake + tools/list, CLI fallback route.
Usage: agent_doctor.py [--json] [--root DIR] [--workspace DIR]
       [--session-mcp-roots DIR[,DIR]] [--session-fingerprint HEX]
       [--no-handshake]
       [--harness grok|claude|cursor|codex|gemini|muse|opencode]
       [--fixtures]  (self-tests: exact fingerprint, missing stamps,
       pinned binary version)
--root is the kit folder (default cwd); --workspace is the session
workspace folder (default $KIT_WORKSPACE, else cwd).
Exit 0 = live session proven ready, 1 = floor (restart/install;
no intake). CLI fallback alone never exits 0.
"""
import hashlib, json, os, re, select, subprocess, sys
from pathlib import Path

CONFIGS = [".grok/config.toml", ".mcp.json", ".cursor/mcp.json",
           ".codex/config.toml", ".gemini/settings.json",
           "opencode.json"]
MIRRORS = [".grok/skills", ".claude/skills", ".agents/skills"]
# Same kit-walk exclusions as detector.py kit branch: local product
# trees plus install-owned app/vendor trees that appear after install.
WALK_EXCLUDE = {"projects", "examples", "figcraft", "vendor",
                "apps", ".kit-backup"}


def handshake(binary, root, timeout=10):
    """MCP initialize + tools/list over stdio. Returns (ok, detail)."""
    try:
        p = subprocess.Popen(
            [str(binary), "mcp", "--headless",
             "--automation-read-root", str(root),
             "--automation-write-root", str(root)],
            cwd=root, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, text=True)
    except OSError as e:
        return False, f"spawn failed: {e}"
    msgs = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
            "protocolVersion": "2025-06-18", "capabilities": {},
            "clientInfo": {"name": "agent-doctor", "version": "1"}}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
    ]
    try:
        for m in msgs:
            p.stdin.write(json.dumps(m) + "\n")
        p.stdin.flush()
        tools, buf = None, ""
        import time
        deadline = time.time() + timeout
        while time.time() < deadline and tools is None:
            r, _, _ = select.select([p.stdout], [], [], 0.5)
            if not r:
                if p.poll() is not None:
                    break
                continue
            chunk = os.read(p.stdout.fileno(), 65536).decode("utf-8", "replace")
            if not chunk:
                break
            buf += chunk
            for line in buf.splitlines():
                try:
                    obj = json.loads(line)
                except ValueError:
                    continue
                if obj.get("id") == 2 and "result" in obj:
                    tools = len(obj["result"].get("tools", []))
        if tools is not None:
            return True, f"{tools} tools via stdio handshake"
        return False, "no tools/list response (server may need restart/trust)"
    finally:
        try:
            p.kill()
        except OSError:
            pass


def workspace_ok(root, workspace):
    """Session workspace == kit root exactly. Descendant, sibling
    and parent folders all floor (hard gate)."""
    return Path(root).resolve() == Path(workspace).resolve()


def parse_roots(value):
    if not value:
        return []
    if isinstance(value, (list, tuple)):
        items = list(value)
    else:
        items = str(value).replace(";", ",").split(",")
    return [str(Path(x.strip()).resolve()) for x in items if x.strip()]


def session_roots_ok(root, roots):
    roots = parse_roots(roots)
    return bool(roots) and all(r == str(Path(root).resolve())
                               for r in roots)


PINNED_FIGCRAFT = "0.21.0"


def fingerprint_match(current, given):
    """Exact match only. A prefix (even 1 char) or an over-long
    value proves nothing about the session that loaded."""
    return bool(given) and bool(current) and \
        str(given).strip().lower() == str(current).strip().lower()


def binary_version_ok(version_out):
    """--version must name the pinned FigCraft exactly (0.21.0 as a
    whole version token; 0.21.0-beta / 10.21.0 / any-version fail)."""
    return bool(re.search(
        r"(?<![0-9A-Za-z.])v?" + re.escape(PINNED_FIGCRAFT) +
        r"(?![0-9A-Za-z.\-])", version_out or ""))


def stamp_wrapper_floors(root):
    """Stamp/wrapper roots must equal the session kit root."""
    root = Path(root).resolve()
    out = []
    for stamp_name in (".kit-session.json", ".kit-mcp.json"):
        stamp = root / stamp_name
        if stamp.is_symlink():
            out.append(f"{stamp_name}: symlinked stamp refused — "
                       "remove the link, rerun ./install.sh here, "
                       "then restart the session in this folder")
            continue
        if not stamp.is_file():
            out.append(f"{stamp_name}: missing stamp — kit was "
                       "never installed/stamped in this folder; "
                       "run ./install.sh here, then restart the "
                       "session in this folder. Missing stamp "
                       "floors, never passes.")
            continue
        try:
            recorded = json.loads(stamp.read_text()).get("root")
        except (ValueError, AttributeError) as e:
            out.append(f"{stamp_name}: unreadable stamp ({e})")
            continue
        if not recorded:
            out.append(f"{stamp_name}: stamp records no root — "
                       "rerun ./install.sh here, then restart")
        elif Path(str(recorded)).resolve() != root:
            out.append(f"{stamp_name} records root {recorded}, "
                       f"session kit root is {root} — kit moved/"
                       "copied or stale session; rerun ./install.sh "
                       "here, then restart the session in this folder")
    wrapper = root / "tools/figcraft-mcp.sh"
    if wrapper.is_file():
        try:
            got = subprocess.run(
                ["sh", str(wrapper), "--print-root"],
                capture_output=True, text=True,
                timeout=10).stdout.strip()
        except (OSError, subprocess.TimeoutExpired) as e:
            got = f"<{e}>"
        if not got or Path(got).resolve() != root:
            out.append(f"tools/figcraft-mcp.sh resolves root {got!r}, "
                       f"session kit root is {root}")
    return out


def workspace_walk_check(root):
    """Kit-as-workspace walk (ICM self-audit): audit the kit root
    excluding local-only product trees and install-owned app/vendor
    trees (same set as detector kit walk). Floor findings floor the
    doctor; reflexes are counted in the detail. The AGENTS.md
    entry-length reflex is a documented exception (contract+router,
    161 lines — references/workspace-audit.md), never a floor.
    Returns (ok, detail)."""
    root = Path(root)
    tool = root / "tools/workspace_walk.py"
    if not tool.is_file():
        return False, ("tools/workspace_walk.py missing — stale/"
                       "partial kit copy, re-extract the current "
                       "archive")
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "kit_workspace_walk", tool)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        findings = mod.audit(root, exclude=set(WALK_EXCLUDE))
    except Exception as e:  # checker itself broken = floor
        return False, f"workspace_walk failed: {e}"
    floors = [f for f in findings if f["severity"] == "FLOOR"]
    reflexes = [f for f in findings if f["severity"] != "FLOOR"]
    if floors:
        shown = "; ".join(f"{f['rule']}: {f['message']}"
                          for f in floors[:3])
        more = f" (+{len(floors) - 3} more)" if len(floors) > 3 \
            else ""
        return False, (f"FLOOR kit walk excl projects/examples/"
                       f"install-owned: {len(floors)} floor — "
                       f"{shown}{more}")
    entry = sum(1 for f in reflexes
                if f["rule"] == "workspace.entry")
    other = sorted({f["rule"] for f in reflexes
                    if f["rule"] != "workspace.entry"})
    detail = (f"kit factory walk excl projects/examples/"
              f"install-owned: 0 floor, "
              f"{len(reflexes)} reflex")
    if entry:
        detail += (" (AGENTS.md entry length = documented "
                   "exception, references/workspace-audit.md)")
    if other:
        detail += f" (other reflex: {', '.join(other)})"
    return True, detail


def gate_rows(root):
    """Tree-state gate rows [(name, ok, detail)]: options gates
    under projects/ (sheet/manifest must exist, options SHOWN —
    Grok v5 presentation failure) + kit workspace walk. Untouched
    template/example projects (placeholder manifest, shown: no,
    no pick/journal) are skipped, not floored (issue #59): doctor
    FAIL set is actionable for a started gate; gate.py/detector
    on the project itself still floor its template."""
    sys.path.insert(0, str(Path(root) / "tools"))
    skipped = []
    try:
        import options_check
        gate_floors = []
        proj = Path(root) / "projects"
        if proj.is_dir():
            for d in sorted(x for x in proj.iterdir() if x.is_dir()):
                if not options_check.gate_started(d):
                    skipped.append(d.name)
                    continue
                gate_floors += [f"{d.name}: {f['message']}"
                                for f in options_check.findings(d)]
    except Exception as e:
        gate_floors = [f"options_check failed: {e}"]
    walk_ok, walk_detail = workspace_walk_check(root)
    detail = ("no unshown options gate under projects/"
              if not gate_floors else "; ".join(gate_floors))
    if skipped:
        detail += (f" (skipped untouched template/example: "
                   f"{', '.join(skipped)})")
    return [("options-gates", not gate_floors, detail),
            ("workspace-walk", walk_ok, walk_detail)]


def verdict_next(floors, mcp_ok, root):
    session_floors = [f for f in floors if f in (
        "session-workspace", "live-session-mcp",
        "session-freshness", "stamp-wrapper-root")]
    if floors:
        verdict = "NOT READY"
        if ("figcraft-binary" in floors
                or "figcraft-cli-fallback" in floors) \
                and not session_floors:
            nxt = (f"Install in a terminal: cd {root} && "
                   "./install.sh --profile=core, then RESTART the "
                   "session in this folder and prove it with "
                   "--session-mcp-roots/--session-fingerprint. "
                   "Do not continue intake.")
        elif session_floors:
            nxt = ("RESTART ONLY: close this session, open "
                   f"{root} as the workspace root, restart there, "
                   "call a read-only FigCraft tool in-session "
                   "(agent_folders/inspect_ui), rerun doctor with "
                   "--session-mcp-roots <returned-root> "
                   "--session-fingerprint <stamp>. Do not "
                   "continue intake. CLI fallback is UNVERIFIED.")
        else:
            nxt = "Fix floors above; do not continue intake."
    elif mcp_ok:
        verdict = "READY"
        nxt = ("Live session proven: workspace, in-session MCP "
               "roots and fingerprint all match this kit root.")
    else:
        verdict = "READY WITH SUBSTITUTIONS"
        nxt = ("Live session proven; CLI handshake unverified, "
               "CLI fallback proven. Restart to retry handshake.")
    return verdict, nxt


def duplicate_loaded_roots(root, harness=None, home=None):
    """Census duplicate-root detection for this kit root (A3/A11):
    identical skill+hash in >1 root the harness loads. Returns
    (duplicates, roots_summary). Import failure = ([], error str)
    so doctor reports it instead of silently passing."""
    root = Path(root)
    sys.path.insert(0, str(root / "tools"))
    try:
        import skill_census
        existing = skill_census.existing_skills(
            root, harness=harness or None, home=home, kit_root=root)
        dup = skill_census.duplicate_roots(existing)
        roots = skill_census.skill_roots(root, harness=harness or None,
                                         home=home, kit_root=root)
        summary = ", ".join(f"{label}={'present' if r.is_dir() else 'absent'}"
                            for label, r, _ in roots)
        return dup, summary
    except Exception as e:
        return None, f"skill_census unavailable: {e}"


def census_row(root, harness):
    """(name, ok, detail) duplicate-loaded-root WARN row."""
    dup, roots_summary = duplicate_loaded_roots(root, harness)
    if dup is None:
        return ("skill-census-roots", False,
                f"WARN {roots_summary} — duplicate loaded roots "
                "UNVERIFIED, run tools/skill_census.py --fixtures")
    if dup:
        shown = "; ".join(f"{x['skill']} in {', '.join(x['roots'])}"
                          for x in dup[:3])
        return ("duplicate-loaded-roots", False,
                f"info only, not a doctor floor: "
                f"{len(dup)} identical skill(s) in >1 loaded "
                f"root{' for harness ' + harness if harness else ' (no --harness named: all mirrors counted)'}"
                f": {shown}{' …' if len(dup) > 3 else ''} — listing/"
                "trigger paid per root; load one root where the "
                "harness allows. Mirrors are per-harness delivery "
                "by design: do not delete a mirror. Census: "
                "tools/skill_census.py <project> --stage S "
                f"--harness {harness or '<name>'} --write")
    return ("duplicate-loaded-roots", True,
            f"no identical skill in >1 loaded root"
            f"{' for harness ' + harness if harness else ''} "
            f"({roots_summary})")


def fetched_scripts_row(root):
    """Script-execution approval gate row: fetched vendor trees
    carry no unapproved code (present != install). Absent skip."""
    sys.path.insert(0, str(Path(root) / "tools"))
    try:
        import skills_lock
        violations, _ = skills_lock.script_gate_findings(root)
    except Exception as e:  # checker broken = floor, not silence
        violations = [f"script gate check failed: {e}"]
    return ("fetched-scripts", not violations,
            "no unapproved script files in fetched vendor trees"
            if not violations else "; ".join(violations))


def plugin_safety_row(root):
    """Upgrades before v0.19.1 left figcraft-plugins/ untouched, so a
    current VERSION can sit beside an unsafe plugin (KIT-133)."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import plugins
    bad = plugins.unsafe(Path(root))
    return ("plugin-safety", not bad,
            "no known-unsafe plugin builds" if not bad else
            "; ".join(f"{path} is {why}" for path, why in bad)
            + " — download the current release zip, then: python3 "
              "tools/kit_upgrade.py apply --archive ZIP --sha256 <hash "
              "from the release page> --target . Export again anything "
              "made from a design you do not trust")


def check(root, do_handshake=True, workspace=None,
          session_mcp_roots=None, session_fingerprint=None,
          harness=None):
    root = Path(root).resolve()
    workspace = Path(workspace).resolve() if workspace else \
        Path(os.environ.get("KIT_WORKSPACE") or Path.cwd()).resolve()
    rows, floors = [], []

    def row(name, ok, detail, floor=False):
        # FAIL is reserved for floors that drive NOT READY; a
        # non-floor problem (duplicate loaded roots, mirror
        # shortfall, handshake) is WARN/info, never a FAIL line
        # beside a READY verdict (issue #59).
        level = "ok" if ok else ("fail" if floor else "warn")
        rows.append({"check": name, "ok": bool(ok),
                     "level": level, "detail": detail})
        if not ok and floor:
            floors.append(name)

    row("kit-root", (root / "AGENTS.md").is_file() and (root / "skills").is_dir(),
        f"{root} (open THIS folder as workspace root)", floor=True)
    ws_ok = workspace_ok(root, workspace)
    row("session-workspace", ws_ok,
        f"session workspace {workspace} == kit root"
        if ws_ok else
        f"FLOOR session workspace {workspace} != kit root {root} — "
        "only next step: close this session, open the kit root as "
        "workspace, restart there. Do not continue intake.",
        floor=True)
    live_roots = parse_roots(
        session_mcp_roots or
        os.environ.get("KIT_SESSION_MCP_ROOTS"))
    roots_ok = session_roots_ok(root, live_roots)
    row("live-session-mcp", roots_ok,
        f"in-session FigCraft roots {live_roots} == kit root "
        "(recorded from agent_folders/inspect_ui)"
        if roots_ok else
        "FLOOR live-session MCP roots "
        f"{live_roots or 'UNPROVEN (none recorded)'} != kit root "
        f"{root} — CLI handshake cannot prove this session. Only "
        "next step: restart in the kit root, call a read-only "
        "FigCraft tool in-session (agent_folders/inspect_ui), "
        "rerun doctor --session-mcp-roots <returned-root>. Do not "
        "continue intake. CLI fallback is UNVERIFIED.",
        floor=True)
    sw_floors = stamp_wrapper_floors(root)
    row("stamp-wrapper-root", not sw_floors,
        f"session/install stamps + MCP wrapper root == {root}"
        if not sw_floors else "; ".join(sw_floors), floor=True)
    canonical = len([d for d in (root / "skills").iterdir()
                     if (d / "SKILL.md").is_file()]) if (root / "skills").is_dir() else 0
    row("canonical-skills", canonical > 0, f"{canonical} skills in skills/", floor=True)
    # Kit version + stale-session: a session predating a kit update
    # lacks new tools/skills and must not report them UNVERIFIED
    # (Safa Works: options_check.py missing in live session).
    sys.path.insert(0, str(root / "tools"))
    try:
        import session_start
        s = session_start.state(root)
        row("kit-version", True,
            f"{s['version']} fingerprint {s['fingerprint']} "
            f"({s['skills']} skills, {s['tools']} tools)")
        given_fp = session_fingerprint or os.environ.get(
            "KIT_SESSION_FINGERPRINT")
        # A supplied fingerprint must match EXACTLY — a matching
        # stamp must not mask a wrong supplied value, and a prefix
        # never matches. Stamp fallback only when none supplied.
        fp_ok = fingerprint_match(s["fingerprint"], given_fp) \
            if given_fp else \
            (bool(s["stamp"]) and not s["stale"]
             and not s.get("missing_stamp"))
        row("session-freshness", fp_ok,
            f"session fingerprint {given_fp or (s['stamp'] or {}).get('fingerprint')} "
            f"== current kit {s['fingerprint']}"
            if fp_ok else
            "FLOOR session fingerprint "
            f"{given_fp or (s['stamp'] or {}).get('fingerprint') or 'UNPROVEN'} "
            f"!= current kit {s['fingerprint']} — only next step: "
            "restart in the kit root (install first if binaries "
            "changed), then rerun doctor with "
            "--session-fingerprint <stamp>. Do not continue intake.",
            floor=True)
    except Exception as e:
        row("kit-version", False, f"session_start failed: {e}", floor=True)
    expected = ["agent_doctor.py", "session_start.py",
                "harness_matrix_check.py", "options_check.py",
                "detector.py", "coverage_check.py",
                "proof_sheet.py", "brief_reset.py",
                "workspace_walk.py"]
    missing = [x for x in expected if not (root / "tools" / x).is_file()]
    row("expected-tools", not missing,
        "all present" if not missing else
        f"missing {missing} — stale/partial kit copy, re-extract "
        "the current archive", floor=True)
    for m in MIRRORS:
        d = root / m
        n = len([x for x in d.iterdir() if (x / "SKILL.md").is_file()]) if d.is_dir() else 0
        row(f"mirror {m}", n >= canonical, f"{n} skills (canonical {canonical})")
    row(*census_row(root, harness))
    for c in CONFIGS:
        f = root / c
        ok, detail = f.is_file(), "present" if f.is_file() else "MISSING"
        if ok and c.endswith(".json"):
            try:
                json.loads(f.read_text())
            except ValueError as e:
                ok, detail = False, f"invalid JSON: {e}"
        if ok and "figcraft" not in f.read_text(errors="ignore"):
            ok, detail = False, "no figcraft server declared"
        row(f"mcp-config {c}", ok, detail, floor=True)
    # Automation roots must be THIS kit folder, never "." (F-005:
    # v5 session inherited v4 roots; opening the v5 .figcraft was
    # rejected). Wrapper derives absolute roots from its location;
    # install stamp records the folder it installed into.
    sys.path.insert(0, str(root / "tools"))
    try:
        import mcp_roots
        # Doctor/session path: require_stamp defaults True, so an
        # absent .kit-mcp.json floors here even though coverage/
        # detector note/skip it pre-install.
        root_floors = mcp_roots.findings(root)
    except Exception as e:  # checker itself broken = floor, not silence
        root_floors = [f"mcp_roots check failed: {e}"]
    row("mcp-automation-roots", not root_floors,
        f"absolute roots = {root} via tools/figcraft-mcp.sh"
        if not root_floors else "; ".join(root_floors),
        floor=True)

    binary = Path(os.environ.get("FIGCRAFT_CLI", root / "figcraft/bin/figcraft-cli"))
    if not binary.is_absolute():
        binary = root / binary
    exists = binary.is_file() and os.access(binary, os.X_OK)
    row("figcraft-binary", exists,
        str(binary) if exists else f"{binary} missing — run ./install.sh --profile=core, then RESTART the agent session (MCP tools register at session start)",
        floor=True)
    version = ""
    if exists:
        try:
            version = subprocess.run([str(binary), "--version"], capture_output=True,
                                     text=True, timeout=15).stdout.strip()
        except (OSError, subprocess.TimeoutExpired):
            version = ""
        row("figcraft-cli-fallback", binary_version_ok(version),
            f"{version} — CLI route always available: figcraft-cli run/info/export, tools/fcbuild.py, tools/fc_patch.py, tools/fc_ops.py"
            if binary_version_ok(version) else
            f"FLOOR figcraft-cli --version {version!r} != pinned "
            f"{PINNED_FIGCRAFT} — wrong/stale binary; rerun "
            "./install.sh --profile=core here, then restart. "
            "Any-version output never passes.",
            floor=True)
    row(*fetched_scripts_row(root), floor=True)
    row(*plugin_safety_row(root), floor=True)
    for name, ok, detail in gate_rows(root):
        row(name, ok, detail, floor=True)
    # FigCraft Snapshot (opt-in --extras=snapshot): row only when
    # installed; absent = opt-in not taken, never a floor. Present
    # but wrong version/missing browser = broken fetch, floor.
    snap = root / "apps/figcraft-snapshot"
    if snap.is_dir():
        snap_ok, snap_detail = True, []
        for browser in ("chrome", "firefox"):
            manifest = snap / browser / "manifest.json"
            try:
                ver = json.loads(manifest.read_text()).get("version")
            except Exception:
                ver = None
            snap_detail.append(f"{browser} {ver or 'MISSING'}")
            if ver != "0.8.1":
                snap_ok = False
        row("figcraft-snapshot", snap_ok,
            "0.8.1 pinned (" + ", ".join(snap_detail) + "); load-unpacked/"
            "store + MCP agent are host steps, signed-in captures are "
            "private data — references/figcraft-snapshot-adoption.md"
            if snap_ok else
            "installed but broken (" + ", ".join(snap_detail) +
            ", want 0.8.1 both) — re-run ./install.sh --extras=snapshot",
            floor=not snap_ok)
    mcp_ok = False
    if exists and do_handshake:
        mcp_ok, detail = handshake(binary, root)
        row("figcraft-mcp-handshake", mcp_ok, detail)
    elif exists:
        row("figcraft-mcp-handshake", False, "skipped (--no-handshake): UNVERIFIED")

    verdict, nxt = verdict_next(floors, mcp_ok, root)
    return {"root": str(root), "workspace": str(workspace),
            "live_session": {"workspace": str(workspace),
                             "mcp_roots": live_roots,
                             "fingerprint": session_fingerprint or
                             os.environ.get(
                                 "KIT_SESSION_FINGERPRINT"),
                             "proven": bool(ws_ok and roots_ok)},
            "verdict": verdict, "next": nxt,
            "floors": floors, "checks": rows}


def fixtures():
    import tempfile
    cases = [
        ("exact fingerprint matches",
         fingerprint_match("abc123", "abc123")),
        ("prefix fingerprint refused",
         not fingerprint_match("abc123", "abc")
         and not fingerprint_match("abc123", "a")),
        ("over-long fingerprint refused",
         not fingerprint_match("abc123", "abc1234")),
        ("empty fingerprint refused",
         not fingerprint_match("abc123", "")
         and not fingerprint_match("abc123", None)),
        ("pinned binary version passes",
         binary_version_ok("figcraft-cli 0.21.0")
         and binary_version_ok("0.21.0")
         and binary_version_ok("figcraft-cli v0.21.0")),
        ("wrong/prerelease binary version refused",
         not binary_version_ok("figcraft-cli 0.20.0")
         and not binary_version_ok("figcraft-cli 0.21.0-beta")
         and not binary_version_ok("figcraft-cli 10.21.0")
         and not binary_version_ok("")),
    ]
    with tempfile.TemporaryDirectory() as td:
        root = Path(td).resolve()
        (root / "tools").mkdir()
        (root / "tools/figcraft-mcp.sh").write_text(
            '#!/bin/sh\n[ "$1" = "--print-root" ] && '
            f'echo "{root}"\n')
        floors = stamp_wrapper_floors(root)
        cases.append(("missing stamps floor (both)",
                      sum("missing stamp" in f for f in floors) == 2))
        # Doctor's mcp_roots call uses the strict default: absent
        # .kit-mcp.json floors (coverage note/skip must not leak).
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import mcp_roots
        import plugins as _pl
        wasm = root / "figcraft-plugins/design2code/design2code.wasm"
        cases.append(("no plugin folder: plugin safety passes",
                      plugin_safety_row(root)[1]))
        wasm.parent.mkdir(parents=True); wasm.write_bytes(b"safe")
        cases.append(("unknown plugin build is not called unsafe",
                      plugin_safety_row(root)[1]))
        _pl.UNSAFE[hashlib.sha256(b"bad").hexdigest()] = "x 1"
        wasm.write_bytes(b"bad")
        bad = plugin_safety_row(root)
        cases.append(("known unsafe plugin floors with the repair command",
                      not bad[1] and "kit_upgrade.py apply" in bad[2]))
        wasm.unlink()
        cases.append(("missing .kit-mcp.json floors (doctor mode)",
                      any("missing install stamp" in f
                          for f in mcp_roots.findings(root))))
        for name in (".kit-session.json", ".kit-mcp.json"):
            (root / name).write_text(json.dumps({"root": str(root)}))
        cases.append(("stamps naming this root pass",
                      stamp_wrapper_floors(root) == []))
        (root / ".kit-mcp.json").write_text(json.dumps({}))
        cases.append(("stamp without root floors",
                      any("records no root" in f
                          for f in stamp_wrapper_floors(root))))
        # Workspace walk row: long AGENTS entry reflex is the
        # documented exception (ok, counted); projects/ product
        # tree is excluded; a broken factory contract floors.
        (root / "tools/workspace_walk.py").write_text(
            (Path(__file__).resolve().parent
             / "workspace_walk.py").read_text())
        (root / "AGENTS.md").write_text("# Kit\n" + "route\n" * 70)
        (root / "projects/p1").mkdir(parents=True)
        (root / "projects/p1/check.md").write_text("fail: local\n")
        walk_ok, walk_detail = workspace_walk_check(root)
        cases.append(("workspace walk: entry reflex exception ok, "
                      "projects excluded",
                      walk_ok and "0 floor, 1 reflex" in walk_detail
                      and "documented exception" in walk_detail))
        # Post-install: FigCraft's bundled README has relative links
        # that do not resolve inside the extracted tarball. Those
        # files are install-owned, not factory contracts.
        fig_readme = (root / "figcraft"
                      / "figcraft-cli-0.21.0-macos-universal"
                      / "README.md")
        fig_readme.parent.mkdir(parents=True)
        fig_readme.write_text("[mcp](docs/mcp.md)\n[cli](docs/cli.md)\n")
        walk_ok, walk_detail = workspace_walk_check(root)
        cases.append(("workspace walk: install-owned figcraft "
                      "README excluded",
                      walk_ok and "0 floor" in walk_detail))
        (root / "skills").mkdir()
        (root / "skills/CONTEXT.md").write_text(
            "# S\n## Inputs\n- `gone.md`\n")
        walk_ok, walk_detail = workspace_walk_check(root)
        cases.append(("workspace walk: broken contract floors",
                      not walk_ok and "FLOOR" in walk_detail))
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "tools").mkdir()
        import shutil
        shutil.copy(Path(__file__).resolve().parent /
                    "skill_census.py", root / "tools/skill_census.py")
        for mirror in (".agents/skills", ".claude/skills"):
            d = root / mirror / "demo-skill"
            d.mkdir(parents=True)
            (d / "SKILL.md").write_text(
                "---\nname: demo-skill\ndescription: demo\n---\nbody\n")
        dup_cursor, _ = duplicate_loaded_roots(
            root, "cursor", home=root / "nohome")
        dup_claude, _ = duplicate_loaded_roots(
            root, "claude", home=root / "nohome")
        cases.append(("duplicate loaded roots: cursor cross-load "
                      "warned, claude single root clean",
                      bool(dup_cursor) and dup_claude == []))
    with tempfile.TemporaryDirectory() as td:
        # Issue #59: untouched template/example project under
        # projects/ must not floor doctor options-gates; a started
        # gate (shown claimed, placeholders left) still floors.
        root = Path(td)
        (root / "tools").mkdir()
        import shutil
        for tool in ("options_check.py", "workspace_walk.py"):
            shutil.copy(Path(__file__).resolve().parent / tool,
                        root / "tools" / tool)
        ex = root / "projects/example"
        ex.mkdir(parents=True)
        (ex / "OPTIONS.md").write_text(
            "status: awaiting-pick\nshown: no\n"
            "shown-evidence: <sheet sha256>\n"
            "design-pick: <number>\n")
        rows = dict((n, (ok, d)) for n, ok, d in gate_rows(root))
        cases.append(("options-gates: untouched template example "
                      "skipped, not floored (#59)",
                      rows["options-gates"][0]
                      and "skipped untouched" in
                      rows["options-gates"][1]))
        (ex / "OPTIONS.md").write_text(
            "status: awaiting-pick\nshown: yes — inline\n"
            "shown-evidence: <sheet sha256>\n")
        rows = dict((n, (ok, d)) for n, ok, d in gate_rows(root))
        cases.append(("options-gates: started gate with "
                      "placeholders still floors",
                      not rows["options-gates"][0]
                      and "example:" in rows["options-gates"][1]))
    for name, passed in cases:
        print(f"{'ok  ' if passed else 'FAIL'} {name}")
    print(f"agent_doctor fixtures: "
          f"{sum(p for _, p in cases)}/{len(cases)} passed")
    return 0 if all(p for _, p in cases) else 1


def main(argv):
    if "--help" in argv or "-h" in argv:
        print(__doc__)
        return 0
    if "--fixtures" in argv:
        return fixtures()
    def arg_value(flag):
        if flag not in argv:
            return None
        i = argv.index(flag)
        return argv[i + 1] if i + 1 < len(argv) else None
    root = Path(arg_value("--root") or Path.cwd())
    workspace = arg_value("--workspace") or \
        os.environ.get("KIT_WORKSPACE") or str(Path.cwd())
    harness = arg_value("--harness") or ""
    result = check(root, do_handshake="--no-handshake" not in argv,
                   workspace=workspace, harness=harness or None,
                   session_mcp_roots=arg_value("--session-mcp-roots"),
                   session_fingerprint=arg_value(
                       "--session-fingerprint"))
    if harness:
        try:
            matrix = json.loads((root / "harness.json").read_text())
            row_h = matrix["harnesses"][harness]
            result["harness"] = {"name": harness, **row_h}
        except Exception as e:
            result["harness"] = {"name": harness, "error": str(e)}
            result["verdict"] = "NOT READY"
    if "--json" in argv:
        print(json.dumps(result, indent=2))
    else:
        for r in result["checks"]:
            tag = {"ok": "ok  ", "warn": "WARN",
                   "fail": "FAIL"}[r.get("level") or
                                   ("ok" if r["ok"] else "fail")]
            print(f"{tag} {r['check']}: {r['detail']}")
        h = result.get("harness")
        if h and "error" not in h:
            print(f"harness {h['name']} ({h['label']}, {h['status']}): "
                  f"workspace: {h['workspaceRoot']}")
            print(f"  trust: {h['trust']} restart: {h['restart']}")
            print(f"  presentation: {h['presentation']}")
            print(f"  hooks: {'; '.join(h.get('hooks') or ['none shipped'])}")
            print(f"  verify: {'; '.join(h['verify'])}")
        elif h:
            print(f"harness {h['name']}: UNKNOWN — {h['error']}")
        print(f"verdict: {result['verdict']}")
        print(f"next: {result['next']}")
    return 1 if result["verdict"] == "NOT READY" else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
