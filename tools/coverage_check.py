#!/usr/bin/env python3
"""Coverage completeness gate (kit self-check): no silent holes.

Unknown-unknowns audit, mechanical part. Floor when:
- a canonical skill is missing from AGENTS.md routing, templates/
  ROUTING.md, evals/, or every install profile (unreachable skill);
- a profile/path names a skill that does not exist;
- an e2e stage in references/e2e.md has no owner skill/tool and is
  not labelled GAP/Partial (stage with no owner and no label);
- a tools/*.py|sh is not mentioned in references/tools.md
  (undiscoverable tool = unused tool);
- a stage artefact template is missing from templates/;
- an app (FigCraft/VectorCraft/PhotoCraft) is not documented with
  pinned version + fetch route in README, AGENTS, install.sh help,
  and templates/INTAKE.md (undiscoverable app = unused app), or its
  documented version drifts from skills-lock.json apps[];
- a nested vendor SKILL.md sits under a mirror skill (harness
  discovery recurses: vendor rules register as project skills —
  Grok host 2026-12-20, 45 vs 37; they install as RULES.md);
- harness.json capability matrix drifts from shipped configs
  (tools/harness_matrix_check.py: every harness row, config/hook/
  command paths, workspace/trust/restart/verify/presentation);
- figcraft-snapshot opt-in drifts: lock apps[] pin/version/asset
  SHA-256 vs fetch script, LICENSES, adoption reference, README,
  llms, install help, recreate-loop routing (undiscoverable or
  unpinned capture route = silent hole);
- llms.txt claims "no X router/skill" for an X that exists in
  skills/, or states a skill count != len(skills/) (llms drift:
  the map agents read first must not deny shipped routers).
Pre-install distinction: an absent .kit-mcp.json stamp is a NOTE
here (fresh clone/CI; install.sh creates it), never a floor —
agent_doctor still floors it. A present stamp that is symlinked,
unreadable, or naming another folder floors here too. NOTE
findings never affect the exit code.
Usage: coverage_check.py [--json]   Exit 1 on Floor.
"""
import json, re, sys, tempfile
from pathlib import Path
KIT = Path(__file__).resolve().parent.parent

STAGE_TEMPLATES = ["INTAKE.md", "INVENTORY.md", "STRATEGY.md", "TONE.md",
                   "COPY.md", "DESIGN.md", "ROUTING.md", "STAGES.md",
                   "DECISION-LOG.md", "PLACEHOLDERS.md", "LAUNCH-CHECKLIST.md", "RECREATE.md", "STACK.md",
                   "FINDINGS.md", "OPTIONS.md", "CHOICE.md", "CHECKPOINT.md", "LANGUAGE-BRIEF.md",
                   "LAUNCH-BRIEF.md"]  # closure/options/checkpoint/language/launch gates

def _empty(path):
    """Exists-but-empty is a hole wearing a filename."""
    try:
        return not path.is_file() or \
            not path.read_text(errors="ignore").strip()
    except OSError:
        return True


def _app_findings(agents):
    out = []
    # apps discoverability: pinned apps must be visible where humans/
    # agents look first, not only in skills-lock.json (hady, 2026-12-20:
    # "i see nothing related to vectorcraft, photocraft in the kit")
    lock = json.loads((KIT / "skills-lock.json").read_text())
    locked = {a["id"]: a.get("version") for a in lock.get("apps", [])
              if a.get("kind") == "optional-app"}
    apps = [("FigCraft", "0.21.0", None),
            ("VectorCraft", locked.get("vectorcraft"), "--artcraft=vectorcraft"),
            ("PhotoCraft", locked.get("photocraft"), "--artcraft=photocraft")]
    readme = (KIT / "README.md").read_text(errors="ignore")
    install = (KIT / "install.sh").read_text(errors="ignore")
    intake = (KIT / "templates/INTAKE.md").read_text(errors="ignore") \
        if (KIT / "templates/INTAKE.md").exists() else ""
    for name, version, flag in apps:
        if not version:
            out.append(("FLOOR", f"app {name} has no pinned version in skills-lock.json apps[]", "skills-lock.json"))
            continue
        for doc, text, where in [("README.md", readme, "README.md"),
                                 ("AGENTS.md", agents, "AGENTS.md"),
                                 ("install.sh --help", install, "install.sh"),
                                 ("templates/INTAKE.md", intake, "templates/INTAKE.md")]:
            if name not in text or version not in text:
                out.append(("FLOOR", f"app {name} {version} not documented in {doc} — undiscoverable", where))
        if flag and flag not in readme:
            out.append(("FLOOR", f"app {name} opt-in flag {flag} missing from README.md", "README.md"))
        if flag and flag not in install:
            out.append(("FLOOR", f"app {name} opt-in flag {flag} missing from install.sh", "install.sh"))
    return out

