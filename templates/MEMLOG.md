# Memlog — {{PROJECT}}

Append-only decision/change log (references/bundles.md). Never
rewrite or delete an entry; a correction is a new entry that
supersedes the old one by date. Every `SPEC-KERNEL.md` change gets
an entry here in the same change. One entry per decision, gate
verdict, scope/cost change, or superseded assumption.

Entry format (copy per entry):

## {{DATE}} — [PLACEHOLDER: short title]
- What changed / decided: [PLACEHOLDER]
- Evidence: [PLACEHOLDER: file, checker output, human pick]
- Supersedes: none / entry dated [PLACEHOLDER]
