# Corrections — {{PROJECT}}

Learn-from-corrections log. Every human correction of agent
work lands here, fixed at the **root class**, not just the
instance: a correction that only repairs one artefact will be
re-taught next project. One row per correction; append, never
rewrite history.

| Date | Correction (human's words, short) | Root class | Rule / checker added | Evidence it holds |
|---|---|---|---|---|
| {{DATE}} | [PLACEHOLDER] | | | |

## Filling a row

- **Correction** — what was wrong, in the human's framing, not
  the agent's excuse. Artefact + where: [PLACEHOLDER path].
- **Root class** — the general failure, named so it can recur
  recognisably: e.g. silent skill skip, invented fact, imposed
  treatment, reskin of prior project, placeholder shipped as
  fact, gate claimed without checker output. If the class is
  new, say so; if seen before, link the earlier row — a repeat
  means the previous rule/checker failed, record why.
- **Rule / checker added** — the durable fix, in order of
  strength: checker/gate (`tools/…`, Floor where it blocks) >
  template field > skill/reference rule > note here. "Will be
  careful" is not a fix. Name the file changed; if no durable
  fix is possible, write that and why.
- **Evidence** — proof the class is now caught: checker output
  on the original failing artefact (before: pass/missed, after:
  flagged), retest render, or the next project passing the new
  gate. No evidence = `UNVERIFIED`, row stays open.

## Rules

- Fix the class in the same session as the instance, or log
  the deferral with a date — silent deferral is how classes
  survive.
- A correction about taste/selection is not a defect: log it
  as a preference only if the human states it as a standing
  rule; one-off picks belong in `templates/DECISION-LOG.md`.
- Review open/`UNVERIFIED` rows at each stage gate; a row
  closes only on evidence, never on time passing.
