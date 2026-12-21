# joaosantos99/figcraft-snapshot adoption (2026-12-21)

MIT, v0.8.1, tag commit
`4936ac6a69b693f3924ba986248833c4f05cf68a` (main at survey:
`6ff002d` — surveyed, not pinned; pin bumps go through
references/pin-bump-review.md). Upstream: a browser extension
(Chrome/Firefox, TypeScript/WXT) that picks an element, a whole
page, or a whole site (up to 50 pages) and pastes it into FigCraft
as editable `.fig` layers — flex/grid become auto-layout, text
stays text, inline SVG becomes vectors. An MCP agent mode
(`list_tabs` / `capture` / `capture_site` / `capture_canvas`)
saves captures as `.fig` files for agents. Adopted under the
closure rule: research ends in adoption/action (KIT-040).

**Decision: direct-use opt-in, not fold.** It is a large
TypeScript/WXT extension plus a native-messaging agent binary;
folding it would mean owning a browser extension and a `.fig`
writer the kit does not need to own. The kit fetches the pinned
release, routes to it capture-first where it fits, and keeps its
own fallbacks. In no default profile.

## Install (opt-in only)

```sh
./install.sh --extras=snapshot        # or add snapshot to a list
tools/fetch-third-party-skills.sh --extras=snapshot   # same fetch
```

Fetches both pinned v0.8.1 release assets into
`apps/figcraft-snapshot/` (gitignored, never in the kit zip),
verifies SHA-256 before extracting, and never executes upstream
code:

| Asset | SHA-256 (computed at adoption, pinned in `skills-lock.json` `apps[]` + LICENSES.md) |
|---|---|
| `figcraft-snapshot-0.8.1-chrome.zip` | `4de1a18ed8b40ffeef58771d6d85c04fef57fe030055a6f9363b0fcf9b843fc0` |
| `figcraft-snapshot-0.8.1-firefox.zip` | `caac1a5be462cca9b0c7a1a6dc4c97a7e34f51bebe7d4f39061b94a1632eb1f3` |

Extracted to `apps/figcraft-snapshot/chrome/` and
`apps/figcraft-snapshot/firefox/` (zips kept in `downloads/`).
`tools/agent_doctor.py` reports a `figcraft-snapshot` row when
installed (manifest version + both browsers); absent = opt-in not
taken, never a floor.

### Host steps (human, labelled — install.sh does none of these)

1. **Load the extension.** Store route (auto-updates; version is
   whatever the store serves, so the pin no longer binds): Chrome
   Web Store / Firefox Add-ons listing for "FigCraft Snapshot".
   Pinned route: Chrome/Chromium — `chrome://extensions`,
   Developer mode, **Load unpacked** →
   `apps/figcraft-snapshot/chrome/`; Firefox —
   `about:debugging#/runtime/this-firefox`, **Load Temporary
   Add-on…** → `apps/figcraft-snapshot/downloads/figcraft-snapshot-0.8.1-firefox.zip`
   (temporary: Firefox drops it on restart).
2. **Agent/MCP mode (optional, separate trust decision).** From a
   clone of the upstream repo at the pinned tag:
   `git clone https://github.com/joaosantos99/figcraft-snapshot`,
   check out `4936ac6a69b693f3924ba986248833c4f05cf68a`, then
   `bun run agent:install -- --chrome-extension-id <id>` (the
   extension options page shows the command with your id; Firefox
   needs no id). Then in the extension options turn on **Let AI
   agents capture pages**, and add the MCP server to your harness,
   e.g. Claude Code:
   `claude mcp add figcraft-snapshot -- ~/.figcraft-snapshot/bin/figcraft-snapshot-agent`.
   This runs upstream code (bun + a native binary) — a host step
   the human approves, never something kit install does.

## Permissions and privacy

Base permissions are `activeTab` + `scripting` only: nothing runs
on page load, no tracking, nothing sent anywhere; the capture
goes to the clipboard / a local `.fig`. Optional, asked only when
needed: `<all_urls>` (cross-site iframes; agent mode capturing any
tab) and `nativeMessaging` (talking to the local agent binary).

