---
name: quality-gates
description: "Pre-launch gates: a11y, RTL, perf, security, SEO, harness evidence. Use before launch. Use frontend-code-review for code."
allowed-tools: Read, Grep, Glob, Write, Edit, Bash
---

> **Pick Shown router** — needs kit helpers/tools/fetched rules; full kit: https://github.com/hadyfayed/pick-shown. Missing pieces? Say so, don't improvise.

# Quality gates (thin router)

Run, don't assert. Evidence in projects/<name>/checks/.
- Visual/a11y/RTL: tests/ Playwright+axe matrix EN/AR x theme x
  viewport; baselines from pinned env only; contrast floors.
- Visual acceptance (`tools/visual_qa.py`, local only): `compare`
  baseline vs candidate (boxed regions, ignore clocks/ads, diff
  budget); `triage` pixels-first (within allowance PASS, no model
  call; above, NEEDS-REVIEW packet, fail-when-unsure); text over
  photo/gradient heroes: `contrast IMAGE --fg #rrggbb` on the
  background region (p5, not mean); journeys JSON/YAML -> Playwright
  semantic locators (`compile`); broken selectors healed unique or
  uncertain (`heal`); trace.zip/HAR root cause -> ACCEPTANCE.md
  (`proof`) — a 5xx is not a flaky locator.
- Perf: budget stated at intake (e.g. LCP/CLS/JS KB), measured on
  preview URL, mobile profile; regressions block launch gate.
  Static sites: `tools/axe_perf.py SITE PAGES...` (axe WCAG A/AA +
  LCP/CLS/weight budget, local proxy labelled, fail-closed).
- Security: headers, no client secrets, spam/rate-limit, deps, HTTPS.
- SEO basics: titles/meta/OG/canonical/hreflang EN+AR, sitemap,
  robots; verified in rendered HTML, not source intent.
- Arabic: references/arabic.md; UNVERIFIED until reviewer.
Floor = NOT READY. Unrun = UNVERIFIED, named.

Engineering: detector N+1/complexity; references/engineering-principles.md.
Opt-in `--extras=superpowers`: obra subset in
`vendor/superpowers/`; kit gates win, no bootstrap.
