# Launch brief (1 page) — [PLACEHOLDER: release]

One page, filled before go/no-go. Detail lives in LAUNCH-CHECKLIST.md;
this brief is the decision record (checkpoint: templates/CHECKPOINT.md).

| Field | Value |
|---|---|
| Owner (named human) | [PLACEHOLDER] |
| Release / scope | [PLACEHOLDER: exactly what ships, to whom] |
| Success metric + target + window | [PLACEHOLDER: one metric, number, by when] |
| Guardrail metric | [PLACEHOLDER: what must not get worse] |
| Rollback | [PLACEHOLDER: trigger, steps, owner, time to revert] |
| Go / no-go | [PLACEHOLDER: human verdict + date; WAITING-HUMAN ≠ go] |
| Debrief | [PLACEHOLDER: within 48h of launch, owner named] |

## Agent hard limits (blockers, not advice)

- **T-24h:** freeze scope. Any new artefact/claim after T-24 needs a
  new checkpoint; detector + launch gate green or no-go.
- **T-2h:** no copy, price, legal, or config edits except rollback
  fixes approved by the owner. Unverified = labelled UNVERIFIED in
  the brief, never upgraded by optimism.
- Agent never approves its own launch, never invents metrics,
  testimonials, or status; placeholders block go unless the owner
  waives in writing with a revisit trigger.

## Gulf commerce gates (when selling)

- [ ] Payment provider live-tested (mada/Apple Pay/cards as routed),
      refunds + failed-payment path tested.
- [ ] ZATCA e-invoicing phase/status confirmed for the entity;
      VAT-inclusive prices, tax invoice fields EN+AR.
- [ ] Delivery/returns terms, CR/VAT numbers where required,
      Arabic consumer copy reviewed.
- [ ] Agentic commerce: product catalog feed accurate (price/stock/
      shipping), machine-readable policies (returns, privacy,
      terms) current — an agent buying on a user's behalf must see
      the same truth as the storefront.

## Evidence

[PLACEHOLDER: detector summary, launch gate, ledger certificate head
hash (tools/run_ledger.py), screenshots EN+AR, form live test.]