def _snapshot_findings():
    out = []
    lock = json.loads((KIT / "skills-lock.json").read_text())
    entry = next((a for a in lock.get("apps", [])
                  if a.get("id") == "figcraft-snapshot"), None)
    if not entry:
        return [("FLOOR", "figcraft-snapshot missing from skills-lock.json apps[]",
                 "skills-lock.json")]
    if entry.get("version") != "0.8.1" or not entry.get("optIn") \
            or len(entry.get("pin", "")) != 40:
        out.append(("FLOOR", "figcraft-snapshot lock entry must pin v0.8.1 "
                    "+ 40-hex commit, optIn", "skills-lock.json"))
    docs = {}
    for doc in ("tools/fetch-third-party-skills.sh", "LICENSES.md",
                "references/figcraft-snapshot-adoption.md", "README.md",
                "llms.txt", "install.sh", "skills/recreate-loop/SKILL.md",
                "references/recreate-loop.md", "profiles.json"):
        p = KIT / doc
        docs[doc] = p.read_text(errors="ignore") if p.exists() else ""
        if not docs[doc]:
            out.append(("FLOOR", f"figcraft-snapshot doc {doc} missing", doc))
    for asset in entry.get("assets", {}).values():
        for doc in ("tools/fetch-third-party-skills.sh", "LICENSES.md",
                    "references/figcraft-snapshot-adoption.md"):
            if asset.get("sha256", "") not in docs[doc] or (
                    doc != "tools/fetch-third-party-skills.sh"
                    and asset.get("file", "") not in docs[doc]):
                out.append(("FLOOR", f"figcraft-snapshot asset {asset.get('file')} "
                            f"SHA-256 not pinned in {doc} — drift", doc))
    for doc in ("README.md", "llms.txt", "install.sh", "profiles.json",
                "skills/recreate-loop/SKILL.md"):
        if "--extras=" not in docs[doc] or "snapshot" not in docs[doc]:
            out.append(("FLOOR", f"figcraft-snapshot --extras=snapshot route "
                        f"missing from {doc} — undiscoverable", doc))
    for needle, doc in (("capture-first", "skills/recreate-loop/SKILL.md"),
                        ("never shipped", "references/figcraft-snapshot-adoption.md"),
                        ("signed-in", "references/figcraft-snapshot-adoption.md"),
                        ("agent:install", "references/figcraft-snapshot-adoption.md")):
        if needle not in docs[doc]:
            out.append(("FLOOR", f"figcraft-snapshot {needle!r} missing from {doc}",
                        doc))
    return out

