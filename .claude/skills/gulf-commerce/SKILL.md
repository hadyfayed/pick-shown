---
name: gulf-commerce
description: "Gulf commerce: ZATCA, VAT, mada/STC Pay/BNPL, SAMA boundary. Use for Saudi/Gulf checkout. Use legal-privacy for PDPL."
allowed-tools: Read, Grep, Glob, Write, Edit, Bash, WebSearch, WebFetch
---

> **Pick Shown router** — needs kit helpers/tools/fetched rules; full kit: https://github.com/hadyfayed/pick-shown. Missing pieces? Say so, don't improvise.

# Gulf commerce (thin router)

Trigger: selling to Saudi/Gulf buyers — checkout, payment methods,
VAT handling, e-invoicing, refunds, BNPL. Not tax or legal advice:
rates, thresholds, deadlines, and filing duties change, so verify
current rules against official sources at build time and flag
qualified tax/legal review. Never quote a rate, threshold, or
deadline from memory into an artefact.

## Human decisions (stop and ask)
Markets served (Saudi first vs wider Gulf, each with own tax and
consumer rules); selling entity and its commercial/VAT registration
status — placeholder if unconfirmed, never invented; payment
provider choice; who owns invoicing, refunds, and chargebacks;
B2B, B2C, or both (invoice duties differ). Agent presents provider
options with fees/settlement trade-offs; human picks.

## Artefact: `GULF-COMMERCE.md` (+ checkout/invoice checklist)
- Money path: cart total → VAT treatment (inclusive/exclusive,
  confirmed by accountant) → payment → invoice issued → refund/
  credit-note path, each step owner named.
- ZATCA e-invoicing: which phase/duties apply to this entity,
  invoice fields and Arabic/English content, QR/UUID requirements
  as currently specified, integration or provider route, test
  evidence from sandbox before live issuing.
- Payment methods buyers expect: mada, cards, STC Pay, wallet
  options, BNPL where eligible — availability verified with the
  provider, not promised in copy first. Arabic checkout, SAR
  formatting, and RTL totals checked as rendered.
- Records: retention and export for the accountant; personal-data
  rows handed to `legal-privacy` (PDPL), prices to
  `pricing-packaging`.

## SAMA boundary (floor)
Taking payment through a licensed provider is normal commerce;
holding customer funds, issuing wallets/e-money, lending, or
offering BNPL on own balance sheet crosses into SAMA-regulated
activity. If a design drifts there — stored balances, credit,
payouts to third parties — stop, flag for qualified review, and
do not build around the boundary.

## Gates / floors
Floor: live checkout without sandbox transaction + refund tested;
invoice issued that the accountant has not seen; VAT treatment
assumed; payment method advertised before provider approval;
placeholder registration details shipped. Evidence: sandbox logs,
sample invoice EN/AR, checkout-total screenshot both languages.
Verdict `READY` only with provider approval + qualified tax
sign-off in `DECISION-LOG.md`; otherwise `UNVERIFIED`/`NOT READY`.
