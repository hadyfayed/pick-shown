# OG capture + Lucide standard (N12)

## OG images
- Capture via Playwright/Chromium screenshot at 1200x630 (2x for
  retina where needed). Do NOT use Satori for Arabic — shaping/RTL
  broken; Chromium shapes Arabic correctly.
- Source page uses generated token CSS (`tokens/generated/`) and
  the one font contract: Inter (FigCraft-shipped) + host Arabic
  default named in DESIGN.md; IBM Plex Sans/Arabic only when the
  project opted in and installed it (README Fonts). `dir=rtl` for
  AR cards with LTR islands for code/URLs.
- Deterministic: fixed viewport, fonts loaded, animations off,
  screenshot diff in visual harness before shipping a card.
- Licence-clean: vector/code composition only; Qwen-Image 2.1
  output is exploration-only, never in a shipped OG card.

## Lucide UI icons
- UI icons: Lucide (ISC), 24 grid, 2px stroke, round caps/joins —
  same geometry rules as `svg-icon-logo` skill.
- Offline subset: vendor only used icons as own SVG files with
  licence note in LICENSES.md; no CDN dependency at runtime.
- RTL: mirror directional icons (arrows, chevrons) under
  `[dir=rtl]`; never mirror logos, clocks, or media controls.
  `tools/rtl_check.py` bans physical-direction utilities.
- Product/brand marks are NOT Lucide — they go through the
  svg-icon-logo + logo-design helpers, user picks.
