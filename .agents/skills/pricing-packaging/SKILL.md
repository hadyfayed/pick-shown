---
name: pricing-packaging
description: "Pricing: tiers, value metric, trial, SAR/VAT display. Use when setting prices. Use gulf-commerce for tax/payments."
allowed-tools: Read, Grep, Glob, Write, Edit, WebSearch, WebFetch
---

> **Pick Shown router** — needs kit helpers/tools/fetched rules; full kit: https://github.com/hadyfayed/pick-shown. Missing pieces? Say so, don't improvise.

# Pricing & packaging (thin router)

Trigger: pricing page, plan tiers, free/trial design, discounts,
seat/usage limits, price changes, or "what should we charge".
This skill structures the decision and its evidence; it does not
know the market. Never invent competitor prices, conversion rates,
willingness-to-pay, or unit economics — observed figures cite
their source/date, assumptions are labelled assumptions.

## Human decisions (stop and ask)
Who pays and for what outcome; value metric (seat, usage, site,
transaction…) and why it tracks value; tier count and the one
feature/limit that separates each tier; trial vs freemium vs
demo-only; monthly/annual terms and discount depth; refund and
cancellation stance; grandfathering existing customers on changes.
Present 2–3 numbered packaging options with trade-offs; human
picks — recommendation labelled, never silently committed.

## Artefact: `PRICING.md` (+ pricing-page table EN/AR)
- Options table: tier, audience, included limits, excluded items
  stated plainly, price or `[PRICE — human to set]` placeholder.
- Evidence ledger: costs that scale (hosting, support, payment
  fees), observed competitor prices with source/date, open unknowns.
- Rules in writing: upgrade/downgrade timing, proration, failed
  payment grace, limit-hit behaviour (block vs warn vs overage),
  discount eligibility and expiry.
- Page table EN+AR: same numbers both languages; currency format
  and numeral style (Western/Arabic-Indic) a human choice, applied
  consistently; RTL layout keeps prices as LTR islands.

## Gulf context
Price in SAR first for Saudi buyers; state plainly whether shown
prices include VAT or add it at checkout — the human/accountant
confirms which, `gulf-commerce` owns the tax/invoice mechanics.
BNPL instalment framing, mada/STC Pay availability, and annual
billing norms are checkout facts to verify, not copy to assume.
No tax or consumer-law claim here without qualified review.

## Gates / floors
Floor: hidden fees or VAT surprise at checkout; fake strikethrough
"was" prices; countdown/scarcity not literally true; tier limits
the product does not enforce; EN/AR price mismatch; placeholder
price shipped unlabelled. Check the live checkout total equals
the page promise in both languages before launch gate.
Verdict `READY` only with human-picked option + verified checkout
total; unpriced tiers = `READY WITH SUBSTITUTIONS`, invented
market data = `NOT READY`.
