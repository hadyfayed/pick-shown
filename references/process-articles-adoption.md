# Process articles adoption register (Exa sweep, 2026-12-21)

Nine lite Exa queries, $0.036 total. Sources are articles/guides
(copyright — everything below is paraphrased in kit words, nothing
copied, no upstream code adopted). Verdicts: **adopt** (landed this
commit), **already** (kit had it; verified, no duplicate built),
**defer** (named trigger), **reject** (reason recorded).

## Design-to-code (Callstack visual-diff practice; FigmaBench)

- **adopt** Bounded visual-diff loop: iterate against a numeric diff
  budget (target <2% differing pixels at matched viewport), hard cap
  3 correction passes, then stop and report the residual — endless
  pixel-chasing is a failure mode, not diligence. Aspect-ratio
  mismatch between reference and render = freeze and fix geometry
  first; diffing mismatched aspects produces noise, not signal.
  (skills/frontend-code-review/references/codegen-and-fidelity.md)
- **adopt** Metadata trap / two-pass reading: pass 1 reads structure
  and semantics only (hierarchy, components, tokens) with absolute
  x/y deliberately ignored; pass 2 checks geometry. Coordinates read
  first anchor the build into transcription.
- **adopt** 4-axis scorecard per screen: layout, type, colour/token,
  interaction/state — scored separately, never one blended fidelity
  number that hides a broken axis.
- **adopt** Blind numeric reviewer: a reviewer who did not build the
  screen scores the table cold; a separate diagnostician explains
  deltas; rejected findings are recorded with reasons (a finding
  argued away silently returns next project).
- **adopt** Component-bindings coverage: bound instances ÷ total
  instances reported per screen; unbound lookalikes are drift.
- **already** Evidence ledger (observed/inferred/substituted), source
  modes, macro-to-micro order, two correction passes (KIT-042).
- **new gate** `frontend.absolute-density` Reflex: absolute
  placements ≥25% of elements = canvas transcription.

## Skills + evals (Anthropic skill/eval guidance)

- **already** 20 trigger queries/skill, 10/10 balanced, near-miss
  neighbours named, Arabic included (evals/README.md).
- **adopt** Trigger-rate target ~90% on the balanced near-miss set,
  recorded as `trigger_policy` and checker-validated; a rate is only
  claimed after a graded run (scaffold ≠ measurement).
- **adopt** Assertions vs taste: binary expectations only for
  decidable outcomes; taste/preference is qualitative rubric + human
  pick — checker rejects binary-graded taste (mutant fixture).
- **adopt** Degrees of freedom: expectations pin outcome, not path;
  checker rejects tool-sequence/step pinning.
- **adopt** Capability vs regression split (≥1 suite each/skill),
  reference solution must pass its own eval before grading,
  efficiency (tokens/time/tool calls) scored separately, mutant
  fixtures prove the checker catches each defect class, eval state
  versioned (all files v2). Weak-model test: **defer** — trigger is
  the first graded run; run the same set on a weaker model to check
  the skill, not the model, carries the behaviour.

## Human-in-the-loop checkpoints

- **adopt** Durable checkpoint artefact (templates/CHECKPOINT.md):
  exact payload + digest, alternatives, consequence/blast radius,
  gate-policy version, scoped approval with expiry, decision ∈
  approve / reject / edit-then-approve / escalate. No timeout-yes:
  silence never approves (ledger certificate enforces).
- **already** Stage gates WAITING-HUMAN ≠ pass, options consultation,
  findings waivers human-only.

## Token economy

- **adopt** Budget per stage pack (already gated ≤4000 tok) plus
  loaded-to-used accounting: log what was loaded vs what the stage
  actually cited; packs that load unused files shrink next revision.
  Retention rule, graduated pressure (summary → outline → full only
  on need), artefact index over re-reads, 6-part handoff summary.
  (references/token-economy.md)

## Evidence (Microsoft ledger/certificate pattern, paraphrased)

- **adopt** `tools/run_ledger.py`: hash-chained JSONL, digests only
  (payloads/secrets never stored), append refuses a broken chain,
  certificate withheld fail-closed on tamper, missing required
  evidence kind, evidence-free claim, incomplete checkpoint, or
  absent/expired/out-of-scope approval. Transfer boundaries: a
  `transfer` entry records hand-off scope; evidence does not cross
  a boundary it was not scoped for. Claim-vs-evidence: every claim
  carries evidence digests or cannot certify.
- **reject** Signing/identity infrastructure: hash chain proves
  tamper-evidence inside the repo, not authorship; claiming more
  would be theatre. Revisit if ledgers leave the repo.

## EN/AR

- **adopt** templates/LANGUAGE-BRIEF.md gate: glossary gate,
  formatter pinning (digits/calendar/money/percent, pinned locale
  strings, no hand-rolled formatters), string completeness incl.
  placeholder/alt/aria, bidi fixtures, email/PDF RTL.
- **adopt** Mirror/don't-mirror table + untranslated-string rules
  (references/arabic.md).
- **new gates** `rtl.arabic-letter-spacing` Floor (tracking breaks
  Arabic joining), `launch.og-locale-parity` Floor (og:locale +
  alternate + hreflang x-default both ways).
- **already** hreflang page parity, bidi-placeholder floor, Arabic
  shaping-safe rendering, reviewer UNVERIFIED labelling.

## Launch

- **adopt** templates/LAUNCH-BRIEF.md 1-pager: owner, one success
  metric + guardrail, rollback trigger/steps, human go/no-go,
  debrief within 48h, agent hard limits at T-24 (scope freeze) and
  T-2 (no edits except owner-approved rollback fixes), Gulf payment
  + ZATCA gates, agentic-commerce catalog/policy truth.
- **already** LAUNCH-CHECKLIST, launch gate, Gulf commerce router.

## Counts

Detector 99 → 102 rules (3 new gates above, each fixture-covered).
No new skill; templates wired into stage-map (intake CHECKPOINT,
copy LANGUAGE-BRIEF, launch LAUNCH-BRIEF).
