# Gulf format pack

Deterministic Gulf formats: `tools/gulf_format.py`.

## Commands

EN/AR depth was prose with no executable formatter; this is
the deterministic layer (0 LLM tokens, stdlib, detector
`gulf.*` 144 rules). Gallery: `gallery/gulf-format.html`.

| Area | Command | Rule |
|---|---|---|
| Hijri | `hijri 2026-12-21` / `gregorian 1448-07-11` | tabular/civil arithmetic, EN+AR month names, dual-date display |
| IBAN | `iban SA03… [--mask]` | GCC lengths (SA/AE/KW/QA/BH/OM), mod-97, group-4 format, mask for display/logs |
| Phone | `phone 0551234567 [--country SA] [--ar]` | GCC mobile normalise to E.164/national/display/tel:, trunk-0 and +/00 forms |
| Bidi | `bidi "اتصل على +966…"` | LTR tokens (phone/IBAN/email/URL/code) wrapped U+2066…U+2069 in Arabic text; detector floors unisolated phone/code tokens in RTL HTML |
| Digits | `--ar` outputs | Western vs Arabic-Indic is a recorded market decision, converted mechanically |
| Money/VAT | `vat 11500 [--rate 15]` | integer halalas only, inclusive split sums exact, SAR EN/AR display |
| ZATCA | `zatca-qr …` / `zatca-check invoice.json` | simplified-invoice QR TLV encode/decode, VAT-no shape (15 digits 3…3), inclusive VAT math, line-sum, QR↔invoice match |

Artefact: `templates/GULF-FORMAT.md` records the per-project
decisions (calendar, digits, phone display, IBAN display/masking,
VAT treatment, ZATCA phase/provider). Detector `gulf.*` runs
fixtures on the kit, artefact + RTL/IBAN scan on projects.

## Limits

- **Hijri:** tabular calendar can differ by a day from Saudi
  official Umm al-Qura. Legal/religious/official dates verify
  against the official calendar; display dual dates where the
  day matters. Ramadan/Eid copy never computed-and-shipped blind.
- **ZATCA:** field + QR payload validation only. Phase-2
  clearance/reporting, CSID, signing = provider/accountant
  integration; this tool never files, clears, or signs.
- **VAT rate/treatment:** input from accountant/human, not advice;
  defaults labelled, verify current rules (gulf-commerce skill).
- **Phone:** GCC mobile prefixes only; landlines/short codes are
  rejected loudly, not guessed. IBAN validity = checksum+length,
  not account existence.
- Arabic strings here are format labels, not copy: native
  reviewer rule unchanged (references/arabic.md).
