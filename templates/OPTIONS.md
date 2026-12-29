# Options gate — presentation + consultation manifest

<!-- A gate the user cannot see is not a gate (Grok v5 lesson:
     options named in text, never shown, user could not choose).
     Consultation comes FIRST (hady 2026-12-20: agent never
     consulted on colors/schemas; same-class audit added
     typography + imagery, which had a silent Plex default and
     no gate): palette, layout/schema, type pairing and
     art direction are user decisions, not agent defaults baked
     into design options unseen. Show each axis inline, record
     the human pick per axis or a labelled recommendation, THEN
     ask for the design/mark pick. tools/options_check.py floors
     missing presentation OR missing consultation.
     Typography not-applicable only with a reason and almost
     never (bare mark, no text/wordmark — any design with words
     has a type decision); one pairing only if the user
     explicitly accepted the labelled recommendation/default
     (typography-accepted: yes — who/what, specimen still shown).
     Imagery not-applicable + reason when e.g. text-only brief.
     Voice/copy: no axis here — stage 3 copy approval precedes
     layout already.
     Defaults below are shown: no / *-consulted: no on purpose:
     a copied template must FLOOR until the sheet is actually
     shown inline and each axis actually consulted. After showing,
     set shown: yes, shown-evidence: sheet sha256:<64-hex>
     (sha256sum the sheet file; options_check verifies it against
     the sheet on disk), shown-at: <YYYY-MM-DD shown>, and each
     *-consulted: yes — <how shown>. Placeholder <...> values in
     fields/table cells floor.
     Choice contract (hady 2026-12-24, detector
     choice.presentation): Kit UI is the PRIMARY pick surface,
     chat the recorded fallback. Every human pick creates a Kit
     UI session record: serve tools/kit_ui.py, present screenshot
     + reachable link, fill kit-ui-session/kit-ui-presented/
     kit-ui-event (seq + id verified against ui-events.jsonl,
     journal must cover every recorded pick). Only when Kit UI
     is unreachable, record chat-fallback with the explicit
     reason and present rendered options inline in chat instead.
     A pick with neither floors. Non-design decisions use
     templates/CHOICE.md generic axes, never forced design axes. -->

status: awaiting-pick
round: A-directions
axes-varied: schema, palette, typography, imagery
schema-locked: no
shown: no — not shown yet; present Kit UI screenshot + link (chat fallback: rendered images inline), then set yes
shown-evidence: none — after showing: sheet sha256:<64-hex of sheet file>
shown-at: none — <YYYY-MM-DD shown inline>
sheet: design/options-sheet.png
recommendation: Option <N> (recommendation only)
pick-prompt: Pick in Kit UI (link above) or reply with color number + schema number + typography number + imagery number + design number + mark number
kit-ui-session: none — created at presentation; then: ui-events.jsonl session record
kit-ui-presented: none — then: screenshot path + link URL presented to user (token omitted)
kit-ui-event: none — after pick: seq N id event-id from ui-events.jsonl
chat-fallback: none — only if Kit UI unreachable: explicit reason here
colors-consulted: no — not consulted yet; show swatches inline, then set yes — swatches shown inline in chat
schemas-consulted: no — not consulted yet; show layout/schema options inline, then set yes — layout/schema options shown inline in chat
typography-consulted: no — not consulted yet; show specimens EN+AR inline, then set yes — specimens shown inline EN+AR in chat
imagery-consulted: no — not consulted yet; show art-direction options inline, then set yes — art-direction options shown inline in chat
colors-recommendation: Option <N> (recommendation only)
schemas-recommendation: Option <N> (recommendation only)
typography-recommendation: Option <N> (recommendation only)
imagery-recommendation: Option <N> (recommendation only)
<!-- After the user answers, replace each recommendation line
     with its pick line (axis name + "-pick: N", human pick
     recorded). Do not leave pick lines in comments: parsers read
     line-start fields wherever they appear. -->

## Option rounds (Round A / Round B)

Two different gates; never blur them, never present one as the other.

- **Round A — directions, BEFORE schema lock.** The user has not yet
  locked a layout/schema (or mark concept). Variants must differ on
  **>=2 axes** (schema/skeleton, palette, typography, imagery,
  voice, mark concept). Three skins of one skeleton = ONE direction,
  however different the colours. Consultation axes above are decided
  in this round (pick or labelled recommendation per axis).
- **Round B — refinements, AFTER schema lock.** The user picked/locked
  one skeleton/direction (`schema-locked: yes — <name>, <date>`).
  Variants are labelled **"refinements of <locked skeleton>"** and
  vary **only axes still free** (e.g. palette, type pairing, imagery,
  detail/treatment). Re-opening a locked axis needs the user's
  explicit say-so, recorded here — silent re-opening invalidates the
  earlier pick.
- Manifest fields: `round: A-directions | B-refinements`,
  `axes-varied: <comma list, >=2 in Round A>`,
  `schema-locked: no | yes — <skeleton name + date>`.
  Round B with `schema-locked: no`, or Round A with <2 axes varied,
  is a gate failure even if every image is shown.

## Color options
| # | name | hex | contrast | rationale | swatch |
|---|---|---|---|---|---|
| 1 | <palette name> | #FAF6EF / #1C1917 | 15.9:1 | <why: register, mechanism, where accent lives> | design/color-1.png |
| 2 | <palette name> | #101828 / #F9FAFB | 15.4:1 | <why> | design/color-2.png |

## Schema options
| # | name | rationale | image |
|---|---|---|---|
| 1 | <layout/content schema> | <skeleton, reading path, what it optimises> | design/schema-1.png |
| 2 | <layout/content schema> | <why> | design/schema-2.png |

## Typography options
| # | pairing | coverage | licence | rationale | specimen |
|---|---|---|---|---|---|
| 1 | <display + text + Arabic companion> | EN+AR | OFL | <register it speaks, why this pairing> | design/type-1.png |
| 2 | <pairing> | EN+AR | OFL | <why> | design/type-2.png |

## Imagery options
| # | kind | rationale | image |
|---|---|---|---|
| 1 | <photo/vector/illustration/none/type-led> | <art direction, source/licence, what it carries> | design/imagery-1.png |
| 2 | <kind> | <why> | design/imagery-2.png |

## Design options
<!-- Multi-pick/mix (optional): declare under any axis heading
     kit-ui: mode=mix max=3 parts=hero,navigation,colors,typography
     (in an HTML comment) — checkboxes + mix tray; records
     design-pick: 2+3 + design-mix: hero=2 colors=3. -->
| # | name | image |
|---|---|---|
| 1 | <direction name> | design/exports/option-1.png |
| 2 | <direction name> | design/exports/option-2.png |

## Mark options
| # | name | image |
|---|---|---|
| 1 | <mark name> | identity/exports/mark-1.png |
| 2 | <mark name> | identity/exports/mark-2.png |

## Report
Sheet NOT shown yet: design/options-sheet.png — present Kit UI
screenshot + link (or recorded chat fallback inline), then record
shown/shown-evidence/shown-at + kit-ui-* above and rewrite this
line as shown + date. Pick pending; no winner committed.
Colors/schemas/typography/imagery consulted before design pick (above).
No winner committed; code/tokens/launch stay stopped until pick.
