#!/usr/bin/env python3
"""Skill census: inventory before pulling kit skills (KIT-081).

Problem: a receiving agent either ignores kit skills (defaults to
its native habit) or, when forced, pulls a skill it already has —
duplicate tokens, version drift, wrong copy wins.

Fix: census first. Inventory harness-available skills vs the kit
skills a stage needs, match by name / normalized capability /
content hash, and record one decision per needed skill in
PROJECT/SKILL-CENSUS.json (+ .md summary):

  use-existing  same hash, or existing version >= kit version
  use-kit       kit version newer (pull/upgrade only this one)
  pull-missing  not present anywhere (the delta — pull only these)
  conflict      same name, different content, no version to order
                them — recorded decision owed, never silent duplicate
  waived        human waiver with reason (in census or --waive)

Pull = delta, never whole pack blind. Tokens saved by
use-existing vs pull-all are reported.

Usage:
  skill_census.py PROJECT --stage copy [--path marketing-site]
                  [--have DIR ...] [--need a,b] [--write] [--json]
  skill_census.py PROJECT --check [--stage copy] [--json]
  skill_census.py --fixtures
Existing-skill search roots: --have dirs plus PROJECT/.agents/skills,
.claude/skills, .cursor/skills, .grok/skills, ~/.agents/skills,
~/.claude/skills, ~/.cursor/skills, ~/.codex/skills (existing only).
Kit canonical skills/ is the pull source, never counted as existing.
Check floors: missing census, ignored needed skill (no decision),
duplicate pull (pull-missing/use-kit recorded while identical copy
already exists), unresolved conflict, stale kit_hash, use-existing
without existing hash/path, waived without reason. Exit 1 on floor.

Audit closures (KIT-081 follow-up): every root a harness loads is
enumerated (kit mirrors, project, home/global, --have) and identical
skills in >1 loaded root are reported as duplicate_roots (mirrors are
per-harness delivery, by design — detection + doctor warning, never
mirror deletion); vendor lock entries and conditional
(disable-model-invocation) skills get census rows; --profile emits
the install delta (profile minus already-have, skipped-with-reason,
tokens saved); --trigger names conditional skills a path triggers.
"""
import argparse, hashlib, json, re, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GATE_TO_MAP = {"intake": "0-intake", "inventory": "1-inventory",
               "strategy": "2-strategy", "copy": "3-copy",
               "identity": "4-identity", "axes": "5-design",
               "mark": "4-identity", "design": "5-design",
               "code": "6-code", "assets": "7-assets",
               "launch": "8-launch", "on-demand": "on-demand"}
HARNESS_DIRS = (".agents/skills", ".claude/skills", ".cursor/skills",
                ".grok/skills", ".codex/skills", ".opencode/skills",
                ".muse/skills")
MIRROR_DIRS = (".agents/skills", ".claude/skills", ".grok/skills")
# Project skill roots each harness actually loads (harness.json;
# compat roots included — cross-loading is the duplicate source).
HARNESS_LOADS = {
    "claude": (".claude/skills",),
    "codex": (".agents/skills",),
    "cursor": (".agents/skills", ".cursor/skills", ".claude/skills"),
    "gemini": (".agents/skills",),
    "grok": (".grok/skills",),
    "muse": (".agents/skills", ".claude/skills", ".codex/skills"),
    "opencode": (".agents/skills", ".claude/skills"),
}
DECISIONS = {"use-existing", "use-kit", "pull-missing", "conflict",
             "waived"}


def parse_skill(md):
    text = md.read_text(errors="ignore")
    name = md.parent.name
    desc = ""
    m = re.search(r'^name:\s*"?([^"\n]+)"?', text, re.M)
    if m:
        name = m.group(1).strip()
    m = re.search(r'^description:\s*"?([^"\n]+)"?', text, re.M)
    if m:
        desc = m.group(1).strip()
    m = re.search(r'^version:\s*"?([\d.]+)"?', text, re.M)
    cond = bool(re.search(r"^disable-model-invocation:\s*true",
                          text, re.M))
    return {"name": name, "description": desc, "conditional": cond,
            "version": m.group(1) if m else None,
            "hash": hashlib.sha256(text.encode()).hexdigest()[:16],
            "tokens": round(len(text) / 4), "path": str(md)}


def norm_cap(desc):
    return set(re.findall(r"[a-z0-9]+", desc.lower()))


