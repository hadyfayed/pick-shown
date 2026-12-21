## Research

- Use the `exa-search` skill in this repo for researching design references, competitor screens, and skill sources before designing (needs `EXA_API_KEY` in the environment).

## Websites

- [FigCraft on GitHub](https://github.com/storytold/figcraft) for official releases, docs, and the command and MCP references. Verify version details there before upgrading the install.

- [DESIGN.md format](https://github.com/google-labs-code/design.md) for the token and prose brief format this skill adapts.

- [Anthropic frontend-design skill](https://github.com/anthropics/skills/blob/main/skills/frontend-design/SKILL.md) and [Impeccable](https://github.com/pbakaus/impeccable) for the design principles distilled above. Read them as reference only and never install or run third party skill scripts without the user asking.

- [ArtCraft Skills](https://github.com/midasmatterhorn/artcraft-skills) for a community figcraft skill pinned to older releases. Compare its claims against the installed build before trusting them.

- [awesome-design-md](https://github.com/VoltAgent/awesome-design-md) for DESIGN.md examples extracted from real brand sites when a brief needs a reference system. The collection is MIT, but the extracted files describe other companies' visual identities: use them as format and structure reference, never as a brand to copy for a client.

- [hallmark](https://github.com/Nutlope/hallmark), [oil-ui](https://github.com/oil-oil/oil-ui), and [emilkowalski/skills](https://github.com/emilkowalski/skills) for the gate tiers, variant comparison, and mobile-native and stress-testing ideas adapted above. All MIT; read as reference only and never install or run their scripts or installers without the user asking. For discipline review of existing work, use the companion `design_review` skill instead of adding another builder.

## Alternatives for better results

- Research references with the `exa_search` skill when the brief needs real world grounding, and prefer primary sources over directory summaries.

- Build two quick variants of one frame when the direction is genuinely open, render both, and let the user pick instead of guessing.

- Hand off to code only after the design is approved, and keep the `.figcraft` file as the editable source of truth either way. Export with the design2code plugin (React/HTML+CSS/Tailwind/Vue/Svelte/SwiftUI), follow the `css_frameworks` skill for Tailwind v4 + shadcn token mapping, and review any generated code with the `frontend_code_review` skill and its `frontend-lint.py` checker before calling it production-ready — generated output is a static export until data, states, and routes are wired (semantics/flow/tokens are handled by design2code 3.0.0).

- Keep an evidence ledger for design-to-code work (adapted from Atharv Jadav's MIT design-to-code skill via Setproduct; see `frontend_code_review` for the full method): label decisions observed / inferred / substituted. From a FigCraft file, geometry, tokens, and copy are observed, while interaction states, responsive transforms (preserve/reflow/collapse/reorder/crop/simplify/hide per section), and semantic roles are inferred — record them in the handoff. From a screenshot, nearly everything is inferred or substituted; agree a fidelity contract first (reconstruction = source wins, no taste drift) and verify by rendering side-by-side, fixing layout → spacing → type → colour → details. Icons in generated code are inline SVG, never emoji. State a readiness verdict (READY / READY WITH SUBSTITUTIONS / NOT READY / UNVERIFIED) instead of implying production-readiness. Compose named components from the project vocabulary before inventing controls (see `css_frameworks`).
