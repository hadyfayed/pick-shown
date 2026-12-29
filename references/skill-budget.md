# Skill budget — L1/L2/L3, collisions, install gate

Surveyed 2026-12-21: Eliot5566/skill-gate (MIT, zero-dep, Node>=18;
article dev.to/eliot5566, scan v0.5.1, repo at commit
`21cfc27dac6ce523e70f78593ed89731a0e9cca0`, README v0.5.3).
**Decision: fold own** (`tools/skill_budget.py`, stdlib) as the gate,
because the kit needs install-profile caps, vendor `RULES.md`
accounting (L1=0 by design), frozen-pin fetch wiring, and detector
integration a generic scanner does not know. **Direct use stays
opt-in**: clone the repo, checkout the pinned commit above, run its
CLI from the checkout — never the article's unpinned
`npx @eliot5566/skill-gate` (supply-chain fence, AGENTS.md). Its
SARIF/CI + `--exact` tiktoken routes are the reason to keep it as a
second opinion; host run UNVERIFIED here.

## Layers (estimates, ~4 chars/token, labelled ~tok)

- **L1 always-on/turn**: name+description(+when_to_use) listing,
  truncated 1536 chars; 0 with `disable-model-invocation: true`
  (Claude Code listing behaviour per article/repo README; other
  harnesses may still list explicit-only skills, so raw L1 is always
  reported beside auto L1 — never claim the saving where unverified).
- **L2 on-active**: whole SKILL.md. **L3 on-demand**: largest other
  file in the skill folder (what an agent might read whole).

## Measured kit vs article (2026-12-21, skill_budget.py)

Article estimates (their estimator, o200k-checked 1-5%): 258 skills /
10 repos = ~14,570 always-on tok/turn; largest pack 163 skills =
8,765; anthropics/skills 20 = 2,324, largest body 27,276;
mattpocock 39 = 963 because 24/39 set disable-model-invocation.

| | skills | L1 auto | L1 raw | largest body |
|---|---:|---:|---:|---:|
| kit `core` profile (default install) | 6 | ~230 | ~230 | figcraft-design ~2,204 |
| kit `design` profile | 12 | ~445 | ~445 | " |
| kit all canonical | 37 | ~893 | ~1,120 | " |
| article: mattpocock/skills | 39 | 963 | — | 2,919 |
| article: anthropics/skills | 20 | 2,324 | — | 27,276 |
| article: 163-skill pack | 163 | 8,765 | — | 10,564 |

Kit bodies total ~28,995 tok, avg L1 raw ~30/skill. Default install
is `core`, never all-on, so the everyday tax is ~230, not ~893.
Gallery proof: `gallery/skill-budget.html` (generated).

## Explicit-only conditional routers

The 11 conditional routers (observability, seo-content-ops,
docs-help, ai-evals, i18n-qa, admin-backoffice, api-data, aso,
product-discovery, naming-clearance, support-iteration) carry
`disable-model-invocation: true`: their trigger is a project
condition decided at intake/ROUTING.md, not a user phrasing to
guess. Saving ~227 tok/turn where the harness honours the field
(Claude Code documented; Codex/Cursor/Gemini/Grok/OpenCode
UNVERIFIED — raw L1 reported, mirrors carry the same frontmatter,
unknown fields are the risk to verify on host). Explicit invocation
intact: `/name`, ROUTING.md routing, and stage packs read the file
directly. Auto skills keep front-loaded triggers + neighbour
routing; descriptions were shortened only on the four longest
(motion-design, logo-design, artcraft-production, css-frameworks)
and the lexical trigger proxy re-run (below).

## Gates

`tools/skill_budget.py --check` (detector `skill.budget` FLOOR):
L1 auto cap 1200, per-profile caps (core 300/design 550/marketing
350/motion 350/all 1200/launch 1000/marketing-site 950), body cap
2500/skill + 32000 total (incl. standalone guard/allowed-tools, KIT-102), trigger-collision FLOOR at TF-IDF cosine
>=0.45 (WARN >=0.30; kit max measured 0.209 css-frameworks/
stack-router — neighbour-routing clauses stripped before scoring),
CRITICAL security scan of canonical skills.