def ver_tuple(v):
    return tuple(int(x) for x in v.split(".")) if v else None


def kit_skills(kit_root=None):
    base = Path(kit_root) if kit_root else ROOT
    return {p.parent.name: parse_skill(p)
            for p in sorted((base / "skills").glob("*/SKILL.md"))}


def skill_roots(project, have=(), harness=None, home=None,
                kit_root=None):
    """[(label, Path, kind)] every root that may already supply a
    skill: --have, project-local, kit mirrors (per-harness delivery;
    only the roots `harness` loads when named, else all mirrors so
    cross-load duplicates are visible), home/global per harness."""
    kit_root = Path(kit_root) if kit_root else ROOT
    home = Path(home) if home else Path.home()
    loads = HARNESS_LOADS.get(harness) if harness else None
    roots = [(f"have:{h}", Path(h).expanduser(), "have") for h in have]
    if project:
        for d in (loads or HARNESS_DIRS):
            roots.append((f"project:{d}", Path(project) / d, "project"))
    for d in MIRROR_DIRS:
        if loads is None or d in loads:
            roots.append((f"kit-mirror:{d}", kit_root / d, "kit-mirror"))
    for d in (loads or HARNESS_DIRS):
        roots.append((f"global:{d}", home / d, "global"))
    seen, out = set(), []
    for label, path, kind in roots:
        key = str(path)
        try:
            key = str(path.resolve())
        except OSError:
            pass
        if key not in seen:
            seen.add(key)
            out.append((label, path, kind))
    return out


def existing_skills(project, have=(), harness=None, home=None,
                    kit_root=None):
    kit_root = Path(kit_root) if kit_root else ROOT
    found = []
    for label, r, kind in skill_roots(project, have, harness, home,
                                      kit_root):
        if not r.is_dir():
            continue
        for md in sorted(r.glob("*/SKILL.md")) + sorted(r.glob("SKILL.md")):
            try:
                if md.resolve().is_relative_to(
                        (kit_root / "skills").resolve()):
                    continue  # kit canonical = pull source
            except (OSError, ValueError):
                pass
            e = parse_skill(md)
            e.update(root=label, root_kind=kind, root_path=str(r))
            found.append(e)
    return found


def duplicate_roots(existing):
    """Identical skill (name+hash) supplied by >1 distinct root:
    the harness lists/loads it more than once (A3/A11). Mirrors are
    by-design per-harness delivery; this is detection, and doctor
    warns — the fix is loading one root, never deleting mirrors."""
    groups = {}
    for e in existing:
        groups.setdefault((e["name"], e["hash"]), []).append(e)
    out = []
    for (name, h), es in sorted(groups.items()):
        roots = sorted({e.get("root", e["path"]) for e in es})
        if len(roots) > 1:
            out.append({"skill": name, "hash": h, "roots": roots,
                        "paths": sorted({e["path"] for e in es}),
                        "tokens_each": es[0]["tokens"]})
    return out


def conditional_skills():
    return sorted(n for n, k in kit_skills().items()
                  if k.get("conditional"))


