#!/usr/bin/env python3
"""Stage gate: one quiet verdict per human-checkpoint stage.

Runs only the checkers appropriate to the stage (subprocess, output
captured — full detail to PROJECT/checks/<stage>.txt, 8-12 lines to
stdout): intake/inventory/strategy = stage+routing+findings
registers (unconditional: missing register floors, never skips);
axes/design/mark/identity = options_check --require +
detector --summary; code = detector --summary + frontend-lint
--strict; assets/launch/on-demand = detector --summary (options
when a manifest exists); copy_check on COPY.md when present,
findings/stage/routing registers unconditional at every stage
(register-less/empty never READY; unpicked OPTIONS.md blocks
READY at every stage); workspace_walk at any stage when the
project carries a CONTEXT.md contract (workspace-form projects).
Every stage-map stage (0-intake..8-launch, on-demand) is a valid
--stage, so stage packs always emit a runnable gate command.
Parses OPTIONS.md for
awaiting status + missing *-pick fields, FINDINGS.md for
waiting-human rows (separate from open defects), and COPY.md/STAGES.md
for the recorded copy verdict. Refuses to continue (exit 1) while a
required human pick or copy approval is missing — selection is the
user's eye, copy is approved before layout; a recommendation is not
a pick.

Usage:
  gate.py PROJECT [--stage intake|inventory|strategy|axes|copy|
      identity|mark|design|code|assets|launch|on-demand]
      Stage inferred from STATUS.md when omitted (default design).
  gate.py --fixtures     self-test in a temp project
Verdict: READY (exit 0) | WAITING-HUMAN | NOT READY (exit 1).
"""
import argparse, hashlib, os, re, struct, subprocess, sys, tempfile, zlib
from datetime import date
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
STAGES = ("intake", "inventory", "strategy", "axes", "copy",
          "identity", "mark", "design", "code", "assets",
          "launch", "on-demand", "present")
AXES = ("colors", "schemas", "typography", "imagery")
PICK_ALIASES = {"colors": ("colors-pick", "color-pick"),
                "schemas": ("schemas-pick", "schema-pick"),
                "typography": ("typography-pick", "type-pick"),
                "imagery": ("imagery-pick", "image-pick"),
                "design": ("design-pick",), "mark": ("mark-pick",)}
REQUIRED_PICKS = {"intake": (), "inventory": (), "strategy": (),
                  "axes": AXES, "copy": (),
                  "identity": AXES + ("mark",), "mark": ("mark",),
                  "design": ("design",), "code": (), "assets": (),
                  "launch": AXES + ("design", "mark"),
                  "present": AXES + ("design", "mark"),
                  "on-demand": ()}
COPY_REQUIRED = {"design", "copy", "code", "launch", "present"}
INFER = [("launch", r"launch|deploy|go-live|ship"),
         ("intake", r"\bintake\b"),
         ("inventory", r"\binventory\b"),
         ("strategy", r"\bstrategy\b|positioning"),
         ("identity", r"\bidentity\b"),
         ("assets", r"\bassets?\b|banner|og image"),
         ("code", r"\bcode\b|frontend|implementation|build"),
         ("mark", r"mark|logo|icon"),
         ("copy", r"copy|tone|voice|wording"),
         ("axes", r"axes|consult|colou?rs?|schemas?|typography|"
                  r"imagery|art direction"),
         ("design", r"design|options|layout|screen"),
         ("on-demand", r"on-demand")]


def field(text, name):
    m = re.search(rf"(?im)^\s*{re.escape(name)}:\s*(.+?)\s*$", text)
    return m.group(1).strip() if m else None


def _strip(text):
    """Blank HTML comments + fenced code: quoted examples of
    status:/pick:/copy-approved: are not the gate record."""
    def blank(m):
        return "".join("\n" if c == "\n" else " " for c in m.group(0))
    text = re.sub(r"```.*?```|~~~.*?~~~", blank, text, flags=re.S)
    return re.sub(r"<!--.*?-->", blank, text, flags=re.S)


GENERIC_HUMAN = {"", "human", "team", "tbd", "todo", "someone",
                 "anyone", "unassigned", "agent", "ai", "executor",
                 "assistant", "bot", "system", "sidra", "claude",
                 "grok", "none", "-", "placeholder", "reviewer",
                 "owner", "user", "client"}


def _valid_human(name):
    name = (name or "").strip().strip(".,;:`'\"()[]{}<>")
    return len(name) >= 2 and name.lower() not in GENERIC_HUMAN \
        and not re.search(r"PLACEHOLDER|\{\{|<|>", name, re.I)


