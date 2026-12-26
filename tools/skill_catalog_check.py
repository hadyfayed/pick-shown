#!/usr/bin/env python3
"""Spec + composition checker for the kit skill catalog (Phase A / N3).

Checks, over canonical skills/ (source of truth):
  - frontmatter present; name is kebab-case, <=64 chars, == folder name
  - description 1..1024 chars, front-loaded trigger ("Use when/for/before")
  - negative trigger: description routes away to a named neighbour skill
    ("use <neighbour> for/instead …") — prevents routing shadowing
  - SKILL.md body < 500 lines (progressive-disclosure budget)
  - catalog token budget: estimated always-on metadata tokens
    (name+description, ~4 chars/token) per skill, total, and per
    install profile (profiles.json); total must stay under budget
  - description drift: skill.yaml description == SKILL.md frontmatter
    description (one source; catalog.py gates catalog/ vs skill.yaml)
  - mirrors (.agents/.claude/.grok) in sync with canonical (vendor/ and
    fetched logo-design/ excluded) — same rule as generate_mirrors.py
  - skills-lock.json pins appear in the fetch scripts (drift gate) and
    every lock entry is in some profile; profile skills exist
  - AGENTS.md size budget (always-on context diet, N4)
  - relative Markdown links in README/AGENTS/references resolve

Usage: python3 tools/skill_catalog_check.py [--root DIR] [--fixtures] [--summary]
  --fixtures  also run tools/fixtures/skill-check cases (good must pass,
              bad-* must fail for the named reason)
Exit 1 on any failure. Report-only findings are labelled WARN.
"""
import argparse
import json
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
TRIGGER_RE = re.compile(r"\bUse (when|for|before)\b")
# Budgets tightened 2026-12-20 (third review): descriptions trimmed +
# skill.yaml synced to frontmatter (metadata 1251->1089), repeated
# helpers/boilerplate compressed and conditional detail moved to
# references/ (bodies 28026->26395; ~26650 with router helper lines). Budgets = actual + small headroom
# (~5% metadata: a router + edits; ~2% bodies: edits only — a new
# skill must earn its tokens by trimming/disclosure, not budget creep).
CATALOG_TOKEN_BUDGET = 1200  # 38 skills metadata ~1138; per-profile + stage peak gated separately
AGENTS_BYTE_BUDGET = 8500
# Working-set budgets: a SKILL.md body is loaded whole when its skill
# routes, so cap it and force conditional detail into references/
# (progressive disclosure). ~4 chars/token, whole file.
BODY_TOKEN_BUDGET = 2500        # per skill incl. standalone guard+allowed-tools
TOTAL_BODY_TOKEN_BUDGET = 32000  # 38 skills + guard/permissions (~60 tok each, registry standalone installs); stage peak <=8000
# Intentional standalone copies (skill folder travels alone) must not
# drift from their tools/ canonical: (tools copy, skill copy) pairs.
DUPLICATE_PAIRS = [
    ("tools/design-lint.py", "skills/figcraft-design/bin/design-lint.py"),
    ("tools/repetition-check.py", "skills/figcraft-design/bin/repetition-check.py"),
    ("tools/fcbuild.py", "skills/figcraft-design/bin/fcbuild.py"),
    ("tools/frontend-lint.py", "skills/frontend-code-review/bin/frontend-lint.py"),
]


def parse_frontmatter(text):
    if not text.startswith("---\n"):
        return None, text
    end = text.find("\n---", 4)
    if end == -1:
        return None, text
    fm = {}
    for line in text[4:end].splitlines():
        m = re.match(r"^([\w-]+):\s*(.*)$", line)
        if m:
            fm[m.group(1)] = m.group(2).strip().strip('"')
    return fm, text[end + 4:]