**Signed-in capture warning:** with agent mode on, a connected
agent can list your tabs and capture any page you can open,
**signed in as you** — account pages, dashboards, private data
included. Captures land in local files, but they contain whatever
the page showed. Turn agent mode off when not capturing, never
capture signed-in third-party pages into shared artefacts, and
treat every capture of a signed-in page as private data: local
only, never committed, never in archives/evidence.

## Routing: capture-first inventory (recreate-loop owns)

Capture is an **inventory/measurement** route, first choice when
the target is a site you own, are licensed to work on, or are
studying as a recreate reference:

1. **Own / licensed site** (client migration, redesign of your
   own product): capture element/page/site → editable layers are
   the inventory artefact; rebuild from them with own tokens,
   copy review, and gates as usual. Licence to reuse still comes
   from the client/owner, not from the capture.
2. **Recreate reference** (third party): capture is study
   material under the recreate licence fence — structure, layout
   system, spacing/type rhythm measured from real layers instead
   of screenshots. **Third-party captures are never shipped:**
   no captured copy, imagery, logos, icons, or layer trees in
   deliverables, kit scaffolds, or archives; own copy, own
   assets, fictional brand, exactly as references/recreate-loop.md
   already requires. A capture makes copying *easier*, so the
   fence matters more, not less: keep captures local/gitignored,
   graduate patterns only as own code + own words.
3. **Fallbacks when absent or it fails:** `tools/site_audit.py`
   (route/IA inventory) + `tools/style_extract.py` (measured
   style system) + manual screenshot/IA pass — the pre-snapshot
   route, still fully supported. Snapshot absence never blocks a
   recreate; say which route produced the inventory in RECREATE.md.

## Known limits (upstream v0.8.1, plan around them)

- `filter`: only `blur()` / `drop-shadow()` paste; colour filters
  (grayscale, brightness…) are dropped.
- Skewed elements, and rotated+flipped/unevenly-scaled ones,
  paste straight at their bounding box.
- `row-reverse` / `column-reverse` paste forward; `fr` grid
  tracks paste at measured pixel size (auto-layout is a snapshot,
  not responsive truth — re-derive breakpoints yourself).
- `::before` / `::after` paste as positioned boxes **without
  their text** — pseudo-element copy is invisible to capture;
  check icon-font/pseudo text manually.
- `<textarea>` text and WebGL canvases are left out; multi-layer
  `mask-image` (gradient borders) does not paste.
- Site capture caps at 50 pages, cross-site iframes only on the
  starting page, framed pages can behave differently
  (`about:srcdoc`); background-tab agent captures run slower.
- Browser-internal pages and extension stores cannot be captured.
  Safari: no agent mode.

A capture that "looks right" is still a measurement, not proof:
fidelity diff, detector, and the human-eye pass run as usual.

## Verdicts

| Piece | Decision | Why |
|---|---|---|
| Extension (pick element/page/site → `.fig`) | **Direct-use opt-in** `--extras=snapshot`, pinned release + SHA-256 | Capture-first inventory beats screenshot archaeology; big TS/WXT codebase, fold = owning an extension |
| MCP agent (`list_tabs`/`capture`/`capture_site`/`capture_canvas`) | **Direct-use, host step** (bun clone + `agent:install` + options enable + MCP add) | Runs upstream binary + signed-in tab access: human trust decision, never kit install |
| Folding capture/`.fig`-writer into kit tools | **Reject** | Duplicates upstream; kit keeps site_audit/style_extract/manual fallbacks |
| Shipping third-party captures | **Reject (licence/trademark fence)** | Study only; own copy/assets/brand or it does not ship |
| Store install as the pinned route | **Reject as pin, allow as convenience** | Store auto-updates past the pin; load-unpacked of the verified zip is the pinned route |

## Honest limits

Fetch + checksum + extraction are verified by the kit gates
(coverage drift gate pins version/flag/hashes across lock,
LICENSES, install, README, llms, recreate routing); loading the
extension in a real browser, capturing a real page, and the MCP
agent round-trip are **UNVERIFIED until a host run** (KIT-011
class). Detector/skill counts unchanged: no new skill, no new
rule — routing lives in `recreate-loop`.