Pre-install: `tools/skill_budget.py --gate DIR` — CRITICAL blocks
(exit 2: credential files, env dump, exfil endpoints, pipe-to-shell
in scripts, hidden comments/invisible unicode, prompt override);
HIGH prints file:line for review, never blocks (cookie/keychain,
docs pipe-to-shell, credential+network, agent-config/hook edits,
unpinned npx). Defensive phrasing downgrades one level; escape
`skill-budget-allow: <reason>`. Wired into
`tools/fetch-third-party-skills.sh`: every fetched pinned vendor
tree is gated before rules copy into mirrors; CRITICAL dies the
install. Frozen hashes (skills-lock) still verify content identity;
this gate verifies content safety/cost — both, neither replaces
pin-bump human diff review.

`--prune` lists largest L1/L2/L3 candidates; `--scan DIR` reports a
foreign pack's L1 + collisions vs kit before anyone installs it.

## Script-execution approval gate (present != install)

Fetching a pinned skill's rules never implies permission to execute
its code. Every `skills-lock.json` entry declares `scriptsAllowed`
explicitly (schema verify floors a missing/non-boolean value);
default is `false`, and `true` requires a `scriptsReason`. The one
reviewed exception is the deck entry (scripts copied at pinned
fetch, never executed by install; running them is a separate
explicit user step).

`tools/skills_lock.py script-gate` scans installed vendor trees in
all mirrors for script/executable files (extension, executable bit,
shebang, or symlink) and fails closed on any in a `false` entry.
Wired into fetch (unapproved code dies the install), `agent_doctor`
(`fetched-scripts` floor), and the detector (`script-gate`
checker). Uninstalled entries skip — opt-in not taken is not a
violation. Fixtures: `tools/skills_lock.py selftest`.

## Second opinion: skill-audit v1.4.0 (adopted 2026-12-27, optional)

`eltociear/skill-audit-mcp` pinned commit
`f25b197fc4259de4304e3d618c5207f231a026c8` in skills-lock apps[]
(MIT, Python stdlib only, fetch-on-install to `apps/skill-audit`,
never vendored, never unpinned marketplace/`npx`). Run it **beside**
`tools/skill_budget.py --gate`, never instead: ours knows kit
semantics (rules-only vendor copy, L1/L2/L3 budget, trigger
collisions, frozen-hash identity, defensive-phrasing downgrade,
fetch wiring where CRITICAL dies the install); it adds whole-file
behaviour checks (secret-read + network-send in one script), hook /
symlink-escape / persistence shapes, SARIF, and an `--installed`
sweep of already-installed skills/plugins.

When: foreign skill before install, pin-bump review
(references/pin-bump-review.md), installed sweep. Pinned routes
only, nothing in the target executes:

    python3 apps/skill-audit/cli.py --github owner/repo/path@<pin> --json
    python3 apps/skill-audit/cli.py --path DIR --sarif out.sarif
    python3 apps/skill-audit/cli.py --installed

Exit codes: 0 clean / 1 risk at-or-above `--fail-on` / 3 usage or
fetch error (verify against the pinned checkout; treat any other
code as failure, not pass).

Honest numbers (publisher's bench, v1.4.0): 51.4% of 1,500 unseen
malicious packages caught, 0.7% false-flag on harmless skills —
but 0/103 where harm is written as ordinary instructions, and
5.8% false alarms on popular skills untuned. Static patterns are
evadable by anyone who knows the rules. **Clean means "none of
these shapes found", never "safe"**; human diff review on pin
bumps still decides. Measured here 2026-12-27: kit canonical
skills scan SAFE, 0 findings / 120 files (INFO only: broad
`allowed-tools: Bash` pre-approval, already declared per KIT-102).

## Trigger evals, honestly

`--trigger-evals` is a lexical TF-IDF proxy over evals/ EN trigger
queries, not a harness router measurement: should-trigger
118/195 auto skills, should-not 196/221, 66 should-trigger queries
belong to explicit-only routers (routed by ROUTING, not listing).
Before description trims + disabling: 140/261 and 278/309 over all
37. No trigger-accuracy claim is made from this; graded harness runs
stay in evals/README.md territory.