def vendor_rows(existing, needed=(), profile=None, kit_root=None):
    """Census rows for pinned third-party (vendor) entries (A5):
    pin + computedHash + installed mirrors; use-existing when the
    agent already has an upstream skill from a non-kit root (skip
    fetch, wrapper LOCAL-OVERRIDES still applies), use-existing
    when installed at pin in a mirror, else pull-missing."""
    kit_root = Path(kit_root) if kit_root else ROOT
    lock = kit_root / "skills-lock.json"
    if not lock.is_file():
        return []
    entries = json.loads(lock.read_text()).get("entries", [])
    if profile:
        prof = json.loads((kit_root / "profiles.json").read_text())
        want = set(prof["profiles"].get(profile, {})
                   .get("thirdParty", []))
        entries = [e for e in entries if e["id"] in want]
    elif needed:
        wrappers = set(needed)
        entries = [e for e in entries
                   if e["installPath"].split("/")[0] in wrappers]
    upstream_names = {}
    for e in existing:
        if e.get("root_kind") == "kit-mirror":
            continue
        try:
            rel = Path(e["path"]).resolve().relative_to(
                kit_root.resolve())
            if rel.parts[0] in (".agents", ".claude", ".grok",
                                "skills"):
                continue  # kit's own copy, not agent's upstream
        except (OSError, ValueError, IndexError):
            pass
        upstream_names.setdefault(e["name"], e)
    rows = []
    for e in entries:
        mirrors, at_pin = [], []
        for m in MIRROR_DIRS:
            tree = kit_root / m / e["installPath"]
            if tree.is_dir():
                mirrors.append(m)
                stamp = tree / ".pinned-commit"
                if stamp.is_file() and \
                        stamp.read_text().strip() == e["pin"]:
                    at_pin.append(m)
        paths = [str(x).rstrip("/").rsplit("/", 1)[-1]
                 for x in e.get("path", [])]
        have_up = [upstream_names[n] for n in paths
                   if n in upstream_names]
        if have_up:
            decision = "use-existing"
            reason = (f"upstream {have_up[0]['name']} already "
                      f"available at {have_up[0]['path']} — skip "
                      "fetch; kit wrapper LOCAL-OVERRIDES applies")
        elif at_pin:
            decision = "use-existing"
            reason = f"installed at pin in {', '.join(at_pin)}"
        elif mirrors:
            decision = "conflict"
            reason = ("vendor tree present without matching "
                      ".pinned-commit — decision owed, not silent "
                      "re-fetch")
        else:
            decision = "pull-missing"
            reason = "not installed — fetch at pin (delta only)"
        rows.append({"id": e["id"], "pin": e["pin"],
                     "computed_hash": e.get("computedHash"),
                     "install_path": e["installPath"],
                     "upstream_skills": paths,
                     "installed_mirrors": mirrors,
                     "at_pin_mirrors": at_pin,
                     "decision": decision, "reason": reason})
    return rows


def profile_delta(profile, project=None, have=(), harness=None,
                  home=None, kit_root=None):
    """Install/profile delta (A6): profile own skills + third-party
    minus already-have, skipped-with-reason + tokens saved. Install
    consults this instead of pulling the whole profile blind."""
    kit_root = Path(kit_root) if kit_root else ROOT
    prof = json.loads((kit_root / "profiles.json").read_text())
    if profile not in prof["profiles"]:
        raise ValueError(f"unknown profile {profile!r} "
                         f"(known: {', '.join(sorted(prof['profiles']))})")
    own = prof["profiles"][profile].get("ownSkills", [])
    data = census(project, stage="profile", need=",".join(own),
                  have=have, harness=harness, home=home,
                  kit_root=kit_root)
    vendor = vendor_rows(existing_skills(project, have, harness,
                                         home, kit_root),
                         profile=profile, kit_root=kit_root)
    skipped = [{"skill": d["skill"], "reason": d["reason"]}
               for d in data["decisions"]
               if d["decision"] in ("use-existing", "waived")]
    skipped += [{"skill": v["id"], "reason": v["reason"]}
                for v in vendor if v["decision"] == "use-existing"]
    return {"profile": profile, "decisions": data["decisions"],
            "vendor": vendor, "skipped": skipped,
            "pull": [d["skill"] for d in data["decisions"]
                     if d["decision"] in ("pull-missing", "use-kit")]
                    + [v["id"] for v in vendor
                       if v["decision"] == "pull-missing"],
            "tokens": data["tokens"],
            "duplicate_roots": data["duplicate_roots"]}


def needed_skills(stage, path, need, triggers=()):
    if need:
        base = [n.strip() for n in need.split(",") if n.strip()]
    else:
        smap = json.loads((ROOT / "stage-map.json").read_text())
        spec = smap.get(path, {}).get(GATE_TO_MAP.get(stage, stage), {})
        base = list(spec.get("skills", []))
    for t in triggers or ():
        if t not in base:
            base.append(t)
    return base


def path_mapped(path):
    smap = json.loads((ROOT / "stage-map.json").read_text())
    return path in smap and not path.startswith("_")


