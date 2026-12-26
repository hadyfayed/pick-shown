# Entry points & flows — registry

Single map of every way into Pick Shown and where each route exits.
Machine registry: `references/entry-flows.json`; gate:
`python3 tools/entry_flows_check.py` (ids unique, every entry has
flow+exit+error path, this file and both Flows pages name every id,
≥5 Mermaid diagrams, every gap has a status). Slice B inventory;
detector/CI wiring is parent integration.

## Entries

| id | Entry | Trigger | First step | Exit | Owner doc |
|---|---|---|---|---|---|
| `pages-home` | Pages home (story → install) | Visitor lands on GitHub Pages | Read grievance→method→proof→join; pick install command | Installed kit folder | `docs/_src/index.page.html` |
| `pages-explore` | Pages explore: catalog/skills/pulled/tools/search/gallery/proof/plugins | Visitor compares capability before installing | Open catalog/skills/pulled/tools/search/gallery/proof/plugins | Decision to install (or leave informed) | `docs/_src/catalog.page.html` |
| `readme-llms` | README / README.ar / llms.txt (agent map) | Human or agent arrives via GitHub | README for humans; llms.txt map; AGENTS.md is the contract | Correct install/intake route | `README.md` |
| `get-sh-oneliner` | One-liner get.sh (pinned release) | curl the pinned get.sh from the release tag | Inspect first or --dry-run, then run with --profile | Kit folder installed, session restart next | `get.sh` |
| `clone-install` | Clone + install.sh (profile pick) | git clone, then ./install.sh --profile=<pick> | Choose profile (core default, never all-on); --dry-run previews | Installed kit; restart agent in kit root | `install.sh` |
| `release-zip` | Release zip (full, self-contained) | Download pick-shown-<version>.zip + SHA256SUMS | Verify archive hash out-of-band before extracting | Installed kit from archive alone | `references/cold-path-proof.md` |
| `release-lite-plugins` | Release lite zip + plugins pack | Lite zip (no plugin binaries) or plugins.zip asset | Lite: install as full; plugins: import manifests in FigCraft | Kit without plugin binaries, or plugins imported | `tools/make_release.py` |
| `upgrade-rollback` | Upgrade / rollback (kit-upgrade.py) | New release while a live kit folder exists | Terminal only: kit-upgrade.py check --archive --sha256 <out-of-band> | Live folder on new version, projects preserved | `kit-upgrade.py` |
| `quickstart` | Quickstart (doctor → intake → first artefact) | python3 tools/quickstart.py after install | Answer intake prompts (or --yes --name --idea --path) | Stamped project + exact next prompt | `tools/quickstart.py` |
| `harness-session` | Harness session start / doctor / stale restart | Open kit root in Grok/Claude/Cursor/Codex/Gemini/OpenCode/Muse | tools/agent_doctor.py --harness <name> + session_start.py --check | READY session, or restart instruction | `AGENTS.md` |
| `idea-intake` | Idea intake (unvalidated → path pick) | One-line idea/brief, nothing exists yet | templates/IDEA-ASSESSMENT.md, then path options with trade-offs | Stamped project + emitted install command | `references/brief-upscale.md` |
| `existing-project-scan` | Existing project scan / entry states | Anything already exists: code, design, site, brand, handover | tools/project_scan.py PATH --write (or --url / --reference) | ENTRY-STATE.md routing to the right stage | `references/entry-states.md` |
| `recreate` | Recreate / benchmark loop | Human picks a reference target to rebuild as capability test | Score target, stamp RECREATE.md (project_init --recreate) | Kit improvements + labelled proof, never shipped as target | `references/recreate-loop.md` |
| `skill-census-routing` | Skills census + routing (ROUTING.md) | Before routing or pulling any skill at a stage | tools/skill_census.py <proj> --stage S --write | Delta-only pulls; every skill used/N-A/deferred with evidence | `references/skill-census.md` |
| `stage-gates-detector` | Stage gates + detector (Floor/Reflex/Finish) | Each stage checkpoint, or any artefact audit | tools/gate.py projects/<name> --stage <stage>; detector.py <target> --summary | READY / WAITING-HUMAN / NOT READY verdict | `tools/gate.py` |
| `design-cycle` | Design cycle (consult → options → pick → canvas) | Copy approved; identity/art-direction/design stage | Consult colours/schema/typography/imagery as separate axes first | Picked design at exact fidelity with rendered proof | `AGENTS.md` |
| `design2code` | FigCraft canvas → design2code + tokens | Picked screens need production code | design2code plugin + token-binder; tokens compile to framework theme | Token-bound code in the picked stack | `figcraft-plugins/design2code` |
| `kit-ui-picker` | Kit UI numbered picker (localhost) | Any human pick ready: design OPTIONS.md or generic CHOICE.md | MCP kit-ui present_options/present_pair (blocks for human Confirm) or serve tools/kit_ui.py projects/<name>, present screenshot+link, agent blocks on --wait (chat = recorded chat-fallback only) | Recorded pick event (ui-events.jsonl) the agent acts on | `references/kit-ui.md` |
| `vc-pc-decision` | VectorCraft/PhotoCraft agent decision | Vector/raster job: trace, mark cleanup, PSD, batch assets | Human opts in at intake (--artcraft=...); wrappers vc_ops/pc_ops | Asset + ops-manifest with engine labelled | `references/artcraft-ops.md` |
| `plugins-install-verify` | Plugins install / verify | User wants design-lint/token-binder/design2code/redraw/Tidy/Swatch | python3 tools/plugins.py verify, then import manifest in FigCraft | Working plugins, shipped vs build-required honest | `plugins.json` |
| `cli-tools-search` | CLI tools + catalog search by need | 'I need a logo/checkout/Arabic QA' without reading the catalog | python3 tools/catalog_search.py "<need>" (top 5, exact next step) | Right tool/skill with its command | `tools/catalog_search.py` |
| `github-pr-ci` | GitHub PR / CI (validate, install-matrix, visual) | Branch pushed / PR opened against pick-shown | Draft PR while parallel work runs; push once ready | Merged main, Pages redeploy | `references/ci.md` |
| `release-publish` | Release publish (prepare → tag → assets) | Maintainer cuts a version (Sidra owns versioning) | sh tools/publish.sh --prepare; make_release builds archives + sums | Tagged release whose one-liner verifies the uploaded archive | `references/versioning.md` |
| `host-proof` | Host proof (cold path on a real machine) | New host / new zip must prove itself cold | tools/host_proof.py --cold ZIP --work DIR [--install] | PASS only with real restarted-session MCP roots+fingerprint | `tools/host_proof.py` |
| `launch-operate` | Launch → operate (go/no-go, incident, rollback) | Code stage done; deploy/launch/operate routers | quality-gates → deploy → launch/analytics; human go/no-go | Live product with runbook/incident/support artefacts | `references/operate.md` |
| `error-recovery` | Error / rollback paths (cross-cutting) | Any entry fails: stale, floor, checksum, 409, red CI | Read the verdict verbatim; follow its single next step | Recovered state with evidence, or honest UNVERIFIED | `AGENTS.md` |

