# Kit UI Mix A proof: FigCraft -> design2code -> kit_ui.py

Hady pick Mix A 2026-12-24 (Instrument coal sidebar + Atelier
paper editorial cards + coal actual-preview pane).
Built headless figcraft-cli 0.21.0 (`build.py`, fcbuild) ->
`kitui-mix-a.figcraft` frame `kit-ui-mix-a` 1600x900, variables
color/coal #111418 / paper #f6f1e7 / red #e63b2e / amber
#e8a33d -> node.find + select.set + plugin.import
(figcraft-plugins/design2code) + plugin.run export "HTML + CSS"
-> `generated.html` (6626 bytes) -> shipped render in
tools/kit_ui.py (same shell/cards/preview, hand layer below).

## sha256
| file | sha256 |
|---|---|
| build.py | 21e4f0097ae657e1eae9e7e74cf3cdfcee815278aa2416a7553874ecfaf9da5f |
| kitui-mix-a.figcraft | cbe4efa3ea5d89cfc6199a393ee57033390544ae4f904ec7d38f6129ab6a8051 |
| generated.html | 04f0ed66b66d3521c2a0e28d1bd3281116670519628ef92e49ccf867a15509b9 |
| canvas.png | 367868fa87e477d2acc78388db71edc69c446f5cf51367cf61ac74bd511320da |

## What survived
Three-column shell, coal/paper/red/amber tokens, serif headline,
numbered cards, preview pane, confirm button element.

## Hand layer (codegen losses restored, never silent)
- Radios/labels/fieldset semantics, aria-live preview, focus-visible
- Actual preview: selected option image/content swaps live (JS),
  meta layout/changes/states/risk, confirm label per pick
- RTL logical layout EN/AR, responsive stack <=820px
- Motion reveal/preview transition + prefers-reduced-motion
- States waiting/settled/none/stale/echo/presence (existing loop)