def census(project, stage="copy", path="marketing-site", need=None,
           have=(), waive=(), harness=None, triggers=(), home=None,
           kit_root=None, profile=None):
    kit = kit_skills(kit_root)
    existing = existing_skills(project, have, harness, home, kit_root)
    triggers = tuple(triggers or ())
    by_name = {}
    for e in existing:
        by_name.setdefault(e["name"], []).append(e)
    waived = {}
    for w in waive:
        name, _, reason = w.partition(":")
        waived[name.strip()] = reason.strip() or "waived"
    decisions = []
    for name in needed_skills(stage, path, need, triggers):
        k = kit.get(name)
        if k is None:
            decisions.append({"skill": name, "decision": "conflict",
                              "reason": "needed skill not in kit canonical",
                              "kit_hash": None, "existing_hash": None,
                              "kit_tokens": 0})
            continue
        d = {"skill": name, "kit_hash": k["hash"],
             "kit_version": k["version"], "kit_tokens": k["tokens"],
             "conditional": bool(k.get("conditional")),
             "triggered": name in triggers,
             "sources": sorted({e["path"] for e in
                                by_name.get(name, [])}),
             "shadowed_sources": sorted(
                 {e["path"] for e in by_name.get(name, [])
                  if e["hash"] != k["hash"]}),
             "existing_hash": None, "existing_path": None}
        if name in waived:
            d.update(decision="waived", reason=waived[name])
        else:
            same = by_name.get(name, [])
            identical = [e for e in same if e["hash"] == k["hash"]]
            if identical:
                d.update(decision="use-existing",
                         reason="identical content already available",
                         existing_hash=identical[0]["hash"],
                         existing_path=identical[0]["path"])
            elif same:
                e = same[0]
                kv, ev = ver_tuple(k["version"]), ver_tuple(e["version"])
                d.update(existing_hash=e["hash"], existing_path=e["path"],
                         existing_version=e["version"])
                if kv and ev and ev >= kv:
                    d.update(decision="use-existing",
                             reason=f"existing v{e['version']} >= kit v{k['version']}")
                elif kv and ev:
                    d.update(decision="use-kit",
                             reason=f"kit v{k['version']} > existing v{e['version']}")
                else:
                    d.update(decision="conflict",
                             reason="same name, different content, no version order — decision owed")
            else:
                cap = norm_cap(k["description"])
                twin = None
                for e in existing:
                    ec = norm_cap(e["description"])
                    if cap and ec and len(cap & ec) / len(cap | ec) >= 0.9:
                        twin = e
                        break
                if twin:
                    d.update(decision="use-existing",
                             reason=f"capability twin {twin['name']!r} already available",
                             existing_hash=twin["hash"],
                             existing_path=twin["path"])
                else:
                    d.update(decision="pull-missing",
                             reason="not available in harness — pull delta")
        decisions.append(d)
    pull_all = sum(d["kit_tokens"] for d in decisions)
    saved = sum(d["kit_tokens"] for d in decisions
                if d["decision"] in ("use-existing", "waived"))
    pull = sum(d["kit_tokens"] for d in decisions
               if d["decision"] in ("pull-missing", "use-kit"))
    dup = duplicate_roots(existing)
    for d in decisions:
        d["duplicate_roots"] = [x["roots"] for x in dup
                                if x["skill"] == d["skill"]]
    cond = [{"skill": n, "triggered": n in triggers,
             "decision": next((d["decision"] for d in decisions
                               if d["skill"] == n), "not-triggered")}
            for n in sorted(n for n, k in kit.items()
                            if k.get("conditional"))]
    return {"stage": stage, "path": path, "harness": harness,
            "path_mapped": path_mapped(path) if not need else True,
            "decisions": decisions,
            "conditional": cond,
            "vendor": vendor_rows(existing,
                                  needed=[d["skill"]
                                          for d in decisions],
                                  profile=profile,
                                  kit_root=kit_root),
            "duplicate_roots": dup,
            "roots": [{"label": label, "path": str(r), "kind": kind,
                       "present": r.is_dir()}
                      for label, r, kind in skill_roots(
                          project, have, harness, home, kit_root)],
            "existing_count": len(existing),
            "tokens": {"pull_all": pull_all, "pull_delta": pull,
                       "saved_by_use_existing": saved}}


