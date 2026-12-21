# Tokens — DTCG 2025.10 single source of truth

`starter.tokens.json` is a **neutral placeholder starter** — no
client identity, no baked palette. At project intake, copy values
from the project's `DESIGN.md`/identity into a project token file
and compile with `--src`; starter values must never ship as a brand.
(Worked client token example lives locally in `examples/`, excluded
from git/archives.)

```sh
python3 tools/tokens_compile.py            # validate + regenerate starter outputs
python3 tools/tokens_compile.py --check    # CI drift gate
python3 tools/tokens_compile.py --fixtures # checker tests
python3 tools/tokens_compile.py --src projects/<name>/tokens.json
```

Outputs in `generated/` (never hand-edit): `tokens.css`,
`theme.css` (Tailwind v4 `@theme`), `tokens.ts`,
`figcraft-variables.json` (direct `variable.import` UNVERIFIED).
Standard DTCG 2025.10, so Style Dictionary/Terrazzo later is a
compiler swap, not a token rewrite.
