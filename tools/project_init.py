#!/usr/bin/env python3
"""Stamp a fresh project workspace from templates/ + emit install command.

Human-in-the-loop: --path is the human's intake pick; this tool never
chooses a stack. It maps the chosen path to the exact install shape
(profile + extras + apps) so a fresh user need not guess flags.
Usage: python3 tools/project_init.py NAME --path marketing-site [--recreate] [--dry-run]
--recreate stamps templates/RECREATE.md (loop artefact, recreate_check gate);
without it RECREATE.md is skipped and recreate-loop routes not-applicable.
Paths are examples only (thousands of stacks): any --path label
accepted; stack-router discovery decides profile/extras with human.

--form {product,pipeline,record-library,knowledge-bundle,context-map,
system-map}: product (default) is the idea->product stamp above.
The other forms are workspace-architecture recipes
(references/workspace-architecture.md) for repeatable work that is
not a product: entry AGENTS.md catalog + a CONTEXT.md contract
(Inputs/Process/Outputs/Check) in each working folder + a
_templates/ shelf template + STATUS.md. The human picks the form
at intake; a non-product form is never defaulted or inferred.
Usage: python3 tools/project_init.py NAME --form pipeline [--path LABEL]
Then audit cold: python3 tools/workspace_walk.py projects/NAME
"""
import argparse, contextlib, datetime, importlib.util, io, sys, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
PATHS={
 "marketing-site":("./install.sh --profile=marketing-site","static/SSR site; scaffold tools/scaffold.py; VC/PC alpha apps optional=agent-decided (not default profile, kit provides pinned fetch/skills/ops/plugins/fallbacks): agent adds --artcraft=vectorcraft,photocraft when tools/artcraft_decide.py job criteria met, no human pick"),
 "mobile-app":("./install.sh --profile=motion --extras=iconflow","screens+motion+store assets; GAP: no mobile build/signing/store scaffold yet; VC/PC optional=agent-decided via tools/artcraft_decide.py"),
 "saas-rust":("./install.sh --profile=design --stack=rust","frontend design/tokens; GAP: no Rust stack skill fetched yet — backend/auth/data improvised per intake, labelled; --stack records the human pick"),
 "saas-typescript":("./install.sh --profile=design --stack=typescript","frontend design/tokens + fetched shadcn/Tailwind; GAP: no TS backend/auth skill yet"),
 "desktop-tool":("./install.sh --profile=design","UX; GAP: packaging/signing scaffold absent; VC/PC optional=agent-decided via tools/artcraft_decide.py"),
 "api-product":("./install.sh --profile=core","API/docs route; backend stack fetches only"),
}

# --- Non-product workspace forms -------------------------------------
# Folder spec: (rel, job, inputs[(path, note)], process[], outputs[],
# check, seeds{rel-in-folder: body}). Input paths must resolve at
# stamp time (workspace_walk floors unresolved contract inputs), so
# seed files below are the first run's labelled placeholders.
def _folder(rel, job, inputs, process, outputs, check, seeds=None):
 return {"rel": rel, "job": job, "inputs": inputs,
         "process": process, "outputs": outputs, "check": check,
         "seeds": seeds or {}}

