# Panda + Ark adapter — second design-system stack

Contract: Panda CSS 2.7.0 (MIT) typed tokens/semanticTokens/recipes
from the kit DTCG projection (`tokens/generated/panda-tokens.ts`),
`_dark`/`_rtl` conditions, logical properties; Ark UI 5.40.3 (MIT,
`@ark-ui/react`; same anatomy for Vue/Solid/Svelte) headless
components with `dir` from locale. Park UI (MIT,
github.com/chakra-ui/park-ui @ 4de531946ff86390fe191a430d7363e34f45097f)
is copy-in styled components — record pin/licence in the project,
never vendor into the kit.

Static-extraction rule: Panda reads source at build time; a dynamic
style value emits no CSS silently. Keep `css()`/recipe values static
literals; run `@pandacss/eslint-plugin` in the project.

Agent tooling (official): Panda skills `panda-css`,
`panda-css-theming`, `panda-css-migrate` fetched pinned
(`tools/fetch-third-party-skills.sh --stacks=panda`), Panda MCP +
llms.txt per panda-css.com; Ark MCP (`@ark-ui/mcp`) +
`https://ark-ui.com/llms.txt` (Ark ships no skills — verified
2026-12-20). See `scaffolds/adapters/agent-tooling/`.

Verify: `npm install && npm run prepare && npm run css`
(codegen + cssgen prove config/tokens/recipes extract).
