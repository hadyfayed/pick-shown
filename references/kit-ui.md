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
  as numbered cards with images, per-axis radio pick (or
  multi/mix checkboxes + tray, below), **none of these** as a
  first-class answer, notes, explicit **Confirm**.
- **Generic axes:** `CHOICE.md` `## Axis: slug — EN / AR`
  sections are pickable cards beside the six design axes; both
  manifests may coexist, one journal, picks write back to the
  declaring manifest. Non-design decisions never borrow a
  design axis.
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

## Flow — choice contract (hady 2026-12-24)

Kit UI is the **primary** pick surface for every human pick;
chat is the recorded fallback, never the silent default.
Detector `choice.presentation` floors a recorded pick with
neither Kit UI session/event evidence nor a recorded fallback.
Legacy projects picked before the `kit-ui-*` manifest fields
existed (issue #61): an existing `ui-events.jsonl` whose pick
events cover every recorded pick is accepted as the session
evidence, no hand-backfill; a manifest recording any `kit-ui-*`
field must record all of them.

1. Build options + proof sheet in `OPTIONS.md` (design gate) or
   `CHOICE.md` (generic decision). Create the session: serve
   `python3 tools/kit_ui.py projects/<name>` in background
   (loopback URL + per-run token), screenshot the picker, and
   present **screenshot + link** to the user where reachable.
   Record `shown/shown-evidence/shown-at` (screenshot sha256) +
   `kit-ui-session: ui-events.jsonl` + `kit-ui-presented:
   screenshot <path> + link <URL, token omitted>`.
   No background shells: `--exit-on-pick` / poll `--status`.
   Kit UI unreachable (chat-only, no localhost): record
   `chat-fallback: <explicit reason>`, present options inline —
   fallback is a recorded decision, not a shrug.
2. Block on `python3 tools/kit_ui.py projects/<name> --wait
   --timeout 1800` — presence heartbeat turns the page dot green.
3. User picks per axis (or none + notes), Confirm. Every pick
   appends the session record (`ui-events.jsonl` event +
   manifest pick lines). Duplicate submit returns the recorded
   event; partial pick says so.
4. `--wait` prints the pick JSON and exits 0 (timeout: exit 3,
   re-wait; chat fallback only with the reason recorded).
   Agent `--ack <seq>`, records `kit-ui-event: seq N id <id>`
   in the manifest (options_check verifies it against the
   journal and that journal picks cover every recorded pick),
   runs `tools/gate.py`, posts `--set-status working` / `done`
   with EN+AR message — UI never gates/installs/commits.
5. Stale session stamp or changed manifest since render:
   banner + picks disabled / POST refused 409. Restart in kit
   root, re-serve. A pick can never land on unseen evidence.

Security: bind 127.0.0.1 only, random port + token (never in JS
source; `/app.js` reads it from the page URL), Host + Origin/Sec-Fetch-Site check (cross-site and opaque `null` origins refused 403 even with the token; headerless clients still need the token), CSP
`default-src 'none'; script-src 'self'; connect-src 'self'; frame-src 'self'` (sandboxed HTML previews, opaque origin),
path containment, 64KB POST cap, atomic writes + fsync journal,
session lease (token expires at idle 1800s of no authenticated
activity or absolute `--lease` 28800s even with the tab open;
unauthenticated probes cannot extend it; revoked on shutdown;
MCP lease = wait timeout + 120s), no external
requests/fonts/telemetry, no localStorage truth (draft cache
only, below).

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

## Pair preview + confirm actions (v0.15.0)

Generic pair preview: two options side by side as sandboxed
live HTML or real images, with Prefer A/B and
continue/pivot/finish confirm actions ("Done — build this").
Kit UI already had the blocking wait, journal, generic axes,
none/deal-again, labelled recommendation, EN/AR RTL and gates;
pair preview fits that files+CLI truth, own code in
`tools/kit_ui.py`:

- **Pair actual preview:** the coal preview pane shows the
  selected option (A) side by side with the next option in the
  same axis (B, wrapping). Each figure is the option's real
  image, or a **sandboxed live HTML preview** when the manifest
  row cell is an `.html`/`.htm` file: iframe
  `sandbox="allow-scripts"` (never `allow-same-origin`), served
  through the existing `/asset` containment, page CSP gains
  `frame-src 'self'`, and the HTML asset is served with a
  `sandbox allow-scripts` CSP so it is an opaque origin even
  opened directly — preview code can run but can never reach
  the picker page or its token. **Prefer A / Prefer B** sets
  the corresponding radio and updates the preview. EN/AR.
  Preview refs parse in every form agents write (bare path,
  backticked, markdown image/link, gif) — a non-bare ref previously
  showed no preview and escaped the preview-bytes hash binding
  (KIT-106). Cards also carry the option's actual image as a
  thumbnail; a referenced-but-missing preview file renders as
  no-preview, never a broken image.
- **Confirm actions:** three submit actions — `continue`
  (Next batch), `pivot` (Pivot direction), `finish`
  (Done — build this). The action is validated server-side
  (anything else = 400, nothing recorded), stored in the
  journal event, written as a `kit-ui-action:` line in the
  manifest(s) that received picks, and carried by the
  `--wait` JSON. Default is `finish`, so existing
  `apply_pick` callers and pre-action journals are unchanged.
  The agent reads the action: continue = deal the next batch
  on this axis, pivot = re-deal in a new direction (notes say
  why), finish = build the pick and gate it.

## Multi-pick / mix tray (hady pick 2026-12-29, option 1; KIT-120)

A user may like 2 or 3 options, or a mix (hero of 2, colors of
3). Opt in per axis with a declaration under its heading —
default single is unchanged:

```markdown
## Design options
<!-- kit-ui: mode=mix max=3 parts=hero,navigation,colors,typography -->
```

`mode=multi` = checkboxes, pick a set; `mode=mix` adds parts.
The axis renders checkboxes (none stays exclusive) + a sticky
**mix tray**: live recipe (`2 + 3`), take-from selects per
declared part, Confirm mix (action `continue` — the agent
renders/merges the actual mix and re-presents before `finish`;
an image mix cannot recompose in-browser, so finishing on an
unpreviewed mix is never the silent default). No-JS form still
submits (native checkboxes/selects); Alpine enhances the tray
(recipe, max toast, part options limited to the picked set,
draft/live-update preserve sets + part selects). EN/AR strings.

Manifest + journal (additive, old consumers keep working):

```
design-pick: 2+3
design-mix: hero=2 colors=3 typography=2
{"picks": {"design": "2+3"}, "pick_sets": {"design": [2, 3]},
 "mixes": {"design": {"hero": 2, "colors": 3}}}
```

Server validates: distinct, 1..max, every member a shown row,
none alone, mix parts declared and sources inside the picked
set — invalid = 400, nothing recorded. Hash binding already
covers every row's preview bytes, so a mix authorizes exactly
the artifacts shown. Gates (`options_check`): set members,
declared mode/max, mix sources/parts floor; journal coverage
compares sets (`pick_sets`, legacy `"2"` = `{2}`, pre-multi
journals and the #61 legacy path keep passing). Generic
CHOICE.md axes declare the same comment under `## Axis: slug`.
Themes/colors/typography by configuration stays cross-axis:
each axis picks (or mixes) independently and writes its own
pick line — no duplicate config state. Fixtures: kit_ui 88/88,
options_check 57/57; Mac host + native Arabic UNVERIFIED.

## MCP wrapper (tools/kit_ui_mcp.py)

MCP-native harnesses present picks without shelling to `--wait`:
stdlib stdio JSON-RPC server, declared as `kit-ui` beside
`figcraft` in every shipped harness config (.mcp.json,
.cursor/mcp.json, .gemini/settings.json, opencode.json,
.codex/config.toml, .grok/config.toml; references/clients.md).
Restart the session after install/update — MCP registers at
session start. Tools:

- `present_options(project, timeout_seconds=1800, since_seq?,
  lang?)` — starts the same loopback picker (token/CSP/sandbox
  unchanged; multi/mix axes included), announces the URL via
  logging + progress notifications, blocks on the same journal
  wait as `--wait`, returns the pick event
  (picks/pick_sets/mixes/action/notes/seq) or
  `{status: timeout}`. Never fabricates a pick.
- `present_pair(project, axis, option_a?, ...)` — same, with the
  pair actual preview opening on A vs next-in-axis (wrap);
  preselect is presentation only, journal untouched until the
  human Confirms. Sandboxed HTML stays sandboxed.
- `pick_status(project)` — non-blocking progress/picks/seqs/
  latest event + active presentation URL while a present call
  is blocked (parallel call).
- `ack_pick(project, seq)` — same ack/resume as `--ack`.

Cancel (`notifications/cancelled`) stops the wait, sends no
response for that request, leaves journal + manifest untouched.
Timeout likewise records nothing; re-present, or chat only as
recorded chat-fallback. Stale kit session refuses up front.
Manifest must already declare numbered axes — the wrapper never
authors options. Fixtures: `tools/kit_ui_mcp.py --fixtures`
(handshake, tools/list, pair roundtrip, timeout, cancel,
malformed input, real stdio subprocess). Host harness run
UNVERIFIED (KIT-101).

## Later

Held lane (12), proof compare slider (14/15), hash-chained pick
receipts over the journal (17), artefact status matrix (10),
compare mode + viewport widths (5), SSE only if 2s polling ever
feels slow in host use. Each lands only if host use shows the
need; UI must never hide stale-root failure or become where
truth lives. KIT-052 closes on host serve+wait+pick+ack+gate.

## Design: Mix A (hady pick 2026-12-24)

Instrument coal sidebar (project/status/settled/presence) +
Atelier paper editorial numbered cards + coal actual-preview
pane: selecting an option swaps its real image/content, meta
(layout/changes/states/risk) and confirm label live. Motion
reveal/preview, prefers-reduced-motion, EN/AR RTL, stacks
<=820px. Provenance: components/proof/kitui-mix-a/.
Navigation 2+3 mix (hady pick 2026-12-28, after "Ui kit is hard
to navigate... add alpine.js"): command rail in the sidebar
(axis TOC, settled/open marks, `/` jump search, scrollspy) +
focus stage on the preview pane (axis tabs, options filmstrip
with actual thumbnails, arrow keys flip the pair, RTL-aware) +
sticky confirm bar naming the next open axis; settled axes
collapse to a summary line. Alpine.js CSP build 3.17.6 (MIT)
vendored pinned in `tools/assets/`, served same-origin
`/alpine.js` behind the same token/Host/Origin checks — no CDN,
no `unsafe-eval`, CSP unchanged. No-JS fallback: rail links are
anchors, sections render expanded, the form POST is untouched;
Alpine enhances navigation, never gates the pick. Export stays
script-free (static tabs/filmstrip).

Alpine foundation (hady 2026-12-29, slice A): ONE Alpine CSP
component owns all page state — pair preview/Prefer, presence,
dirty/stale, `x-for` tabs/filmstrip (static stage remains the
no-JS/export render). Draft picks+notes autosave to
localStorage keyed by `options_sha` and restore on reload
(cache, never truth; pruned to 5/7 days, cleared after a
recorded pick). Options changing on disk update in place:
rail/main/preview are swapped from a fresh server render and
re-inited, preserving picks, notes, scroll, filters and
collapsed axes — no morph plugin (deferred with an Apply
banner while typing; reload banner is the fallback). Cmd/Ctrl-K
jump palette over axes+options; filters hide-rejected /
only-unsettled / search (cards too); `?` shortcuts overlay;
roving-tabindex tabs (`role=tab`, `aria-selected`) and
filmstrip, arrow/Home/End, focus return from overlays;
`x-transition` motion honouring `prefers-reduced-motion`; live
sidebar progress; autogrow notes, rail note dot, unsaved
indicator; toast + compact-density / light-backdrop toggles
persisted in localStorage. Alpine CSP forbids expressions on
`<iframe>`, so the sandboxed preview frame is painted from
component state. Fixtures 77/77; headless-Chromium proof
18/18 EN/AR/mobile; Mac host UNVERIFIED.

Design picks (hady 2026-12-29, "go with recommendations",
KIT-124; Mix A coal `#14161a` / paper `#f3efe6` / red
`#d63a2f`, Georgia serif + red italic):

- **A1 confirm bottom sheet.** Any Confirm (preview actions,
  confirm bar, mix tray) opens a bottom sheet over the dimmed
  stage first: per axis the pick(s), axis + verdict notes,
  short preview hashes, Reopen (jumps to that axis). An open
  axis is named and **Done (`finish`) is blocked** until it
  settles; `continue`/`pivot` partial confirms stay allowed.
  Esc/back records nothing — only the sheet's confirm submits
  the same hash-bound POST. No-JS submits directly as before.
- **B1+B2 lightbox.** Enlarge (card link or pair button) opens
  the lightbox on the current A/B pair. Default **B1 drag
  wipe** (pointer drag, ←/→, range slider; B revealed from
  inline-end, RTL-aware). Toggle **B2 synced side-by-side**:
  synced zoom (−/+) and pan, hold Space (or press-hold Blink)
  to blink-compare. Actual-size and backdrop toggles, Prefer
  A/B, focus trap + return, Esc closes. Live HTML previews
  stay sandboxed iframes painted from state.
- **C2 loser tray + verdicts.** A sticky coal tray under each
  axis asks once, for every non-picked option: verdict chips
  (keep/kill/pin/none) + a note ≤280 chars; stamps appear on
  the cards (KEEP·PICKED / KEPT / KILLED / PINNED FOR NEXT
  BATCH) and notes are shown back in the A1 sheet and the F3
  export. Verdicts are **written on confirm only** (never on
  click/hover; unconfirmed axes stay draft) as journal rows
  `{axis_id, option_id, verdict: picked|keep|kill|pin|none,
  note≤280, preview_hash, batch_id, ts}` for every option of
  each confirmed axis; picked options are forced `picked`,
  a note over 280 or a verdict for an unshown option refuses
  the whole confirm (400, nothing saved). Agent semantics:
  **`kill` + note ⇒ do not re-deal that direction next batch
  without addressing the note; `pin` ⇒ carry that option into
  the next batch / B pair verbatim (same preview hash), do
  not regenerate it; `keep` (not picked) ⇒ survives as an
  alternate; `none` = unjudged, draw no inference.** Empty
  note is valid. Latest verdict per option wins across
  batches for stamps/export.
- **D2+D1 mobile (≤820px).** Coal top bar with hamburger;
  the preview becomes a bottom sheet (grab handle expands to
  full) above the sticky filmstrip + fixed confirm bar, so
  confirm never scrolls away. ☰ opens the command rail as a
  drawer from inline-start (left EN, right AR) with search,
  axis TOC and settled state; backdrop/Esc/link closes it,
  focus returns to the hamburger.
- **F3 export (default).** `--export FILE.html [--lang en|ar]`
  is native `<details>` per axis + print stylesheet, **0 KB
  script**, pair shown stacked, verdicts/notes/hashes frozen
  from the journal, all text escaped. **F1** inline-Alpine
  read-only snapshot (expand/collapse-all + wipe) exists only
  behind the explicit `--interactive` flag: the vendored
  Alpine CSP build + a static component are inlined, no
  user/agent text ever enters the script (a note containing
  `</script>` stays escaped in the body, fixture-proven),
  no submit, no network.

EN/AR authored strings, RTL logical properties,
reduced-motion, aria-expanded/selected/pressed throughout.
Server POST, hash-bound picks, Origin checks, CSP
`script-src 'self'` and the no-JS expanded form are
unchanged. Fixtures kit_ui 100/100; Mac host + native Arabic
UNVERIFIED.
