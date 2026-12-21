# UnoCSS adapter — Tailwind-vocab alternative

Contract: UnoCSS 66.14.0 + presetWind4 (MIT), theme from the kit
DTCG projection (`tokens/generated/uno-theme.ts`), shortcuts for
btn/card, logical utilities only so `dir=rtl` mirrors with no
overrides (proof block in `index.html`).

Agent tooling: antfu UnoCSS skill fetched opt-in
(`--frameworks=unocss`, pinned in skills-lock.json).
Verify: `npm install && npm run build`.