FORMS={
 "pipeline": {
  "desc": "same steps every run, one deliverable per run (sequence)",
  "template": ("run.md",
   "# Run — <date / run id>\n\nInputs used: <paths>\n"
   "Output: <path>\nCheck verdict: <pass | fail: why>\n"
   "Human pick / note: <what the human decided this run>\n"),
  "folders": [
   _folder("01_intake", "capture one run's raw input, unchanged",
    [("../STATUS.md", "run state + owner"),
     ("../_templates/run.md", "run record shape (reference)")],
    ["Copy this run's raw input into intake.md verbatim; note its source + date.",
     "Label anything missing [PLACEHOLDER]; never invent run facts."],
    ["01_intake/intake.md — raw input for this run, source noted"],
    "Human confirms intake.md is this run's real input before work starts; missing facts stay labelled placeholders.",
    {"intake.md": "# Intake\n\n[PLACEHOLDER — paste this run's raw input here, source + date noted.]\n"}),
   _folder("02_work", "do the run's work from intake only",
    [("../01_intake/intake.md", "this run's input (working)"),
     ("../_templates/run.md", "run record shape (reference)")],
    ["Work only from 01_intake/intake.md + the factory reference named in AGENTS.md.",
     "Write the deliverable to work.md; keep reasoning/decisions in the run record."],
    ["02_work/work.md — this run's deliverable"],
    "Self-check against intake.md: every input item answered or labelled placeholder; then 03_check judges.",
    {"work.md": "# Work\n\n[PLACEHOLDER — this run's deliverable goes here.]\n"}),
   _folder("03_check", "verify the deliverable before it ships",
    [("../02_work/work.md", "deliverable under check (working)"),
     ("../01_intake/intake.md", "what was asked (working)")],
    ["Compare work.md against intake.md item by item.",
     "Write check.md: first line `pass` or `fail: <why>`; fail stops the run."],
    ["03_check/check.md — verdict, first line pass/fail"],
    "Human opens check.md + work.md and accepts or sends back; a fail verdict blocks delivery until fixed and re-checked."),
  ]},
 "record-library": {
  "desc": "unit is an accumulating record on a shelf (shelf + index)",
  "template": ("record.md",
   "# <Record title>\n\nDate: <YYYY-MM-DD>\nOwner: <human>\n"
   "Status: <open | closed>\n\n## Facts\n\n- <observed fact + source>\n\n"
   "## Next\n\n- <next action or none>\n"),
  "folders": [
   _folder("records", "shelf of same-shaped records + their index",
    [("../_templates/record.md", "record shape (reference)"),
     ("INDEX.md", "shelf index (working)"),
     ("../STATUS.md", "library state + owner")],
    ["New record = copy _templates/record.md to records/<slug>.md; fill facts with sources.",
     "Add one INDEX.md row per record (slug, title, status, date); index is rebuilt/checked, never the only copy of a fact."],
    ["records/<slug>.md — one record per file",
     "records/INDEX.md — one row per record"],
    "Human spot-checks new records against their sources; every record file has an index row and every row resolves to a file.",
    {"INDEX.md": "# Records index\n\n| Slug | Title | Status | Date |\n|---|---|---|---|\n| example-record | [PLACEHOLDER example] | open | [PLACEHOLDER] |\n",
     "example-record.md": "# [PLACEHOLDER example record]\n\nDate: [PLACEHOLDER]\nOwner: [PLACEHOLDER human]\nStatus: open\n\n## Facts\n\n- [PLACEHOLDER — replace with a real record copied from _templates/record.md, or delete this example + its index row.]\n"}),
  ]},
 "knowledge-bundle": {
  "desc": "product is the knowledge; claims checked against sources",
  "template": ("note.md",
   "# <Claim in one sentence>\n\nSource: <sources/ file + locator>\n"
   "Quote: \"<verbatim quote supporting the claim>\"\n"
   "Confidence: <observed | inferred from what>\n"),
  "extra_agents": [
   "## Keep-out list (human confirms/edits at intake)",
   "- Secrets, credentials, .env values — never enter this bundle.",
   "- Personal data the synthesis does not need.",
   "- Full copyrighted text; short quoted excerpts with source only.",
   "- Unverified claims stated as fact (label inferred/substituted).",
   "- Anything the human names here before the first run: [PLACEHOLDER]",
  ],
  "folders": [
   _folder("sources", "raw sources, kept verbatim and citable",
    [("SOURCES.md", "source register (working)"),
     ("../STATUS.md", "bundle state + owner")],
    ["Add each source file here unchanged; register it in SOURCES.md (title, origin, date).",
     "Apply the AGENTS.md keep-out list before anything lands here."],
    ["sources/<source files> + sources/SOURCES.md register"],
    "Human confirms each source is allowed in (keep-out list) and registered before notes cite it.",
    {"SOURCES.md": "# Sources register\n\n| File | Title | Origin | Date |\n|---|---|---|---|\n| [PLACEHOLDER] | [PLACEHOLDER] | [PLACEHOLDER] | [PLACEHOLDER] |\n"}),
   _folder("notes", "one checked claim per note, quoted from a source",
    [("../sources/SOURCES.md", "registered sources (working)"),
     ("../_templates/note.md", "note shape (reference)")],
    ["Copy _templates/note.md per claim; quote verbatim, name file + locator.",
     "Mark inferred claims as inferred; a claim with no quote does not land."],
    ["notes/<claim-slug>.md — one claim, one quote, one source"],
    "Checker/human opens the cited source and verifies the quote supports the claim; unsupported notes are deleted or downgraded.",
    {"example-note.md": "# [PLACEHOLDER claim]\n\nSource: [PLACEHOLDER sources/ file + locator]\nQuote: \"[PLACEHOLDER verbatim quote]\"\nConfidence: inferred\n"}),
   _folder("synthesis", "the bundle's answer, built only from notes",
    [("../notes/example-note.md", "checked notes (working; then notes/<claim>.md)"),
     ("../sources/SOURCES.md", "source register (reference)")],
    ["Write SYNTHESIS.md from notes/ only; every load-bearing claim links its note.",
     "Name gaps as gaps; do not backfill from memory or unregistered sources."],
    ["synthesis/SYNTHESIS.md — answer with note-backed claims"],
    "Human reads SYNTHESIS.md against notes/: any claim without a note is cut or labelled substituted.",
    {"SYNTHESIS.md": "# Synthesis\n\n[PLACEHOLDER — answer built from notes/ only, each claim linked to its note.]\n"}),
  ]},
 "context-map": {
  "desc": "organisation map: teams/processes/data, consumes/produces",
  "template": ("entry.md",
   "# <Team | Process | Data store name>\n\nOwner: <human/team>\n"
   "Consumes: <links to teams/processes/data entries>\n"
   "Produces: <links to teams/processes/data entries>\n"
   "Notes: <observed facts + source>\n"),
  "folders": [
   _folder("teams", "who exists and what they own",
    [("../_templates/entry.md", "entry shape (reference)"),
     ("index.md", "team index (working)")],
    ["One entry per team copied from _templates/entry.md; link what it consumes/produces.",
     "Keep index.md one row per team entry."],
    ["teams/<team>.md + teams/index.md"],
    "Human who knows the org confirms owners; a team with no owner is a labelled placeholder, not a guess.",
    {"index.md": "# Teams index\n\n| Team | Owner | Entry |\n|---|---|---|\n| [PLACEHOLDER] | [PLACEHOLDER] | [PLACEHOLDER] |\n"}),
   _folder("processes", "how work flows, step by step",
    [("../teams/index.md", "teams involved (working)"),
     ("../data/index.md", "data touched (working)"),
     ("../_templates/entry.md", "entry shape (reference)")],
    ["One entry per process: trigger, steps, owning team, consumes/produces links.",
     "Link teams/ and data/ entries; never restate their facts here."],
    ["processes/<process>.md + processes/index.md"],
    "Process owner walks the entry end to end; broken consumes/produces links block the map.",
    {"index.md": "# Processes index\n\n| Process | Owner team | Entry |\n|---|---|---|\n| [PLACEHOLDER] | [PLACEHOLDER] | [PLACEHOLDER] |\n"}),
   _folder("data", "what data exists, where, owned by whom",
    [("../_templates/entry.md", "entry shape (reference)"),
     ("index.md", "data index (working)")],
    ["One entry per data store/flow: owner, producers, consumers (links).",
     "Record sensitivity/retention as observed; unknown stays placeholder."],
    ["data/<store>.md + data/index.md"],
    "Data owner confirms ownership + consumers; unowned data is flagged, not silently mapped.",
    {"index.md": "# Data index\n\n| Store | Owner | Entry |\n|---|---|---|\n| [PLACEHOLDER] | [PLACEHOLDER] | [PLACEHOLDER] |\n"}),
  ]},
 "system-map": {
  "desc": "tree later agents edit: nouns, verbs, change-impact",
  "template": ("entry.md",
   "# <Noun | Verb name>\n\nWhere: <path/module>\n"
   "Depends on: <links to nouns/verbs entries>\n"
   "Changed by: <verbs that mutate it / nouns it mutates>\n"
   "Re-verify: <exact command or check after a change>\n"),
  "folders": [
   _folder("nouns", "the system's things: entities, modules, stores",
    [("../_templates/entry.md", "entry shape (reference)"),
     ("index.md", "noun index (working)")],
    ["One entry per noun copied from _templates/entry.md; name where it lives.",
     "Link verbs that change it; keep index.md one row per noun."],
    ["nouns/<noun>.md + nouns/index.md"],
    "Spot-check entries against the tree: a noun whose path no longer exists is stale and flagged.",
    {"index.md": "# Nouns index\n\n| Noun | Where | Entry |\n|---|---|---|\n| [PLACEHOLDER] | [PLACEHOLDER] | [PLACEHOLDER] |\n"}),
   _folder("verbs", "the system's actions: operations and flows",
    [("../nouns/index.md", "nouns acted on (working)"),
     ("../_templates/entry.md", "entry shape (reference)")],
    ["One entry per verb: trigger, nouns read/written (links), side effects.",
     "Name the re-verify command for each verb."],
    ["verbs/<verb>.md + verbs/index.md"],
    "Run each verb's re-verify command after edits; a verb with no check is labelled unverified.",
    {"index.md": "# Verbs index\n\n| Verb | Mutates | Entry |\n|---|---|---|\n| [PLACEHOLDER] | [PLACEHOLDER] | [PLACEHOLDER] |\n"}),
   _folder("change-impact", "what a change touches, checked before editing",
    [("../nouns/index.md", "noun index (working)"),
     ("../verbs/index.md", "verb index (working)")],
    ["Before editing, list affected nouns/verbs in IMPACT.md with their re-verify commands.",
     "After editing, run every listed re-verify; record pass/fail beside each."],
    ["change-impact/IMPACT.md — affected entries + re-verify results"],
    "Human/agent confirms IMPACT.md covers the diff and every re-verify passed before the change is called done.",
    {"IMPACT.md": "# Change impact\n\n[PLACEHOLDER — per change: affected nouns/verbs + re-verify command + result.]\n"}),
  ]},
}
FORM_NAMES=("product",)+tuple(FORMS)

