# Security

Report vulnerabilities privately via GitHub Security Advisories
(repo > Security > Report a vulnerability), never a public issue
with exploit detail. Include version, harness, reproduction, impact.

Supply chain: third-party skills/apps are pinned + checksum-verified
at install, rules-only, upstream code never executed on fetch.
Secrets live in `.env`/secure flows only, never in repo/chat.