def _valid_date(text):
    try:
        return date.fromisoformat(text) <= date.today()
    except ValueError:
        return False


def infer_stage(project):
    status = project / "STATUS.md"
    if status.exists():
        text = status.read_text(errors="ignore")
        m = re.search(r"(?im)^.*\bstage:\s*(.+)$", text)
        hay = (m.group(1) if m else text).lower()
        for stage, pat in INFER:
            if re.search(pat, hay):
                return stage
    return "design"


def waiting_picks(project, stage):
    """(missing pick names, options status, sheet path)."""
    f = project / "OPTIONS.md"
    if not f.exists():
        return [f"{a}-pick" for a in REQUIRED_PICKS[stage]], \
            "no OPTIONS.md", None
    text = _strip(f.read_text(errors="ignore"))
    status = (field(text, "status") or "?").lower().split()[0] \
        if field(text, "status") else "?"
    missing = []
    for axis in REQUIRED_PICKS[stage]:
        if any(re.match(r"\s*(?:option\s*)?[A-Za-z]?[1-9]\d*\b",
                        field(text, n) or "", re.I)
               and not re.search(r"PLACEHOLDER|\{\{|<[^>]+>",
                                 field(text, n) or "", re.I)
               for n in PICK_ALIASES[axis]):
            continue
        consulted = (field(text, f"{axis}-consulted") or "").lower()
        if consulted.startswith("not-applicable") and \
                len(consulted) > len("not-applicable") + 3 and \
                not re.search(r"PLACEHOLDER|\{\{|<[^>]+>|\bTODO\b",
                              consulted, re.I):
            continue
        if axis == "typography" and \
                (field(text, "typography-accepted") or "").lower() \
                .startswith("yes"):
            continue
        # Launch only enforces picks for gates that exist in OPTIONS.md.
        if stage == "launch" and axis in ("design", "mark") and \
                not re.search(rf"(?im)^#{{1,3}}\s+{axis} options", text):
            continue
        missing.append(f"{axis}-pick")
    return missing, status, field(text, "sheet")


def copy_verdict(project):
    for name in ("COPY.md", "STAGES.md"):
        f = project / name
        if not f.exists():
            continue
        text = _strip(f.read_text(errors="ignore"))
        for m in re.finditer(
                r"(?im)^\s*(?:[-*]\s*)?copy-approved:\s*(\S+)\s+"
                r"(\d{4}-\d{2}-\d{2})\b", text):
            if _valid_human(m.group(1)) and _valid_date(m.group(2)):
                return f"copy-approved: {m.group(1)} {m.group(2)}"
        for m in re.finditer(
                r"(?im)^\s*(?:[-*]\s*)?copy-deferred-human:\s*(.+)$",
                text):
            reason = m.group(1).strip()
            if len(reason) >= 8 and not re.search(
                    r"PLACEHOLDER|\{\{|<[^>]+>|\b(TODO|TBD)\b|"
                    r"^not\b.*\bdeferred\b", reason, re.I):
                return f"copy-deferred-human: {reason[:60]}"
    return None


def findings_state(project):
    """(waiting-human ids, open floor/high + malformed count).

    Columns are mapped from the register header (findings_check
    contract), never assumed positional: a reordered register
    must not hide waiting-human / open-high rows from the gate.
    Truncated rows after the header block (malformed = not READY).
    """
    f = project / "FINDINGS.md"
    if not f.exists():
        return [], 0
    waiting, blocking, header = [], 0, None
    cols = ("id", "finding", "source", "kind", "severity", "owner",
            "status", "plan", "evidence", "date")
    for line in _strip(f.read_text(errors="ignore")).splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip().strip("`")
                 for c in line.strip().strip("|").split("|")]
        low = [c.lower() for c in cells]
        if "id" in low and "status" in low:
            header = {}
            for i, name in enumerate(low):
                for col in cols:
                    if name.startswith(col) or (col == "plan" and
                            ("adoption" in name or
                             "decision" in name)):
                        header.setdefault(col, i)
            header["_width"] = len(cells)
            continue
        if header is None or set("".join(cells)) <= set("-: "):
            continue
        if len(cells) != header["_width"] or \
                not {"id", "severity", "status"} <= set(header):
            blocking += 1  # truncated/malformed row: never READY
            continue
        rid = cells[header["id"]]
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9]*-\d+", rid):
            blocking += 1
            continue
        status = cells[header["status"]].lower()
        if status == "waiting-human":
            waiting.append(rid)
        elif status == "open" and \
                cells[header["severity"]].lower() in ("floor", "high"):
            blocking += 1
    return waiting, blocking