def _display(dest):
 try: return str(dest.relative_to(ROOT))
 except ValueError: return str(dest)

def _context_text(name, form, folder):
 lines=[f"# {folder['rel']} — {folder['job']}","",
        f"Form: {form} (human pick, recorded in AGENTS.md)",
        "Owner check: human named in STATUS.md","",
        "## Inputs","","Working / reference (exact paths):"]
 lines+=[f"- `{p}` — {note}" for p,note in folder["inputs"]]
 lines+=["","## Process",""]
 lines+=[f"{i}. {s}" for i,s in enumerate(folder["process"],1)]
 lines+=["","## Outputs",""]
 lines+=[f"- {o}" for o in folder["outputs"]]
 lines+=["","## Check","",folder["check"],
         "Non-person checks write check.md beside the output, "
         "first line `pass` or `fail: <why>`; fail stops the run.",""]
 return "\n".join(lines)

def _agents_text(name, form, spec, path_label, today):
 lines=[f"# {name} — workspace catalog","",
        f"Form: {form} (human pick, {today}) — {spec['desc']}."]
 if path_label: lines.append(f"Path label (human pick): {path_label}.")
 lines+=["Purpose: [PLACEHOLDER — one sentence, human confirms at intake.]",
         "This file routes only; content lives in the folders below.","",
         "## Routes",""]
 lines+=[f"- [{f['rel']}/CONTEXT.md]({f['rel']}/CONTEXT.md) — {f['job']}"
         for f in spec["folders"]]
 tmpl=spec["template"][0]
 lines+=[f"- [_templates/{tmpl}](_templates/{tmpl}) — shelf template; copy, never edit in place",
         "- [STATUS.md](STATUS.md) — current state, owner, next step","",
         "## Rules","",
         "- One folder, one job; read its CONTEXT.md + named inputs only (~8k tok/step).",
         "- One home per fact: link, don't copy. Placeholders labelled in the artefact.",
         "- Status lives in STATUS.md; update it at every check.",
         f"- Audit cold: `python3 tools/workspace_walk.py projects/{name}`"]
 if spec.get("extra_agents"): lines+=[""]+spec["extra_agents"]
 return "\n".join(lines)+"\n"

