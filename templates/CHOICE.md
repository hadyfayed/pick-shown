# Choice gate — generic decision manifest

<!-- Non-design picks first-class (hady 2026-12-24): runtime,
     database, provider, name, scope — never force into OPTIONS.md
     design axes. OPTIONS.md + CHOICE.md may coexist, one journal.
     Choice contract (detector choice.presentation): Kit UI is
     the PRIMARY pick surface, chat the recorded fallback. Serve
     tools/kit_ui.py PROJECT, present screenshot + reachable
     link, human picks per axis (or none + notes), Confirm.
     Every pick creates the session record: fill kit-ui-session /
     kit-ui-presented / kit-ui-event (seq + id verified against
     ui-events.jsonl; journal must cover every recorded pick).
     Only when Kit UI is unreachable record chat-fallback with
     the explicit reason and present the options inline in chat.
     A pick with neither floors. Defaults below floor on purpose
     until actually presented. Axis slug: lowercase kebab, not a
     fixed design axis (colors/schemas/typography/imagery/
     design/mark belong in OPTIONS.md). Label EN / AR both.
     Image cell optional for text decisions. -->

status: awaiting-pick
decision: <name the decision the human is picking>
shown: no — not shown yet; present Kit UI screenshot + link, then set yes
shown-evidence: none — after showing: sheet sha256:64-hex-of-screenshot
shown-at: none — YYYY-MM-DD presented
sheet: design/kit-ui.png
recommendation: Option 1 (recommendation only)
pick-prompt: Pick in Kit UI (link above) or reply with runtime number
kit-ui-session: none — created at presentation; then: ui-events.jsonl session record
kit-ui-presented: none — then: screenshot path + link URL presented to user (token omitted)
kit-ui-event: none — after pick: seq N id event-id from ui-events.jsonl
chat-fallback: none — only if Kit UI unreachable: explicit reason here

## Axis: runtime — Runtime / بيئة التشغيل
<!-- Multi-pick/mix (optional): kit-ui: mode=multi max=2
     in an HTML comment under the axis heading. -->
| # | name | rationale |
|---|---|---|
| 1 | <first option> | <why it could win, trade-off named> |
| 2 | <second option> | <why it could win, trade-off named> |

## Report
Not presented yet. Pick pending; no winner committed. After the
pick, record runtime-pick (one slug-pick line per axis) +
kit-ui-event above, or chat-fallback reason, before building on it.