def write_census(project, data):
    """Write census, merging prior stage decisions: ROUTING `used`
    binds to decisions from earlier stages, so a later stage census
    must not erase them (new decision for a skill wins)."""
    p = Path(project)
    prior = p / "SKILL-CENSUS.json"
    if prior.exists():
        try:
            old = json.loads(prior.read_text()).get("decisions", [])
            have = {d["skill"] for d in data["decisions"]}
            data = {**data, "decisions": data["decisions"] +
                    [d for d in old if d.get("skill") not in have]}
        except (ValueError, KeyError, TypeError, AttributeError):
            pass
    (p / "SKILL-CENSUS.json").write_text(json.dumps(data, indent=2) + "\n")
    lines = [f"# Skill census — stage {data['stage']} ({data['path']})", "",
             "| skill | decision | reason |", "|---|---|---|"]
    lines += [f"| {d['skill']} | {d['decision']} | {d['reason']} |"
              for d in data["decisions"]]
    t = data["tokens"]
    lines += ["", f"Tokens: pull-all {t['pull_all']}, pull delta "
              f"{t['pull_delta']}, saved by use-existing "
              f"{t['saved_by_use_existing']}.", ""]
    if data.get("duplicate_roots"):
        lines += ["## Duplicate loaded roots (same skill+hash in "
                  ">1 root — load one root; mirrors are per-harness "
                  "delivery, do not delete)", ""]
        lines += [f"- {x['skill']}: {', '.join(x['roots'])}"
                  for x in data["duplicate_roots"]] + [""]
    if data.get("vendor"):
        lines += ["## Vendor (pinned third-party)", "",
                  "| id | decision | pin | reason |", "|---|---|---|---|"]
        lines += [f"| {v['id']} | {v['decision']} | {v['pin'][:12]} "
                  f"| {v['reason']} |" for v in data["vendor"]] + [""]
    if data.get("conditional"):
        lines += ["## Conditional skills (explicit-only; trigger "
                  "check, not listing presence)", ""]
        lines += [f"- {c['skill']}: "
                  f"{'triggered' if c['triggered'] else 'not-triggered'}"
                  f" — {c['decision']}"
                  for c in data["conditional"]] + [""]
    (p / "SKILL-CENSUS.md").write_text("\n".join(lines))


def check(project, stage=None, path="marketing-site", need=None,
          triggers=()):
    """[(severity, rule, message)] floors for a project census."""
    p = Path(project)
    f = p / "SKILL-CENSUS.json"
    if not f.exists():
        return [("FLOOR", "census.missing",
                 "SKILL-CENSUS.json missing — census before stage: "
                 "tools/skill_census.py PROJECT --stage <stage> --write "
                 "(or recorded human waiver in census)")]
    try:
        data = json.loads(f.read_text())
        decisions = {d["skill"]: d for d in data["decisions"]}
    except (json.JSONDecodeError, KeyError, TypeError):
        return [("FLOOR", "census.missing",
                 "SKILL-CENSUS.json unparseable — rerun skill_census.py --write")]
    out = []
    kit = kit_skills()
    # Every recorded decision must be internally earned, not typed:
    # valid decision + reason, kit_hash == current canonical (stale
    # census floors), use-existing names its source hash+path,
    # waived names a human reason.
    for name, d in decisions.items():
        dec = d.get("decision")
        if dec not in DECISIONS:
            out.append(("FLOOR", "census.ignored",
                        f"skill {name} decision {dec!r} invalid — "
                        "use-existing/use-kit/pull-missing/conflict/"
                        "waived"))
            continue
        if len(str(d.get("reason", ""))) < 8:
            out.append(("FLOOR", "census.ignored",
                        f"skill {name} decision {dec} without a "
                        "recorded reason"))
        if name in kit and d.get("kit_hash") != kit[name]["hash"]:
            out.append(("FLOOR", "census.missing",
                        f"skill {name} census kit_hash "
                        f"{d.get('kit_hash')!r} != current canonical "
                        f"{kit[name]['hash']} — stale census, rerun "
                        "skill_census.py --write"))
        if dec == "use-existing" and not (d.get("existing_hash")
                                          and d.get("existing_path")):
            out.append(("FLOOR", "census.duplicate",
                        f"skill {name} use-existing without "
                        "existing_hash+existing_path — name the copy "
                        "being used"))
        if dec == "conflict":
            out.append(("FLOOR", "census.conflict",
                        f"skill {name} conflict unresolved: "
                        f"{d.get('reason')}"))
        if dec in ("pull-missing", "use-kit") and \
                d.get("existing_hash") and \
                d["existing_hash"] == d.get("kit_hash"):
            out.append(("FLOOR", "census.duplicate",
                        f"skill {name} duplicate pull: identical copy "
                        "already exists, decision must be use-existing"))
    for v in data.get("vendor", []):
        if v.get("decision") == "conflict":
            out.append(("FLOOR", "census.conflict",
                        f"vendor {v.get('id')} conflict unresolved: "
                        f"{v.get('reason')}"))
    for c in data.get("conditional", []):
        if c.get("triggered") and c["skill"] not in decisions:
            out.append(("FLOOR", "census.ignored",
                        f"conditional skill {c['skill']} triggered "
                        "but has no census decision"))
    if stage and not need and not path_mapped(path):
        out.append(("FLOOR", "census.ignored",
                    f"path {path!r} has no stage map — census with "
                    "--need <skills> (plus --trigger for conditional "
                    "skills); conditional rows alone do not cover "
                    "stage skills"))
    want = needed_skills(stage, path, need, triggers) \
        if (stage or need or triggers) else list(decisions)
    for name in want:
        if name not in decisions:
            out.append(("FLOOR", "census.ignored",
                        f"stage skill {name} ignored: no census "
                        "decision (use-existing/pull-missing/waived)"))
    return out

