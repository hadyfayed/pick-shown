# Language brief — [PLACEHOLDER: project]

Gate before any EN/AR copy or layout ships. Fill with the human;
undecided = labelled placeholder + UNVERIFIED, never a silent default.
Rules: references/arabic.md.

## Locales + ownership

| Locale | Audience/market | Author | Native reviewer (named) | Status |
|---|---|---|---|---|
| en | [PLACEHOLDER] | | | |
| ar | [PLACEHOLDER] | | [PLACEHOLDER: no reviewer = UNVERIFIED] | |

## Glossary gate

Client/product terms with owner-approved spelling in both languages
(product names, refusals, voice words). No term ships in AR before
its row exists; transliteration of names is a human decision.

| EN term | AR term | Approved by/date | Notes (never translate / LTR island) |
|---|---|---|---|
| [PLACEHOLDER] | | | |

## Formatter pinning (decide once, use everywhere)

| Concern | Decision |
|---|---|
| Digits | [PLACEHOLDER: Western 0-9 vs Arabic-Indic ٠-٩, per market] |
| Calendar / dates | [PLACEHOLDER: Gregorian/Hijri, format, timezone] |
| Money | [PLACEHOLDER: currency, symbol placement, decimals, VAT-inclusive?] |
| Numbers/percent | [PLACEHOLDER: separators, % placement in RTL] |
| Phone / IDs / codes | LTR islands, bidi-isolated |
| Formatter library + locale strings | [PLACEHOLDER: e.g. Intl ar-SA / ar-EG pinned, not hand-rolled] |

## Mirror / don't-mirror

Mirror: nav order, reading order, alignment, directional icons
(arrows, progress), drawer side. Don't mirror: logos, media
playback controls, charts/axes, clocks, phone numbers, code.
Full table: references/arabic.md.

## String completeness

- [ ] Every key translated incl. placeholder, alt, aria-label,
      title/meta/OG, form errors, empty states, emails, PDFs.
- [ ] Untranslated keys ship only as Arabic-only placeholders
      `[مؤقت: … — بانتظار مراجعة عربية أصيلة]` (bidi floor).
- [ ] Bidi fixtures pass: mixed AR + latin brand/number/URL in
      heading, button, placeholder, alt, aria-label, meta.
- [ ] og:locale + og:locale:alternate + hreflang en/ar/x-default
      parity on every page pair (launch gate).
- [ ] Email/PDF RTL: dir/lang set, tables mirror, fonts embedded,
      shaping proof rendered (tools/arabic_render.py).
