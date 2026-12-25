<p align="left"><img src="brand/logo.svg" alt="Pick Shown mark" width="72" height="72"></p>

# Pick Shown

![Options picked, not assumed — 38 core routers, 104 pulled-in skills, 234 detector rules](docs/assets/social-preview.png)

**Idea to product for AI agents. Design included, human decides.**

Pick Shown is a kit your coding agent loads — skills, checkers, templates
and apps — to take a product from a one-line brief to launch: discovery,
naming, identity, copy EN/AR, design, code, backend, auth, payments,
deploy, mobile, operate. At every gate the agent shows numbered options
and the human picks. It does not pick for you.

[Site](https://hadyfayed.github.io/pick-shown/) ·
[Catalog](https://hadyfayed.github.io/pick-shown/site/) ·
[Proof](EVIDENCE.md) · [العربية](README.ar.md) ·
[Agents: read AGENTS.md](AGENTS.md)

## Who it is for

Anyone building a product with an AI agent who does not want the agent's
first guess shipped as the answer: a marketing site, a SaaS, a mobile
app, a desktop tool, an API. Those are different routes through the kit,
chosen at an intake checkpoint — product, platform, stack, language,
budget — with trade-offs shown. There is no default stack and no all-on
install; profiles follow the path you pick.

Works in Grok Build, Claude Code, Cursor, Codex, OpenCode, Gemini CLI,
Muse, or any agent that can read `AGENTS.md`, load skill folders, run
Python checkers, and talk MCP to FigCraft. No harness is primary.

## Install (today: clone)

```sh
git clone https://github.com/hadyfayed/pick-shown.git
cd pick-shown
./install.sh --profile=core
python3 tools/quickstart.py
```

Install first, then open this folder as your agent's workspace root and
start a new session — skills and MCP register at session start.
`quickstart.py` runs the doctor, asks the intake questions, stamps your
project, and writes the exact next prompt.

The one-line installer is live: `curl -fsSL https://github.com/hadyfayed/pick-shown/releases/download/v0.13.0/get.sh | sh` (pinned archive SHA verified by get.sh; `--dry-run` prints the plan). Clone also works. Release
preparation: `sh tools/publish.sh --prepare` (notes:
`docs/releases/v0.13.0.md`). Versioning is owned by Sidra:
semver + bump rules, changelog discipline, deprecation window in
`references/versioning.md`; `VERSION` is the single source of
truth and drift floors in CI (`tools/version_check.py`).

Prerequisites: macOS or Linux, `python3`, `git`, `curl` or `wget`.
No sudo, nothing system-wide, install never deletes.

Optional extras are opt-in and pinned, never in a default profile:
`./install.sh --extras=iconflow,deck,seamproof,uxui,snapshot,animotion,superpowers,icm`
— `snapshot` is the FigCraft Snapshot 0.8.1 capture extension
(`references/figcraft-snapshot-adoption.md`); each extra stays
UNVERIFIED until host QA. Impeccable verb playbooks (pbakaus,
Apache-2.0, pinned) fetch rules-only into the design-review
wrapper on design/marketing-site/all profiles — scripts, hooks,
and its live runtime are never fetched or run, and an existing
standalone install is used instead of duplicated
(`references/impeccable-adoption.md`).

## How a run looks

| Stage | What happens | Gate |
|---|---|---|
| 0 Intake | Agent presents path options with trade-offs | **You pick the path** |
| 1 Inventory | Observed facts only: site, logo, copy, audience | Gaps = labelled placeholders |
| 2 Strategy | Audience, offer, positioning, one page | Before any visuals |
| 3 Voice + copy | Full copy as plain text, EN/AR | **You approve words before layout** |
| 4 Identity | Mark/type/palette options, shown numbered | **You pick** |
| 5 Art direction | Banned-pattern + anti-repetition check | No reskin of the last project |
| 6 Design | FigCraft screens, rendered PNG proof | **You pick from shown options** |
| 7 Code | design2code / your stack, token-bound | Checker + review |
| 8 Launch | Forms tested live, deploy, analytics | **Your go / no-go** |

The rule underneath: options are shown as rendered, numbered artefacts —
never as file paths — colours, schema, typography and imagery are
consulted as separate decisions, and a recommendation is labelled as a
recommendation only.

## Proof, not claims

![Gulf format pack data panel](docs/assets/gulf-format.webp)

Deterministic EN/AR output of `tools/gulf_format.py` — Hijri, IBAN,
phone-bidi, VAT, ZATCA QR, with limits labelled in
[gallery/gulf-format.html](gallery/gulf-format.html).

![Brief upscale panel](docs/assets/proof-brief.webp)

Same brief, anonymised: kit 61/70, rival-style 40, baseline 33
(structured self-judge, labelled as such — `benchmarks/taste/`).
Small EN+AR landing on lite depth measured 0.28× total context+output
vs a disciplined baseline; large site on standard 1.09× total, 0.18×
peak ([references/paired-ab.md](references/paired-ab.md)).

[EVIDENCE.md](EVIDENCE.md) records what was actually tested, including
the losses: rejected first directions, a cold test that found the kit
would not launch a product, a retest that caught overstated fix claims.
No external users, stars or launched sites are claimed. Unverified items
— host install on your machine, live provider accounts, store signing,
native Arabic review — are labelled UNVERIFIED, never upgraded by
optimism.

## The detector

```sh
python3 tools/detector.py <project-or-site-or-SVG> [--summary] [--json] [--html FILE]
python3 tools/detector.py --rules   # 234-rule catalogue: Floor / Reflex / Finish
```

One command over every gate: design-lint, anti-repetition, frontend,
SVG/logo, RTL, launch, tokens, routing/stage coverage, slop and layout
rules. Exit 1 on any Floor, CI-ready. A pass means deterministic signals
did not fire — not proof of quality or taste. Your eye is still the gate
the kit cannot replace.

## Apps it drives

| App | Pinned | Job | Get it |
|---|---|---|---|
| FigCraft | 0.21.0 | Canvas, screens, design system, editable `.figcraft`, PNG proof, plugins | Default: `./install.sh` fetches it |
| VectorCraft | 0.26.0 | Live image-trace, Pathfinder, mark cleanup, SVG export | Optional, agent-decided: `--artcraft=vectorcraft` |
| PhotoCraft | 0.24.6 | Layered raster, masks, PSD round-trip, batch OG/favicon | Optional, agent-decided: `--artcraft=photocraft` |

Binaries are not in this repo: `install.sh` downloads the pinned
official release asset for your platform, verifies its SHA-256, and
extracts into gitignored folders. All three are MIT OR Apache-2.0
([LICENSES.md](LICENSES.md)). VectorCraft/PhotoCraft are alpha and in
no default profile — "optional" means the kit provides everything
they need (pinned fetch, skills, `tools/vc_ops.py`/`pc_ops.py`,
`plugins-vcpc/` source/build, VTracer/redraw and PIL/code fallbacks,
doctor/census evidence) and the **agent decides per job** whether to
fetch and use them (`python3 tools/artcraft_decide.py <job>`), without
asking you at intake; the decision is recorded in the project's
`ROUTING.md`. You still pick designs from shown options and approve
budget/licence — tool choice for a defined job is the agent's.

## What is inside

- **104 pulled-in skills** from 26 pinned sources (`skills-lock.json`, fetched at install, [catalogue](https://hadyfayed.github.io/pick-shown/pulled.html)) — they do most of the work.
- **38 core routers/wrappers** (`skills/`, canonical; mirrors generated per harness) — mostly routing to the pulled-in skills, plus overrides and gates:
  copywriting, brand identity, logo/SVG, FigCraft design, design review,
  frontend review, motion, stack router, deploy, launch, legal/pricing/
  Gulf/security, onboarding, lifecycle, experimentation, and conditional
  routers loaded only when named.
- **Third-party skills fetched at install**, pinned in
  `skills-lock.json`, rules-only, upstream code never executed,
  `--frozen` verifies content hashes. Never committed copies.
- **Templates + scaffolds**: intake, inventory, strategy, DESIGN.md,
  placeholders, launch, marketing site EN/AR, stack adapters with
  functional smoke tests.
- **Kit UI**: a localhost viewer + numbered options picker
  (`tools/kit_ui.py`) so picks happen on shown artefacts, with a
  wait/journal loop back to the agent.
- **EN/AR throughout**: Arabic authored as Arabic, RTL mirrored, code
  and URLs as LTR islands. Arabic README is a stub pending native
  review — [README.ar.md](README.ar.md) says so plainly.

Find any capability by need: `python3 tools/catalog_search.py "<need>"`.
Agents: [llms.txt](llms.txt) is the short map; [AGENTS.md](AGENTS.md)
is the contract.

## Upgrade

Never unzip a new kit over a live folder, never upgrade inside a running
session. The release zip is self-contained (`kit-upgrade.py` +
`SHA256SUMS.txt` inside); verify the archive hash out-of-band, then
`kit-upgrade.py check|apply`, reinstall, restart the session in the kit
root. Details: [references/cold-path-proof.md](references/cold-path-proof.md)
and AGENTS.md bootstrap.

## Licence

Kit-original material is **MIT** ([LICENSE](LICENSE)). Pick Shown name
and mark are trademarks, not licensed — forks rename ([NOTICE](NOTICE)).
Fetched third-party skills keep their upstream licences; one candidate
was excluded because its licence file is BSL 1.1 despite a permissive
claim elsewhere, and Qwen-Image 2.1 is non-commercial/research —
exploration only, nothing it generates ships commercially. Full
inventory: [LICENSES.md](LICENSES.md).

## Maintainer loop

Continuous improvement: Sense→Decide→Build→Prove→Learn→Release,
backlog scored impact×evidence/cost, PR-review + CI-fixing duties
— [references/continuous-improvement.md](references/continuous-improvement.md),
queue in [IMPROVEMENT-BACKLOG.md](IMPROVEMENT-BACKLOG.md)
(`python3 tools/improvement_loop.py rank`).

## Repo fields (maintainer)

- Description: `Idea to product for AI agents — design included, human picks from shown options. EN/AR, multi-harness, detector-gated.`
- Homepage: `https://hadyfayed.github.io/pick-shown/`
- Topics: `agent-skills ai-agents design-system figcraft arabic rtl bilingual svg claude-code cursor codex grok human-in-the-loop`
- Social preview: upload `brand/derived/social-preview.png` (1280×640)
  via Settings → Social preview. GitHub has no API for it.