def has_context(project):
    """Any CONTEXT.md contract in the project (workspace forms
    stamped by project_init --form; product projects have none
    until a folder contract is added). Skip dirs match
    workspace_walk's own SKIP set."""
    skip = {".git", "node_modules", "vendor", "__pycache__", ".venv"}
    for dirpath, dirnames, filenames in os.walk(project):
        dirnames[:] = [d for d in dirnames if d not in skip]
        if "CONTEXT.md" in filenames:
            return True
    return False


WORKSPACE_FORMS = ("pipeline", "record-library", "knowledge-bundle",
                   "context-map", "system-map")


def workspace_form(project):
    """Non-product form recorded by project_init --form, else None.
    A workspace-form project gates on the walk test alone: product
    registers (STAGES/ROUTING/FINDINGS) are not its contract, and
    flooring it for missing them would make every stamped form
    NOT READY by construction. Marker must be in STATUS.md and no
    product STAGES.md may exist (a product project cannot opt out
    of registers by writing a form line)."""
    status = project / "STATUS.md"
    if not status.exists() or (project / "STAGES.md").exists():
        return None
    m = re.search(r"(?im)^Form \(human pick\):\s*([a-z-]+)",
                  status.read_text(errors="ignore"))
    return m.group(1) if m and m.group(1) in WORKSPACE_FORMS else None


def checker_plan(project, stage):
    """[(label, argv)] — only this stage's checkers.

    Register checkers (stage/routing/findings) are unconditional at
    intake/inventory/strategy: a missing register is a Floor from
    the checker itself, not a silent skip. At later stages they run
    when their register exists (detector also covers them).
    Detector --summary runs at every visual/build gate
    (axes/design/mark/identity/code/assets/launch/on-demand), not
    launch only — a design/mark presented over detector Floors is
    not a gate pass."""
    plan = []
    def add(label, script, *args, when=True):
        if when:
            plan.append((label, [sys.executable, str(TOOLS / script),
                                 *args]))
    p = str(project)
    if workspace_form(project):
        add("workspace", "workspace_walk.py", p)
        return plan
    # Registers are unconditional at EVERY stage: a register-less
    # (or empty) project must never gate READY at code/assets/
    # on-demand just because the early-stage checks were skipped.
    registers = True
    if stage in ("axes", "design", "mark", "identity"):
        add("options", "options_check.py", p, "--require")
    else:
        add("options", "options_check.py", p,
            when=(project / "OPTIONS.md").exists())
    if stage in ("axes", "design", "mark", "identity", "code",
                 "assets", "launch", "on-demand", "present"):
        add("detector", "detector.py", p, "--summary")
    if stage == "code":
        # Explicit frontend detail in checks/code.txt; detector
        # already includes frontend-lint in its summary counts.
        add("frontend", "frontend-lint.py", p, "--strict")
    add("copy", "copy_check.py", str(project / "COPY.md"),
        when=(project / "COPY.md").exists())
    # Workspace-form contract audit at ANY stage: a broken
    # CONTEXT.md (missing sections, unresolved inputs, no entry
    # catalog) floors the gate, not just a late-stage check.
    add("workspace", "workspace_walk.py", p, when=has_context(project))
    add("findings", "findings_check.py", "--summary", p)
    add("stage", "stage_check.py", p)
    add("routing", "routing_check.py", p)
    add("completeness", "completeness_check.py", p,
        when=stage == "present" or (project / "COMPLETENESS.md").exists())
    add("skill-census", "skill_census.py", p, "--check", "--stage",
        "launch" if stage == "present" else stage)
    return plan

