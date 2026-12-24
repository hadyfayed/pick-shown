#!/usr/bin/env python3
"""Apply a tagged brief to a project: stamp stage artefacts, invent nothing.

Usage:
  brief_apply.py PROJECT --brief brief.md [--force]
  brief_apply.py --fixtures

Brief format (either or both; headings win over key: value on conflict
only when the heading body is non-empty):
  name: Acme            <- key: value lines (bullets/bold tolerated)
  offer: ...
  ## Audience           <- ## headings, body until next heading
  ...

Recognised fields: name offer audience pages voice constraints prices
proof languages path platform stack budget timeline contact cta goals
assets url options positioning words-use words-never arabic refusals.
Unknown tagged fields are preserved verbatim in INVENTORY.md.

Stamps BRIEF.md (verbatim copy), INTAKE.md, INVENTORY.md, STRATEGY.md,
PLACEHOLDERS.md, TONE.md, COPY.md (draft, Human verdict:
awaiting-approval), STATUS.md, STAGES.md (from templates/STAGES.md when
present, brief-hash: = first 8 hex of sha256(BRIEF.md)), and OPTIONS.md
only when the brief carries an options/design field (never fake a
consultation). Missing facts become labelled [PLACEHOLDER: ...] rows in
PLACEHOLDERS.md; nothing is invented.

Overwrite rule: an existing non-empty target that is not a pristine
template skeleton (project_init output), not identical to the new
content, and not this tool's own stamp of the *same* brief hash is
refused (exit 2). --force first moves those files aside via
tools/brief_reset.py when present (superseded/<date>/ + manifest),
else an own move to superseded/<date>-brief-apply-force/; never deletes.
"""
import argparse
import difflib
import hashlib
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ALIASES = {
    "name": "name", "project": "name", "brand": "name", "title": "name",
    "offer": "offer", "product": "offer", "service": "offer",
    "services": "offer", "what": "offer",
    "audience": "audience", "customers": "audience", "who": "audience",
    "pages": "pages", "sections": "pages", "screens": "pages",
    "sitemap": "pages",
    "voice": "voice", "tone": "voice",
    "constraints": "constraints", "constraint": "constraints",
    "must-haves": "constraints", "must haves": "constraints",
    "refusals": "refusals", "never": "refusals",
    "prices": "prices", "pricing": "prices", "price": "prices",
    "proof": "proof", "evidence": "proof", "testimonials": "proof",
    "languages": "languages", "language": "languages",
    "market": "languages",
    "path": "path", "product-type": "path", "product type": "path",
    "platform": "platform", "stack": "stack", "budget": "budget",
    "timeline": "timeline", "contact": "contact", "cta": "cta",
    "goal": "goals", "goals": "goals", "assets": "assets",
    "existing-assets": "assets", "existing assets": "assets",
    "url": "url", "site": "url", "options": "options",
    "design": "options", "directions": "options",
    "positioning": "positioning",
    "words-use": "words_use", "words we use": "words_use",
    "words-never": "words_never", "words we never use": "words_never",
    "arabic": "arabic",
}
CORE = ["name", "offer", "audience", "pages", "voice", "constraints",
        "prices", "proof"]
PH = "[PLACEHOLDER: {what} — owner to supply; not invented]"


def norm_key(k):
    return re.sub(r"\s+", " ", k.strip().strip("*_`").lower())


def parse_brief(text):
    """{field: text} + {unknown_key: text}; headings and key: value."""
    fields, unknown = {}, {}
    lines = text.splitlines()
    # # Title -> name candidate
    for ln in lines:
        m = re.match(r"#\s+(.+)", ln)
        if m and not re.match(r"(?i)brief\b", m.group(1).strip()):
            fields.setdefault("name", m.group(1).strip())
            break
    # ## headings
    cur, buf = None, []
    def flush():
        if cur is None:
            return
        body = "\n".join(buf).strip()
        if body:
            key = ALIASES.get(norm_key(cur))
            (fields if key else unknown)[key or norm_key(cur)] = body
    for ln in lines:
        m = re.match(r"#{2,6}\s+(.+?)\s*$", ln)
        if m:
            flush(); cur, buf = m.group(1), []
        elif cur is not None:
            buf.append(ln)
    flush()
    # key: value lines (outside heading bodies already captured; a
    # duplicate key inside a section body is harmless: heading wins)
    for ln in lines:
        m = re.match(r"\s*(?:[-*]\s*)?\**([A-Za-z][\w /-]{0,40}?)\**\s*:\s*(\S.*)$", ln)
        if not m or ln.lstrip().startswith("#"):
            continue
        key = ALIASES.get(norm_key(m.group(1)))
        if key and key not in fields:
            fields[key] = m.group(2).strip()
        elif not key and norm_key(m.group(1)) not in unknown \
                and len(m.group(1)) <= 30:
            unknown[norm_key(m.group(1))] = m.group(2).strip()
    return fields, unknown