## Flow nodes & error paths

| id | Nodes | Error path |
|---|---|---|
| `pages-home` | land → story → proof → install-cta → get.sh-or-clone | No JS/motion: content still readable; install command is plain text |
| `pages-explore` | explore → catalog → pulled → proof → plugins → install-cta | Stale counts floor in CI via derived site data; dead links caught by pages crawl |
| `readme-llms` | readme → llms-map → agents-contract → install-or-intake | Arabic README is a labelled stub pending native review; never treat as full parity |
| `get-sh-oneliner` | fetch-get.sh → dry-run-plan → verify-sha256 → extract-prevalidate → install.sh → quickstart | SHA mismatch / non-empty dir / unsafe archive entry: refuse, extract nothing (fail closed) |
| `clone-install` | clone → profile-pick → figcraft-fetch-verify → skills-fetch-pinned → census-delta → stamp-session | Missing python3/git or checksum fail: stop, no sudo, nothing system-wide, idempotent re-run |
| `release-zip` | download → verify-out-of-band → extract-temp → install.sh → doctor | Hash from inside the zip proves nothing about origin; mismatch = do not extract over live |
| `release-lite-plugins` | download-lite-or-plugins → verify-sums → install-or-import → plugins-verify | Lite has no figcraft-plugins binaries by design; build-required plugins never claimed shipped |
| `upgrade-rollback` | check → apply → preserve-projects → reinstall → restart-session → rollback-if-needed | Never unzip over live, never upgrade mid-session; rollback restores backup |
| `quickstart` | doctor → intake-prompts → stamp-project → first-artefact → next-prompt | Doctor FLOOR: scaffold only, labelled; restart in kit root before agent work |
| `harness-session` | open-kit-root → session-stamp → doctor → mcp-roots-check → ready-or-restart | STALE/missing MCP = restart in kit root only, no intake; CLI fallback is UNVERIFIED |
| `idea-intake` | idea → assess → brief-upscale → path-options → human-pick → project-init-stamp | Thin brief: upscale with labelled assumptions/placeholders, never invent facts |
| `existing-project-scan` | scan → entry-state-md → primary-state-plus-tags → depth → human-confirm → entry-stage | Refuses overwrite (exit 3); secrets noted by name only; repo URL cloned first, then scanned |
| `recreate` | pick-target → score → licence-fence → rebuild-own-copy-assets → measure-gaps → fix-kit-root | Own copy/assets/fictional brand only; captures study-only; recreate_check floors fence breaches |
| `skill-census-routing` | inventory-roots → census-decisions → use-existing-or-kit-or-pull → routing-md → stage-pack | Conflict/duplicate roots recorded, never silently deleted; blank ROUTING.md floors |
| `stage-gates-detector` | stage → gate-checkers → detector-rules → human-pick-or-fix → present-gate | Floor blocks readiness; WAITING-HUMAN is not a pass; agent never self-waives |
| `design-cycle` | axes-consult → options-shown-numbered → human-pick → figcraft-canvas → png-proof → present-gate | None-of-these = change method, not another blind round; paths are not shown options |
| `design2code` | canvas → tokens → design2code → frontend-review → detector | Canvas required or human waiver; undefined tokens/div-soup caught by frontend lint |
| `kit-ui-picker` | serve-loopback → numbered-cards → pick-or-none → confirm → journal-event → agent-ack | Stale manifest: picks disabled / 409; timeout exit 3 = re-wait; pick without session evidence or recorded fallback floors choice.presentation |
| `vc-pc-decision` | job → app-present-and-pinned → vc-or-pc-op → fallback-vtracer-pil-code → manifest | No app: labelled degraded fallback or exit 2 writing nothing; unpinned refused unless labelled |
| `plugins-install-verify` | registry → verify → import-manifest → use-in-canvas → package-pack | VC/PC WASM is build-required (Rust wasm32), GUI UNVERIFIED; never claimed shipped |
| `cli-tools-search` | need → catalog-search → ranked-skill-tool-ref → run-tool → fixtures | No hits exit 1: fall back to tools/search.py full-text |
| `github-pr-ci` | branch → draft-pr → ci-validate → install-matrix → visual-axe-rtl → review → merge-green-only | Red CI root-caused same cycle; never merge red or mask a broken user path |
| `release-publish` | version-bump → build-archives → pin-get-sha → tag → release-assets → freshness-check | Release drift (site ahead of installable) floors via release_freshness; prepare-only never publishes |
| `host-proof` | unzip-alone → verify-sums → upgrade-copy → real-install → mcp-handshake → ui-pick-roundtrip → host-proof-md | Stdio-only = CLI-ONLY, verdict HOST-PENDING exit 3; step failure FAIL exit 1 |
| `launch-operate` | quality-gates → deploy → forms-tested-live → go-no-go → operate-cadence → incident-rollback | Rollback/backup-restore proven by drill or UNVERIFIED; never claimed unmeasured |
| `error-recovery` | failure → labelled-verdict → single-next-step → restart-or-rollback-or-fix → re-verify | No silent retry loops, no self-waive, no upgrading UNVERIFIED by optimism |