def check_skill(skill_dir: Path, all_names):
    """Return (errors, meta) for one skill folder."""
    errors = []
    md = skill_dir / "SKILL.md"
    if not md.is_file():
        return [f"{skill_dir.name}: SKILL.md missing"], {}
    text = md.read_text()
    fm, body = parse_frontmatter(text)
    if fm is None:
        errors.append(f"{skill_dir.name}: no frontmatter")
        fm = {}
    name, desc = fm.get("name", ""), fm.get("description", "")
    if not NAME_RE.match(name or "") or len(name) > 64:
        errors.append(f"{skill_dir.name}: name {name!r} not kebab-case/<=64")
    if name != skill_dir.name:
        errors.append(f"{skill_dir.name}: frontmatter name {name!r} != folder")
    if not (1 <= len(desc) <= 1024):
        errors.append(f"{skill_dir.name}: description {len(desc)} chars (limit 1024)")
    if desc and not TRIGGER_RE.search(desc):
        errors.append(f"{skill_dir.name}: description lacks front-loaded trigger "
                      "('Use when/for/before …')")
    neighbours = [n for n in all_names if n != skill_dir.name]
    routed = any(re.search(
        rf"\b(use|see)\b[^.;]*\b{'[-_]'.join(map(re.escape, n.split('-')))}\b",
        desc, re.I) for n in neighbours)
    if desc and not routed:
        errors.append(f"{skill_dir.name}: description lacks negative trigger "
                      "naming a neighbour skill ('use <neighbour> for …')")
    yaml_file = skill_dir / "skill.yaml"
    if yaml_file.is_file():
        m = re.search(r'^description:\s*"(.*)"\s*$',
                      yaml_file.read_text(), re.M)
        if not m:
            errors.append(f"{skill_dir.name}: skill.yaml has no quoted description")
        elif m.group(1) != desc:
            errors.append(f"{skill_dir.name}: skill.yaml description drift "
                          f"from SKILL.md frontmatter (sync skill.yaml)")
    # Standalone guard + declared permissions (registries install one
    # SKILL.md alone; routers must point at the full kit, not improvise).
    sys.path.insert(0, str(ROOT / "tools"))
    try:
        import skill_guard as sg
        if sg.GUARD not in text:
            errors.append(f"{skill_dir.name}: standalone guard missing "
                          "(run tools/skill_guard.py)")
        declared = fm.get("allowed-tools", "")
        if declared != sg.allowed_tools(skill_dir.name):
            errors.append(f"{skill_dir.name}: allowed-tools {declared!r} != "
                          f"declared {sg.allowed_tools(skill_dir.name)!r} "
                          "(run tools/skill_guard.py)")
    except Exception as exc:
        errors.append(f"skill_guard check failed: {exc}")
    body_lines = len(body.splitlines())
    if body_lines >= 500:
        errors.append(f"{skill_dir.name}: body {body_lines} lines (limit <500)")
    body_tokens = math.ceil(len(text) / 4)
    if body_tokens > BODY_TOKEN_BUDGET:
        errors.append(f"{skill_dir.name}: body ~{body_tokens} tokens over budget "
                      f"{BODY_TOKEN_BUDGET} (move conditional detail to references/)")
    tokens = math.ceil((len(name) + len(desc)) / 4)
    return errors, {"name": skill_dir.name, "descChars": len(desc),
                    "bodyLines": body_lines, "bodyTokens": body_tokens,
                    "metaTokens": tokens}


def check_catalog(root: Path):
    errors, metas = [], []
    skills_dir = root / "skills"
    dirs = sorted(p for p in skills_dir.iterdir() if p.is_dir()) if skills_dir.is_dir() else []
    if not dirs:
        return ["no canonical skills/ found"], [], {}
    names = [d.name for d in dirs]
    for d in dirs:
        errs, meta = check_skill(d, names)
        errors += errs
        if meta:
            metas.append(meta)
    total_body = sum(m.get("bodyTokens", 0) for m in metas)
    if total_body > TOTAL_BODY_TOKEN_BUDGET:
        errors.append(f"skill bodies ~{total_body} tokens over budget "
                      f"{TOTAL_BODY_TOKEN_BUDGET} (split references, trim)")
    for a, b in DUPLICATE_PAIRS:
        pa, pb = root / a, root / b
        if pa.is_file() and pb.is_file() and pa.read_bytes() != pb.read_bytes():
            errors.append(f"duplicate drift: {b} != {a} (sync the skill copy)")
    total = sum(m["metaTokens"] for m in metas)
    if total > CATALOG_TOKEN_BUDGET:
        errors.append(f"catalog metadata ~{total} tokens over budget {CATALOG_TOKEN_BUDGET}")
    # Profiles
    profile_tokens = {}
    profiles_file = root / "profiles.json"
    if profiles_file.is_file():
        profiles = json.loads(profiles_file.read_text())["profiles"]
        by_name = {m["name"]: m["metaTokens"] for m in metas}
        for pname, p in profiles.items():
            for s in p["ownSkills"]:
                if s not in by_name:
                    errors.append(f"profile {pname}: unknown own skill {s}")
            profile_tokens[pname] = sum(by_name.get(s, 0) for s in p["ownSkills"])
    # Mirrors in sync (reuse generator logic in check mode)
    sys.path.insert(0, str(root / "tools"))
    try:
        import generate_mirrors as gm
        drift = []
        for mirror in gm.MIRRORS:
            for skill in gm.canonical_skills(root):
                gm.sync_skill(skill, root / mirror / skill.name, True, drift)
        errors += [f"mirror drift: {d} (run tools/generate_mirrors.py)" for d in drift]
    except Exception as exc:
        errors.append(f"mirror check failed to run: {exc}")
    # Lockfile pins vs fetch scripts + profile coverage
    lock_file = root / "skills-lock.json"
    if lock_file.is_file():
        lock = json.loads(lock_file.read_text())
        fetch_text = ""
        for f in ("tools/fetch-third-party-skills.sh", "tools/fetch-logo-design-skill.sh"):
            p = root / f
            fetch_text += p.read_text() if p.is_file() else ""
        profiled = set()
        if profiles_file.is_file():
            prof = json.loads(profiles_file.read_text())
            for p in prof["profiles"].values():
                profiled |= set(p["thirdParty"])
            for p in prof.get("stackProfiles", {}).values():
                if isinstance(p, dict): profiled |= set(p.get("thirdParty", [])) | set(p.get("skills", []))
        for e in lock["entries"]:
            if e["pin"] not in fetch_text:
                errors.append(f"lock {e['id']}: pin not found in fetch scripts (drift)")
            if e["id"] not in profiled:
                errors.append(f"lock {e['id']}: not in any install profile")
    agents = root / "AGENTS.md"
    if agents.is_file() and agents.stat().st_size > AGENTS_BYTE_BUDGET:
        errors.append(f"AGENTS.md {agents.stat().st_size} bytes over diet budget "
                      f"{AGENTS_BYTE_BUDGET} (move inventory to references/)")
    # Relative markdown links
    for md in [root / "README.md", root / "AGENTS.md", *sorted((root / "references").glob("*.md"))]:
        if not md.is_file():
            continue
        for target in re.findall(r"\]\(([^)#\s]+)(?:#[^)]*)?\)", md.read_text()):
            if re.match(r"^[a-z]+://", target) or target.startswith("mailto:"):
                continue
            if not (md.parent / target).exists():
                errors.append(f"{md.relative_to(root)}: broken relative link {target}")
    return errors, metas, profile_tokens


