# Stages — {{PROJECT}}

Every stage: artefact present, or `waived`/`deferred-human` + reason.
Missing + unwaived = detector Floor (`tools/stage_check.py`).
Copy was once skipped silently; this file makes skipping a decision.
Load per stage only: `tools/stage_load.py --path <path> --stage <stage>`
(summaries first, drill-downs logged in LOADLOG.md).

brief-hash: {{BRIEF_HASH}}
Brief identity: `brief-hash:` above is the first 8 hex of
sha256(BRIEF.md) — or sha256(INTAKE.md) when there is no BRIEF.md
(`tools/stage_check.py --brief-hash <project>` prints it). Every
`done` row's evidence carries `brief:<hash8> YYYY-MM-DD`; when the
brief changes, done rows stamped with the old hash floor as stale
until re-evidenced against the new brief (or the old artefacts are
moved aside with `tools/brief_reset.py`). Leave the placeholder
until a brief exists — the hash gate arms on a concrete hash here
or on BRIEF.md being present.
Copy approval: `tone-copy` may be marked `done` only with a recorded
human verdict — `copy-approved: <human> YYYY-MM-DD` in COPY.md (or
here), or `copy-deferred-human: <reason>`. Design artefacts existing
while COPY.md has no verdict also floor: copy is approved before
layout, not retro-fitted after it.

| Stage | Status | Evidence / reason |
|---|---|---|
| intake |  |  |
| inventory |  |  |
| strategy |  |  |
| tone-copy |  |  |
| identity |  |  |
| design |  |  |
| tokens |  |  |
| imagery |  |  |
| motion |  |  |
| stack |  |  STACK.md layers decided/sourced/verified, or waived (static/no-code) |
| routing |  |  |
| launch |  |  |
| recreate-loop |  | recreate builds only: RECREATE.md loop artefact (recreate_check Floor); else waived + "not a recreate" |
