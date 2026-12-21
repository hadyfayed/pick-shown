# Evals scaffold (per own skill)

Anthropic skill-creator style: `evals/<skill>/evals.json` with
`skill_name`, task `evals[]` (id/prompt/expected_output/files/
expectations), plus kit extension `trigger_queries[]`: exactly 20 per
skill — 10 should-trigger (incl. ≥2 Arabic), 10 near-miss should-not
(incl. ≥1 Arabic), each should-not naming the neighbour skill it
belongs to. Schema: `evals.schema.json`.

```sh
python3 tools/evals_check.py            # deterministic scaffold gate
python3 tools/evals_check.py --fixtures # checker test
```

Each file also carries (checker-validated, mutant-fixture-proven):
capability vs regression suites (≥1 each), `reference_solution`
must-pass-before-grading, `trigger_policy` balanced near-miss with
~90% target rate, efficiency scored separately from outcome,
outcome-not-path expectations, and no binary grading of taste
(qualitative rubric + human pick). Versioned state: files are v2.

**LLM-graded runs executed for six skills 2026-12-21** (structured
self-judge, labelled): design-review, copywriting-voice,
quality-gates, launch, brand-identity, figcraft-design —
`evals/<skill>/runs-2026-12-21.json` (pass/partial/not-run per
suite; taste benchmark benchmarks/taste/RESULTS.md). Remaining
skills NOT executed; no harness trigger-accuracy or with/without
benchmark is claimed (lexical proxy only: tools/skill_budget.py
--trigger-evals). Next: run trigger queries against a harness's
skill router, record model/harness/date + scores beside each file,
tune descriptions by measured score — subjective design quality
stays qualitative + user pick (selection rule).
Evals live at repo root, not inside `skills/`, so generated harness
mirrors stay lean.
