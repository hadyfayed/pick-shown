---
name: analytics
description: "Analytics: event plan, consent, tool choice, live verify. Use when measuring a product. Use launch for SEO."
allowed-tools: Read, Grep, Glob, Write, Edit, Bash
---

> **Pick Shown router** — needs kit helpers/tools/fetched rules; full kit: https://github.com/hadyfayed/pick-shown. Missing pieces? Say so, don't improvise.

# Analytics (thin router)

Human decides consent stance + tool at launch gate (Gulf market:
state data residency/retention plainly). Agent recommends, labelled.
- Event plan first: 5-10 events tied to offer (enquiry sent, call
  clicked, product viewed), names stable, no PII in properties.
- Privacy: consent banner only if tool/region requires; cookieless
  option presented; no dark patterns.
- Verify live: events fire on prod EN+AR, form success counted once,
  internal traffic excluded. Screenshot/log evidence in checks/.
- Dashboard the owner will actually open: one page, weekly cadence.
Unverified events = UNVERIFIED, never reported as numbers.
