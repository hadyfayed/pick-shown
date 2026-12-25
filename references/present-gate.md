# Present gate

Floors, not reminders:

1. **Story-first home** — grievance/problem, method/how, proof,
   join/CTA, FAQ/limits before counts/catalog. A home about
   itself (skills/rules counts) is not a story.
2. **Motion required or waived** — transitions/animation actually
   applied (declared-but-dead `@keyframes` floor: the ticker
   keyframes existed unapplied), `prefers-reduced-motion`
   honoured, transform/opacity only, no layout shift. Waiver:
   `PRESENT-WAIVERS.md` with `motion: <human reason>`.
3. **Exact fidelity to picked design** — picked source declared
   in `PRESENT.md` requires `FIDELITY.md` side-by-side evidence.
   An adaptation presented as the picked design floors.
4. **Reference comparison** — `PRESENT.md` names reference(s),
   taken = structure, not taken = text/assets, or none + reason.
5. **Completeness before present** — `PRESENT.md` checklist:
   story, motion, fidelity, reference, screenshots,
   axe-or-UNVERIFIED, crawl, detector; each `[x]` + evidence,
   waived + reason, or UNVERIFIED labelled.

Motion rules (Emil): ease-out entrances, interruptible
transitions over keyframes for state, stagger 50-80ms, hover/
active feedback, page transitions where static-feasible
(view-transition), reduced-motion disables all.

Alias: present.* duplicates completeness axes (story/motion/
fidelity/reference/manifest). In detector output the completeness
finding stands and the present duplicate suppresses; standalone
present_check.py output is unchanged. See references/completeness.md.