## Missing entry points / flows / nodes (ranked)

| id | Gap | Severity | Status | Evidence | Proposed node | Blocks |
|---|---|---|---|---|---|---|
| `missing-uninstall` | No uninstall / remove entry | high | open | install.sh 'never deletes'; no doc removes figcraft/, apps/, vendor/, .venv, session stamp | Documented remove flow listing exactly what to delete, projects preserved | `clone-install` |
| `missing-windows-wsl` | No Windows / WSL entry | high | open | Prerequisites say macOS or Linux only; no WSL path or explicit unsupported page | WSL2 route or labelled unsupported node at install entry | `get-sh-oneliner` |
| `missing-ar-parity` | Arabic site/README parity incomplete | high | partial | docs/_src/ar has index/catalog/proof/pulled (+flows now); no ar skills/tools/search/gallery/plugins; README.ar is a stub; native review UNVERIFIED | AR pages for remaining surfaces + native review sign-off node | `readme-llms` |
| `missing-vcpc-plugin-install` | VC/PC WASM plugins have no install node | high | partial | plugins.json: build-required (Rust wasm32 build), GUI UNVERIFIED; FigCraft plugins import by manifest, VC/PC do not | Shipped binaries or one-command build+import flow | `plugins-install-verify` |
| `missing-pages-install-cta` | Proof/catalog/plugins pages lack install conversion node | medium | open | proof/catalog/plugins page sources link only back home; no install CTA or profile→command picker on site | Install CTA + profile picker emitting the exact install command | `pages-explore` |
| `missing-contribute-security` | Contribute/security entry stale or absent | medium | open | CONTRIBUTING.md says 'repo not public yet'; no SECURITY.md, no issue/PR templates in .github | Fresh CONTRIBUTING + SECURITY.md + issue/PR templates | `github-pr-ci` |
| `missing-resume-handoff` | No resume/handoff entry command | medium | partial | templates/HANDOFF.md exists but no resume flow tying doctor+stage+ROUTING+open picks for a returning session | session resume entry: doctor → stage → open picks → next step | `harness-session` |
| `missing-offline-bundle` | No offline / air-gapped install entry | medium | open | Skills and app binaries are fetched at install; no vendored offline bundle route documented | Offline bundle asset or labelled network-required node with cache story | `clone-install` |
| `missing-downgrade-pin` | Downgrade / stay-on-version flow undocumented | medium | partial | get.sh --version needs that release's SHA; upgrade rollback exists, deliberate downgrade/stay does not | Documented pin/downgrade flow with sums source | `upgrade-rollback` |
| `missing-host-proof-close` | Host proof cannot close without human machine step | medium | unverified | host_proof PASS needs real restarted-session MCP roots; macOS GUI UNVERIFIED; GitHub social preview is manual Settings upload | Recorded host-proof run per release + manual-step checklist node | `host-proof` |
| `missing-support-feedback` | No support/feedback entry beyond issues link | low | open | Home links GitHub issues; no support expectations, SLA placeholder, or feedback route for kit users | Support node: where to ask, what evidence to attach (doctor/detector output) | `pages-home` |
| `missing-entry-registry-gate` | Entry registry itself was missing (this slice) | low | partial | No single registry/diagram of entry points existed; flows lived scattered across README/AGENTS/references | This registry + entry_flows_check in detector/CI (parent integration) | `readme-llms` |

