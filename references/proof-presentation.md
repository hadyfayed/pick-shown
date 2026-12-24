# Proof presentation

Unseen options are not a gate: names/paths don't count (Grok v5;
`options_check.py` floors it). Numbered options, pick by
number, recommendation labelled only. **Kit UI primary**
(references/kit-ui.md): screenshot + link, session record per
pick; chat inline = recorded `chat-fallback:` reason only
(`choice.presentation` floors neither). Generic: `CHOICE.md`.

## Build the sheet

```sh
python3 tools/proof_sheet.py \
  --label 1=option-proof/1-hero.png \
  --label 2=option-proof/2-hero.png \
  --label 3=option-proof/3-hero.png \
  --out option-proof/proof-sheet.png \
  --html option-proof/proof-sheet.html \
  --title "<project> — design options"
# or a whole folder (numbers from leading filename digits):
python3 tools/proof_sheet.py --dir option-proof/ \
  --out option-proof/proof-sheet.png
```

- PNG contact sheet via Pillow when available: numbered badge +
  filename per cell, same thumbnail box per option (fair test).
- `--html` writes a self-contained page with every image embedded
  as base64 — no external files, opens in any browser, attachable
  where inline images are not supported. Without Pillow the tool
  falls back to this HTML automatically and says so; it never
  silently produces nothing.
- Labels are explicit and must be unique: the same numbers appear
  in the sheet, `OPTIONS.md`, and the pick prompt.

## Presentation checklist

`proof_sheet.py` prints this on every run; it is the gate, not
decoration:

1. Present the Kit UI picker: screenshot **and** reachable link
   in the chat/report (record `kit-ui-presented`). Local
   paths/links alone ≠ shown. Chat fallback only with recorded
   reason: embed sheet + per-option images inline; where a
   harness cannot embed, attach the HTML sheet and say plainly
   that inline presentation was substituted.
2. Every option numbered; identical numbers in sheet, `OPTIONS.md`
   manifest, and pick prompt.
3. Recommendation labelled `recommendation only`; no option
   pre-selected, no silent default applied on any axis (colors,
   schemas, typography, imagery consulted first — see
   `templates/OPTIONS.md`).
4. Ask for the pick by number, every consulted axis.
5. Fair test: same size/crop/background per option; differences
   are the design, not the presentation. Kill only technical
   failures, never variants the user has not seen.
6. Record the human pick in `OPTIONS.md`/`CHOICE.md`
   (`status: picked`) + `kit-ui-event: seq N id <id>` (or
   `chat-fallback:` reason) before building on it. Until then the detector's **project
   verdict** is `NOT READY` (blocker `options-unpicked`), even if
   the checker verdict passes — the two verdicts are separate
   lines on purpose.

## Where proof lives: lighter detector profile

Consultation artefacts are not product surface. Keep them under
`option-proof/` or `consultation-boards/` in the project:

- Exempt from product checks in the detector: frontend-lint, RTL,
  copy, nav, launch, stack-lint, engineering. A swatch board with
  physical-direction utilities or placeholder labels must not
  floor the product, and product gates must not force polishing
  throwaway boards.
- **Not** exempt from presentation: `options_check.py` still
  requires the manifest, sheet, per-option images, consultation
  axes, labelled recommendation, and pick prompt.
- The moment an option is picked and built, the built artefact
  lives outside these folders and every product gate applies.

## Gallery specimens: proof that survives being copied

Committed proof (`gallery/`) is held to the same bar as an
options sheet, because it gets copied into READMEs and chats
without its surrounding page:

- **Labels burned into the image.** Contact sheets name every
  cell in the PNG (route, viewport, number). The taste sheet
  shipped X/Y/Z spliced unlabelled — unreadable as evidence.
- **Caption on the artefact:** claim, method, limits, and the
  regenerate command, plus a dated index (`gallery/README.md`)
  ordered by proof strength. `slop.fake-proof` flags gallery
  images without figcaption/descriptive alt and gallery tables
  without a caption.
- **Whole specimen or labelled crop**, legible at the width it
  will be read: no table cut mid-row, no half-empty frame.
- **Distinct tiles** on a reference board — one diagram per
  aspect studied, never the same placeholder repeated.
- **One identity:** specimens reuse the shipped front-door
  tokens; proof in a second brand (navy+amber Gulf panel) reads
  as a template, and banned defaults apply to proof too.
- **Data is the hero:** profile-vs-cap bars, the invoice stack,
  the format table — the measured thing large, chrome quiet.

## Superseded artefacts and brief resets

When the brief changes materially, old artefacts stop being
evidence but remain history:

```sh
python3 tools/brief_reset.py <project> COPY.md DESIGN.md OPTIONS.md \
  --reason "brief v2: new audience" --dry-run   # plan first
python3 tools/brief_reset.py <project> --all-stage-artefacts \
  --reason "brief v2: new audience"
```

Moves (never deletes, never overwrites) into
`superseded/<date>/` preserving project-relative paths, with a
`MANIFEST.md` recording what moved and why. The detector skips
`superseded/` entirely. `FINDINGS.md` is refused — the register is
continuous across briefs; close, waive, or `waiting-human` its
rows instead. After a reset, restamp the brief identity
(`tools/stage_check.py --brief-hash <project>` → `brief-hash:` in
`STAGES.md`, `brief:<hash8> YYYY-MM-DD` in done-row evidence);
done rows stamped with the old hash floor as stale until
re-evidenced against the new brief.