def split_list(v):
    if not v:
        return []
    parts = re.split(r"[\n;,]", v)
    out = []
    for p in parts:
        p = re.sub(r"^\s*(?:[-*]|\d+[.)])\s*", "", p).strip()
        if p:
            out.append(p)
    return out


def val(f, k, what=None):
    return f.get(k) or PH.format(what=what or k)


def stamp_files(project, f, unknown, brief_text, h8, today):
    name = f.get("name") or project.name
    marker = f"<!-- brief_apply: brief:{h8} {today} -->"
    missing = [k for k in CORE + ["languages", "contact", "cta"]
               if not f.get(k)]
    pages = split_list(f.get("pages"))
    files = {}
    files["BRIEF.md"] = brief_text if brief_text.endswith("\n") \
        else brief_text + "\n"
    files["INTAKE.md"] = f"""# Intake — {name}
{marker}

Date: {today} · Source: BRIEF.md (brief:{h8}) · **human pick**: {val(f, 'path', 'path/stack pick')}

| Question | Answer (observed, from brief) | Assumption if unanswered |
|---|---|---|
| Product type / path | {f.get('path') or PH.format(what='path')} | none — ask |
| Platform + devices | {f.get('platform') or PH.format(what='platform')} | none — ask |
| Stack prefs/constraints/refusals | {f.get('stack') or f.get('constraints') or PH.format(what='stack/constraints')} | none — ask |
| Languages/market (EN/AR?) | {f.get('languages') or PH.format(what='languages')} | none — ask |
| Budget/hosting/domain | {f.get('budget') or PH.format(what='budget')} | none — ask |
| Timeline, must-haves, refusals | {f.get('timeline') or f.get('constraints') or PH.format(what='timeline/must-haves')} | none — ask |
| Audience + offer in one sentence | {f.get('audience') or PH.format(what='audience')} — {f.get('offer') or PH.format(what='offer')} | none — ask |
| Existing assets (logo/site/copy) | {f.get('assets') or f.get('url') or PH.format(what='existing assets')} | none — ask |
| Contact / CTA | {f.get('contact') or PH.format(what='contact')} / {f.get('cta') or PH.format(what='cta')} | none — ask |
| Apps — FigCraft default; VectorCraft/PhotoCraft optional, agent decides (artcraft_decide.py), record ROUTING | agent decision + evidence | none |

Checkpoint: copy draft in COPY.md is awaiting-approval; design does
not start before a recorded human verdict (AGENTS step 3).
"""
    extra = "\n".join(f"- {k}: {v} (observed, from brief)"
                      for k, v in sorted(unknown.items()))
    files["INVENTORY.md"] = f"""# Inventory — {name}
{marker}

Observed facts only, as supplied in BRIEF.md (brief:{h8}); not
independently verified. Missing = substituted placeholder, tracked in
PLACEHOLDERS.md.

## Site/app observed
- Name: {val(f, 'name')}
- URL: {val(f, 'url')}
- Offer: {val(f, 'offer')}
- Audience: {val(f, 'audience')}
- Pages/sections: {', '.join(pages) if pages else PH.format(what='pages')}
- Prices: {val(f, 'prices')}
- Proof (observed only, as supplied): {val(f, 'proof')}
- Languages: {val(f, 'languages')}
- Existing assets: {val(f, 'assets')}
- Contact: {val(f, 'contact')}
{extra}
## Missing / owner must supply
- See PLACEHOLDERS.md ({len(missing)} open: {', '.join(missing) or 'none'})
## Anti-references / taste
- Constraints: {val(f, 'constraints')}
- Refusals: {val(f, 'refusals')}
"""
    files["STRATEGY.md"] = f"""# Strategy — {name} (one page, before visuals)
{marker}

Audience: {val(f, 'audience')}
Offer: {val(f, 'offer')}
Positioning in one sentence (concept gate): {f.get('positioning') or PH.format(what='positioning sentence — draft with human, do not invent')}
Kill test (why this could fail): {PH.format(what='kill test')}
Reflex test (first obvious idea, rejected because): {PH.format(what='reflex test')}
Proof available (observed only): {val(f, 'proof')}
Refusals (what it will not become): {val(f, 'refusals')}
Direction gate: human verdict + date: {PH.format(what='direction human verdict')}
"""
    rows = "\n".join(
        f"| {i} | [PLACEHOLDER: {k}] | BRIEF.md/INTAKE.md/COPY.md | | |"
        for i, k in enumerate(missing, 1)) or \
        "| 1 | none from brief | | | |"
    files["PLACEHOLDERS.md"] = f"""# Placeholders — {name}
{marker}

One list the owner can answer in one pass. Nothing here ships as fact.

| # | Placeholder | Where it appears | Owner answer | Resolved date |
|---|---|---|---|---|
{rows}
"""
    files["TONE.md"] = f"""# Tone — {name} (copywriting-voice, before layout)
{marker}

Audience in their own words: {val(f, 'audience')}
Voice (3 adjectives + evidence from client words): {val(f, 'voice')}
Words we use: {val(f, 'words_use', 'words we use')}
Words we never use: {val(f, 'words_never', 'words we never use')}
Banned cadences checked (copy_check): no — run tools/copy_check.py COPY.md
Arabic voice (authored, reviewer): {f.get('arabic') or '[PLACEHOLDER: arabic voice/reviewer — UNVERIFIED until reviewed]'}
Human verdict + date: awaiting-approval
"""
    sections = [s for s in pages if s.lower() not in
                ("pricing", "proof", "contact")] or ["Overview"]
    sec_text = "\n\n".join(
        f"## {s}\n\n{f.get('offer') if i == 0 and f.get('offer') else PH.format(what='section copy for ' + s)}"
        for i, s in enumerate(sections))
    files["COPY.md"] = f"""# Copy — {name} (full text first, approved before layout)
{marker}

Status: draft awaiting-approval (brief:{h8}, {today}). Drafted only
from BRIEF.md facts; gaps are labelled placeholders, never invented.

## {name}

{val(f, 'offer')}

Audience: {val(f, 'audience')}

{sec_text}

## Pricing

{val(f, 'prices')}

## Proof

{val(f, 'proof')}

## Contact

{val(f, 'contact')}
CTA: {val(f, 'cta')}

Fact placeholders (price/quote/rating — labelled, tracked): see
PLACEHOLDERS.md.
Human verdict: awaiting-approval
"""
    files["STATUS.md"] = f"""# STATUS — {name}
{marker}

Stage: copy-awaiting-human (brief applied {today}, brief:{h8}).
Copy draft: COPY.md, Human verdict: awaiting-approval — design does
not start before approval. Open placeholders: {len(missing)} in
PLACEHOLDERS.md. Next: human approves/edits copy, answers placeholders.
"""
    # STAGES.md from template when present, else minimal stamp.
    tmpl = ROOT / "templates" / "STAGES.md"
    if tmpl.exists():
        stages = tmpl.read_text(encoding="utf-8") \
            .replace("{{PROJECT}}", name).replace("{{DATE}}", today) \
            .replace("{{BRIEF_HASH}}", h8)
    else:
        stages = (f"# Stages — {name}\n\nbrief-hash: {h8}\n\n"
                  "| Stage | Status | Evidence / reason |\n|---|---|---|\n"
                  "| intake |  |  |\n| inventory |  |  |\n"
                  "| strategy |  |  |\n| tone-copy |  |  |\n")
    for stage in ("intake", "inventory", "strategy", "tone-copy"):
        stages = re.sub(
            rf"(?m)^(\|\s*{stage}\s*\|)\s*\|\s*\|",
            rf"\1  | brief-applied brief:{h8} {today}; awaiting human verdict |",
            stages, count=1)
    if marker not in stages:
        stages = stages.rstrip() + f"\n\n{marker}\n"
    files["STAGES.md"] = stages
    if f.get("options"):
        files["OPTIONS.md"] = f"""# Options gate — {name}
{marker}

status: awaiting-consultation
Brief options/design field (observed): {f['options']}
Consultation (colors/schemas/typography/imagery) not yet shown; no
pick recorded, no winner committed. Present numbered options inline
and record the human pick before design/code (AGENTS selection rule).
"""
    return files, missing


