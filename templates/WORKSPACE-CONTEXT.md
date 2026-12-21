# <NN_name> — <one-line job of this folder>

Form: <pipeline|record-library|knowledge-bundle|context-map|system-map>
Owner check: <person|script|model — who/what judges the output>

## Inputs

Working (this run):
- `<exact/relative/path>`

Reference (every run, factory):
- `<exact/relative/path>`

## Process

1. <step; a code step names its exact command from workspace root>
2. <step>

## Outputs

- `<exact/relative/path>` — <what done looks like>

## Check

<How the output is verified before anything moves on. Non-person
check writes check.md beside the output, first line `pass` or
`fail: <why>`; fail stops the run. Human check names what the
human looks at and what would make them send it back.>
