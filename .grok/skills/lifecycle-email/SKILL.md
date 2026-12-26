---
name: lifecycle-email
description: "Use when planning transactional/lifecycle email. Use legal-privacy for consent law."
allowed-tools: Read, Grep, Glob, Write, Edit, Bash
---

> **Pick Shown router** — needs kit helpers/tools/fetched rules; full kit: https://github.com/hadyfayed/pick-shown. Missing pieces? Say so, don't improvise.

# lifecycle-email (thin router)

Trigger: welcome, activation nudges, receipts, dunning, win-back, digests, sender/domain setup.
Structures decision + evidence; does not invent metrics, users, or
provider facts — observed cite source/date, assumptions labelled.

## Human decisions (stop and ask)
Which messages are transactional vs marketing (legal-privacy owns consent); sender identity/domain; trigger events from analytics plan; frequency cap; human reply handling. Options for cadence with annoyance trade-off; human picks.

## Artefact: `LIFECYCLE-EMAIL.md`
- Message map: trigger, audience, purpose, exit condition, EN/AR subject+body via copywriting-voice
- SPF/DKIM/DMARC + dedicated subdomain plan, provider chosen via stack-router, secrets in env only
- Unsubscribe/preferences for marketing, plain-text part, RTL-safe templates, LTR islands for codes/links
- Bounce/complaint handling, suppression, test sends to seed inboxes both languages
- Evidence ledger + verdict; placeholders labelled in artefact.

## Gates / floors
Floor: marketing without consent basis; no unsubscribe; bought lists; fake personalisation/reply-to nobody; credentials in repo. Deliverability claims UNVERIFIED until real sends measured.
Verdict `READY` only with human pick + verified evidence;
labelled gaps = `READY WITH SUBSTITUTIONS`, invented data = `NOT READY`.
EN/AR both considered; no Arabic reviewer = AR `UNVERIFIED`.
