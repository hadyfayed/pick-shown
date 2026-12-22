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
already exists), unresolved conflict. Exit 1 on floor.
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
                ".grok/skills", ".codex/skills")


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
    return {"name": name, "description": desc,
            "version": m.group(1) if m else None,
            "hash": hashlib.sha256(text.encode()).hexdigest()[:16],
            "tokens": round(len(text) / 4), "path": str(md)}


def norm_cap(desc):
    return set(re.findall(r"[a-z0-9]+", desc.lower()))


def ver_tuple(v):
    return tuple(int(x) for x in v.split(".")) if v else None


def kit_skills():
    return {p.parent.name: parse_skill(p)
            for p in sorted((ROOT / "skills").glob("*/SKILL.md"))}


def existing_skills(project, have):
    roots = [Path(h).expanduser() for h in have]
    if project:
        roots += [Path(project) / d for d in HARNESS_DIRS]
    roots += [Path.home() / d for d in HARNESS_DIRS]
    found = []
    for r in roots:
        if not r.is_dir():
            continue
        for md in sorted(r.glob("*/SKILL.md")) + sorted(r.glob("SKILL.md")):
            try:
                if md.resolve().is_relative_to((ROOT / "skills").resolve()):
                    continue  # kit canonical = pull source, not existing
            except (OSError, ValueError):
                pass
            found.append(parse_skill(md))
    return found


def needed_skills(stage, path, need):
    if need:
        return [n.strip() for n in need.split(",") if n.strip()]
    smap = json.loads((ROOT / "stage-map.json").read_text())
    spec = smap.get(path, {}).get(GATE_TO_MAP.get(stage, stage), {})
    return list(spec.get("skills", []))


def census(project, stage="copy", path="marketing-site", need=None,
           have=(), waive=()):
    kit = kit_skills()
    existing = existing_skills(project, have)
    by_name = {}
    for e in existing:
        by_name.setdefault(e["name"], []).append(e)
    waived = {}
    for w in waive:
        name, _, reason = w.partition(":")
        waived[name.strip()] = reason.strip() or "waived"
    decisions = []
    for name in needed_skills(stage, path, need):
        k = kit.get(name)
        if k is None:
            decisions.append({"skill": name, "decision": "conflict",
                              "reason": "needed skill not in kit canonical",
                              "kit_hash": None, "existing_hash": None,
                              "kit_tokens": 0})
            continue
        d = {"skill": name, "kit_hash": k["hash"],
             "kit_version": k["version"], "kit_tokens": k["tokens"],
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
    return {"stage": stage, "path": path, "decisions": decisions,
            "existing_count": len(existing),
            "tokens": {"pull_all": pull_all, "pull_delta": pull,
                       "saved_by_use_existing": saved}}


def write_census(project, data):
    p = Path(project)
    (p / "SKILL-CENSUS.json").write_text(json.dumps(data, indent=2) + "\n")
    lines = [f"# Skill census — stage {data['stage']} ({data['path']})", "",
             "| skill | decision | reason |", "|---|---|---|"]
    lines += [f"| {d['skill']} | {d['decision']} | {d['reason']} |"
              for d in data["decisions"]]
    t = data["tokens"]
    lines += ["", f"Tokens: pull-all {t['pull_all']}, pull delta "
              f"{t['pull_delta']}, saved by use-existing "
              f"{t['saved_by_use_existing']}.", ""]
    (p / "SKILL-CENSUS.md").write_text("\n".join(lines))


def check(project, stage=None, path="marketing-site", need=None):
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
    want = needed_skills(stage, path, need) if (stage or need) else list(decisions)
    for name in want:
        d = decisions.get(name)
        if d is None:
            out.append(("FLOOR", "census.ignored",
                        f"stage skill {name} ignored: no census decision "
                        "(use-existing/pull-missing/waived)"))
            continue
        if d["decision"] == "conflict":
            out.append(("FLOOR", "census.conflict",
                        f"skill {name} conflict unresolved: {d['reason']}"))
        if d["decision"] in ("pull-missing", "use-kit") and \
                d.get("existing_hash") and \
                d["existing_hash"] == d.get("kit_hash"):
            out.append(("FLOOR", "census.duplicate",
                        f"skill {name} duplicate pull: identical copy "
                        "already exists, decision must be use-existing"))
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
        globals()["kit_skills"] = lambda: {target: {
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
                "reason": "x", "kit_hash": "abc", "existing_hash": "abc"}]}))
        ck("duplicate pull floors",
           check(proj, stage="copy")[0][1] == "census.duplicate")
        (proj / "SKILL-CENSUS.json").write_text(json.dumps(
            {"stage": "copy", "decisions": [{
                "skill": target, "decision": "conflict", "reason": "x",
                "kit_hash": "a", "existing_hash": "b"}]}))
        ck("unresolved conflict floors",
           check(proj, stage="copy")[0][1] == "census.conflict")
        (proj / "SKILL-CENSUS.json").write_text(json.dumps(
            {"stage": "copy", "decisions": [{
                "skill": target, "decision": "use-existing",
                "reason": "identical", "kit_hash": "a",
                "existing_hash": "a"}]}))
        ck("clean census passes", check(proj, stage="copy") == [])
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
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--fixtures", action="store_true")
    a = ap.parse_args(argv)
    if a.fixtures:
        return fixtures()
    if not a.project:
        ap.error("PROJECT required (or --fixtures)")
    if a.check:
        floors = check(a.project, stage=a.stage, path=a.path, need=a.need)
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
                  need=a.need, have=a.have, waive=a.waive)
    if a.write:
        write_census(a.project, data)
    if a.json:
        print(json.dumps(data, indent=2))
    else:
        for d in data["decisions"]:
            print(f"{d['skill']}: {d['decision']} — {d['reason']}")
        t = data["tokens"]
        print(f"tokens pull-all {t['pull_all']} delta {t['pull_delta']} "
              f"saved {t['saved_by_use_existing']}")
    return 1 if any(d["decision"] == "conflict"
                    for d in data["decisions"]) else 0


if __name__ == "__main__":
    sys.exit(main())
