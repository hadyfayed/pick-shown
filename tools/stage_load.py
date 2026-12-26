#!/usr/bin/env python3
"""Stage-scoped LOAD LIST + reference summaries (tested 2026-12-20).

Honesty: this tool does not load anything into an agent by itself.
Default output is a load-list — the files to open for a stage.
--emit DIR writes one concatenated bundle file per stage that the
agent can read in ONE open (the actual loading aid); --cat prints
that bundle to stdout. Both warn with the token cost first: a
bundle is the whole stage in context, so emit/cat only the stage
you are about to work, never every stage "to be safe".

Stage peak ~7.7k tok at 37 skills (computed catalog metadata +
AGENTS + stage files; --check gates ≤8000), equal quality/rework
in controlled test vs path-scoped resident loading. Load only the
current stage; reference summaries first, drill to full ref on need.

Usage:
  stage_load.py --path marketing-site [--stage 3-copy] [--summary]
  stage_load.py --path P --stage S --emit DIR   # bundle file(s)
  stage_load.py --path P --stage S --cat        # bundle to stdout
  stage_load.py --path P --stage S --pack [FILE] # one stage-pack.md (default checks/stage-pack.md): exact commands + stage contract (stage-map.json _contracts, keyed by gate stage) + AGENTS excerpt (not full) + skills stripped of frontmatter/helper banner (outline-extracted when several/large; on-demand = index only) + template summaries/pointers (not full) + reference summaries
  stage_load.py --path P --pack-delta DIR [--stages a,b,c] # standard/full: 00-cache-prefix.md (shared AGENTS/selection/commands ONCE, cache-stable) + one <stage>.delta.md per stage (stage-specific only; selection rule + shared header not re-carried)
  stage_load.py --lite-pack [FILE] # lite depth (tools/depth_router.py): ONE pack for a small static job, minimal launch-essential artefacts, detector --edit
  stage_load.py --write-summaries | --check  (budgets + drift gate)
Budgets: stage peak <=8000 tok, cumulative unique <=26000, summaries
file <=2500 tok, stage pack <=4000 tok every marketing stage
(2-4k target; tiny stages run under). ~4 chars/token.
"""
import argparse, json, math, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
PEAK_BUDGET, CUM_BUDGET, SUM_BUDGET = 8000, 26000, 2500  # sum +50: present-gate reference (KIT-086); cum +1500: CHECKPOINT/LANGUAGE-BRIEF/LAUNCH-BRIEF gate templates (KIT-044); peak/pack unchanged, packs carry summaries only
PACK_BUDGET = 4000  # tok, every marketing stage pack (target 2-4k)
# Stage-map stage -> tools/gate.py --stage. Every stage-map stage
# (0-intake..8-launch, on-demand) maps to a real gate stage, so a
# pack never emits an unrunnable gate command. Fixtures cross-check
# these values against gate.py STAGES.
GATE_STAGE = {"0-intake": "intake", "1-inventory": "inventory",
              "2-strategy": "strategy", "3-copy": "copy",
              "4-identity": "identity", "5-design": "design",
              "6-code": "code", "7-assets": "assets",
              "8-launch": "launch", "on-demand": "on-demand"}

def tok(p): return round(Path(p).stat().st_size / 4)

def catalog_tokens():
    """Always-on metadata (name+description, ~4 chars/tok) — same
    formula as skill_catalog_check; computed, never hardcoded
    (was stale 1074 for 28 skills while catalog grew to 37)."""
    total = 0
    for md in sorted((ROOT / "skills").glob("*/SKILL.md")):
        text = md.read_text()
        if re.search(r"^disable-model-invocation:\s*true", text, re.M):
            continue  # explicit-only: not in always-on listing (skill-budget)
        m = re.search(r'^description:\s*"(.*)"', text, re.M)
        total += math.ceil((len(md.parent.name) +
                            len(m.group(1) if m else "")) / 4)
    return total