def stamp_workspace(dest, name, form, path_label=None, dry_run=False):
 spec=FORMS[form]; today=datetime.date.today().isoformat()
 display=_display(dest)
 files={"AGENTS.md": _agents_text(name,form,spec,path_label,today),
        "STATUS.md": (f"# STATUS — {name}\n\nForm (human pick): {form}. "
                      f"Stage: intake. Owner: [PLACEHOLDER human].\n"
                      f"Next: confirm purpose in AGENTS.md, then "
                      f"{spec['folders'][0]['rel']}/CONTEXT.md. "
                      f"Local-only, gitignored.\n"),
        f"_templates/{spec['template'][0]}": spec["template"][1]}
 for f in spec["folders"]:
  files[f"{f['rel']}/CONTEXT.md"]=_context_text(name,form,f)
  for rel,body in f["seeds"].items(): files[f"{f['rel']}/{rel}"]=body
 print(f"project: {display}/  form: {form} (human pick) — {spec['desc']}"
       + (f"; path label: {path_label}" if path_label else ""))
 print(f"walk audit: python3 tools/workspace_walk.py {display}")
 if not dry_run and dest.exists() and any(dest.iterdir()):
  print(f"error: {dest} exists and is not empty",file=sys.stderr); return 1
 for rel in files:
  print(("would write " if dry_run else "write ")+f"{display}/{rel}")
 if dry_run: return 0
 for rel,text in files.items():
  p=dest/rel; p.parent.mkdir(parents=True,exist_ok=True); p.write_text(text)
 print(f"done — next: confirm purpose/owner placeholders, then "
       f"{spec['folders'][0]['rel']}/CONTEXT.md; audit with the walk command above.")
 return 0