def run_checkers(project, stage):
    """[(label, rc, floors, output)]; floors parsed from summaries."""
    results = []
    for label, argv in checker_plan(project, stage):
        if not Path(argv[1]).exists():
            results.append((label, 1, 1,
                            f"FLOOR checker {argv[1]} missing — "
                            "UNVERIFIED, not a pass"))
            continue
        try:
            r = subprocess.run(argv, capture_output=True, text=True,
                               timeout=300)
            out = (r.stdout + r.stderr).strip()
            rc = r.returncode
        except subprocess.TimeoutExpired:
            out, rc = "FLOOR checker timed out after 300s", 1
        counts = [int(n) for n in re.findall(r"(\d+) floor\b", out)]
        floors = max(counts) if counts else \
            sum(1 for l in out.splitlines() if "FLOOR" in l)
        if label == "detector":
            # Detector's project verdict re-counts unpicked options /
            # waiting-human / open findings as blockers (exit 1 even
            # at 0 checker floors). Gate computes WAITING-HUMAN from
            # picks/findings/copy itself; count only checker floors
            # so a clean-but-unpicked gate stays WAITING-HUMAN, not
            # NOT READY. No checker-verdict line = crash = floor.
            m = re.search(r"checker verdict: .+? — (\d+) floor", out)
            floors = int(m.group(1)) if m else max(floors, 1)
        elif rc and not floors:
            floors = 1
        results.append((label, rc, floors, out))
    if stage == "copy" and not (project / "COPY.md").exists():
        results.append(("copy", 1, 1,
                        "FLOOR COPY.md missing — copywriting-voice "
                        "before layout (templates/COPY.md)"))
    return results


# Checkers detector already runs on the same project: gate keeps
# them for stage detail (options --require, census --stage,
# frontend --strict) but must not count their floors twice.
DETECTOR_COVERED = {"options", "copy", "workspace", "findings",
                    "stage", "routing", "completeness",
                    "skill-census", "frontend"}

def floor_total(results):
    """Detector floors + uncovered floors, once per condition.

    A covered checker flooring while detector floors 0 keeps 1:
    its stage-specific semantics (missing OPTIONS under --require,
    census stage pack) are not in detector's verdict."""
    det = next((f for l, _, f, _ in results if l == "detector"), None)
    total = 0
    for label, _rc, floors, _out in results:
        if label == "detector" or det is None:
            total += floors
        elif label in DETECTOR_COVERED:
            total += 1 if floors and not det else 0
        else:
            total += floors
    return total

def gate(project, stage):
    project = Path(project).expanduser()
    if not project.is_dir():
        print(f"gate: {project} is not a project directory",
              file=sys.stderr)
        return 2
    results = run_checkers(project, stage)
    floors = floor_total(results)
    form = workspace_form(project)
    picks, opt_status, sheet = ([], "workspace-form", None) if form \
        else waiting_picks(project, stage)
    verdict_copy = copy_verdict(project)
    copy_missing = not form and stage in COPY_REQUIRED \
        and not verdict_copy
    waiting, blocking = ([], 0) if form else findings_state(project)
    # An OPTIONS.md that is not picked blocks READY at every
    # stage (code/assets/on-demand included): awaiting-pick with
    # stray pick fields, or a garbage status, is still unpicked.
    unpicked = not form and (project / "OPTIONS.md").exists() and \
        opt_status != "picked"
    human = bool(picks or copy_missing or waiting or unpicked)
    verdict = "NOT READY" if floors or blocking else \
        "WAITING-HUMAN" if human else "READY"
    proofs = sorted(str(p.relative_to(project))
                    for p in (project / "proofs").rglob("*")
                    if p.is_file()) if (project / "proofs").is_dir() \
        else []
    checks = project / "checks"
    checks.mkdir(exist_ok=True)
    detail = checks / f"{stage}.txt"
    lines = [f"gate {stage} {project} verdict={verdict} "
             f"floors={floors} options-status={opt_status}",
             f"waiting picks: {', '.join(picks) or 'none'}",
             f"copy verdict: {verdict_copy or 'MISSING'}",
             f"waiting-human findings: {', '.join(waiting) or 'none'}"
             f"; open floor/high: {blocking}",
             f"sheet: {sheet or '-'}; proofs: "
             f"{', '.join(proofs[:12]) or 'none'}", ""]
    for label, rc, fl, out in results:
        lines += [f"== {label} (exit {rc}, {fl} floor) ==", out, ""]
    detail.write_text("\n".join(lines), encoding="utf-8")
    first_floor = next((l.strip()[:110] for _, _, _, out in results
                        for l in out.splitlines() if "FLOOR" in l), "")
    if unpicked and not picks:
        nxt = ("OPTIONS.md is not picked (status: "
               f"{opt_status}) — show the sheet inline, record the "
               "human pick + status: picked; no stage proceeds "
               "past an awaiting pick")
    elif picks:
        nxt = (f"show {sheet or 'the options sheet'} inline, ask pick "
               f"by number ({', '.join(picks)}); recommendation only, "
               "commit nothing until the human picks")
    elif copy_missing:
        nxt = ("get recorded copy verdict (copy-approved: <human> "
               "YYYY-MM-DD in COPY.md) before layout/launch")
    elif waiting:
        nxt = (f"human decision owed on {', '.join(waiting)} "
               "(FINDINGS.md waiting-human) — do not proceed past it")
    elif floors or blocking:
        nxt = f"fix floors (first: {first_floor or 'see detail'}), rerun gate"
    elif form:
        nxt = (f"workspace form {form}: walk clean — run the form's "
               "contracts; human check per CONTEXT.md Check section")
    else:
        nxt = f"proceed past {stage} gate; record pick/verdict in OPTIONS.md/STAGES.md"
    print(f"gate: {stage} {project}")
    print(f"verdict: {verdict}")
    print("floors: " + (", ".join(f"{l} {f}" for l, _, f, _ in results)
                        or "no checkers ran")
          + f" (total {floors}; detector-covered counted once)")
    print(f"waiting picks: {', '.join(picks) or 'none'}"
          f" (OPTIONS.md status: {opt_status})")
    print(f"waiting-human findings: {', '.join(waiting) or 'none'}"
          f"; open floor/high: {blocking}")
    print("copy approval: " + (verdict_copy or
          ("MISSING — required" if copy_missing else "not required here")))
    print(f"proof: sheet={sheet or '-'} proofs/="
          + (f"{len(proofs)} file(s), first {proofs[0]}" if proofs
             else "none"))
    print(f"detail: {detail}")
    print(f"next: {nxt}")
    return 0 if verdict == "READY" else 1


