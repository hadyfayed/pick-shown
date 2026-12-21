# Goal loop report — rounds 1–8 (2026-12-21)

Mandate (hady): best kit at what it does, any skill/OSS anywhere,
most cost-effective, fraction of LLM cost, no slop/limitation.
Human picks, licence fences, EN/AR, pinned fetch never vendored.

## Layers: before / beside / after / meta

| Layer | State after loop |
|---|---|
| Before idea→product | idea assessment, validation execution (Wilson/interview), finance+GTM unit/runway/TAM |
| Core | intake→inventory→strategy→copy→identity→design (canvas+design2code)→code (spec/factory lane)→launch |
| Build depth | backend/auth RBAC/reset/jobs/audit, mobile Expo/offline, desktop Tauri, API compose, commerce, event-media attendee/studio |
| Beside | legal/privacy, pricing, Gulf/ZATCA formats, AppSec/compliance, data ops, placeholder services registry |
| After | retention/sunset, observability, support, client delivery SOW/invoice, operate cadence |
| Meta | workspace architecture (ICM), Kit UI picker live loop, cost ledger, proof/distribution, rivals matrix, gallery |

Remaining layer gaps are human/host, not machinery: licence/publish,
frozen hashes, Arabic reviewer, KIT-039 apply+restart+MCP rebind,
store/payment/ZATCA providers, paired host output-cost A/B.

## Cost — honest numbers

- Context: stage pack ~4,983 tok vs load-all 126,095 = 3.95%;
  cost-ab median ratio 0.0298 (97% context saving, 7 stages).
- Paired vs disciplined baseline: SIMULATED median 0.4508,
  p95 0.9509 — never quote as host saving; host A/B still owed.
  Vs disciplined baseline plausibly cost-neutral to +20–40%,
  buying repeatability/launch completeness/human picks.
- Deterministic offload is the real fraction-cost win: detector,
  design2code, fc_patch, finance/Gulf/P1 calculators = 0 LLM tok.
- Round 8 detector: full kit 2.69s (jobs=4) vs 2.97s (jobs=1);
  `--changed` 248ms wall, `--edit` 48ms wall on this VM.
  Scoped verdicts are labelled, never full-pass claims.

## Slop audit

- Detector 144 rules, kit target 0 floor; 96–97 reflex are mostly
  eng.complexity in own tools — recorded, not hidden; complexity
  is the kit's own slop debt and the next prune target.
- False-pass classes fixed across loop: empty-dir PASS, apps/
  blind spot, dead-loop artefact checkers, kit-mode spoof,
  fake options READY, forgeable doctor, symlink upgrade overwrite.
- Taste remains human: checker-clean ≠ good; options shown
  numbered, recommendation labelled only, nothing auto-commits.

## Detector incremental (round 8)

`detector.py TARGET --changed [REF]` git changed+untracked →
checker subset by input intersection; `--edit FILE...` edit-time
fast subset, summary implied; `--timing` wall+group ms;
`--jobs N` parallel checker groups (default 4). Report carries
`mode`+`changed_files`+`timing_ms`; scoped pass ≠ project pass,
full detector remains the gate at stage boundaries.
