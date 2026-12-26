---
name: ai-evals
description: "Use when AI features need evals. Use quality-gates for non-AI gates."
disable-model-invocation: true
allowed-tools: Read, Grep, Glob, Write, Edit, Bash
---

> **Pick Shown router** — needs kit helpers/tools/fetched rules; full kit: https://github.com/hadyfayed/pick-shown. Missing pieces? Say so, don't improvise.

# ai-evals (conditional router)

Trigger: intake says yes to AI features (chat, generation, RAG,
agents, classification) or a model/prompt change is proposed.
No AI feature = `not-applicable` in ROUTING.md with that reason;
never run eval theatre on a deterministic feature. Structures
decision + evidence; does not invent scores, users, or provider
facts — observed cite source/date, assumptions labelled.

## Human decisions (stop and ask)
What failure hurts users first (wrong, unsafe, slow, costly,
off-brand, Arabic-broken); acceptable error rate per failure class;
who owns the eval set and who may change thresholds; data allowed
in evals (PII, client data, retention); budget/latency ceiling per
run. Present 2-3 numbered strictness options with cost/coverage
trade-offs; recommendation labelled; human picks.

## Artefact: `AI-EVALS.md`
- Feature inventory: surface, model/provider pinned, prompt/version,
  inputs, tools/actions the model can take, blast radius if wrong
- Eval set: real-ish cases per failure class incl. adversarial,
  empty, long, EN + AR (dialect/MSA as shipped); source + consent
  per case; held-out split never used for prompt tuning
- Grading: deterministic checks first (schema, exact facts, refusal
  rules), rubric + judge model only where judgement is required;
  judge pinned, rubric versioned, human spot-check rate stated
- Thresholds per class set before running; regression rule: any
  class below threshold or >agreed delta vs baseline blocks release
- Run ledger: date, commit, model/prompt versions, n, scores per
  class, cost, failures linked; placeholders labelled in artefact

## Gates / floors
Floor: shipping a model/prompt change with no eval run; eval set
written by the same prompt it grades with no held-out cases; judge
scores reported without human spot-check; PII/client data in eval
fixtures without consent + retention note; Arabic claimed from
English-only cases; cherry-picked n. Re-run on model, prompt,
retrieval-corpus, or tool change — a pass expires with its versions.
Verdict `READY` only with human pick + verified run at/above
thresholds; labelled gaps = `READY WITH SUBSTITUTIONS`, invented
scores = `NOT READY`. EN/AR both considered; no Arabic reviewer =
AR `UNVERIFIED`. Cost/latency regression is a gate, not a footnote:
report both beside quality in every ledger row.

Helper: `python3 tools/router_helpers.py ai-evals cases.jsonl --outputs out.jsonl` (exact/contains/regex scoring per class).

Wiring: conditional on intake AI=yes (references/bundles.md); artefact gated by `tools/router_check.py` when present; quality-gates consumes the verdict at release, observability owns live drift/cost alerts after launch.
