# P1 ops adoption (goal loop round 3, 2026-12-21)

Own deterministic gate `tools/p1_ops.py` first (0 LLM tokens);
OSS adopted as opt-in pinned routes at project pick, never vendored,
licence checked at pick: PostHog (MIT core, ee/ excluded, self-host
unsupported) / GrowthBook (MIT core) retention+experiments;
Opengrep (LGPL-2.1, rules unrestricted vs Semgrep Rules License),
OSV-Scanner/Syft/Grype/ZAP (Apache-2.0), Gitleaks (MIT) AppSec —
CodeQL restricted, TruffleHog AGPL fenced; dlt (Apache-2.0)/Meltano
(MIT) ingest, dbt Core/Great Expectations/OpenMetadata (Apache-2.0)
data — Airbyte/Soda ELv2 source-available fenced; Taiga (MPL-2.0) /
Odoo Community (LGPL-3.0) delivery — Plane AGPL/OpenProject GPL
copyleft human-pick only. Templates RETENTION-SUNSET,
APPSEC-COMPLIANCE, DATA-OPS, CLIENT-DELIVERY. Detector p1.* rules.
Cost A/B: `p1_ops.py cost-ab --kit` measured stage packs vs load-all
(median ratio in CHANGELOG); paired host output-cost runs still owed.
