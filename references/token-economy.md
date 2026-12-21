# Token economy

Measured ~4 chars/token (kit convention). Working set = always-on
(AGENTS.md + profile catalog metadata) + skill bodies a path actually
loads + references it reads + templates. Bodies load whole on routing,
so conditional detail lives in skill `references/` behind pointers.

## Before → after (tok)

| Workflow | Always-on | Skill bodies | Refs+templates | Total |
|---|---|---|---|---|
| marketing-site | 3010 → 2798 | 18789 → 14539 | 8372 → 9246* | 30171 → 26583 |
| mobile-app | 2525 → 2332 | 16147 → 11944 | 5060 → 5934* | 23732 → 20210 |
| saas-rust | 2706 → 2547 | 17460 → 13011 | 5676 → 6550* | 25842 → 22108 |

\* refs/templates grew from the concurrent recreate-loop addition
(17th skill, RECREATE template), not this audit. Catalog metadata
852 (16 skills) → 768 (17 skills); AGENTS.md 8937 → 8355 bytes despite
the added routing row. Bodies: figcraft-design 4825 → 2794,
frontend-code-review 2996 → 1738, svg-icon-logo 2624 → 1751,
exa-search 1441 → 1184 (conditional sections split to references/).

## Tool output (bytes, failing scaffold / dry-run)

| Command | Before | After |
|---|---|---|
| detector.py SITE | 25284 | 4669 (grouped, fix once, cap 5/rule) |
| detector.py SITE --summary | — | 1370 |
| detector.py SITE --json (stdout) | 52826 | 40981 (compact; file stays pretty) |
| detector.py --rules --summary | 7735 | 3892 |
| install.sh --dry-run --profile=marketing-site --quiet | 14623 | 250 |
| skill_catalog_check.py --fixtures --summary | 2239 | 138 |

## Stage-scoped test

Same fictional EN/AR marketing-site brief, parallel arms. Path-scoped:
34 files upfront, resident ~28.9k tok, detector FAIL 10 floor → PASS,
1 fix round. Stage-scoped (`stage-map.json`, summary-first refs, no
drill-downs needed): peak resident ~7.3k tok (code stage), cumulative
unique ~20.1k, detector FAIL 14 floor → PASS WITH NOTES 0 floor,
1 fix round. Both copy_check PASS, launch READY, ROUTING/STAGES fully
filled, screenshot UNVERIFIED both. Verdict: adopt — peak −75%,
cumulative −29%, equal rework/quality gates. Caveats: n=1, agents knew
condition, load compliance self-logged, visual quality unverified.
Stage-map gate notes carry the floor-causes summaries missed (DESIGN
sections, artefact names, form hook, OG live text, locale parity).

## Rules that keep it there

- Budgets gated in `tools/skill_catalog_check.py`: catalog ≤1200 tok (37 skills, per-profile accounting),
  AGENTS.md ≤8500 B, body ≤2400 tok/skill, bodies ≤29000 tok total.
  Stage budgets gated in `tools/stage_load.py --check`: stage peak
  ≤8000 tok (measured peak ~7.7k at 37 skills), cumulative unique
  ≤24000, summaries file ≤2400, stage pack ≤4000 every marketing
  stage (P1 routers on-demand, peak unchanged).
- Search canonical `skills/` only; mirrors are generated duplicates
  (`.ignore`/`.cursorignore` exclude them; ~729KB across the 3 mirrors).
- One batched gate call (`detector.py --summary`), full JSON to disk;
  install/fetch `--quiet`; checker `--summary` modes.
- Stage pack, not whole skills/refs: one file per stage with
  `python3 tools/stage_load.py --path P --stage S --pack`
  (writes `checks/stage-pack.md` by default: AGENTS excerpt + skill
  + templates + exact commands, helper boilerplate stripped;
  measured packs ~280–2873 tok across marketing stages, gated
  ≤4000). Read the pack; drill to a
  full reference only on need. Checkpoint verdict likewise one
  quiet call: `python3 tools/gate.py projects/<name> --stage
  axes|design|mark|copy|launch` (detail to `checks/<stage>.txt`).
  Builders stay quiet too: `site_frames.py` writes its script JSON
  to `--out` unprinted, `fc_build.py` logs per-step JSON to
  `checks/fc-run.json`; `proof_sheet.py`/`mark_sheet.py` emit the
  numbered sheet instead of hand-built contact sheets.