def _normalise(text, project_name):
    text = re.sub(r"\d{4}-\d{2}-\d{2}", "{{DATE}}", text)
    text = text.replace(project_name, "{{PROJECT}}")
    text = re.sub(r"(?m)^Install command.*$", "", text)
    text = re.sub(r"(?m)^.*\*\*human pick\*\*:.*$", "", text)
    return re.sub(r"\s+", " ", text).strip()


def is_skeleton(path, project):
    """Pristine template / project_init STATUS / placeholder-only file."""
    text = path.read_text(encoding="utf-8", errors="ignore")
    if not text.strip():
        return True
    if path.name == "STATUS.md" and re.search(
            r"Stage: intake\. Placeholders in PLACEHOLDERS\.md", text):
        return True
    tmpl = ROOT / "templates" / path.name
    if tmpl.exists():
        a = _normalise(text, project.name)
        b = _normalise(tmpl.read_text(encoding="utf-8"), project.name)
        if difflib.SequenceMatcher(None, a, b).ratio() > 0.92:
            return True
    body = [ln for ln in text.splitlines()
            if ln.strip() and not ln.lstrip().startswith(("#", "|", "<!--"))
            and "[PLACEHOLDER" not in ln and "{{" not in ln]
    return not body


def protected(project, files, h8):
    out = []
    for name, content in files.items():
        p = project / name
        if not p.exists() or not p.read_text(
                encoding="utf-8", errors="ignore").strip():
            continue
        old = p.read_text(encoding="utf-8", errors="ignore")
        if old == content or f"brief_apply: brief:{h8}" in old:
            continue
        if is_skeleton(p, project):
            continue
        out.append(name)
    return out