def summaries_text():
    out = ["# Reference summaries — drill-down pointers",
           "Read the section for your stage; open the full reference only",
           "when the summary is insufficient. Log drill-downs in LOADLOG.", ""]
    for p in sorted((ROOT / "references").glob("*.md")):
        # Survey/adoption/audit records are evidence, not stage
        # drill-downs; CONTEXT.md is the folder contract.
        if p.name in ("SUMMARIES.md", "CONTEXT.md", "workspace-audit.md", "ecc-adoption.md", "data-formats.md", "tweaks.md", "uxui-adoption.md", "impeccable-adoption.md", "designer-skills-adoption.md", "figcraft-snapshot-adoption.md", "artcraft-repos-adoption.md", "setproduct-adoption.md", "process-articles-adoption.md", "superpowers-adoption.md", "icm-architect-adoption.md","placeholder-services.md","p1-ops-adoption.md","prune-audit.md","proof-distribution.md","goal-loop-report.md","vc-commands.md","pc-commands.md","cold-path-proof.md","paired-ab.md","depth-router.md","entry-states.md","onboarding-lite.md","onboarding-measurement.md","skill-budget.md","artcraft-plugin-api-proposal.md","artcraft-plugins.md","providers-defaults.md","release-signing.md","ai-slop.md","brief-upscale.md","layout-components.md","continuous-improvement.md","completeness.md","component-cycle.md","entry-flows.md", "diagramming.md","i18n.md","audit-recipe.md"): continue
        if p.name in ("SUMMARIES.md", "CONTEXT.md", "workspace-audit.md", "ecc-adoption.md", "data-formats.md", "tweaks.md", "uxui-adoption.md", "designer-skills-adoption.md", "figcraft-snapshot-adoption.md", "artcraft-repos-adoption.md", "setproduct-adoption.md", "process-articles-adoption.md", "superpowers-adoption.md", "icm-architect-adoption.md","placeholder-services.md","p1-ops-adoption.md","prune-audit.md","proof-distribution.md","goal-loop-report.md","vc-commands.md","pc-commands.md","cold-path-proof.md","paired-ab.md","depth-router.md","entry-states.md","onboarding-lite.md","onboarding-measurement.md","skill-budget.md","artcraft-plugin-api-proposal.md","artcraft-plugins.md","providers-defaults.md","release-signing.md","versioning.md","ai-slop.md","brief-upscale.md","layout-components.md","continuous-improvement.md","completeness.md","component-cycle.md","entry-flows.md", "diagramming.md","i18n.md","audit-recipe.md"): continue
        if p.name in ("SUMMARIES.md", "CONTEXT.md", "workspace-audit.md", "ecc-adoption.md", "data-formats.md", "tweaks.md", "uxui-adoption.md", "designer-skills-adoption.md", "figcraft-snapshot-adoption.md", "artcraft-repos-adoption.md", "setproduct-adoption.md", "process-articles-adoption.md", "superpowers-adoption.md", "icm-architect-adoption.md","placeholder-services.md","p1-ops-adoption.md","prune-audit.md","proof-distribution.md","goal-loop-report.md","vc-commands.md","pc-commands.md","cold-path-proof.md","paired-ab.md","depth-router.md","entry-states.md","onboarding-lite.md","onboarding-measurement.md","skill-budget.md","artcraft-plugin-api-proposal.md","artcraft-plugins.md","providers-defaults.md","release-signing.md","ai-slop.md","brief-upscale.md","layout-components.md","skill-census.md","continuous-improvement.md","completeness.md","component-cycle.md","entry-flows.md", "diagramming.md","i18n.md","audit-recipe.md"): continue
        if p.name in ("SUMMARIES.md", "CONTEXT.md", "workspace-audit.md", "ecc-adoption.md", "data-formats.md", "tweaks.md", "uxui-adoption.md", "designer-skills-adoption.md", "figcraft-snapshot-adoption.md", "artcraft-repos-adoption.md", "setproduct-adoption.md", "process-articles-adoption.md", "superpowers-adoption.md", "icm-architect-adoption.md","placeholder-services.md","p1-ops-adoption.md","prune-audit.md","proof-distribution.md","goal-loop-report.md","vc-commands.md","pc-commands.md","cold-path-proof.md","paired-ab.md","depth-router.md","entry-states.md","onboarding-lite.md","onboarding-measurement.md","skill-budget.md","artcraft-plugin-api-proposal.md","artcraft-plugins.md","providers-defaults.md","release-signing.md","ai-slop.md","brief-upscale.md","layout-components.md","continuous-improvement.md","completeness.md","component-cycle.md","ci.md","entry-flows.md", "diagramming.md","i18n.md","audit-recipe.md"): continue
        lines = p.read_text(errors="ignore").splitlines()
        heads = [l.lstrip("# ") for l in lines if l.startswith("#")]
        first = [l[:70] for l in lines if l.strip() and not l.startswith("#")][:2]
        out += [f"## {p.name} drill: references/{p.name}"]
        out += first
        out += ["Headings: " + "; ".join(heads[:4]), ""]
    return "\n".join(out)

def section_tokens():
    secs = {}
    for chunk in summaries_text().split("\n## ")[1:]:
        secs[chunk.split(" ")[0].removesuffix(".md")] = round(len(chunk) / 4)
    return secs

def load_sets(path):
    stage_map = json.loads((ROOT / "stage-map.json").read_text())
    if path not in stage_map or path.startswith("_"):
        known = ", ".join(k for k in stage_map if not k.startswith("_"))
        raise SystemExit(
            f"error: no stage map for path {path!r} (known: {known}). "
            "Only marketing-site has a stage map/pack today; for other "
            "paths census first (tools/skill_census.py <project> "
            "--need <routed-skills> --trigger <conditional> --write), "
            "then load AGENTS.md + the routed skill(s) for the current "
            "stage only (references/e2e.md), never the whole kit. "
            "No pack never means no census.")
    data = stage_map[path]
    secs = section_tokens(); stages = {}
    for stage, spec in data.items():
        if stage.startswith("_"): continue
        files = [f"skills/{s}/SKILL.md" for s in spec["skills"]] + \
                [f"templates/{t}.md" for t in spec["templates"]]
        if stage.startswith("0-"): files = ["AGENTS.md"] + files
        refs = spec["refs"]
        # e2e at intake loads full (path decision); others summary-first
        ref_tok = sum(tok(ROOT / f"references/{r}.md") if r == "e2e"
                      else secs.get(r, 0) for r in refs)
        stages[stage] = (files, refs, sum(tok(ROOT / f) for f in files) + ref_tok)
    return stages

def summary_section(ref):
    """One reference's summary chunk from summaries_text()."""
    for chunk in summaries_text().split("\n## ")[1:]:
        if chunk.split(" ")[0] == f"{ref}.md":
            return "## " + chunk.rstrip() + "\n"
    return f"## {ref}.md (no summary section — open references/{ref}.md)\n"