## Diagrams

Source specs `diagrams/*.json` (tools/diagram.py, skill diagramming); Mermaid below emitted from spec, Pages SVG rendered EN/AR from same spec.

### 1. Install → session
```mermaid
flowchart TD
  pages(["Pages / README"])
  route{"Install route?"}
  oneliner["One-liner, SHA verified"]
  clone["Clone + profile"]
  archive["Release archive"]
  install["install.sh pinned fetch"]
  quick["Quickstart + doctor"]
  session["Restart in kit root"]
  ready(["Ready: intake"])
  stale["Stale: restart only"]
  pages --> route
  route -->|one-liner| oneliner
  route -->|clone| clone
  route -->|archive| archive
  oneliner --> install
  clone --> install
  archive --> install
  install --> quick
  quick --> session
  session -->|READY| ready
  session -->|STALE| stale
  stale --> session
```

### 2. Project entry (idea vs existing vs recreate)
```mermaid
flowchart TD
  exists{"What exists?"}
  idea["Idea: assess + options"]
  scan["Scan: ENTRY-STATE"]
  recreate["Recreate: score + licence"]
  pick["Human picks path"]
  stamp["Stamp + install command"]
  census(["Skill census + routing"])
  exists -->|nothing| idea
  exists -->|something| scan
  exists -->|reference| recreate
  idea --> pick
  scan --> stamp
  recreate --> stamp
  pick --> stamp
  stamp --> census
```