def backup(project, names, today):
    """Move protected files aside; brief_reset.py if present. Never delete."""
    reset = Path(__file__).resolve().parent / "brief_reset.py"
    if reset.exists():
        r = subprocess.run(
            [sys.executable, str(reset), str(project), *names,
             "--reason", "brief_apply --force: superseded by new brief"],
            capture_output=True, text=True)
        print(r.stdout, end="")
        if r.returncode != 0:
            print(r.stderr, end="", file=sys.stderr)
            raise SystemExit(
                "brief_apply: brief_reset backup failed; nothing overwritten")
        return
    dest = project / "superseded" / f"{today}-brief-apply-force"
    n = 2
    while dest.exists() and any(dest.iterdir()):
        dest = project / "superseded" / f"{today}-brief-apply-force-{n}"
        n += 1
    dest.mkdir(parents=True, exist_ok=True)
    lines = [f"# Superseded — brief_apply --force {today}\n"]
    for name in names:
        src = project / name
        digest = hashlib.sha256(src.read_bytes()).hexdigest()[:16]
        shutil.move(str(src), str(dest / name))
        lines.append(f"- `{name}` -> `superseded/{dest.name}/{name}` "
                     f"(sha256:{digest})")
    (dest / "MANIFEST.md").write_text("\n".join(lines) + "\n",
                                      encoding="utf-8")
    print(f"brief_apply: backed up {len(names)} file(s) -> "
          f"superseded/{dest.name}/; nothing deleted")


def apply_brief(project, brief_path, force=False, today=None):
    today = today or date.today().isoformat()
    brief_text = Path(brief_path).read_text(encoding="utf-8")
    h8 = hashlib.sha256(brief_text.encode()).hexdigest()[:8]
    f, unknown = parse_brief(brief_text)
    project = Path(project)
    files, missing = stamp_files(project, f, unknown, brief_text, h8, today)
    if project.exists():
        bad = protected(project, files, h8)
        if bad and not force:
            print("brief_apply: refusing to overwrite non-empty, "
                  "non-template file(s): " + ", ".join(bad) +
                  "\nRe-run with --force to move them to superseded/ "
                  "first (never deleted), or pick a fresh project.",
                  file=sys.stderr)
            return 2
        if bad and force:
            backup(project, bad, today)
    project.mkdir(parents=True, exist_ok=True)
    for name, content in files.items():
        (project / name).write_text(content, encoding="utf-8")
        print(f"write {project}/{name}")
    print(f"brief_apply: brief:{h8} stamped {len(files)} file(s); "
          f"missing fields -> placeholders: "
          f"{', '.join(missing) or 'none'}; COPY draft awaiting-approval")
    return 0