CORE_TEMPLATES={"INTAKE.md","BRIEF-UPSCALED.md","INVENTORY.md","STRATEGY.md","ROUTING.md","STAGES.md","PLACEHOLDERS.md","DECISION-LOG.md","SPEC-KERNEL.md","MEMLOG.md","FINDINGS.md","HANDOFF.md","CORRECTIONS.md","CHECKPOINT.md","OPTIONS.md","CHOICE.md","COPY.md","TONE.md","DESIGN.md","LANGUAGE-BRIEF.md"}
PATH_TEMPLATES={
 "marketing-site":{"LAUNCH-BRIEF.md","LAUNCH-CHECKLIST.md","PLACEHOLDER-SERVICES.md","STACK.md"},
 "mobile-app":{"STACK.md","CAPABILITY-SPEC.md","CHANGE-SPEC.md","LAUNCH-CHECKLIST.md"},
 "saas-rust":{"STACK.md","CAPABILITY-SPEC.md","CHANGE-SPEC.md","FINANCE-GTM.md","VALIDATION.md"},
 "saas-typescript":{"STACK.md","CAPABILITY-SPEC.md","CHANGE-SPEC.md","FINANCE-GTM.md","VALIDATION.md"},
 "desktop-tool":{"STACK.md","CAPABILITY-SPEC.md","CHANGE-SPEC.md"},
 "api-product":{"STACK.md","CAPABILITY-SPEC.md","CHANGE-SPEC.md","RUNBOOK.md","INCIDENT.md"},
}
def selected_templates(path_label,recreate=False,full=False):
 all_t={f.name for f in (ROOT/"templates").glob("*.md")}-{"README.md"}
 if full: return all_t if recreate else all_t-{"RECREATE.md"}
 sel=(CORE_TEMPLATES|PATH_TEMPLATES.get(path_label,{"STACK.md"}))&all_t
 return sel|({"RECREATE.md"} if recreate else set())