def _llms_findings(skills):
    """llms.txt is the agent-facing map: floor stale absence/count claims."""
    out = []
    llms = KIT / "llms.txt"
    if not llms.exists():
        return [("FLOOR", "llms.txt missing — agent map absent", "llms.txt")]
    text = llms.read_text(errors="ignore")
    # skill-count claims: "36 canonical skills", "36 skills", "36-skill"
    for found in re.findall(r"(\d+)(?:\s+canonical)?[-\s]skills?\b", text):
        if int(found) != len(skills):
            out.append(("FLOOR", f"llms.txt says {found} skills, skills/ has "
                        f"{len(skills)} — llms drift", "llms.txt"))
    # absence claims: "no <...> router/skill" in one clause; any skill
    # name (hyphen/underscore/space-joined) inside the clause floors.
    flat = re.sub(r"\s+", " ", text)  # claims wrap across lines
    for m in re.finditer(r"\bno\s+([^.;:]{0,90}?)\b(routers?|skills?)\b",
                         flat, re.I):
        clause = m.group(1).lower().replace("_", "-")
        tokens = re.findall(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*", clause)
        named = set(tokens)
        for i in range(len(tokens)):  # "naming clearance" -> naming-clearance
            for j in range(i + 2, min(i + 4, len(tokens)) + 1):
                named.add("-".join(tokens[i:j]))
        for s in sorted(named & set(skills)):
            out.append(("FLOOR", f"llms.txt claims no {s} {m.group(2).lower()} "
                        f"but skills/{s} exists — llms drift", "llms.txt"))
    return out

def _mcp_findings(kit):
    """MCP-root coverage findings: absent stamp = NOTE/skip
    (pre-install fresh clone/CI), present-but-wrong = FLOOR.
    Doctor uses mcp_roots.findings() default and still floors
    an absent stamp."""
    sys.path.insert(0, str(KIT / "tools"))
    import mcp_roots
    out = [("FLOOR", e, "tools/mcp_roots.py")
           for e in mcp_roots.findings(kit, require_stamp=False)]
    note = mcp_roots.missing_stamp_note(kit)
    if note:
        out.append(("NOTE", note, "tools/mcp_roots.py"))
    return out


def _exit_code(findings):
    """NOTE (pre-install stamp) never blocks; FLOOR does."""
    return 1 if any(s == "FLOOR" for s, _, _ in findings) else 0


def check():
    out = []
    skills = sorted(p.name for p in (KIT / "skills").iterdir()
                    if (p / "SKILL.md").exists())
    agents = (KIT / "AGENTS.md").read_text(errors="ignore")
    routing_tpl = (KIT / "templates/ROUTING.md").read_text(errors="ignore") \
        if (KIT / "templates/ROUTING.md").exists() else ""
    profiles = json.loads((KIT / "profiles.json").read_text())
    in_profile = set()
    for name, prof in profiles.get("profiles", {}).items():
        for s in prof.get("ownSkills", []):
            in_profile.add(s)
            if s not in skills:
                out.append(("FLOOR", f"profile {name} names unknown skill {s}", "profiles.json"))
    for s in skills:
        if _empty(KIT / "skills" / s / "SKILL.md"):
            out.append(("FLOOR", f"skill {s} SKILL.md empty — "
                        "routed but carries no rules",
                        f"skills/{s}/SKILL.md"))
        if f"`{s}`" not in agents:
            out.append(("FLOOR", f"skill {s} not routed in AGENTS.md — undiscoverable", "AGENTS.md"))
        if routing_tpl and f"`{s}`" not in routing_tpl:
            out.append(("FLOOR", f"skill {s} missing from templates/ROUTING.md — can be silently skipped", "templates/ROUTING.md"))
        if s not in in_profile:
            out.append(("FLOOR", f"skill {s} in no install profile — unreachable by intake", "profiles.json"))
        ev = KIT / "evals" / s
        if not ev.exists():
            out.append(("FLOOR", f"skill {s} has no evals/ dir", f"evals/{s}"))
    # helper fetched skill must be routed too (not canonical, still a path)
    if "`logo-design`" not in agents:
        out.append(("FLOOR", "fetched helper logo-design not routed in AGENTS.md", "AGENTS.md"))
    # stages: every e2e table row owner or labelled gap
    e2e = (KIT / "references/e2e.md").read_text(errors="ignore")
    for line in e2e.splitlines():
        m = re.match(r"\| ([^|]+) \| ([^|]+) \| ([^|]+) \|", line)
        if not m or m.group(1).strip() in ("Stage", "Path") or "---" in line:
            continue
        stage, coverage, gap = (g.strip() for g in m.groups())
        if coverage.lower() in ("", "—", "-") and "gap" not in gap.lower():
            out.append(("FLOOR", f"e2e stage {stage!r} has no owner and no GAP label", "references/e2e.md"))
    tools_doc = (KIT / "references/tools.md").read_text(errors="ignore")
    for t in sorted((KIT / "tools").glob("*.py")) + sorted((KIT / "tools").glob("*.sh")):
        if t.name not in tools_doc:
            out.append(("FLOOR", f"tool {t.name} not in references/tools.md — undiscoverable", "references/tools.md"))
    for tpl in STAGE_TEMPLATES:
        if not (KIT / "templates" / tpl).exists():
            out.append(("FLOOR", f"stage template templates/{tpl} missing", f"templates/{tpl}"))
        elif _empty(KIT / "templates" / tpl):
            out.append(("FLOOR", f"stage template templates/{tpl} empty — stamped projects inherit a blank gate", f"templates/{tpl}"))
    # install smoke contract: every tool --help exits 0 with usage
    # (Grok host Phase 1, 2026-12-20: 4 tools treated --help as a
    # path / usage-error and failed a healthy install)
    for t in sorted((KIT / "tools").glob("*.py")):
        src = t.read_text(errors="ignore")
        if '"--help"' not in src and "argparse" not in src:
            out.append(("FLOOR", f"tool {t.name} has no --help handling — install smoke will fail it", f"tools/{t.name}"))
    # vendor discovery pollution: no SKILL.md below */vendor/ in mirrors
    for mirror in (".agents", ".claude", ".grok"):
        base = KIT / mirror / "skills"
        if base.is_dir():
            for md in sorted(base.glob("*/vendor/**/SKILL.md")):
                out.append(("FLOOR", f"nested vendor {md.relative_to(KIT)} "
                            "registers as a standalone project skill — "
                            "vendor rules install as RULES.md, loaded "
                            "only via wrapper", str(md.relative_to(KIT))))
    fetch = (KIT / "tools/fetch-third-party-skills.sh").read_text(errors="ignore")
    if "RULES.md" not in fetch or "hide_vendor_skills" not in fetch:
        out.append(("FLOOR", "fetch-third-party-skills.sh lost the "
                    "SKILL.md->RULES.md vendor hiding (discovery pollution)",
                    "tools/fetch-third-party-skills.sh"))
    logo_fetch = (KIT / "tools/fetch-logo-design-skill.sh").read_text(
        errors="ignore")
    if "RULES.md" not in logo_fetch or "hide_vendor_skill" not in logo_fetch:
        out.append(("FLOOR", "fetch-logo-design-skill.sh lost the "
                    "SKILL.md->RULES.md vendor hiding (discovery pollution)",
                    "tools/fetch-logo-design-skill.sh"))
    out += _app_findings(agents)
    out += _snapshot_findings()
    out += _llms_findings(skills)
    # MCP automation roots portable (F-005): configs launch the
    # self-locating wrapper, never "." roots / direct binary.
    # Absent install stamp = NOTE here (fresh clone/CI passes
    # pre-install); doctor still floors it.
    try:
        out += _mcp_findings(KIT)
    except Exception as exc:
        out.append(("FLOOR", f"mcp_roots check failed: {exc}",
                    "tools/mcp_roots.py"))
    # docs-count drift: every doc rule count must match detector
    # RULES (single source; external review 2026-12-20: 52/42/36 vs 61)
    sys.path.insert(0, str(KIT / "tools"))
    import detector as _det
    n_rules = len(_det.RULES)  # single source of truth
    for doc in ("README.md", "llms.txt", "EVIDENCE.md", "CHANGELOG.md", "references/e2e.md", "references/coverage.md", "references/tools.md"):
        text = (KIT / doc).read_text(errors="ignore")
        if doc == "CHANGELOG.md":  # history: only latest entry is current
            text = text.split("\n## ", 2)[1] if "\n## " in text else text
        text = "\n".join(l for l in text.splitlines() if "at that time" not in l and "historical" not in l.lower())
        for found in re.findall(r"(\d+)[- ]rules?\b", text):
            if int(found) != n_rules:
                out.append(("FLOOR", f"{doc} says {found} detector rules, detector.py has {n_rules} — docs drift", doc))
    # stage-scoped loading: map skills exist + budgets/summaries drift
    smap = KIT / "stage-map.json"
    if not smap.exists():
        out.append(("FLOOR", "stage-map.json missing — stage loading unrouted", "stage-map.json"))
    else:
        for path, stages in json.loads(smap.read_text()).items():
            if path.startswith("_"): continue
            for stage, spec in stages.items():
                if stage.startswith("_"): continue
                for s in spec.get("skills", []):
                    if s not in skills:
                        out.append(("FLOOR", f"stage-map {path}/{stage} unknown skill {s}", "stage-map.json"))
        sys.path.insert(0, str(KIT / "tools"))
        try:
            import stage_load
            for e in stage_load.check():
                out.append(("FLOOR", e, "tools/stage_load.py"))
        except Exception as exc:
            out.append(("FLOOR", f"stage_load check failed: {exc}", "tools/stage_load.py"))
    sys.path.insert(0, str(KIT / "tools"))
    try:
        import harness_matrix_check
        for e in harness_matrix_check.findings(KIT):
            out.append(("FLOOR", e, "harness.json"))
    except Exception as exc:
        out.append(("FLOOR", f"harness matrix check failed: {exc}",
                    "tools/harness_matrix_check.py"))
    return out

def fixtures():
    cases = []
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "empty.md").write_text("  \n")
        (root / "real.md").write_text("# Real\n")
        cases.append(("empty file detected", _empty(root / "empty.md")))
        cases.append(("missing file detected",
                      _empty(root / "nope.md")))
        cases.append(("real file passes", not _empty(root / "real.md")))
        cases.append(("unknown arg is usage error",
                      main(["--banana"]) == 2))
        cases.append(("NOTE-only findings exit 0, FLOOR exits 1",
                      _exit_code([("NOTE", "n", "f")]) == 0
                      and _exit_code([("NOTE", "n", "f"),
                                      ("FLOOR", "x", "f")]) == 1
                      and _exit_code([]) == 0))
        # Coverage stamp distinction on a fake pre-install kit:
        # absent stamp NOTE/skip, wrong stamp FLOOR.
        sys.path.insert(0, str(KIT / "tools"))
        import mcp_roots
        kit = root / "kit"
        for c in mcp_roots.CONFIGS:
            f = kit / c
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(f'command = "{mcp_roots.WRAPPER}"\n')
        (kit / "tools").mkdir(exist_ok=True)
        (kit / mcp_roots.WRAPPER).write_text(
            '#!/bin/sh\n[ "$1" = "--print-root" ] && '
            f'echo "{kit.resolve()}"\n')
        got = _mcp_findings(kit)
        cases.append(("absent stamp = NOTE, no floor (coverage)",
                      [s for s, _, _ in got] == ["NOTE"]
                      and _exit_code(got) == 0))
        (kit / mcp_roots.STAMP).write_text(json.dumps(
            {"root": str(kit / "elsewhere")}))
        got = _mcp_findings(kit)
        cases.append(("mismatched stamp floors (coverage)",
                      any(s == "FLOOR" for s, _, _ in got)
                      and not any(s == "NOTE" for s, _, _ in got)))
        (kit / mcp_roots.STAMP).unlink()
        (kit / mcp_roots.STAMP).symlink_to(kit / "elsewhere.json")
        got = _mcp_findings(kit)
        cases.append(("symlinked stamp floors (coverage)",
                      any(s == "FLOOR" and "symlinked" in m
                          for s, m, _ in got)
                      and not any(s == "NOTE" for s, _, _ in got)))
    ok = True
    for name, passed in cases:
        print(f"{'ok  ' if passed else 'FAIL'} {name}")
        ok = ok and passed
    print(f"coverage_check fixtures: "
          f"{sum(p for _, p in cases)}/{len(cases)}")
    return 0 if ok else 1


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--fixtures" in argv:
        return fixtures()
    if "--help" in argv or "-h" in argv:
        print(__doc__)
        return 0
    unknown = [a for a in argv if a != "--json"]
    if unknown:
        print(f"coverage_check: unknown argument(s) {unknown} — "
              "usage: coverage_check.py [--json] | --fixtures",
              file=sys.stderr)
        return 2
    findings = check()
    if "--json" in argv:
        print(json.dumps([{"severity": s, "message": m, "file": f}
                          for s, m, f in findings]))
    else:
        for s, m, f in findings:
            print(f"{s} {f}: {m}")
        floors = sum(1 for s, _, _ in findings if s == "FLOOR")
        notes = sum(1 for s, _, _ in findings if s == "NOTE")
        print(f"coverage_check: {floors} floor"
              + (f", {notes} note" if notes else ""))
    return _exit_code(findings)

if __name__ == "__main__":
    sys.exit(main())
