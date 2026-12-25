# Completeness / present gate (KIT-086)

Positive evidence before present.


- `COMPLETENESS.md` per project (templates/COMPLETENESS.md), axes:
  story, motion, motion-reduced, fidelity, reference, states,
  surface, truth, interactive-proof, quality, launch.
- Status `pass` (evidence path exists + cross-checks: motion CSS,
  reduced-motion, story arc markers, fidelity hash) |
  `waived` (human, dated, reasoned, revisitable; agent waiver
  floors) | `unverified` (labelled, floors at present).
- `tools/completeness_check.py PROJECT|--fixtures`;
  detector rules complete.manifest, story.arc, motion.inventory,
  motion.reduced, fidelity.picked, reference.bar, states.matrix,
  surface.matrix, truth.derived, proof.interactive,
  quality.budgets, launch.smoke (233 rules).
- `tools/gate.py PROJECT --stage present` runs completeness +
  detector + registers; AGENTS: no present/merge-ready incomplete.
- Detector wiring (2026-12-25): completeness is a named detector
  checker (`--only completeness`), not gate-only. present.* and
  completeness axes alias the same conditions
  (present.story=story.arc, present.motion=motion.inventory,
  present.fidelity=fidelity.picked, present.reference=reference.bar,
  present.completeness=complete.manifest): when both floor the
  same path the completeness finding stands and the present
  duplicate is suppressed — one floor per condition. Standalone
  checkers keep full output.

Remaining UNVERIFIED by design: native Arabic, real analytics/legal
review, host proof, independent taste judge — labelled, never
silently passed.
