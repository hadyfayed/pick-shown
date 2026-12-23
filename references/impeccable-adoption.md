# pbakaus/impeccable adoption (2026-12-23, KIT-085)

Apache-2.0, v4.13.20, pinned
`bf2be0d5187b1779a2596b2237682f244050baff`.
Upstream: <https://github.com/pbakaus/impeccable> (official repo,
Paul Bakaus; `LICENSE` checked — Apache License 2.0; `NOTICE.md`
carries third-party attributions, incl. MIT platform-design-skills
distilled into `ios.md`/`android.md`). Hady approved adoption
2026-12-23. Surveyed under the closure rule: research ends in
adoption/action, never research-only.

**Decision: rules-only playbooks via the design-review wrapper.**
Impeccable is one skill with verb commands (critique, audit,
polish, bolder, quieter, distill, typeset, layout, animate,
harden, adapt, clarify, shape, live, …), reference playbooks per
verb, a deterministic detector engine, hooks, and a Live browser
loop. The kit already owns critique routing (design-review),
canvas design (figcraft-design), deterministic gates
(tools/detector.py `slop.*`/`layout.*`/`design-qa.*`), and shown
options (proof_sheet/kit_ui). What the kit lacked was
Impeccable's verb vocabulary and per-verb playbook depth — that
is what is adopted. Its executable half is not.

## Verdicts

| Upstream piece | Decision | Why / where it landed |
|---|---|---|
| `skill/reference/*.md` (44 playbooks: critique + rubric, audit, polish, craft-floor, modes, verbs, live, hooks, ios/android) | **Direct-use, fetch-on-install** | Sparse fetch of `skill/reference` only, rules-only, into `design-review/vendor/impeccable/reference/` in every mirror + upstream `LICENSE` + `NOTICE.md`. Lock `pbakaus-impeccable`, Apache-2.0, frozen computedHash recorded from the reviewed tree. Profiles: design / marketing-site / all (not core — core stays lean). Load one playbook per verb, never the whole tree. |
| Verb vocabulary (bolder/quieter/distill/typeset/layout/harden/…) | **Adopt (routing)** | design-review wrapper maps each verb to its playbook + the kit owner that still wins (motion-design for animate, copywriting-voice for clarify, i18n-qa/quality-gates for harden/adapt RTL). Detector vocabulary: upstream `<!-- rule:<id> -->` markers are read as finding ids in reports, never as kit detector rules. |
| `skill/SKILL.src.md` (entry skill, `allowed-tools: Bash(npx impeccable *)`, setup runs the launcher) | **Reject (not fetched)** | It instructs executing the upstream binary on load and would register a second design trigger beside design-review/figcraft-design. Routing is AGENTS.md + the wrapper. |
| `skill/scripts/` (launcher `impeccable`/`impeccable.cmd` exec'ing a platform binary, `live-browser*.js` page injection, screenshot bundle, font fetch) | **Reject (never fetched/run)** | Kit rule: upstream code never executed at fetch or load; no opaque binaries, no `npx impeccable`, no auto-update. The launcher also falls back to `~/.impeccable/bin` and PATH binaries — unpinned execution. Deterministic class stays own-code: tools/detector.py. |
| Hooks (SessionStart / PostToolUse Edit\|Write / Stop running the binary; consent in `.impeccable/config.local.json`, auto-repair of hook manifests) | **Reject (never installed)** | Kit hooks are SessionStart-only and kit-owned; a second hook suite editing harness config = drift and two verdicts. `reference/hooks.md` is fetched as documentation of what was rejected, not as instructions to wire it. |
| Live loop (localhost server injecting `live-browser.js`, variant generation in-page, accept/discard polling) | **Adopt method, reject runtime** | The loop shape — variants in the real page, user picks, accepted variant baked to semantic code — runs through kit routes: proof_sheet/kit_ui numbered options shown inline, pick-by-number, then design2code/tokens. Upstream live server/binary never runs under the kit. A human who already runs Impeccable Live themselves may keep doing so outside the kit; picks still follow the selection rule. |
| Detector engine (deterministic anti-slop rules in the binary) | **Reject runtime, steal vocabulary** | Kit detector already floors the slop cluster own-code with fixtures; running a second engine beside it gives two verdicts. Upstream rule ids/names may label findings in a critique report; kit `slop.*` floors decide readiness. |
| Pro/Team upsell, usage-question consent flow, update checks | **Reject** | No telemetry/upsell in kit installs. Wrapper override: never suggest Pro, never run the usage/update flow. |
| `skill/agents/*.md`, pi/hermes/dsh plugins, extension, vscode, cli, crates | **Reject (not fetched)** | Harness-specific runtimes and subagent definitions duplicate kit owners; sparse fetch excludes them. |

## Census dedupe (use-existing wins)

Impeccable is widely installed standalone, so duplication is the
expected case, not the exception (KIT-081 census concept):

- Census first: if the harness already has an `impeccable` skill
  (project or user skills root), record **use-existing** in
  ROUTING.md/SKILL-CENSUS and do not fetch the vendor copy —
  the wrapper still governs selection, EN/AR, and licence fences.
- `tools/fetch-third-party-skills.sh` enforces the same check at
  install: a standalone `impeccable` skill in a mirror skills
  root or `~/.claude|~/.agents|~/.codex|~/.grok/skills` skips the
  vendor fetch with a use-existing log line
  (`KIT_IMPECCABLE_FORCE=1` overrides deliberately).
- Never pull a second copy to "have the kit version": pull =
  delta only.

## Overrides (wrapper wins, always)

Recorded in `skills/design-review/SKILL.md`: selection is the
user's eye — numbered options shown inline, recommendation
labelled only, consultation-first (colors/schemas/typography/
imagery) — beats any playbook prescription, including upstream
decision-page and variant flows; EN/AR parity, authored Arabic,
and RTL mirroring beat upstream examples (adapt/harden playbooks
are read through i18n-qa + references/arabic.md; upstream has no
Arabic/RTL depth, so kit gates decide); licence/trademark —
Apache-2.0 attribution travels (`LICENSE` + `NOTICE.md` in the
vendor tree), the Impeccable name/marks are upstream's, never a
client identity, and ios/android playbooks carry their MIT
distillation notice; upstream scripts/hooks/live runtime are
never executed, at fetch or later, without a fresh human
decision + code review at a new pin.

## Gate calibration found en route

`tools/skill_budget.py --gate --rules-only` first blocked the
reference tree with 8 CRITICALs, all false positives on
inspection: `<!-- rule:<id> -->` detector-vocabulary markers and
a `<!-- SEED: … -->` template comment read as hidden
instructions, and a `http://127.0.0.1:5173` dev URL read as an
exfil endpoint. The scanner now strips rule-marker/SEED
comments before the hidden-comment check and exempts loopback
IPs from exfil-endpoint; real hidden instructions and non-loopback
IP endpoints still floor (fixtures in skill_budget.py). HIGH
findings that remain (hooks.md agent-config edits, unpinned npx
mentions in doctor/hooks playbooks) are documented rejections
above — reviewed, never followed.

## Honest limits

Rules-only adoption loses the upstream detector engine and Live
runtime by design; kit detector + proof routes are the
substitutes and are not claimed equivalent. Fetch is
fixture/dry-run verified here; first reviewed host fetch +
`--frozen` verify on hady's Mac closes KIT-085. Pin bumps are
human diff review only (references/pin-bump-review.md) —
upstream moves fast (v4.13.20 at pin), so expect frequent bumps.
