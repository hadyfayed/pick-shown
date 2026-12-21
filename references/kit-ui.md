# Kit UI

## Decision

Thin localhost viewer+picker+live loop, own stdlib
(`tools/kit_ui.py`); files+CLI truth. Adopt none of 19 studied;
patterns only, no code copied.

## Provides

- One page per project, rendered from disk per request: kit root +
  version + fingerprint header, project status, findings counts
  (open / waiting-human), recommendation labelled only.
- OPTIONS axes (colors/schemas/typography/imagery) + design/mark
  as numbered cards with images, per-axis radio pick, **none of
  these** as a first-class answer, notes, explicit **Confirm**.
- Proof image grid from the project tree.
- EN/AR authored strings, `dir=rtl`, logical CSS. No runtime
  translation.
- `--export` static read-only snapshot; `--json` parsed state for
  the agent; `--fixtures` self-test.
- **Live loop (Impeccable steal, below):** `--wait` long-polls the
  journal, heartbeats presence, prints one JSON event, exits 0
  (timeout exit 3); append-only `ui-events.jsonl` (seq/id/at,
  idempotent submit, per-axis notes, settled/total/remaining),
  `ui-picks.json` latest compat, `--ack SEQ` resume (unacked
  redelivers, acked never replays; pre-journal ui-picks delivered
  once as seq 0), `--status`/`--set-status` waiting-next banner,
  `--exit-on-pick`. Page: presence dot (green agent-waiting /
  amber no-agent), settled X/Y + remaining axes, partial ≠ done,
  PRG 303 lang-preserved, friendly stale-409 echoing selections,
  live reload via same-origin `/app.js` polling `GET /state`
  (sha changed + untouched = reload, dirty = banner), selected-
  card `:has(:checked)`, focus-visible, image enlarge, per-axis
  notes, keyboard 1–9/N in a focused axis, AR axis headings.

## Flow

1. Build options, proof sheet, set `shown/shown-evidence/shown-at`
   in OPTIONS.md (inline chat presentation still counts first;
   UI supplements, never replaces shown-evidence).
2. Serve in background: `python3 tools/kit_ui.py projects/<name>`
   (loopback URL + per-run token; give the user the URL), then
   block on `python3 tools/kit_ui.py projects/<name> --wait
   --timeout 1800` — presence heartbeat turns the page dot green.
   Harness without background shells: `--exit-on-pick` serve, or
   poll `--status`.
3. User picks per axis (or none + notes), Confirm. Duplicate
   submit returns the recorded event; partial pick says so.
4. `--wait` prints the pick JSON and exits 0 (timeout: exit 3,
   re-wait or ask in chat). Agent `--ack <seq>`, reads OPTIONS.md
   pick lines, runs `tools/gate.py`, posts `--set-status working`
   / `done` with EN+AR message — UI never gates/installs/commits.
5. Stale session stamp or changed OPTIONS.md since render:
   banner + picks disabled / POST refused 409. Restart in kit
   root, re-serve. A pick can never land on unseen evidence.

Security: bind 127.0.0.1 only, random port + token (never in JS
source; `/app.js` reads it from the page URL), Host check, CSP
`default-src 'none'; script-src 'self'; connect-src 'self'`,
path containment, 64KB POST cap, atomic writes + fsync journal,
idle shutdown (state polling is the heartbeat), no external
requests/fonts/telemetry, no localStorage truth.

## Study

| # | Repo (licence) | Steal (pattern) | Reject |
|---|---|---|---|
| 1 | Superpowers visual companion (MIT) | session key, waiting/paused screen, 2–4 options | telemetry logo, Node+bash, events cleared, newest-file-wins hides stale root |
| 2 | AgentClick (MIT) | typed review payloads, wait semantics | npm server-as-truth, fixed port stale server, tunnel, no auth |
| 3 | visual-loop (MIT claim, NOASSERTION) | neutral theme tokens, local fonts | stale Superpowers fork, pre-auth, latin-only font |
| 4 | rich-decision (MIT claim, NOASSERTION) | **spec-in/result-out, explicit Confirm, token-per-run, explainer mode** | LAN by default, Mermaid CDN, LLM translate, macOS popup compile |
| 5 | variant-picker (MIT) | **per-axis flows, none+notes, compare/viewports, atomic picks, validate-on-read** | auto `git pull`, unsandboxed previews, shell on-pick, no token |
| 6 | GrillBoard (MIT) | **file-truth loop, settled/open progress, wait-answers, static fallback** | interview scope, JS session files, bulk pick-recommendations |
| 7 | perelin/visual-companion (MIT) | **loopback+key, no external resources, idle/owner exit, append-only events** | arbitrary HTML fragments, newest-fragment staleness |
| 8 | SkillDeck (MIT) | three-pane IA, filesystem auto-refresh, explicit refused states, language switch | macOS SwiftUI, marketplace/sync/usage tracking |
| 9 | chrlsio/agent-skills (MIT) | status header counts, view/decide/administer separation | Tauri/Rust/React/SQLite second truth, marketplace |
| 10 | SkillUI (Apache-2.0) | frontmatter list/detail, artefact status matrix | Wails desktop, tray/autostart/daemon, marketplace |
| 11 | AgentGate (**no licence**) | approval packet, snapshot-bound decision, audit states (concepts only) | Postgres platform, execution tokens; **do not copy** |
| 12 | smf-praxis Command Deck (MIT) | one SSE stream, Held lane, timeline, command palette | autonomous daemon, SQLite truth, spend/voice/browser control |
| 13 | OpenDesign (Apache-2.0) | numbered direction picker, sandboxed preview, CLI/UI parity | always-on telemetry, Electron/SQLite/marketplace platform |
| 14 | diffscope (MIT) | proof grid, Expected/Actual/Diff, keyboard + auto-advance, AI suggestion separate | browser-storage decisions, React build chain |
| 15 | Syngrisi (MIT) | diff grouping/filters, baseline history, cluster same-change | Mongo platform, **auto-accept/MCP accept violates human pick** |
| 16 | awaithumans (Apache-2.0) | typed decision schema, timeout-as-state, audit trail | blocking workflow engine, DB/channels, AI verifier over human |
| 17 | Viewport Console (Apache-2.0) | **fail-closed unverified⇒read-only, hash-chained receipts, scoped approve** | daemon/relay/tenants, 5-repo build, preview churn |
| 18 | Gatewerk (**AGPL-3.0**) | schema fields, suggested-vs-approved, request-changes retry (ideas only) | AGPL code, Postgres, auto-approve/timeout actions |
| 19 | Impeccable Live (browser overlay ↔ localhost helper ↔ long-polling agent ↔ source; SSE server→browser, POST browser→server, agent `GET /poll` blocks, prints one JSON event, exits; journal/ack/resume, amber presence dot, typed validation, idempotent accept receipts, expected-source hash) | **agent wake-up `--wait` one-JSON-exit, journal+ack/resume, presence heartbeat+amber dot, idempotent submit receipts, expected-sha binding (already had), live reload** | injection into the user's app, source wrappers, CSP patching, freeform steer execution, token in page JS, localStorage truth, repo scripts; SSE itself — 2s `/state` poll is enough at picker scale, no held connections |

## Later

Held lane (12), proof compare slider (14/15), hash-chained pick
receipts over the journal (17), artefact status matrix (10),
compare mode + viewport widths (5), SSE only if 2s polling ever
feels slow in host use. Each lands only if host use shows the
need; UI must never hide stale-root failure or become where
truth lives. KIT-052 closes on host serve+wait+pick+ack+gate.
