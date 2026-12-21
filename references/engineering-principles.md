# Engineering principles

Judgement, not dogma. Principles serve the product, the team that
maintains it, and measured cost — never the reverse. A principle
applied where its problem does not exist is a defect (premature
abstraction, interface-per-class, DRY-ing coincidental similarity).

## Library-first

Default: use a maintained library/package/crate; handroll only with a
recorded reason. Decision protocol, per need:

1. **Search** official ecosystem first (registry/docs of the chosen
   stack), then maintained community options. Record candidates.
2. **Check** licence (actual LICENSE), maintenance (recent release,
   issues answered), security (advisories, install scripts, telemetry),
   size/transitive weight, API fit, exit cost (wrap behind own seam
   when replacement is plausible).
3. **Pin** exact version + lockfile; bumps are reviewed diffs
   (references/pin-bump-review.md), never floating ranges in prod.
4. **Wrap** thinly where the library leaks into domain code; use it
   directly where it does not. No wrapper that only renames.
5. **Handroll only when** recorded in STACK.md/decision log: no
   maintained option, licence/security fail, need is tiny+stable
   (a 20-line pure function beats a dependency), or library cost
   (size, lock-in, behaviour) exceeds build+maintain cost. Security-
   critical primitives (crypto, auth, password hashing, sanitising)
   are never handrolled — library or platform, no exceptions.

Dependency budget: every dependency is attack surface + upgrade tax.
Prefer stdlib/platform, then one well-kept library over three small
ones. Audit: lockfile present, pins exact, `audit` command in CI.

## Complexity & performance (Big-O, N+1)

- State complexity where data grows: list/search/render paths name
  their Big-O and the expected n. O(n²) at n=50 is fine; at n=50k
  it is a launch defect. Measure before optimising; profile, don't
  guess. Constants and I/O usually dominate at product scale.
- **N+1 is a defect class:** query/fetch/render per item inside a
  loop over a collection. Batch, join, eager-load, or cache with a
  stated invalidation rule. Checker flags query-in-loop heuristics;
  reviewer confirms (some loops are genuinely sequential).
- Pagination/bounds on every list endpoint and render; timeouts and
  retries with backoff on every network call; no unbounded caches.

## Clean code / SOLID / DRY

- **Clean code:** names say intent; functions do one thing at one
  level; guard clauses over nesting; errors handled or propagated,
  never swallowed; comments explain why, code shows what.
- **SOLID by context:** single responsibility for modules that change
  for different reasons; depend on abstractions at real boundaries
  (DB, payments, email, clock) so tests/swaps are cheap; do not
  create an interface for one implementation with no test/swap need.
- **DRY = one source of truth for knowledge**, not identical text.
  Duplicated business rule = defect. Two similar-looking blocks that
  change for different reasons stay separate (rule of three before
  abstracting).
- **CLEAN/layered where it pays:** domain logic independent of
  framework/transport; adapters at edges; dependencies point inward.
  A marketing site or CRUD tool does not need four layers — a
  long-lived SaaS with payments does. Intake/stack decides, record it.
- Tests at the level of risk: unit for domain rules, integration for
  boundaries, e2e for money/auth/launch flows. Coverage % is not a
  goal; untested money/auth paths are a Floor.

## Mechanical vs judgement

Checker (`tools/engineering_check.py`, in detector): unpinned deps,
missing lockfile, query-in-loop (N+1 heuristic), function length /
nesting / branch complexity, swallowed errors, handrolled
crypto/auth signals, TODO without owner. Everything else — SOLID,
DRY-vs-coincidence, layering, Big-O fitness — is reviewer judgement
against this reference, recorded in review, not pattern-matched.
Escape hatch: `engineering-allow: <rule> <reason>` on the line;
reason required, reviewer reads them.

## Routing

`stack-router` applies library-first per layer; `frontend-code-review`
reviews code against this; `quality-gates` runs dependency audit +
complexity budgets pre-launch; `deploy` pins runtime/deps and records
rollback. New code in any skill follows this reference.
