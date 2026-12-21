# Handoff — <project> (<from-harness> → <to-harness>, YYYY-MM-DD)

Cross-harness handoff (ECC unified-memory class, file-based): the next
agent picks up the thread without re-reading the whole history.

## State
- Stage: <stage> · Gate verdict: <READY/NOT READY/WAITING-HUMAN>
- Kit version + fingerprint: <VERSION / session_start output>

## Human picks made (never re-ask, never re-decide)
- <axis>: <pick> (date)

## Waiting on human
- <decision> — options shown where: <proof sheet path>

## Blockers / open findings
- <ID + one line> (FINDINGS.md is the register; this is a pointer)

## Next command
`<exact command the next agent runs first>`

## Do not redo
- <work already verified, with evidence pointer>