def stamp_product(dest, name, path_label, recreate=False, dry_run=False, full=False, locales=None):
 cmd,note=PATHS.get(path_label,("./install.sh --profile=design","any-stack: stack-router discovery first; profile/extras follow human stack pick, never example defaults"))
 display=_display(dest)
 sel=selected_templates(path_label,recreate,full)
 files=[f for f in sorted((ROOT/"templates").glob("*.md")) if f.name in sel]
 deferred=sorted({f.name for f in (ROOT/"templates").glob("*.md")}-sel-{"README.md"})
 print(f"project: {display}/  path: {path_label} ({note})")
 _prof=cmd.split("--profile=")[-1].split()[0] if "--profile=" in cmd else "core"
 print(f"census first (delta, not blind pull): python3 tools/skill_census.py {display} --profile={_prof} (delta report; then --stage S --write per stage); install consults the same delta")
 print(f"install command (exact, from intake): {cmd}")
 print("apps (agent decides VC/PC, record decision in ROUTING.md): "
       "FigCraft 0.21.0 fetched by default; VectorCraft 0.26.0 "
       "(vector live-trace) + PhotoCraft 0.24.6 (layered raster) are "
       "optional alpha apps — not in a default profile, binaries not "
       "in the zip, but kit provides everything they need (pinned "
       "fetch, skills, vc_ops/pc_ops, plugins-vcpc source/build, "
       "VTracer/redraw + PIL fallbacks, doctor/census evidence). "
       "Agent fetches/uses them without asking when job criteria "
       "met: python3 tools/artcraft_decide.py <job> (add "
       "--artcraft=vectorcraft,photocraft to install when it says "
       "fetch-then-use). Human decides design picks + budget/licence "
       "only (README 'Apps').")
 skills=sorted(p.name for p in (ROOT/"skills").iterdir() if (p/"SKILL.md").exists())
 print("applicable skills checklist (route every one in ROUTING.md; "
       "stage artefacts in STAGES.md — blank = detector Floor):")
 print("  "+", ".join(skills)+" + helpers svg-icon-logo/logo-design")
 print(f"templates: {'full' if full else 'selective'} {len(files)} stamped; deferred on-demand ({len(deferred)}): "+", ".join(deferred)+" — stamp later from templates/ when stage triggers, never preload")
 if locales: print(f"i18n single-source (human locale pick {locales}): stamp site/_i18n dictionaries + one template via tools/i18n.py init; never separate locale pages (references/i18n.md)")
 print(f"stage-scoped loading: python3 tools/stage_load.py --path {path_label} "
       "--stage 0-intake (then per stage; summaries first, drill logged)")
 for f in files:
  if f.name=="README.md": continue
  print(("would write " if dry_run else "write ")+f"{display}/{f.name}")
 if dry_run: return 0
 if dest.exists() and any(dest.iterdir()): print(f"error: {dest} exists and is not empty",file=sys.stderr); return 1
 dest.mkdir(parents=True,exist_ok=True); (dest/"checks").mkdir(exist_ok=True)
 today=datetime.date.today().isoformat()
 for f in files:
  if f.name=="README.md": continue
  text=f.read_text().replace("{{PROJECT}}",name).replace("{{DATE}}",today).replace("{{INSTALL_COMMAND}}",cmd).replace("**human pick**: [PLACEHOLDER]","**human pick**: "+path_label)
  (dest/f.name).write_text(text)
 if locales:
  import subprocess; subprocess.run([sys.executable,str(ROOT/"tools/i18n.py"),"init",str(dest/"site"),"--locales",locales],check=True)
 (dest/"STATUS.md").write_text(f"# STATUS — {name}\n\nPath (human pick): {path_label}. Stage: intake. Placeholders in PLACEHOLDERS.md. Local-only, gitignored.\nTemplates: {'full' if full else 'selective'} ({len(files)}); deferred on-demand: {', '.join(deferred)}.\n")
 print("done — next: "+("score target + licence fence in RECREATE.md (references/recreate-loop.md), then inventory." if recreate else "inventory (tools/site_audit.py), then strategy gate."))
 return 0