def run_fixtures(root: Path):
    """Each fixture dir: skills/<case>/SKILL.md + expected.txt (pass|fail:<substring>)."""
    base = root / "tools" / "fixtures" / "skill-check"
    failures = []
    if not base.is_dir():
        return ["fixtures dir missing"]
    for case in sorted(p for p in base.iterdir() if p.is_dir()):
        expected = (case / "expected.txt").read_text().strip()
        dirs = sorted(p for p in (case / "skills").iterdir() if p.is_dir())
        names = [d.name for d in dirs]
        errs = []
        for d in dirs:
            e, _ = check_skill(d, names)
            errs += e
        if expected == "pass":
            if errs:
                failures.append(f"fixture {case.name}: expected pass, got {errs}")
        elif expected.startswith("fail:"):
            needle = expected[5:]
            if not any(needle in e for e in errs):
                failures.append(f"fixture {case.name}: expected failure containing "
                                f"{needle!r}, got {errs or 'no errors'}")
        else:
            failures.append(f"fixture {case.name}: bad expected.txt {expected!r}")
    return failures


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=str(ROOT))
    ap.add_argument("--fixtures", action="store_true")
    ap.add_argument("--summary", action="store_true",
                    help="totals only, no per-skill table (token-cheap)")
    args = ap.parse_args()
    root = Path(args.root)
    errors, metas, profile_tokens = check_catalog(root)
    if not args.summary:
        print("Catalog (canonical skills/):")
        for m in metas:
            print(f"  {m['name']:<24} desc {m['descChars']:>4} chars  "
                  f"body {m['bodyLines']:>3} lines ~{m.get('bodyTokens', 0)} tok  "
                  f"metadata ~{m['metaTokens']} tokens")
        for pname, tok in sorted(profile_tokens.items()):
            print(f"  profile {pname:<10} own-skill metadata ~{tok} tokens")
    print(f"catalog: {len(metas)} skills, metadata ~{sum(m['metaTokens'] for m in metas)}"
          f"/{CATALOG_TOKEN_BUDGET} tok, bodies ~{sum(m.get('bodyTokens', 0) for m in metas)}"
          f"/{TOTAL_BODY_TOKEN_BUDGET} tok, AGENTS.md "
          f"{(root / 'AGENTS.md').stat().st_size if (root / 'AGENTS.md').is_file() else 0}"
          f"/{AGENTS_BYTE_BUDGET} bytes")
    if args.fixtures:
        ferr = run_fixtures(root)
        errors += ferr
        print(f"Fixtures: {'ok' if not ferr else 'FAIL'}")
    if errors:
        for e in errors:
            print(f"FAIL {e}", file=sys.stderr)
        return 1
    print("ok: skill catalog check passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