def bundle_text(path, stage):
    """Concatenated stage bundle: every load-list file's contents,
    refs as summary sections (e2e full). One open = whole stage."""
    files, refs, est = load_sets(path)[stage]
    parts = [f"# Stage bundle — {path} / {stage}",
             "Generated by tools/stage_load.py --emit/--cat. Contents:",
             *[f"- {f}" for f in files],
             *[f"- references/{r}.md" + (" (full)" if r == "e2e" else " (summary)")
               for r in refs], ""]
    for f in files:
        parts += [f"\n===== {f} =====\n", (ROOT / f).read_text(errors="ignore")]
    for r in refs:
        parts += [f"\n===== references/{r}.md"
                  + (" (full) =====\n" if r == "e2e" else " (summary) =====\n"),
                  (ROOT / f"references/{r}.md").read_text(errors="ignore")
                  if r == "e2e" else summary_section(r)]
    return "\n".join(parts) + f"\n\n<!-- stage bundle ~{est} tok -->\n"

def emit(path, stage, outdir):
    stages = load_sets(path)
    todo = [stage] if stage else [s for s in stages if s != "on-demand"]
    out = Path(outdir); out.mkdir(parents=True, exist_ok=True)
    for s in todo:
        text = bundle_text(path, s)
        dest = out / f"{path}-{s}.md"
        dest.write_text(text)
        print(f"wrote {dest} (~{round(len(text)/4)} tok — open this one "
              f"file to load stage {s}; do not also open its parts)")
    return 0

def gate_stage(stage):
    return GATE_STAGE.get(stage, stage.split("-", 1)[-1])


CONTRACT_FIELDS = ("inputs", "process", "outputs", "check")


def contracts():
    """stage-map.json _contracts, keyed by gate stage: each stage's
    Inputs/Process/Outputs/Check contract (ICM fold)."""
    data = json.loads((ROOT / "stage-map.json").read_text())
    return data.get("_contracts") or {}


def contract_block(stage):
    """'## Stage contract' pack block for a stage-map stage, or ''
    when its gate stage has no complete contract (check() floors
    that; a pack never invents contract text)."""
    c = contracts().get(gate_stage(stage)) or {}
    if not all(isinstance(c.get(f), str) and c[f].strip()
               for f in CONTRACT_FIELDS):
        return ""
    return "\n".join(
        [f"## Stage contract ({gate_stage(stage)})"]
        + [f"- {f.title()}: {c[f].strip()}" for f in CONTRACT_FIELDS])


def contract_errors():
    """Every marketing stage's gate stage must carry a complete
    contract (all four fields, non-empty strings)."""
    errs, have = [], contracts()
    for path, stages in json.loads(
            (ROOT / "stage-map.json").read_text()).items():
        if path.startswith("_"):
            continue
        for stage in stages:
            if stage.startswith("_"):
                continue
            g = gate_stage(stage)
            c = have.get(g)
            missing = [f for f in CONTRACT_FIELDS
                       if not isinstance((c or {}).get(f), str)
                       or not (c or {})[f].strip()]
            if missing:
                errs.append(
                    f"{path}/{stage} stage contract incomplete for "
                    f"gate stage {g!r}: missing/empty "
                    + ", ".join(missing)
                    + " (stage-map.json _contracts)")
    return errs


def strip_helper_banners(text):
    """Strip ONLY exact helper-banner blockquotes from a skill.

    A banner starts `> **Helpers:**` / `> **Helper:**` /
    `> **Role: cross-cutting helper**`; its `>` continuation lines
    go with it, stopping at the next `> **...**` lead (e.g.
    brand-identity's Presentation+consultation block is kept).
    Nothing else is stripped — in particular not the pack header,
    the bundle file list, or a `# Logo Design` skill heading (the
    old substring filter ate any short line containing both
    'logo-design' and 'skill')."""
    out, stripping = [], False
    for line in text.splitlines():
        if re.match(r"^> \*\*(Helpers?:|Role: cross-cutting "
                    r"helper\*\*)", line):
            stripping = True
            continue
        if stripping:
            if line.startswith("> **"):
                stripping = False
            elif line.startswith(">"):
                continue
            else:
                stripping = False
        out.append(line)
    return "\n".join(out)


def _frontmatter(text):
    """(description, body-without-YAML-frontmatter)."""
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        return "", text
    d = re.search(r'^description:\s*"(.*)"', m.group(1), re.M)
    return (d.group(1) if d else ""), text[m.end():]


def _cap(text, chars, note):
    text = text.strip()
    return text if len(text) <= chars else \
        text[:chars].rsplit("\n", 1)[0] + f"\n{note}"


def selection_section(text):
    """AGENTS Selection section (heading is '## Selection (hady,
    …)', not '## Selection rule' — the old literal search silently
    dropped the selection rule from every pack)."""
    m = re.search(r"(?m)^## Selection.*$", text)
    if not m:
        return ""
    return text[m.start():].split("\n## ", 1)[0].strip()