def stamp(dest, name, form="product", path_label=None, recreate=False,
          dry_run=False, full=False, locales=None):
 """Stamp into dest (fixtures pass a temp dest; CLI passes
 projects/<name>). form is the human's pick; product is default."""
 dest=Path(dest)
 if form=="product":
  return stamp_product(dest,name,path_label,recreate=recreate,
                       dry_run=dry_run,full=full,locales=locales)
 return stamp_workspace(dest,name,form,path_label=path_label,
                        dry_run=dry_run)

def fixtures():
 cases=[]
 def check(label,cond): cases.append((label,bool(cond)))
 def run_stamp(dest,name,**kw):
  buf=io.StringIO()
  with contextlib.redirect_stdout(buf):
   rc=stamp(dest,name,**kw)
  return rc,buf.getvalue()
 # Human picks form: product is the only default, never non-product.
 a=build_parser().parse_args(["demo","--path","marketing-site"])
 check("default form is product",a.form=="product")
 a=build_parser().parse_args(["demo","--form","pipeline"])
 check("non-product form needs no --path",a.form=="pipeline" and a.path is None)
 walk=None
 try:
  spec=importlib.util.spec_from_file_location(
   "workspace_walk",ROOT/"tools/workspace_walk.py")
  walk=importlib.util.module_from_spec(spec); spec.loader.exec_module(walk)
 except Exception:
  walk=None  # structural asserts below still run
 with tempfile.TemporaryDirectory() as td:
  td=Path(td)
  # Product dry-run unchanged: same plan, nothing written.
  dest=td/"prod"
  rc,out=run_stamp(dest,"prod",path_label="marketing-site",dry_run=True)
  check("product dry-run unchanged + writes nothing",
        rc==0 and not dest.exists()
        and "install command (exact, from intake): "
            "./install.sh --profile=marketing-site" in out
        and f"would write {dest}/ROUTING.md" in out
        and f"would write {dest}/RECREATE.md" not in out)
  check("clean selective fixture: core+path only, deferred listed",
        len(selected_templates("marketing-site"))<30
        and "FINANCE-GTM.md" not in selected_templates("marketing-site")
        and "STACK.md" in selected_templates("saas-rust")
        and "templates: selective" in out and "deferred on-demand" in out)
  rc,out=run_stamp(dest,"prod",path_label="marketing-site",
                   recreate=True,dry_run=True)
  check("product --recreate dry-run stamps RECREATE.md",
        rc==0 and f"would write {dest}/RECREATE.md" in out)
  for form,spec in FORMS.items():
   dest=td/form
   rc,out=run_stamp(dest,form,form=form)
   agents=(dest/"AGENTS.md").read_text() if rc==0 else ""
   contexts=[dest/f["rel"]/"CONTEXT.md" for f in spec["folders"]]
   check(f"{form}: stamps catalog+status+template+contracts",
         rc==0 and f"Form: {form} (human pick" in agents
         and (dest/"STATUS.md").exists()
         and (dest/"_templates"/spec["template"][0]).exists()
         and all(c.exists() for c in contexts))
   check(f"{form}: every CONTEXT has Inputs/Process/Outputs/Check",
         all(all(f"## {s}" in c.read_text() for s in
                 ("Inputs","Process","Outputs","Check"))
             for c in contexts))
   check(f"{form}: AGENTS routes every working folder",
         all(f"{f['rel']}/CONTEXT.md" in agents
             for f in spec["folders"]))
   check(f"{form}: prints walk command",
         f"python3 tools/workspace_walk.py {dest}" in out)
   if walk is not None:
    floors=[f for f in walk.audit(dest) if f["severity"]=="FLOOR"]
    check(f"{form}: workspace_walk audit 0 floor",not floors)
   # Dry-run writes nothing; re-stamp over non-empty refuses.
   dry=td/(form+"-dry")
   rc,out=run_stamp(dry,form,form=form,dry_run=True)
   check(f"{form}: dry-run writes nothing",
         rc==0 and not dry.exists() and "would write" in out)
   with contextlib.redirect_stderr(io.StringIO()):
    rc,_=run_stamp(dest,form,form=form)
   check(f"{form}: refuses non-empty dest",rc==1)
  check("pipeline sequence 01/02/03",
        all((td/"pipeline"/d).is_dir() for d in
            ("01_intake","02_work","03_check")))
  check("record-library shelf + index",
        (td/"record-library/records/INDEX.md").exists())
  check("knowledge-bundle keep-out list in AGENTS",
        "Keep-out list" in
        (td/"knowledge-bundle/AGENTS.md").read_text())
  check("context-map teams/processes/data",
        all((td/"context-map"/d).is_dir() for d in
            ("teams","processes","data")))
  check("system-map nouns/verbs/change-impact",
        all((td/"system-map"/d).is_dir() for d in
            ("nouns","verbs","change-impact")))
 ok=True
 for label,passed in cases:
  print(f"{'ok  ' if passed else 'FAIL'} {label}"); ok=ok and passed
 print(f"project_init fixtures: {sum(p for _,p in cases)}/{len(cases)} passed")
 return 0 if ok else 1

