# FigCraft design — principles + frame guidance

Loaded on demand from `figcraft-design` SKILL.md (progressive
disclosure): read before building frames.

## Apply design principles

- Make typography carry the personality. Choose type deliberately for this brief, set a clear scale with intentional weights and spacing, and keep line lengths under about 80 characters.

- Treat Inter as the portable default because it is built into FigCraft. A system font may render here and be missing for the user, so use one only when the brief demands it, render with `--no-system-fonts` to see the portable result, and say which fonts the file depends on. When personality must come from type, first try scale, weight, and spacing within Inter before reaching for an unbundled family.

- Keep icons simple and verified. Text glyphs are the de facto icon path in scripted builds, and simple geometric and arrow glyphs such as ↑ ↓ → ⇄ + ✓ have rendered correctly, while emoji and detailed pictographs can render as broken shapes, as a bell glyph did in an early test. Render and inspect every glyph at final size, keep one consistent chip treatment and color, and hand draw important icons from basic vector shapes when no glyph is trustworthy.

- Let visual structure encode information. Numbering belongs on real sequences, labels must say something true, and dividers should group content rather than decorate it.

- Avoid spending free choices on current AI design defaults such as the cream and serif and terracotta palette, near black with a single acid accent, identical rounded cards with the same soft shadow, purple to blue gradient washes, and tracked out all caps eyebrow labels above every heading.

- Use one spacing rhythm and a small radius scale from the brief, and let hierarchy come from size, weight, and space before reaching for borders and shadows.

- Write copy that sounds like the product. Specific names, numbers, and verbs beat generic claims, and templated copy makes a design feel templated.

- Check contrast numerically for text on every background in the brief, before building, and record the pairs and ratios in the brief. Aim for WCAG AA at minimum, meaning 4.5 to 1 for normal text and 3 to 1 for large text, and never put gray text on a colored background without verifying it stays readable. Compute relative luminance per WCAG: linearize each sRGB channel with `c / 12.92` when `c <= 0.03928`, else `((c + 0.055) / 1.055) ** 2.4`, then `L = 0.2126 * R + 0.7152 * G + 0.0722 * B`, and the ratio is `(L_lighter + 0.05) / (L_darker + 0.05)`. This caught a real 4.18 to 1 failure in an early test.

## Frame guidance for web and mobile

- Design mobile app screens at 390 by 844 unless the brief says otherwise, with a status bar, one clear primary action, touch targets of at least 44 points, and a bottom navigation only when the app truly has top level sections.

- Design web heroes at 1440 wide with the most characteristic thing in the subject world first, whether that is a headline, an image, or a live looking product moment.

- Show the product itself on marketing surfaces when possible, such as a phone mockup of the same app beside the web hero, so the two frames tell one story.

- Keep one idea per frame and let whitespace do the grouping. Cramped padding and cards nested in cards are quality problems, not density.

- Design mobile frames for real device behaviour, not a shrunken desktop: no hover-dependent affordances, safe-area aware top and bottom spacing, primary actions reachable by thumb, and text that survives larger accessibility sizes without clipping. These pitfalls are the canvas equivalents of the mobile-native rules in emilkowalski's skills.

- Stress every data-bearing component with the worst realistic content before delivering: longest names, largest amounts, empty and error states, missing images, and a second currency or locale where relevant. A component that only works with tidy sample data is not finished. This adapts the break-ui idea from emilkowalski's skills.

