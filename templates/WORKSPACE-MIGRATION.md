# Workspace migration map — <folder> (approval before any move)

Repeating unit: <episode|client|record|…> · Form picked by human:
<pipeline|record-library|knowledge-bundle|context-map|system-map>
Tracked/backed up: <git status / backup path — required before migrate>

## Target tree

```
<proposed tree, smallest structure that carries the work>
```

## Classification + migration map

| Old path | Role (catalog/contract/factory/product/dead) | New path | Referrers found (internal + outside consumers) |
|---|---|---|---|
| | | | |

Dead → `_archive/` proposal only, never delete, and only with
zero live referrers. Case-fold collisions checked: <none|list —
CONTEXT.md vs context.md overwrites silently on macOS/Windows>.

## Approval

Human verdict: <approved|changes requested — name, date>
Nothing moves before this line is approved.

## Migrate + verify

- [ ] Copy to new home; parity verified (file count + content hash)
- [ ] Every referrer updated in the same change, or link left behind
- [ ] Entry AGENTS.md + contracts written; one home per fact
- [ ] `tools/workspace_walk.py <root>` 0 Floor; human walk verdict recorded