def fixtures():
    checks = []
    def ok(cond, label):
        checks.append((bool(cond), label))
        print(("PASS " if cond else "FAIL ") + label)
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        brief = td / "brief.md"
        brief.write_text(
            "# Acme Widgets\nname: Acme Widgets\n"
            "offer: Widgets repaired in one visit\n"
            "## Audience\nSmall workshops\n"
            "## Pages\nHome, Pricing, Contact\n"
            "voice: plain, direct\n", encoding="utf-8")
        proj = td / "acme"
        ok(apply_brief(proj, brief) == 0, "apply fresh project")
        for n in ("BRIEF.md", "INTAKE.md", "INVENTORY.md", "STRATEGY.md",
                  "PLACEHOLDERS.md", "TONE.md", "COPY.md", "STATUS.md",
                  "STAGES.md"):
            ok((proj / n).exists(), f"stamped {n}")
        ok(not (proj / "OPTIONS.md").exists(),
           "OPTIONS.md skipped without options field")
        copy = (proj / "COPY.md").read_text()
        ok("awaiting-approval" in copy and "copy-approved:" not in copy,
           "COPY draft awaiting-approval, not approved")
        ok("[PLACEHOLDER: prices" in copy, "missing price is placeholder")
        ok("Small workshops" in (proj / "INVENTORY.md").read_text(),
           "heading field parsed")
        h8 = hashlib.sha256(brief.read_bytes()).hexdigest()[:8]
        ok(f"brief-hash: {h8}" in (proj / "STAGES.md").read_text(),
           "STAGES brief-hash stamped")
        ok(apply_brief(proj, brief) == 0, "same brief re-apply idempotent")
        # human edits COPY, new brief without --force must refuse
        (proj / "COPY.md").write_text("# Copy\n\nHuman words here.\n")
        brief2 = td / "brief2.md"
        brief2.write_text("name: Acme Two\noffer: Other offer\n"
                          "options: three directions\n", encoding="utf-8")
        ok(apply_brief(proj, brief2) == 2,
           "refuses overwrite of human COPY without --force")
        ok("Human words" in (proj / "COPY.md").read_text(),
           "refusal left file untouched")
        ok(apply_brief(proj, brief2, force=True) == 0,
           "--force applies after backup")
        moved = list((proj / "superseded").rglob("COPY.md"))
        ok(moved and "Human words" in moved[0].read_text(),
           "forced overwrite backed up to superseded/, not deleted")
        ok((proj / "OPTIONS.md").exists()
           and "awaiting-consultation" in (proj / "OPTIONS.md").read_text(),
           "OPTIONS.md stamped only with options field, no fake pick")
        # template skeleton is overwritable without --force
        proj2 = td / "skel"; proj2.mkdir()
        tmpl = ROOT / "templates" / "COPY.md"
        if tmpl.exists():
            (proj2 / "COPY.md").write_text(
                tmpl.read_text().replace("{{PROJECT}}", "skel"))
            ok(apply_brief(proj2, brief) == 0,
               "pristine template skeleton overwritable")
    bad = [l for c, l in checks if not c]
    print(f"brief_apply fixtures: {len(checks) - len(bad)}/{len(checks)} pass")
    return 1 if bad else 0


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("project", nargs="?", help="project directory")
    ap.add_argument("--brief", help="brief.md with tagged fields")
    ap.add_argument("--force", action="store_true",
                    help="back up protected files to superseded/ first")
    ap.add_argument("--fixtures", action="store_true",
                    help="run self-contained fixtures and exit")
    a = ap.parse_args(argv[1:])
    if a.fixtures:
        return fixtures()
    if not a.project or not a.brief:
        ap.error("PROJECT and --brief are required (or --fixtures)")
    if not Path(a.brief).is_file():
        print(f"brief_apply: brief not found: {a.brief}", file=sys.stderr)
        return 2
    return apply_brief(Path(a.project), Path(a.brief), a.force)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
