# Proof, rivals, distribution (round 6)

Verdict: kit leads on scope (idea→product), EN/AR, human picks,
deterministic gates, cost routing. Rivals lead on distribution,
visible proof, ecosystem, host evidence. Adding scope no longer
closes the gap; proof + distribution do.

## Compare

`python3 tools/proof_dist.py compare` — rivals.json scores 0/1/2
per dimension, every score evidence-backed + as_of date, stars =
attention not quality. Our gaps: distribution, host_proof,
ecosystem. Re-verify before quoting externally.

## Distribution

`python3 tools/proof_dist.py distribution` — NOT READY while
licence (human pick), publish go-ahead, frozen hashes remain.
Tool lists blockers, never auto-closes human ones. Claim drift
(doc skill/rule counts vs tree) floors in detector proof.*.
Order: licence → publish repo/zip+checksums → host-prove
harnesses → npx skills add → thin plugins (front doors only).

## Host proof

`python3 tools/proof_dist.py host-proof --out HOST-PROOF.md`
Cold sequence compact: content sums, session, doctor, detector
summary, install dry-run, UI + upgrade fixtures. Without
`--session-mcp-roots/--session-fingerprint` from a real
in-session FigCraft call after restart: verdict HOST-PENDING,
exit 3 — never PASS. CLI handshake ≠ in-session MCP.
Paste HOST-PROOF.md back to close host-pending findings.

## Cost/slop

Proof is deterministic (0 LLM tokens): one command replaces
scattered paste-back prose. Claim-drift floor stops docs
inflating counts. Rival scores without evidence floor.