def fixtures():
    ok = True
    _r = lambda l, f: (l, 1 if f else 0, f, "")
    assert floor_total([_r("detector", 3), _r("copy", 2),
                        _r("findings", 1)]) == 3
    assert floor_total([_r("detector", 0), _r("options", 2)]) == 1
    assert floor_total([_r("copy", 2), _r("findings", 1)]) == 3
    assert floor_total([_r("detector", 2), _r("other", 1)]) == 3
    print("  ok: floor_total counts detector-covered floors once")
    def check(name, cond):
        nonlocal ok
        print(f"  {'ok' if cond else 'FAIL'}: {name}")
        ok &= bool(cond)
    with tempfile.TemporaryDirectory() as td:
        proj = Path(td) / "proj"
        (proj / "design").mkdir(parents=True)
        (proj / "proofs").mkdir()
        def png(seed):
            w, h = 64, 48
            rgb = bytes(hashlib.sha256(seed.encode()).digest()[:3])
            raw = b"".join(b"\x00" + rgb * w for _ in range(h))
            def chunk(tag, data):
                return (struct.pack(">I", len(data)) + tag + data
                        + struct.pack(
                            ">I", zlib.crc32(tag + data) & 0xffffffff))
            return (b"\x89PNG\r\n\x1a\n"
                    + chunk(b"IHDR", struct.pack(
                        ">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                    + chunk(b"IDAT", zlib.compress(raw))
                    + chunk(b"IEND", b""))
        names = ["sheet"] + [f"{k}-{n}" for k in
                             ("color", "schema", "type", "imagery",
                              "design", "mark") for n in (1, 2)]
        for n in names:
            (proj / "design" / f"{n}.png").write_bytes(png(n))
        (proj / "proofs" / "hero.png").write_bytes(png("hero"))
        asset_files = [f"design/{n}.png" for n in names] + ["proofs/hero.png"]
        (proj / "assets-manifest.json").write_text(
            '{"assets":[' + ",".join(
                '{"file":"%s","source":"own-code","licence":"own",'
                '"mode":"shipped"}' % f for f in asset_files) + "]}\n")
        sheet_hash = hashlib.sha256(png("sheet")).hexdigest()
        # Registers: waived stages + complete routing + kernel, so
        # READY below is earned, not register-less.
        stage_names = ["intake", "inventory", "strategy",
                       "tone-copy", "identity", "design", "tokens",
                       "imagery", "motion", "stack", "routing",
                       "launch"]
        (proj / "STAGES.md").write_text(
            "# Stages\n| Stage | Status | Evidence |\n|---|---|---|\n"
            + "\n".join(f"| {st} | waived | fixture gate project |"
                        for st in stage_names) + "\n")
        skills = sorted(d.name for d in
                        (TOOLS.parent / "skills").iterdir()
                        if (d / "SKILL.md").exists())
        (proj / "ROUTING.md").write_text(
            "# Routing\n| Skill | Status | Evidence |\n|---|---|---|\n"
            + "\n".join(f"| `{sk}` | not-applicable | fixture gate |"
                        for sk in skills) + "\n")
        (proj / "SPEC-KERNEL.md").write_text(
            "# Kernel\n" + "".join(
                f"## {sec}\nFixture human decision, evidence "
                "recorded, verdict READY.\n"
                for sec in ("Identity & path/bundle",
                            "Problem & audience", "Scope / non-scope",
                            "Decisions (human picks)",
                            "Artefacts & evidence",
                            "Constraints & licences",
                            "Open placeholders/assumptions",
                            "Verdict")))
        (proj / "MEMLOG.md").write_text("# Memlog\nFixture entry.\n")
        # Census: every stage skill decided pull-missing (fixture
        # harness has none) with real canonical hashes so the
        # census check (stale-hash floor) passes earned.
        import json as _json
        sys.path.insert(0, str(TOOLS))
        import skill_census as _census
        _kit = _census.kit_skills()
        _smap = _json.loads((TOOLS.parent / "stage-map.json").read_text())
        _need = sorted({sk for spec in _smap["marketing-site"].values()
                        if isinstance(spec, dict)
                        for sk in spec.get("skills", [])})
        (proj / "SKILL-CENSUS.json").write_text(_json.dumps(
            {"stage": "design", "path": "marketing-site", "decisions": [
                {"skill": sk, "decision": "pull-missing",
                 "reason": "fixture harness has none",
                 "kit_hash": _kit[sk]["hash"],
                 "existing_hash": None, "existing_path": None}
                for sk in _need]}))
        (proj / "STATUS.md").write_text(
            "# STATUS — proj\n\nStage: design options gate.\n")
        # Scan-first: existing files without ENTRY-STATE.md floor
        # detector (KIT-074). Stamp after the fixture tree exists.
        subprocess.run(
            [sys.executable, str(TOOLS / "project_scan.py"),
             str(proj), "--write"],
            check=False, capture_output=True, text=True)
        (proj / "COPY.md").write_text(
            "# Copy\n\nHeadline: Segments that ship.\n")
        (proj / "FINDINGS.md").write_text(
            "# Findings register — proj\n\n"
            "| ID | Finding | Source | Kind | Severity | Owner | "
            "Status | Plan / adoption decision | Evidence | Date |\n"
            "|---|---|---|---|---|---|---|---|---|---|\n"
            "| F-001 | Palette undecided at gate | options gate | risk "
            "| high | sidra | waiting-human | waiting-human: hady — "
            "decision needed: pick palette number | OPTIONS.md | "
            "2026-12-20 |\n")
        axes = "\n".join(
            f"{a}-consulted: yes — shown inline in chat\n"
            f"{a}-recommendation: Option 1 (recommendation only)"
            for a in AXES)
        (proj / "OPTIONS.md").write_text(f"""# Options gate
status: awaiting-pick
round: A-directions
axes-varied: schema, palette, typography, imagery
schema-locked: no
shown: yes — rendered images attached inline in chat
shown-evidence: sheet sha256:{sheet_hash}
shown-at: 2026-12-20
sheet: design/sheet.png
recommendation: Option 1 (recommendation only)
pick-prompt: Reply with color number + schema number + typography number + imagery number + design number + mark number
{axes}

## Color options
| # | name | hex | contrast | rationale | swatch |
|---|---|---|---|---|---|
| 1 | paper | #FAF6EF / #1C1917 | 16.2:1 | warm register | design/color-1.png |
| 2 | ink | #101828 / #F9FAFB | 17.0:1 | dark register | design/color-2.png |

## Schema options
| # | name | rationale | image |
|---|---|---|---|
| 1 | roster | logo is the roster | design/schema-1.png |
| 2 | ledger-free | reading path first | design/schema-2.png |

## Typography options
| # | pairing | coverage | licence | rationale | specimen |
|---|---|---|---|---|---|
| 1 | Plex Sans + Plex Arabic | EN+AR | OFL | neutral | design/type-1.png |
| 2 | Fraunces + Noto Naskh | EN+AR | OFL | editorial | design/type-2.png |

## Imagery options
| # | kind | rationale | image |
|---|---|---|---|
| 1 | vector | exact geometry | design/imagery-1.png |
| 2 | type-led | words carry it | design/imagery-2.png |

## Design options
| # | name | image |
|---|---|---|
| 1 | roster | design/design-1.png |
| 2 | bars | design/design-2.png |

## Mark options
| # | name | image |
|---|---|---|
| 1 | hexagon | design/mark-1.png |
| 2 | bars | design/mark-2.png |

## Report
Sheet shown to user: design/sheet.png — pick pending.
""")
        check("stage inferred design from STATUS.md",
              infer_stage(proj) == "design")
        rc = gate(proj, "design")
        detail = (proj / "checks" / "design.txt").read_text()
        check("missing design-pick + copy approval refuses (exit 1)",
              rc == 1)
        check("detail written with checker output",
              "options" in detail and "waiting picks: design-pick"
              in detail)
        check("clean-but-unpicked gate is WAITING-HUMAN, not NOT READY "
              "(detector project blockers not double-counted)",
              "verdict=WAITING-HUMAN" in detail)
        picks, _, sheet = waiting_picks(proj, "axes")
        check("axes picks all missing pre-pick",
              picks == [f"{a}-pick" for a in AXES] and
              sheet == "design/sheet.png")
        (proj / "OPTIONS.md").write_text(
            (proj / "OPTIONS.md").read_text().replace(
                "status: awaiting-pick", "status: picked")
            + "\ndesign-pick: 1\nmark-pick: 1\n"
            + "chat-fallback: fixture harness has no Kit UI session\n")
        with open(proj / "COPY.md", "a") as fh:
            fh.write("\ncopy-approved: hady 2026-12-20\n")
        (proj / "FINDINGS.md").write_text(
            (proj / "FINDINGS.md").read_text().replace(
                "waiting-human | waiting-human: hady — decision "
                "needed: pick palette number",
                "fixed | palette picked at gate, recorded in OPTIONS.md"))
        rc = gate(proj, "design")
        check("pick + copy approval + closed finding -> READY exit 0",
              rc == 0)
        labels = {st: [l for l, _ in checker_plan(proj, st)]
                  for st in STAGES}
        check("intake plan = registers (stage/routing/findings)",
              {"stage", "routing", "findings"} <= set(labels["intake"]))
        check("identity plan = options + detector",
              {"options", "detector"} <= set(labels["identity"]))
        check("code plan = detector + frontend",
              {"detector", "frontend"} <= set(labels["code"]))
        check("axes/design/mark run detector --summary (not launch only)",
              all("detector" in labels[st]
                  for st in ("axes", "design", "mark"))
              and all("--summary" in argv for st in STAGES
                      for l, argv in checker_plan(proj, st)
                      if l == "detector"))
        check("every gate stage has a non-empty checker plan",
              all(labels[st] for st in STAGES))
        ipicks, _, _ = waiting_picks(proj, "identity")
        check("identity waiting picks = axes (mark picked)",
              ipicks == [f"{a}-pick" for a in AXES])
        for stage_name in ("intake", "identity", "code", "assets"):
            (proj / "STATUS.md").write_text(
                f"# STATUS\n\nStage: {stage_name}.\n")
            check(f"stage inferred {stage_name} from STATUS.md",
                  infer_stage(proj) == stage_name)
        bare = Path(td) / "bare"
        bare.mkdir()
        check("no OPTIONS.md waiting picks carry -pick suffix",
              waiting_picks(bare, "identity")[0]
              == [f"{a}-pick" for a in AXES] + ["mark-pick"])
        check("intake gate on register-less project refuses (exit 1)",
              gate(bare, "intake") == 1)
        check("registers unconditional in every stage plan",
              all({"findings", "stage", "routing"} <=
                  {l for l, _ in checker_plan(bare, st)}
                  for st in STAGES))
        for st in ("code", "assets", "on-demand", "copy", "launch"):
            check(f"empty/register-less {st} gate never READY",
                  gate(bare, st) == 1)
        # Awaiting OPTIONS blocks even a stage with no required
        # picks, even when stray pick fields are present.
        (proj / "OPTIONS.md").write_text(
            (proj / "OPTIONS.md").read_text().replace(
                "status: picked", "status: awaiting-pick"))
        rc = gate(proj, "assets")
        detail = (proj / "checks" / "assets.txt").read_text()
        check("awaiting-pick assets gate is WAITING-HUMAN, not READY",
              rc == 1 and "verdict=WAITING-HUMAN" in detail)
        (proj / "OPTIONS.md").write_text(
            (proj / "OPTIONS.md").read_text().replace(
                "status: awaiting-pick", "status: picked"))
        # Copy approver/date validation.
        cproj = Path(td) / "copyproj"
        cproj.mkdir()
        for label, body, want in (
                ("agent approver", "copy-approved: agent 2026-12-20", False),
                ("generic approver", "copy-approved: human 2026-12-20", False),
                ("impossible date", "copy-approved: hady 2026-99-99", False),
                ("future date", "copy-approved: hady 2999-01-01", False),
                ("commented approval",
                 "<!-- copy-approved: hady 2026-12-20 -->", False),
                ("fenced approval",
                 "```\ncopy-approved: hady 2026-12-20\n```", False),
                ("real approval", "copy-approved: hady 2026-12-20", True)):
            (cproj / "COPY.md").write_text("# Copy\n" + body + "\n")
            check(f"copy verdict {label}",
                  bool(copy_verdict(cproj)) == want)
        # Findings header mapping: reordered columns still seen.
        fproj = Path(td) / "findproj"
        fproj.mkdir()
        (fproj / "FINDINGS.md").write_text(
            "# Findings\n| Status | Severity | ID | Finding |\n"
            "|---|---|---|---|\n"
            "| waiting-human | high | F-009 | Pick owed |\n"
            "| open | floor | F-010 | Broken thing |\n"
            "| open | high | F-011 |\n")
        waiting, blocking = findings_state(fproj)
        check("findings header mapping + truncated row blocks",
              waiting == ["F-009"] and blocking == 2)
        # Workspace contracts: no CONTEXT.md = no walk checker;
        # a bad CONTEXT.md floors the gate at any stage; a good
        # one passes that checker (proj registers are READY-clean,
        # intake needs no picks, so READY is earned end to end).
        check("no CONTEXT.md -> no workspace checker in any plan",
              all("workspace" not in
                  {l for l, _ in checker_plan(bare, st)}
                  for st in STAGES))
        (proj / "AGENTS.md").write_text(
            "# Fixture workspace\nRoute: 01_work/CONTEXT.md\n")
        (proj / "01_work").mkdir()
        (proj / "01_work" / "CONTEXT.md").write_text(
            "# Work\n## Inputs\n- `gone.md`\n")
        check("CONTEXT.md -> workspace checker at every stage",
              all("workspace" in
                  {l for l, _ in checker_plan(proj, st)}
                  for st in STAGES))
        rc = gate(proj, "intake")
        detail = (proj / "checks" / "intake.txt").read_text()
        check("bad CONTEXT.md floors gate (exit 1, workspace floor)",
              rc == 1 and "verdict=NOT READY" in detail
              and "== workspace (exit 1," in detail
              and "workspace.contract" in detail)
        (proj / "01_work" / "CONTEXT.md").write_text(
            "# Work — fixture job\n## Inputs\n"
            "- `../STATUS.md`\n- `../AGENTS.md`\n"
            "## Process\nDo the fixture work.\n"
            "## Outputs\n- work.md\n"
            "## Check\nHuman reads work.md.\n")
        ws = [r for r in run_checkers(proj, "intake")
              if r[0] == "workspace"]
        check("good CONTEXT.md passes workspace checker (0 floor)",
              len(ws) == 1 and ws[0][1] == 0 and ws[0][2] == 0)
        check("good CONTEXT.md -> intake gate READY exit 0",
              gate(proj, "intake") == 0)
        ws_proj = Path(td) / "ws-form"
        (ws_proj / "01_work").mkdir(parents=True)
        (ws_proj / "AGENTS.md").write_text(
            "# WS\nRoute: 01_work/CONTEXT.md\n")
        (ws_proj / "STATUS.md").write_text(
            "# STATUS — ws-form\n\nForm (human pick): pipeline.\n")
        (ws_proj / "01_work" / "CONTEXT.md").write_text(
            "# Work\n## Inputs\n- `../STATUS.md`\n"
            "## Process\nDo it.\n## Outputs\n- work.md\n"
            "## Check\nHuman reads work.md.\n")
        check("workspace-form gates on walk alone (no product "
              "registers owed) -> READY",
              workspace_form(ws_proj) == "pipeline"
              and [l for l, _ in checker_plan(ws_proj, "intake")]
              == ["workspace"]
              and gate(ws_proj, "intake") == 0)
    print("gate fixtures:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--fixtures" in argv:
        return fixtures()
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project")
    ap.add_argument("--stage", choices=STAGES,
                    help="default: infer from STATUS.md")
    a = ap.parse_args(argv)
    project = Path(a.project).expanduser()
    return gate(project, a.stage or infer_stage(project))


if __name__ == "__main__":
    sys.exit(main())