def fixtures():
    ok = True
    def ck(name, cond):
        nonlocal ok
        print(f"  {'ok' if cond else 'FAIL'}: {name}")
        ok &= bool(cond)
    kit = kit_skills()
    target = "copywriting-voice"
    ktext = (ROOT / "skills" / target / "SKILL.md").read_text()
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        def have_dir(label, files):
            d = td / label
            for skill, text in files.items():
                (d / skill).mkdir(parents=True)
                (d / skill / "SKILL.md").write_text(text)
            return str(d)
        # already-has-identical -> use-existing, tokens saved
        h = have_dir("identical", {target: ktext})
        c = census(td, need=target, have=[h])
        ck("identical -> use-existing",
           c["decisions"][0]["decision"] == "use-existing")
        ck("tokens saved reported",
           c["tokens"]["saved_by_use_existing"] == kit[target]["tokens"]
           and c["tokens"]["pull_delta"] == 0)
        # already-has-older (version order) -> use-kit; newer -> use-existing
        # kit skills may carry no version; synthesize via need on a
        # temp kit skill is invasive — test decision logic on versions
        # by monkeypatching kit_skills.
        import __main__ as _m  # noqa
        orig = globals()["kit_skills"]
        globals()["kit_skills"] = lambda kit_root=None: {target: {
            "name": target, "description": "write copy voice",
            "version": "2.0", "hash": "kit2", "tokens": 100, "path": "kit"}}
        try:
            h = have_dir("older", {target: "---\nname: copywriting-voice\n"
                                   "description: write copy voice\n"
                                   "version: 1.0\n---\nold\n"})
            c = census(td, need=target, have=[h])
            ck("older existing -> use-kit",
               c["decisions"][0]["decision"] == "use-kit")
            h = have_dir("newer", {target: "---\nname: copywriting-voice\n"
                                   "description: write copy voice\n"
                                   "version: 3.0\n---\nnew\n"})
            c = census(td, need=target, have=[h])
            ck("newer existing -> use-existing",
               c["decisions"][0]["decision"] == "use-existing")
            h = have_dir("conflict", {target: "---\nname: copywriting-voice\n"
                                      "description: write copy voice\n"
                                      "---\ndifferent, no version\n"})
            c = census(td, need=target, have=[h])
            ck("same name diff content no version -> conflict",
               c["decisions"][0]["decision"] == "conflict")
        finally:
            globals()["kit_skills"] = orig
        # missing -> pull-missing (empty have, isolate home roots by
        # pointing project at td and relying on need not in home;
        # home may hold skills, so assert decision in delta/conflict-free
        # only when truly absent from census existing list)
        c = census(td, need="figcraft-design", have=[])
        ck("missing-or-existing decided, never ignored",
           c["decisions"][0]["decision"] in
           ("pull-missing", "use-existing", "use-kit", "conflict"))
        # check floors: missing census / ignored / duplicate / conflict
        proj = td / "proj"; proj.mkdir()
        ck("missing census floors",
           check(proj)[0][1] == "census.missing")
        (proj / "SKILL-CENSUS.json").write_text(json.dumps(
            {"stage": "copy", "decisions": []}))
        ck("ignored stage skill floors",
           check(proj, stage="copy")[0][1] == "census.ignored")
        (proj / "SKILL-CENSUS.json").write_text(json.dumps(
            {"stage": "copy", "decisions": [{
                "skill": target, "decision": "pull-missing",
                "reason": "fixture duplicate",
                "kit_hash": kit[target]["hash"],
                "existing_hash": kit[target]["hash"]}]}))
        ck("duplicate pull floors",
           any(r == "census.duplicate"
               for _, r, _ in check(proj, stage="copy")))
        (proj / "SKILL-CENSUS.json").write_text(json.dumps(
            {"stage": "copy", "decisions": [{
                "skill": target, "decision": "conflict",
                "reason": "fixture conflict decision owed",
                "kit_hash": kit[target]["hash"],
                "existing_hash": "b"}]}))
        ck("unresolved conflict floors",
           any(r == "census.conflict"
               for _, r, _ in check(proj, stage="copy")))
        (proj / "SKILL-CENSUS.json").write_text(json.dumps(
            {"stage": "copy", "decisions": [{
                "skill": target, "decision": "use-existing",
                "reason": "identical copy already available",
                "kit_hash": kit[target]["hash"],
                "existing_hash": kit[target]["hash"],
                "existing_path": kit[target]["path"]}]}))
        ck("clean census passes", check(proj, stage="copy") == [])
        # --- audit closures ---
        h2 = have_dir("identical2", {target: ktext})
        c = census(td, need=target, have=[h, h2], home=td / "nohome")
        ck("duplicate loaded roots detected (A3)",
           any(x["skill"] == target and len(x["roots"]) >= 2
               for x in c["duplicate_roots"]))
        c_claude = census(td, need=target, harness="claude",
                          home=td / "nohome")
        c_cursor = census(td, need=target, harness="cursor",
                          home=td / "nohome")
        ck("per-harness roots: claude one mirror, cursor cross-loads",
           not any(x["skill"] == target
                   for x in c_claude["duplicate_roots"])
           and any(x["skill"] == target
                   for x in c_cursor["duplicate_roots"]))
        ck("conditional rows explicit, triggered decided (A8)",
           len(conditional_skills()) == 11
           and census(td, need=target, triggers=("seo-content-ops",),
                      home=td / "nohome")["conditional"] and
           any(x["skill"] == "seo-content-ops" and x["triggered"]
               and x["decision"] != "not-triggered"
               for x in census(td, need=target,
                               triggers=("seo-content-ops",),
                               home=td / "nohome")["conditional"]))
        c = census(td, stage="copy", home=td / "nohome")
        ck("vendor rows carry pin+decision (A5)",
           bool(c["vendor"]) and all(
               len(v["pin"]) == 40 and v["decision"] in DECISIONS
               for v in c["vendor"]))
        delta = profile_delta("core", td, home=td / "nohome")
        ck("profile delta = profile minus already-have (A6)",
           bool(delta["skipped"]) and "tokens" in delta
           and all(x["skill"] not in delta["pull"]
                   for x in delta["skipped"]
                   if x["skill"] in
                   {d["skill"] for d in delta["decisions"]}))
        (proj / "SKILL-CENSUS.json").write_text(json.dumps(
            {"stage": "copy", "decisions": [{
                "skill": target, "decision": "use-existing",
                "reason": "identical copy already available",
                "kit_hash": "stale00000000000",
                "existing_hash": "stale00000000000",
                "existing_path": "/x/SKILL.md"}]}))
        ck("stale kit_hash floors (typed census)",
           any("stale census" in m
               for _, _, m in check(proj, stage="copy")))
        (proj / "SKILL-CENSUS.json").write_text(json.dumps(
            {"stage": "copy", "decisions": [{
                "skill": target, "decision": "use-existing",
                "reason": "identical copy already available",
                "kit_hash": kit[target]["hash"],
                "existing_hash": None, "existing_path": None}]}))
        ck("use-existing without source floors",
           any(r == "census.duplicate"
               for _, r, _ in check(proj, stage="copy")))
        ck("unmapped path floors without --need (A7)",
           any("no stage map" in m for _, _, m in
               check(proj, stage="copy", path="saas")))
        (proj / "SKILL-CENSUS.json").write_text(json.dumps(
            {"stage": "copy", "decisions": [{
                "skill": target, "decision": "pull-missing",
                "reason": "fixture harness has none",
                "kit_hash": kit[target]["hash"],
                "existing_hash": None}],
             "vendor": [{"id": "x", "decision": "conflict",
                         "reason": "tree without pin stamp"}],
             "conditional": [{"skill": "seo-content-ops",
                              "triggered": True,
                              "decision": "not-triggered"}]}))
        floors = check(proj, stage="copy")
        write_census(proj, {"stage": "copy", "path": "marketing-site",
                            "decisions": [{"skill": target,
                                           "decision": "use-existing",
                                           "reason": "fixture merge"}],
                            "tokens": {"pull_all": 1, "pull_delta": 0,
                                       "saved_by_use_existing": 1}})
        write_census(proj, {"stage": "design",
                            "path": "marketing-site",
                            "decisions": [{"skill": "figcraft-design",
                                           "decision": "pull-missing",
                                           "reason": "fixture merge"}],
                            "tokens": {"pull_all": 1, "pull_delta": 1,
                                       "saved_by_use_existing": 0}})
        merged = {d["skill"] for d in json.loads(
            (proj / "SKILL-CENSUS.json").read_text())["decisions"]}
        ck("stage census merges prior decisions (ROUTING bind)",
           merged == {target, "figcraft-design"})
        ck("vendor conflict + triggered conditional floor",
           any("vendor x" in m for _, _, m in floors)
           and any("seo-content-ops" in m for _, _, m in floors))
    print(f"skill_census fixtures: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("project", nargs="?")
    ap.add_argument("--stage", default=None)
    ap.add_argument("--path", default="marketing-site")
    ap.add_argument("--need")
    ap.add_argument("--have", action="append", default=[])
    ap.add_argument("--waive", action="append", default=[],
                    help="skill:reason (human waiver)")
    ap.add_argument("--harness", choices=sorted(HARNESS_LOADS),
                    help="only roots this harness loads (duplicate-"
                         "root detection is per-harness)")
    ap.add_argument("--trigger", action="append", default=[],
                    help="conditional skill this path triggers "
                         "(repeatable, comma-separated ok)")
    ap.add_argument("--profile",
                    help="install/profile delta: profile minus "
                         "already-have (own skills + vendor)")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--fixtures", action="store_true")
    a = ap.parse_args(argv)
    if a.fixtures:
        return fixtures()
    if not a.project:
        ap.error("PROJECT required (or --fixtures)")
    triggers = tuple(t.strip() for x in a.trigger
                     for t in x.split(",") if t.strip())
    if a.profile and not a.check:
        try:
            delta = profile_delta(a.profile, a.project, a.have,
                                  a.harness)
        except ValueError as e:
            print(str(e), file=sys.stderr); return 2
        if a.json:
            print(json.dumps(delta, indent=2))
        else:
            print(f"profile {a.profile}: pull "
                  f"{delta['pull'] or '[]'}")
            for sk in delta["skipped"]:
                print(f"  skipped {sk['skill']}: {sk['reason']}")
            t = delta["tokens"]
            print(f"tokens pull-all {t['pull_all']} delta "
                  f"{t['pull_delta']} saved "
                  f"{t['saved_by_use_existing']}")
        return 1 if any(d["decision"] == "conflict"
                        for d in delta["decisions"] + delta["vendor"]) \
            else 0
    if a.check:
        floors = check(a.project, stage=a.stage, path=a.path,
                       need=a.need, triggers=triggers)
        if a.json:
            print(json.dumps([{"severity": s, "rule": r, "message": m,
                               "file": a.project}
                              for s, r, m in floors]))
        else:
            for s, r, m in floors:
                print(f"{s} {r}: {m}")
            print(f"skill_census check: {len(floors)} floor")
        return 1 if floors else 0
    data = census(a.project, stage=a.stage or "copy", path=a.path,
                  need=a.need, have=a.have, waive=a.waive,
                  harness=a.harness, triggers=triggers)
    if a.write:
        write_census(a.project, data)
    if a.json:
        print(json.dumps(data, indent=2))
    else:
        for d in data["decisions"]:
            print(f"{d['skill']}: {d['decision']} — {d['reason']}")
        for x in data["duplicate_roots"]:
            print(f"duplicate-root {x['skill']}: "
                  f"{', '.join(x['roots'])} (load one root; mirrors "
                  "are per-harness delivery)")
        for v in data["vendor"]:
            print(f"vendor {v['id']}: {v['decision']} — {v['reason']}")
        t = data["tokens"]
        print(f"tokens pull-all {t['pull_all']} delta {t['pull_delta']} "
              f"saved {t['saved_by_use_existing']}")
    return 1 if any(d["decision"] == "conflict"
                    for d in data["decisions"]) else 0


if __name__ == "__main__":
    sys.exit(main())