def agents_excerpt(stage, selection=True):
    """AGENTS.md excerpt for a stage: its Process item(s) + the
    Selection rule. Not the full file (full AGENTS is ~2.1k tok
    and resident in most harnesses anyway)."""
    text = (ROOT / "AGENTS.md").read_text(errors="ignore")
    items = {"intake": (0,), "inventory": (1,), "strategy": (2,),
             "copy": (3,), "identity": (4,), "mark": (4,),
             "axes": (4, 5), "design": (5, 6), "code": (7,),
             "assets": (6, 7), "launch": (8,), "on-demand": ()}
    proc = text.split("## Process", 1)[-1].split("\n## ", 1)[0]
    chunks = re.split(r"(?m)^(\d+)\. ", proc)
    picked = []
    for i in range(1, len(chunks) - 1, 2):
        if int(chunks[i]) in items.get(gate_stage(stage), ()):
            picked.append(f"{chunks[i]}. " + chunks[i + 1].strip())
    sel = selection_section(text) if selection else ""
    body = "\n\n".join(picked + ([sel.strip()] if sel else []))
    return _cap(body, 1900,
                "[excerpt truncated — full AGENTS.md on disk]")


def template_summary(rel, cap=700):
    """Template summary/pointer for a pack: heading, stamp pointer,
    field lines, table row labels, checklist lines. Full template
    stays on disk to stamp; the pack does not carry it whole."""
    text = (ROOT / rel).read_text(errors="ignore")
    lines = [l.rstrip() for l in text.splitlines()]
    head = next((l for l in lines if l.startswith("# ")), rel)
    keep, rows = [], []
    for l in lines:
        if re.match(r"^[A-Za-z][\w /-]{1,40}:\s", l) or \
                l.startswith("- [ ]"):
            keep.append(l)
        elif l.startswith("|") and "---" not in l:
            cells = [c.strip() for c in l.strip("|").split("|")]
            if cells and cells[0] and cells[0] != "#":
                rows.append(cells[0])
    if len(rows) > 8:
        rows = rows[:8] + [f"+{len(rows) - 8} more rows in full "
                           "template"]
    body = [head, f"Stamp from {rel} (summary only in pack)."]
    body += keep[:14]
    if rows:
        body.append("Rows/fields: " + "; ".join(rows))
    return _cap("\n".join(body), cap,
                f"[summary truncated — stamp {rel} in full]")


def skill_pack(rel, budget_chars):
    """One skill for a pack: frontmatter + helper banner stripped;
    full text when it fits its budget share, else an outline
    extract (intro + every heading with its first lines) with a
    pointer to the full skill — never a blind tail truncation."""
    desc, body = _frontmatter((ROOT / rel).read_text(errors="ignore"))
    body = strip_helper_banners(body).strip()
    head = f"===== {rel} =====" + (f"\n{desc}" if desc else "")
    if len(body) <= budget_chars:
        return head + "\n" + body
    for per_section in (3, 2, 1):
        parts, cur, taken = [], [], 0
        for line in body.splitlines():
            if line.startswith("## "):
                parts += cur; cur, taken = [line], 0
            elif line.strip() and taken < per_section:
                cur.append(line[:200]); taken += 1
        parts += cur
        outline = "\n".join(parts)
        if len(outline) <= budget_chars or per_section == 1:
            return (head + f"\n[outline extract — full skill at "
                    f"{rel}, open it before deep work]\n" + outline)
    return head  # unreachable; keeps linters quiet


def pack_commands(stage):
    g = gate_stage(stage)
    cmds = [f"python3 tools/skill_census.py <project> --stage {g} --write",
            f"python3 tools/gate.py <project> --stage {g}"]
    if g in ("intake", "inventory", "strategy"):
        cmds += ["python3 tools/stage_check.py <project>",
                 "python3 tools/routing_check.py <project>",
                 "python3 tools/findings_check.py --summary <project>"]
    else:
        cmds.append("python3 tools/detector.py <project> --summary")
    if g == "copy":
        cmds.append("python3 tools/copy_check.py <project>/COPY.md")
    if g == "code":
        cmds.append("python3 tools/frontend-lint.py <project> --strict")
    if g in ("axes", "identity", "mark", "design", "assets"):
        cmds.append("python3 tools/proof_sheet.py --dir "
                    "<project>/proofs --out <project>/proofs/sheet.png")
    return cmds


def census_decisions(census):
    """{skill: decision-row} from a census dict / decisions list /
    SKILL-CENSUS.json path, else {}."""
    if not census:
        return {}
    if isinstance(census, (str, Path)):
        try:
            census = json.loads(Path(census).read_text())
        except (OSError, ValueError):
            return {}
    rows = census.get("decisions", []) if isinstance(census, dict) \
        else census
    return {d["skill"]: d for d in rows
            if isinstance(d, dict) and "skill" in d}


def skill_pointer(rel, d):
    """Pointer instead of body for a census use-existing/waived
    skill (A7): the agent already has it; re-carrying the body is
    the duplicate pull. Hash binds the pointer to the census."""
    name = rel.split("/")[1] if rel.startswith("skills/") else rel
    src = d.get("existing_path") or rel
    h = str(d.get("existing_hash") or d.get("kit_hash") or "")[:8]
    return (f"===== {rel} =====\n[{d.get('decision')} (census) — "
            f"body not re-carried; use the copy already available "
            f"at {src} (hash {h}…); kit canonical {rel} is the "
            f"fallback only if that copy is absent. ROUTING used "
            f"evidence cites hash {h}.]")


