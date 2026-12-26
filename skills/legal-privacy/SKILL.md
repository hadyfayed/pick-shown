---
name: legal-privacy
description: "Legal/privacy: privacy/terms/cookies, PDPL/GDPR data map. Use when collecting user data. Use security-threat-model for threats."
allowed-tools: Read, Grep, Glob, Write, Edit, WebSearch, WebFetch
---

> **Pick Shown router** — needs kit helpers/tools/fetched rules; full kit: https://github.com/hadyfayed/pick-shown. Missing pieces? Say so, don't improvise.

# Legal & privacy (thin router)

Trigger: privacy policy, terms, cookie consent, data-processing
terms, retention, user rights, or any form/account/payment flow
that collects personal data. Not legal advice: this skill maps
facts, drafts for review, and flags what needs a qualified lawyer
in the operating jurisdiction. Never state a product is
"compliant", certified, or exempt without that review on record.

## Human decisions (stop and ask)
Operating entity and jurisdictions served; controller vs processor
role per flow; lawful basis claimed per purpose; retention periods;
who owns data-subject requests and breach notification; whether a
DPO/privacy contact is appointed. Unknown = labelled placeholder
in the artefact, e.g. `[ENTITY — human to confirm]`, never invented
registration numbers, addresses, dates, or officer names.

## Artefact: `LEGAL-PRIVACY.md` (+ draft pages)
- Data map: each field/event, source, purpose, basis, recipient/
  subprocessor, storage region, retention, deletion path.
- Inventory first: forms, accounts, analytics, support, payments,
  logs, backups, third-party embeds — observed, not assumed.
- Drafts EN+AR: privacy notice, terms, cookie/consent text, form
  privacy line. Arabic is authored and reviewed as Arabic; no
  reviewer = `UNVERIFIED`, and EN/AR must promise the same thing.
- Rights runbook: access/export/delete/correct request path, owner,
  response target the human sets; breach escalation contacts.

## Gulf + cross-border context
Saudi PDPL is the baseline for Saudi users; GDPR applies only when
its territorial scope is actually met — record why, either way.
Flag, for qualified review: cross-border transfer basis, data
residency expectations, consent vs legitimate-interest claims,
marketing-message consent, children's data, sensitive categories.
Payment/tax records route to `gulf-commerce`; event/consent
implementation to `analytics`; abuse/breach scenarios to
`security-threat-model`; form mechanics to `launch`.

## Gates / floors
Floor: collecting data with no data-map row; consent bundled into
terms or pre-ticked; dark-pattern refusal; policy naming tools,
regions, or retention the build does not match; placeholder legal
text shipped unlabelled. Verify drafts against the live build
(cookies actually set, subprocessors actually called) EN+AR.
Verdict `READY` only with qualified-review sign-off recorded in
`DECISION-LOG.md`; drafts alone = `READY WITH SUBSTITUTIONS` at
best, unreviewed Arabic or unknown entity = `NOT READY`.