- Duplicate standalone copies (skill `bin/` vs `tools/`) are
  drift-gated; `tools/COMMANDS.md` duplicate removed (canonical:
  `skills/figcraft-design/COMMANDS.md`).

## Live context: native meter

Live session usage is the harness's own meter (Claude Code `/context`,
Codex `/status`), never an estimated file scan. Static installation
audit only on explicit ask, bounded to named roots, eager/discovery
metadata separated from on-demand bodies, estimates labelled estimates.

## Loaded-to-used, retention, handoff (2026-12-21)

Register: references/process-articles-adoption.md.

- **Budget per pack** is gated (stage pack ≤4000 tok). Add
  **loaded-to-used**: at stage end, log files loaded vs files
  actually cited in artefacts/commands. A file loaded twice and
  cited never leaves the pack or drops to summary. Ratio target:
  ≥70% of loaded bytes cited; below that, shrink the pack, not the
  budget.
- **Retention:** keep in context only what the current stage's gate
  will check; everything else is an artefact-index entry (path +
  digest + one-line claim) re-read on demand. Decisions live in
  files, not in chat memory.
- **Graduated pressure:** summary first, outline on ambiguity, full
  text only when editing that file. Escalate one level at a time;
  jumping straight to full references is the expensive default this
  kit exists to prevent.
- **Artefact index over re-reads:** one index line per artefact
  (path, digest, verdict) beats re-reading bodies to recall state;
  the run ledger (`tools/run_ledger.py`) is the digest store.
- **6-part handoff summary** (session/stage transfer): 1) goal +
  scope, 2) decisions made + who made them, 3) artefacts + digests,
  4) gate verdicts + evidence, 5) open findings/checkpoints awaiting
  human, 6) next exact command. Anything else is re-derivable.
# Cost model
Measured fraction. `tools/cost_ledger.py`.
## Levers
1. Deterministic offload (0 tok): lint/codegen/export/
   scaffold/token-compile/batch/trace/search/outline are scripts.
   LLM reads the diff/verdict, not the work. `cost_ledger.py route`.
2. **Context diet:** stage pack (~2.9k tok) not all skills+refs+
   templates (~126k tok measured 2026-12-21: kit 4,983 vs baseline
   126,095 = 3.95%, −96%). Baseline is load-everything; honest
   comparison vs a disciplined agent is smaller — say which.
3. **Model routing tiers:** deterministic < small (classify/extract/
   summarise/draft-translate) < frontier (taste, brand, Arabic
   voice, architecture, human-gate options). Escalate on gate
   failure, never start frontier for mechanical work.
4. **Cache:** content-hash key (`cache-key`); hit = 0 tokens.
   Cache stage packs, checker verdicts, codegen, proof sheets by
   input digest; invalidate on digest change only.
5. **Batch + quiet tools:** one gate/detector call, summary output,
   JSON to disk. Tool output is tokens too.
6. **Human gates early:** a pick at axes costs one round; a wrong
   build costs ten. Consultation is cost control, not ceremony.

## Ledger
Per project `checks/cost.jsonl` via `cost_ledger.py record`;
`report` gives token/cost ratio vs all-frontier baseline.
Prices in tool are placeholders — override per provider, ratio
survives. No slop trade: cheaper tier never decides taste,
licence, Arabic voice, or security; gates unchanged at any tier.

## Cache-stable + compile-or-retire (Exa $0.028, 2026-12-21)
- Stable prefix first (AGENTS/skills), volatile last; no timestamps/
  IDs in prefix; append-only history — rewriting invalidates prompt
  cache (0.1x read -> 1.25x write) and can cost more than it saves.
  Compression tools: opt-in measured only, never default.
- Compile-or-retire: workflow run >=15 identical times becomes a
  guarded script (deterministic offload, compiled-AI evidence).
- Execution budget: targeted tests first, full suite once late.
- Benchmark protocol: paired A/B >=5 reps, solved-rate + billed
  cost incl cache writes + p95; no default without passing.
- OSS: RTK-oss/Headroom trial opt-in Apache-2.0; LiteLLM MIT
  adapter doc only; reject Caveman default, GPTCache code,
  Helicone GPL, BUSL/BSL parts.