def pack_text(path, stage, shared=True, census=None):
    """One-read stage pack, <=PACK_BUDGET tok: exact commands,
    stage contract, AGENTS excerpt, stripped skills (on-demand:
    index only — those load when routed, never resident),
    template summaries, reference summaries (e2e summary +
    pointer, not full). shared=False = delta form: the shared
    selection rule / load-only header / detector command live
    once in cache_prefix_text(), not re-carried per stage."""
    files, refs, _est = load_sets(path)[stage]
    skills = [f for f in files if f.startswith("skills/")]
    templates = [f for f in files if f.startswith("templates/")]
    cmds = pack_commands(stage)
    if shared:
        header = (f"# Stage pack — {path} / {stage}\nExact commands:\n"
                  + "\n".join(f"- `{c}`" for c in cmds)
                  + "\nLoad only this stage; drill to full files on "
                    "need and log it.\n")
    else:
        cmds = [c for c in cmds if "detector.py <project> --summary" not in c]
        header = (f"# Stage delta — {path} / {stage} "
                  "(cache-prefix already read; shared rules not "
                  "repeated here)\nExact commands:\n"
                  + "\n".join(f"- `{c}`" for c in cmds) + "\n")
    contract = contract_block(stage)
    excerpt = "## AGENTS.md excerpt\n" + agents_excerpt(
        stage, selection=shared)
    tmpl_cap = 1400 if not skills else 700
    tmpl = [template_summary(t, tmpl_cap) for t in templates]
    ref_parts = [summary_section(r).rstrip() +
                 (f"\nFull path-decision reference: references/{r}.md"
                  if r == "e2e" else "") for r in refs]
    fixed = len(header) + len(contract) + len(excerpt) \
        + sum(len(t) for t in tmpl) \
        + sum(len(r) for r in ref_parts) + 400
    if not shared:
        # Delta must not refill the freed shared space with more
        # skill outline (that made deltas LARGER than packs):
        # price the skill share as if the selection rule were
        # still carried, so dedupe is a real cumulative saving.
        fixed += 750
    if stage == "on-demand":
        index = ["## On-demand skills (index only — open the one "
                 "routed to, in full)"]
        for rel in skills:
            desc, _ = _frontmatter(
                (ROOT / rel).read_text(errors="ignore"))
            index.append(f"- {rel} — {desc}")
        skill_parts = ["\n".join(index)]
    elif skills:
        decisions = census_decisions(census)
        carried = [rel for rel in skills
                   if decisions.get(rel.split("/")[1], {})
                   .get("decision") not in ("use-existing", "waived")]
        share = max(1200, (PACK_BUDGET * 4 - fixed)
                    // max(1, len(carried)))
        skill_parts = []
        for rel in skills:
            d = decisions.get(rel.split("/")[1], {})
            if d.get("decision") in ("use-existing", "waived"):
                skill_parts.append(skill_pointer(rel, d))
            else:
                skill_parts.append(skill_pack(rel, share))
    else:
        skill_parts = []
    parts = [header, contract, excerpt, *skill_parts,
             *(["## Templates (summaries — stamp in full)"] + tmpl
               if tmpl else []),
             *(["## References (summaries)"] + ref_parts
               if ref_parts else [])]
    return "\n\n".join(p.strip() for p in parts if p.strip()) + "\n"

def cache_prefix_text():
    """Shared pack content, read ONCE per job (cache-stable prefix):
    selection rule verbatim from AGENTS.md + shared commands/rules
    every stage pack used to re-carry. Delta packs omit all of it."""
    text = (ROOT / "AGENTS.md").read_text(errors="ignore")
    sel = selection_section(text)
    return ("# Cache prefix — shared kit rules (read once per job)\n"
            "Load only the current stage's delta after this file; "
            "drill to full files on need and log it. Decisions in "
            "files. Search canonical skills/+references/, never "
            "mirrors.\nShared commands:\n"
            "- `python3 tools/detector.py <project> --summary` "
            "(one batched call; --changed per stage, --edit on "
            "edited files)\n"
            "- `python3 tools/gate.py <project> --stage <stage>` "
            "at human checkpoints (WAITING-HUMAN != pass)\n"
            "Truthfulness: placeholders marked in the artefact; "
            "never invent metrics/clients/results/pricing/dates; "
            "not in inventory = substituted+labelled, or out. "
            "EN/AR unless brief says otherwise; Arabic authored, "
            "never generated image text; RTL mirrors, code/URLs "
            "LTR islands. Banned defaults: ledger skeleton, "
            "numbered sections, rationed amber, specimen/terminal "
            "archetypes, slogan copy, purple-blue fintech, default "
            "face, generated logo/text/Arabic, literal predators.\n\n"
            + sel.strip() + "\n")


LITE_BUDGET = 2200  # tok, one pack for the whole lite job


def lite_pack_text(census=None):
    """ONE pack for a lite job (depth_router.py): copy+identity+
    design+code+launch essentials distilled, minimal artefacts,
    detector --edit. Replaces five stage packs on a small static
    brief — the paired A/B showed those lose cumulative context
    there. Floors do not shrink: selection, truthfulness and
    launch essentials below are the full rules, stated once."""
    decisions = census_decisions(census)
    pointers = [skill_pointer(f"skills/{name}/SKILL.md", d)
                for name, d in sorted(decisions.items())
                if d.get("decision") in ("use-existing", "waived")]
    census_block = ("\n## Skill census (before pulling anything)\n"
                    "`python3 tools/skill_census.py <project> "
                    "--stage copy --write` — use-existing skills are "
                    "pointers below, bodies not re-carried; pull "
                    "delta only.\n"
                    + ("\n".join(pointers) + "\n" if pointers
                       else ""))
    return census_block + """# Lite pack — small static job (one pack, read once)
Route: tools/depth_router.py. Escalate to standard/full if scope
grows, payments/auth/regulated data appear, a new logo/identity
system or options are requested, the form needs a real backend,
or the same gate fails twice. User's eye decides any design pick:
show numbered variants inline, recommendation labelled only.
Truthfulness: never invent stats/prices/ratings/testimonials/
clients/dates; unknowns are labelled placeholders IN the page.

## Artefacts (minimal launch-essential set, nothing else)
index.html · ar/index.html (if AR) · 404.html + ar/404.html ·
assets/tokens.css · favicon.svg · sitemap.xml · robots.txt
No registers, no per-stage docs at lite depth.

## Copy (text-first, before layout)
One audience, one offer, one CTA. Plain specific words, no slogan
copy, no lorem. EN authored; AR authored (never generated image
text), dir=rtl lang=ar, RTL mirrors layout, code/URLs LTR islands.
Services/sections come from the brief only; missing facts =
labelled placeholder, re-asked at handoff.

## Identity + design (simple, not a system)
Wordmark text + one palette (<=3 colours + neutrals) + one type
pair (EN+AR, licence-clean); contrast >=4.5:1 body text. Tokens
in assets/tokens.css (:root custom properties), used by both
pages. Banned: purple-blue fintech, ledger skeleton, numbered
sections, rationed amber, specimen/terminal archetypes, default
face. Semantic HTML, one h1, labelled form fields with
autocomplete (name/tel/email), visible focus, alt text, tap
targets >=44px, works at 360px without horizontal scroll.

## Launch essentials (every item, both languages)
- og:title + og:image on EN and AR pages
- og:locale parity: EN page en_* + og:locale:alternate ar_*;
  AR page ar_* + alternate en_*
- hreflang en + ar + x-default on BOTH pages (404 too)
- form with data-endpoint hook (empty = labelled placeholder,
  never a fake submit success)
- sitemap.xml (EN+AR URLs), robots.txt, favicon linked
  (rel=icon), assets/tokens.css linked
- language switch link EN<->AR on every page; AR pages carry
  lang="ar" dir="rtl" (quoted); every EN page has an AR
  counterpart incl. 404; inner pages get breadcrumb (last item
  aria-current="page") + footer nav

## Checks (deterministic, 0 LLM tok)
- `python3 tools/detector.py --edit <edited files>` while editing
- `python3 tools/launch_check.py <site>` must print READY
- `python3 tools/copy_check.py <site>` 0 floors
Fix gate failures, re-run; do not hand-wave a FAIL. Report
cumulative/peak/output ~tok honestly (cost_ledger.py
paired-actual); never quote the simulated paired ratio as saving.
"""


def emit_delta(path, stages, outdir, census=None):
    """Write cache-prefix once + one delta per stage. Returns
    {filename: text} so callers/fixtures can measure without IO."""
    out = Path(outdir); out.mkdir(parents=True, exist_ok=True)
    texts = {"00-cache-prefix.md": cache_prefix_text()}
    for s in stages:
        texts[f"{s}.delta.md"] = pack_text(path, s, shared=False, census=census)
    for name, text in texts.items():
        (out / name).write_text(text)
        print(f"wrote {out / name} (~{round(len(text)/4)} tok)")
    total = round(sum(len(t) for t in texts.values()) / 4)
    print(f"delta set cumulative ~{total} tok "
          f"(prefix once + {len(stages)} deltas)")
    return texts


def fixtures():
    import tempfile
    cases = []
    stages = load_sets("marketing-site")
    stage = "3-copy" if "3-copy" in stages else next(iter(stages))
    text = bundle_text("marketing-site", stage)
    files, refs, est = stages[stage]
    cases.append(("bundle contains every load-list file",
                  all(f"===== {f} =====" in text for f in files)))
    cases.append(("bundle refs are summaries (e2e full)",
                  all(f"references/{r}.md (summary)" in text or r == "e2e"
                      for r in refs)))
    with tempfile.TemporaryDirectory() as td:
        rc = emit("marketing-site", stage, td)
        dest = Path(td) / f"marketing-site-{stage}.md"
        cases.append(("emit writes one bundle file, contents match",
                      rc == 0 and dest.read_text() == text))
    cases.append(("no budget errors (SUMMARIES drift is integration regen)",
                  not [e for e in check() if "budget" in e or "peak" in e
                       or "cumulative" in e]))
    packs = {st: pack_text("marketing-site", st) for st in stages}
    measured = {st: round(len(t) / 4) for st, t in packs.items()}
    print("pack tokens: " + ", ".join(
        f"{st} ~{measured[st]}" for st in stages))
    cases.append((f"every marketing pack <= {PACK_BUDGET} tok",
                  all(v <= PACK_BUDGET for v in measured.values())))
    cases.append(("every marketing pack carries its stage contract",
                  all("## Stage contract" in packs[st] and all(
                      f"- {f.title()}: " in packs[st]
                      for f in CONTRACT_FIELDS) for st in stages)
                  and not contract_errors()))
    import importlib.util
    gspec = importlib.util.spec_from_file_location(
        "gate", ROOT / "tools/gate.py")
    gate = importlib.util.module_from_spec(gspec)
    gspec.loader.exec_module(gate)
    cases.append(("every stage-map pack emits a valid gate command",
                  set(GATE_STAGE) == set(stages) and all(
                      gate_stage(st) in gate.STAGES and
                      f"tools/gate.py <project> --stage "
                      f"{gate_stage(st)}" in packs[st]
                      for st in stages)))
    ident = packs.get("4-identity", "")
    cases.append(("pack header + logo-design heading survive strip; "
                  "helper banner gone, presentation block kept",
                  ident.startswith("# Stage pack")
                  and "===== skills/logo-design/SKILL.md =====" in ident
                  and "# Logo Design" in ident
                  and "**Helpers:**" not in ident
                  and "Presentation+consultation" in ident))
    synthetic = strip_helper_banners(
        "# Logo Design skill\n- skills/logo-design/SKILL.md\n"
        "> **Helpers:** load `logo-design` alongside\n"
        "> numbered options, user picks\n"
        "> **Presentation+consultation (Floor):** consult first\n"
        "> **Note:** keep me\nbody")
    cases.append(("strip only exact helper banner lines",
                  "# Logo Design skill" in synthetic
                  and "skills/logo-design/SKILL.md" in synthetic
                  and "Helpers:" not in synthetic
                  and "numbered options, user picks" not in synthetic
                  and "Presentation+consultation" in synthetic
                  and "keep me" in synthetic))
    intake = packs.get("0-intake", "")
    cases.append(("pack: AGENTS excerpt + template summaries, not full",
                  "## AGENTS.md excerpt" in intake
                  and "## Banned defaults" not in intake
                  and "more rows in full template" in intake
                  and "Stamp from templates/INTAKE.md" in intake))
    cases.append(("on-demand pack is an index, not resident skills",
                  "index only" in packs.get("on-demand", "")))
    five = ["3-copy", "4-identity", "5-design", "6-code", "8-launch"]
    prefix = cache_prefix_text()
    deltas = {s: pack_text("marketing-site", s, shared=False)
              for s in five}
    old_cum = sum(len(packs[s]) for s in five)
    delta_cum = len(prefix) + sum(len(t) for t in deltas.values())
    print(f"delta dedupe: prefix ~{round(len(prefix)/4)} tok, "
          f"5 deltas+prefix ~{round(delta_cum/4)} vs 5 packs "
          f"~{round(old_cum/4)} tok")
    cases.append(("delta set cumulative < five full packs",
                  delta_cum < old_cum))
    cases.append(("AGENTS selection rule once: prefix, no delta "
                  "(skill-internal mentions stay)",
                  "## Selection (hady, 2026-12-20)\n" in prefix
                  and all("## Selection (hady, 2026-12-20)\n"
                          not in t for t in deltas.values())))
    cases.append(("deltas keep contract + gate command",
                  all("## Stage contract" in t
                      and "tools/gate.py" in t
                      for t in deltas.values())))
    lite = lite_pack_text()
    print(f"lite pack ~{round(len(lite)/4)} tok (budget {LITE_BUDGET})")
    cases.append((f"lite pack <= {LITE_BUDGET} tok, one pack",
                  round(len(lite)/4) <= LITE_BUDGET))
    cases.append(("lite pack carries every launch essential",
                  all(k in lite for k in (
                      "og:locale", "x-default", "data-endpoint",
                      "sitemap.xml", "robots.txt", "rel=icon",
                      "tokens.css", "autocomplete", "--edit",
                      "launch_check.py", "READY"))))
    cases.append(("lite pack cheaper than the five-pack route",
                  len(lite) < old_cum // 2))
    census = {"decisions": [{
        "skill": "copywriting-voice", "decision": "use-existing",
        "existing_hash": "abcdef0123456789",
        "existing_path": "/home/agent/.claude/skills/"
                         "copywriting-voice/SKILL.md"}]}
    pointed = pack_text("marketing-site", "3-copy", census=census)
    cases.append(("census use-existing = pointer, body not "
                  "re-carried (A7)",
                  "use-existing (census)" in pointed
                  and "abcdef01" in pointed
                  and len(pointed) < len(packs["3-copy"])))
    cases.append(("lite pack carries census pointers (A7/A10)",
                  "use-existing (census)" in lite_pack_text(census)
                  and "skill_census.py" in lite_pack_text()))
    ok = True
    for name, passed in cases:
        print(f"{'ok  ' if passed else 'FAIL'} {name}"); ok = ok and passed
    print(f"stage_load fixtures: {sum(p for _, p in cases)}/{len(cases)} passed")
    return 0 if ok else 1


def check():
    errs = contract_errors()
    summ = ROOT / "references/SUMMARIES.md"
    if not summ.exists() or summ.read_text() != summaries_text():
        errs.append("references/SUMMARIES.md drift (run stage_load.py --write-summaries)")
    if round(len(summaries_text()) / 4) > SUM_BUDGET:
        errs.append(f"summaries over budget {SUM_BUDGET} tok")
    for path in json.loads((ROOT / "stage-map.json").read_text()):
        if path.startswith("_"): continue
        stages = load_sets(path); cum = set(); cum_tok = 0
        for stage, (files, refs, t) in stages.items():
            if stage == "on-demand": continue
            peak = tok(ROOT / "AGENTS.md") + catalog_tokens() + (t - tok(ROOT / "AGENTS.md") if stage.startswith("0-") else t)
            if peak > PEAK_BUDGET:
                errs.append(f"{path}/{stage} peak ~{peak} > {PEAK_BUDGET}")
            for f in files:
                if f not in cum: cum.add(f); cum_tok += tok(ROOT / f)
            cum_tok += 0  # summary sections counted below once
        for stage in stages:
            pack_tok = round(len(pack_text(path, stage)) / 4)
            if pack_tok > PACK_BUDGET:
                errs.append(f"{path}/{stage} pack ~{pack_tok} > "
                            f"{PACK_BUDGET} tok budget")
        secs = section_tokens()
        used_refs = {r for s, (_, refs, _) in stages.items() if s != "on-demand" for r in refs}
        cum_tok += sum(tok(ROOT / "references/e2e.md") if r == "e2e" else secs.get(r, 0) for r in used_refs)
        if cum_tok > CUM_BUDGET:
            errs.append(f"{path} cumulative ~{cum_tok} > {CUM_BUDGET}")
    return errs

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--path", default="marketing-site")
    ap.add_argument("--stage"); ap.add_argument("--summary", action="store_true")
    ap.add_argument("--emit", metavar="DIR",
                    help="write concatenated stage bundle file(s) to DIR")
    ap.add_argument("--cat", action="store_true",
                    help="print the stage bundle to stdout (needs --stage)")
    ap.add_argument("--write-summaries", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--pack", nargs="?", const="checks/stage-pack.md", metavar="FILE",
                    help="write one stage-pack file (needs --stage)")
    ap.add_argument("--pack-delta", metavar="DIR",
                    help="write 00-cache-prefix.md once + <stage>.delta.md per stage")
    ap.add_argument("--stages", metavar="A,B,C",
                    help="stages for --pack-delta (default: all but on-demand)")
    ap.add_argument("--lite-pack", nargs="?", const="checks/lite-pack.md",
                    metavar="FILE", help="write the one lite-depth pack")
    ap.add_argument("--cache-prefix", nargs="?", const="checks/00-cache-prefix.md",
                    metavar="FILE", help="write only the shared cache-prefix")
    ap.add_argument("--census", metavar="FILE",
                    help="SKILL-CENSUS.json: use-existing/waived "
                         "skills become pointers, bodies not "
                         "re-carried")
    ap.add_argument("--fixtures", action="store_true"); a = ap.parse_args()
    if a.write_summaries:
        (ROOT / "references/SUMMARIES.md").write_text(summaries_text())
        print("wrote references/SUMMARIES.md"); return 0
    if a.check:
        errs = check()
        print("\n".join(errs) if errs else "stage-load budgets ok")
        return 1 if errs else 0
    if a.fixtures:
        return fixtures()
    if a.lite_pack:
        dest = Path(a.lite_pack); dest.parent.mkdir(parents=True, exist_ok=True)
        text = lite_pack_text(census=a.census); dest.write_text(text)
        print(f"wrote {dest} (~{round(len(text)/4)} tok — ONE pack "
              "for the whole lite job; read once)")
        return 0
    if a.cache_prefix:
        dest = Path(a.cache_prefix); dest.parent.mkdir(parents=True, exist_ok=True)
        text = cache_prefix_text(); dest.write_text(text)
        print(f"wrote {dest} (~{round(len(text)/4)} tok — shared "
              "prefix, read once per job)")
        return 0
    stages = load_sets(a.path)
    if a.pack_delta:
        todo = (a.stages.split(",") if a.stages
                else [s for s in stages if s != "on-demand"])
        bad = [s for s in todo if s not in stages]
        if bad:
            print(f"unknown stage(s) {bad}: " + ", ".join(stages),
                  file=sys.stderr); return 2
        emit_delta(a.path, todo, a.pack_delta, census=a.census); return 0
    if a.stage and a.stage not in stages:
        print(f"unknown stage {a.stage!r} for {a.path}: "
              + ", ".join(stages), file=sys.stderr); return 2
    if a.pack:
        if not a.stage:
            print("--pack needs --stage", file=sys.stderr); return 2
        dest = Path(a.pack); dest.parent.mkdir(parents=True, exist_ok=True)
        text = pack_text(a.path, a.stage, census=a.census); dest.write_text(text)
        print(f"wrote {dest} (~{round(len(text)/4)} tok — one Read for stage {a.stage})")
        return 0
    if a.emit:
        if not a.stage:
            print("warning: emitting every stage bundle — open only the "
                  "current stage's file, the rest is token waste on disk "
                  "only if unread", file=sys.stderr)
        return emit(a.path, a.stage, a.emit)
    if a.cat:
        if not a.stage:
            print("--cat needs --stage: printing every stage would dump "
                  "the whole kit into context", file=sys.stderr); return 2
        text = bundle_text(a.path, a.stage)
        print(f"warning: --cat bundle ~{round(len(text)/4)} tok into "
              "context (whole stage, one read)", file=sys.stderr)
        print(text); return 0
    for stage, (files, refs, t) in stages.items():
        if a.stage and stage != a.stage: continue
        print(f"{stage}: ~{t} tok (load-list — open these, or --emit DIR "
              "for one bundle file)" + ("" if a.summary else
              "\n  " + "\n  ".join(files + [f"references/{r}.md (full, path decision)" if r == "e2e"
              else f"references/SUMMARIES.md#{r}" for r in refs])))
    return 0

if __name__ == "__main__":
    sys.exit(main())
