# Checkpoint — [PLACEHOLDER: decision name]

Durable human checkpoint. One file per decision (copy this template);
the decision, not a chat message, is the record. Mirror the outcome
into the run ledger (`tools/run_ledger.py append --kind checkpoint`,
then `--kind approval` with the decision) — digests only, no payloads.

| Field | Value |
|---|---|
| Decision id / date | [PLACEHOLDER] |
| Owner (named human) | [PLACEHOLDER] |
| Gate policy version | [PLACEHOLDER: e.g. gate-v1 — the rules this was judged under] |
| Scope of approval | [PLACEHOLDER: exactly what a yes covers — one artefact/release/action, never "the project"] |
| Approval expiry | [PLACEHOLDER: ISO date-time; after it, re-ask. Silence/timeout is never yes] |
| Consequence / blast radius | [PLACEHOLDER: what changes if yes, who/what is affected, rollback cost] |
| Evidence (digests/links) | [PLACEHOLDER: checker output, renders, ledger head hash] |

## Exact payload under decision

[PLACEHOLDER: the precise artefact/text/values being approved —
link + digest. Approving a summary approves nothing.]

## Alternatives considered

| # | Alternative | Trade-off | Why not (or why) |
|---|---|---|---|
| 1 | [PLACEHOLDER] | | |
| 2 | Do nothing / defer | | |

## Decision (human fills exactly one)

- [ ] **Approve** — as-is, within scope + expiry above.
- [ ] **Reject** — reason: [PLACEHOLDER]; what would change the answer:
- [ ] **Edit-then-approve** — edits listed below are part of the
      approval; anything beyond them needs a new checkpoint.
      Edits: [PLACEHOLDER]
- [ ] **Escalate** — to [PLACEHOLDER: named human/role], because:

Decided by / date: [PLACEHOLDER]

Rules: no timeout-yes; an expired or out-of-scope approval does not
carry to the next artefact; edit-then-approve edits are binding, not
suggestions; rejected/escalated checkpoints stay in the ledger.
