# Recreate loop — fixture-good

## Licence fence

Structure studied only. Own copy, own assets, fictional brand.
Capability proof, never shipped as the target. Target picked by
human for the fixture.

## Brief framing

- Observed: target shows 24 routes, bilingual EN/AR marketing plus
  dashboard templates, measured from the public sitemap and pages.
- Inferred: audience is operations teams, inferred from dashboard
  density and pricing-page structure, not from supplied facts.
- Missing: real pricing, customer names, and Arabic reviewer are
  missing; labelled placeholders stand in for each in the build.
- Audience + purpose: fictional operations audience; purpose is
  proving bilingual dashboard + marketing capability, success is
  detector-clean EN/AR routes with seeded flows exercised.
- Questions: scope capped at four template types? Dark mode in or
  out this round? Both recorded for the human pick.

## Target score

| Criterion | Wt | Score | Evidence |
|---|---:|---:|---|
| Nav depth / IA | 15 | 12 | three levels plus footer sitemap |
| **Total** | **100** | **74** | strong teacher |

## Inventory

24 routes, 4 template types, component census in checks/.

## Skills inventory

| Skill | used / not-applicable | Evidence path or reason |
|---|---|---|
| motion-design (Emil + LottieFiles vendor) | used | checks/motion-route.md, vendor pinned |
| copywriting-voice | used | TONE.md + COPY.md EN/AR |
| design-review | used | checks/design-review.md human-eye pass |
| brand-identity | used | IDENTITY.md fictional brand |
| figcraft-design | used | design.figcraft canvas + proof sheet |
| svg-icon-logo | used | identity/options-sheet.svg own geometry |
| logo-design | used | identity/options-sheet.svg, local overrides |

## Identity + logo

Fictional brand name and wordmark, own palette and typography
EN/AR from brand-identity route. 6 numbered options on the sheet
identity/options-sheet.svg, shown inline, recommendation labelled
only. pick: pending (waiting-human). favicon: favicon.svg derived
from option 2 provisionally, regenerated after the pick.

## Style extract

style_extract.py per template; own token values derived.

## Backgrounds

Layered gradient plus grain texture inventoried per template;
own gradient/grain system built, no target assets.

## Motion

Ambient drift, entrance stagger, hover lift inventoried; own
equivalents built; prefers-reduced-motion parity proven.

## Transitions

Page, tab-state, language-switch, filter, reveal transitions
inventoried; View Transitions API own equivalent, fallback instant
swap where unsupported; prefers-reduced-motion instant parity;
RTL forward/back direction mirrored in AR.

## Canvas + codegen

design.figcraft canvas EN/AR desktop/mobile, proof sheet shown;
design2code used react target to src/App.tsx; token evidence:
fc_build 1 call, design2code 1 call, 4200 tokens vs 31000 tokens
hand-written estimate recorded in checks/token-route.md.

## Demo

Runnable entry demo/index.html; run: `python3 -m http.server 8000
--directory demo` then open localhost. Seeded fictional demo data:
12 demo records and a labelled demo account. Seeded-demo evidence:
checks/demo-smoke.md curl 200 plus screenshot walkthrough of the
seeded list/detail flows exercised.

## Copy

copywriting-voice route; TONE.md and COPY.md fictional brand EN/AR.

## Imagery

VectorCraft scenes plus PhotoCraft composites, manifest recorded.

## Navigation

navigation.md checklist done; nav_check 0 floor in checks/.

## Fidelity diff

visual_diff.py desktop/mobile/AR; own-brand deltas listed.

## Detector

detector.py FAIL 3 floor before gap-fix, output in checks/.

## Gap ledger

| Gap | Class | Evidence | Disposition | Kit commit |
|---|---|---|---|---|
| missing breadcrumb pattern | navigation | nav_check floor on inner pages | kit-fix | abc1234 |
| clone hero spacing | layout | visual_diff delta, own brand | project-only | — |
| dark mode scope | design | needs owner taste decision | deferred-human | — |

## Kit commit

abc1234 breadcrumb pattern plus nav gate, mirrors regenerated.

## Retest

detector rerun PASS 0 floor after kit fix (3 → 0); Arabic reviewer
UNVERIFIED; next target type docs centre for human pick.
