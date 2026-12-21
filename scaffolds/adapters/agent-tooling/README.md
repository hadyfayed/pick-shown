# Official agent tooling per stack — wire, never reimplement

Registry: `profiles.json` → `stackProfiles`. Skills fetch pinned,
opt-in, only for the picked stack:
`tools/fetch-third-party-skills.sh --stacks=<stack>` (pins +
licences in `skills-lock.json`). MCP snippets below are starting
points to merge into the project's agent config (`.mcp.json` /
`.cursor/mcp.json` / `.vscode/mcp.json` — key names differ per
client); pin every package version in the project, never
`npx -y <latest>`.

| Stack | Skills (fetch) | MCP | Docs for agents |
|---|---|---|---|
| Next | none — bundled docs win (official eval) | dev-server `/_next/mcp` via `vercel/next-devtools-mcp` | `node_modules/next/dist/docs/` + managed AGENTS.md block |
| SvelteKit | `svelte-code-writer`, `svelte-core-bestpractices` (sveltejs/ai-tools, MIT) | `https://mcp.svelte.dev/mcp` or local `@sveltejs/mcp` | svelte.dev llms.txt |
| Nuxt | `nuxt-ui` (nuxt/ui, MIT) | `https://nuxt.com/mcp` | nuxt.com llms.txt |
| Angular | `angular-developer`, `angular-new-app` (angular/skills; NO licence file — fence) | project-local `@angular/cli mcp` | angular.dev llms.txt |
| React Router | `react-router` (in remix-run/react-router, MIT) | none official found | docs in node_modules |
| Astro | none exists (verified) | `https://mcp.docs.astro.build/mcp` | docs.astro.build llms.txt + create-astro AGENTS.md |
| Panda+Ark | `panda-css{,-theming,-migrate}` (chakra-ui/panda, MIT); Ark/Park none | `@pandacss/mcp`, `@ark-ui/mcp` (pin) | panda-css.com + ark-ui.com llms.txt |
| Uno | antfu `unocss` (`--frameworks=unocss`) | none | — |

Rules: merge AGENTS.md, never clobber (Next/Astro write managed
blocks); `svelte-mcp-feedback` is deliberately not fetched (it
files upstream issues); Angular skills fetch is opt-in behind the
licence fence. Gate: `python3 tools/agent_tooling_check.py`.