### 3. Design cycle (consult → pick → canvas → code)
```mermaid
flowchart TD
  copy(["Copy approved"])
  axes["Consult axes"]
  options["Numbered options shown"]
  pick{"Human pick?"}
  method["Change method"]
  canvas["FigCraft canvas + proof"]
  gate{"Present gate"}
  code(["design2code + tokens"])
  copy --> axes
  axes --> options
  options --> pick
  pick -->|none| method
  method --> axes
  pick -->|pick| canvas
  canvas --> gate
  gate -->|floor| canvas
  gate -->|pass| code
```

### 4. VectorCraft / PhotoCraft agent decision
```mermaid
flowchart TD
  job(["Vector / raster job"])
  decide{"Agent decides criteria"}
  app{"Pinned app present?"}
  fetch["Fetch pinned + SHA"]
  ops["vc_ops / pc_ops"]
  fallback["Fallback, labelled"]
  manifest(["Manifest: engine labelled"])
  job --> decide
  decide -->|app wins| app
  decide -->|code wins| fallback
  app -->|yes| ops
  app -->|no| fetch
  fetch --> ops
  ops --> manifest
  fallback --> manifest
```

### 5. Release → host proof
```mermaid
flowchart TD
  pr(["Draft PR + CI"])
  merge["Merge green only"]
  bump["Bump + archives + pin"]
  release["Tag + assets + sums"]
  host{"Host proof run"}
  pass(["Pass recorded"])
  pending["Pending, labelled"]
  pr --> merge
  merge --> bump
  bump --> release
  release --> host
  host -->|real session| pass
  host -->|stdio only| pending
```

### 6. Pages conversion (explore → install)
```mermaid
flowchart TD
  story(["Story home"])
  explore["Catalog + proof + plugins"]
  convinced{"Convinced?"}
  proof["Proof / gallery"]
  cta["Install CTA"]
  quick(["Quickstart"])
  story --> explore
  explore --> convinced
  convinced -->|not yet| proof
  proof --> explore
  convinced -->|yes| cta
  cta --> quick
```



## Fixed nodes (2026-12-24)

- **Uninstall (documented, no automated uninstaller):** stop session;
  remove kit folder, `apps/`, `vendor/`, `.venv` inside it; remove
  harness MCP/skill pointers the install printed; restart harness.
  Install never deletes user projects outside the kit folder.
- **Windows:** unsupported natively; WSL2 Ubuntu is the route
  (clone inside WSL filesystem, run install/doctor there) —
  UNVERIFIED until a host WSL run is recorded.
- **Contribute/security/support:** CONTRIBUTING.md (public),
  SECURITY.md (private advisories), issues with version+harness+
  doctor/detector output.