def build_parser():
 ap=argparse.ArgumentParser(description=__doc__)
 ap.add_argument("name",nargs="?")
 ap.add_argument("--path",help="human path/stack label, any stack "
                 "(required for --form product; optional label otherwise)")
 ap.add_argument("--form",choices=FORM_NAMES,default="product",
                 help="human-picked workspace form (default product; "
                      "non-product forms are never defaulted)")
 ap.add_argument("--recreate",action="store_true",help="recreate/clone capability test: stamp RECREATE.md loop artefact (product only)")
 ap.add_argument("--dry-run",action="store_true")
 ap.add_argument("--full-templates",action="store_true",help="stamp every template (default selective core+path; deferred listed in STATUS.md)")
 ap.add_argument("--locales",help="human locale pick e.g. en,ar: stamps single-source i18n starter (dictionaries+one template)")
 ap.add_argument("--fixtures",action="store_true",
                 help="self-test every form in a temp dir")
 return ap

def main():
 ap=build_parser(); a=ap.parse_args()
 if a.fixtures: return fixtures()
 if not a.name: ap.error("name is required (or --fixtures)")
 if a.form=="product" and not a.path:
  ap.error("--path is required for --form product (human intake pick)")
 if a.recreate and a.form!="product":
  ap.error("--recreate is product-only")
 return stamp(ROOT/"projects"/a.name,a.name,form=a.form,
              path_label=a.path,recreate=a.recreate,dry_run=a.dry_run,full=a.full_templates,locales=a.locales)
if __name__=="__main__": sys.exit(main())
