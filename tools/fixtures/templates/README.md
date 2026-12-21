# design2code golden template fixtures

Snapshots of the design2code 3.2 golden frame (heading with hostile
copy + three repeated cards) emitted per template target. Source of
truth is the Rust unit test `golden_targets_escape_and_loop` in
`figcraft-plugins/src/design2code/src/lib.rs`; re-dump these files
when emitter output changes deliberately. `context.json` carries
hostile values on purpose: render checks must show them escaped.

Gate: `python3 tools/template_render_check.py` (structural always;
live render per engine when its runtime is available, else
UNVERIFIED for that engine — never silently passed).
