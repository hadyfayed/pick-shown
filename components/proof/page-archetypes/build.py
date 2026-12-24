#!/usr/bin/env python3
"""Page-archetype provenance: FigCraft canvas -> design2code -> proof.

Run from repo root:  python3 components/proof/page-archetypes/build.py
Needs headless FigCraft (FIGCRAFT_CLI env, else ~/workspace/figcraft/install
/bin/figcraft-cli, else PATH) and figcraft-plugins/design2code in this repo.
Regenerates page-archetypes.figcraft (9 frames), generated.html (the nine
verbatim plugin.run "HTML + CSS" outputs, concatenated with markers — a
proof artefact, NOT a valid single page and never shipped), canvas.png
(whole-page render) and PROOF.md (sha256 + measured codegen losses).
"""
import hashlib, json, os, re, shutil, subprocess, sys, tempfile
sys.path.insert(0, 'tools')  # run from repo root, same pattern as proof/nav
from fcbuild import *

OUT = 'components/proof/page-archetypes'
CLI = (os.environ.get('FIGCRAFT_CLI')
       or os.path.expanduser('~/workspace/figcraft/install/bin/figcraft-cli'))
if not os.path.exists(CLI):
    CLI = shutil.which('figcraft-cli') or CLI

# Mix identity, values copied from docs/assets/site.css :root (read-only here).
COAL, COAL2, PAPER, PAPER2 = '#101114', '#191A1E', '#F2EDE1', '#E9E1CF'
INK, RED, AMBER, LINE, MUT, WHITE = '#17181C', '#E63B2E', '#E8A33D', '#D8CFBA', '#5C594F', '#FFFFFF'
W, H, GAP = 1200, 760, 80

def pos(i):
    return (i % 3) * (W + GAP), (i // 3) * (H + GAP)

def topbar(page, archetype, dark=False):
    bg = PAPER if dark else COAL
    fg = INK if dark else PAPER
    return frame('header-topbar', 0, 0, W, 72, fill=bg, children=[
        text('logo', 40, 22, 200, 'Pick Shown', size=20, weight=700, color=fg),
        text('page-label', 260, 26, 300, page, size=15, weight=600, color=RED if dark else AMBER),
        text('archetype-label', W - 440, 26, 400, archetype, size=15, color=fg, align='end'),
    ])

def title(page, sub, dark=False, x=40, y=104, w=760):
    fg = PAPER if dark else INK
    return [text('h1-' + page.lower(), x, y, w, page, size=56, weight=700, color=fg),
            text('subtitle', x, y + 76, w, sub, size=19, color=PAPER2 if dark else MUT)]

def chip(name, x, y, w, label, fill, fg, h=44, size=15):
    return frame(name, x, y, w, h, fill=fill, radius=8, children=[
        text(name + '-label', 0, (h - size * 1.35) / 2 + 1, w, label,
             size=size, weight=600, color=fg, align='center')])

# 1 — flows: journey map. A path with stops and human gates, not a card grid.
def flows(i):
    stops = [('Idea', 'unvalidated? assess first'), ('Intake', 'human picks the path'),
             ('Design', 'options shown, user picks'), ('Code', 'design2code + hand layer'),
             ('Launch', 'human go / no-go')]
    kids = [topbar('Flows', 'journey-map')] + title('Flows', 'Idea to product, with the human deciding at every gate.')
    kids.append(rect('path-line', 90, 430, 1020, 6, COAL, radius=3))
    for j, (name, note) in enumerate(stops):
        cx = 130 + j * 235
        above = j % 2 == 0
        cy = 300 if above else 500
        kids.append(ellipse('stop-' + name.lower(), cx - 17, 416, 34, 34, RED if j in (1, 4) else AMBER))
        kids.append(rect('stem-' + name.lower(), cx - 2, 350 if above else 450, 4, 66, MUT))
        kids.append(card('section-stop-' + name.lower(), cx - 100, cy - 44, 200, 92, [
            text('stop-name', 16, 12, 168, name, size=19, weight=700, color=INK),
            text('stop-note', 16, 42, 168, note, size=13, color=MUT)], fill=WHITE, radius=10, border=LINE))
        if j < 4:
            kids.append(rect('gate-' + str(j + 1), cx + 108, 424, 18, 18, COAL, rotation=45))
    kids.append(text('gate-legend', 40, 672, 900, '◆ human gate — WAITING-HUMAN is not a pass',
                     size=15, weight=600, color=RED))
    x, y = pos(i)
    return frame('flows-journey-map', x, y, W, H, fill=PAPER, children=kids)

# 2 — catalog: ledger rail. Filter rail + ruled ledger rows.
def catalog(i):
    rows = [('figcraft-design', 'core router', 'shipped'), ('copywriting-voice', 'core router', 'shipped'),
            ('brand-identity', 'core router', 'shipped'), ('frontend-code-review', 'core router', 'shipped'),
            ('css-frameworks', 'core router', 'shipped'), ('motion-design', 'core router', 'shipped')]
    kids = [topbar('Catalog', 'ledger-rail')]
    kids.append(frame('section-filter-rail', 0, 72, 264, H - 72, fill=COAL, children=[
        text('rail-h', 32, 36, 200, 'Filter', size=22, weight=700, color=PAPER)] + [
        chip('filter-' + s.lower(), 32, 92 + k * 60, 200, s, COAL2, AMBER if k == 0 else PAPER)
        for k, s in enumerate(['All', 'Core routers', 'Pulled-in', 'Plugins', 'Tools'])]))
    kids += title('Catalog', 'Every entry accounted for, line by line.', x=304, w=820)
    kids.append(frame('section-ledger', 304, 300, 856, 372, fill=WHITE, radius=10, children=[
        rect('ledger-head-bg', 0, 0, 856, 48, COAL),
        text('col-name', 24, 13, 320, 'NAME', size=13, weight=700, color=AMBER),
        text('col-kind', 380, 13, 220, 'KIND', size=13, weight=700, color=AMBER),
        text('col-status', 680, 13, 150, 'STATUS', size=13, weight=700, color=AMBER)] + [
        item for k, (n, kind, st) in enumerate(rows) for item in (
            text('row-name-' + n, 24, 66 + k * 48, 340, n, size=16, weight=600, color=INK),
            text('row-kind-' + n, 380, 66 + k * 48, 220, kind, size=15, color=MUT),
            text('row-status-' + n, 680, 66 + k * 48, 150, st, size=15, weight=600, color=RED),
            rect('row-rule-' + n, 24, 102 + k * 48, 808, 1, LINE))]))
    x, y = pos(i)
    return frame('catalog-ledger-rail', x, y, W, H, fill=PAPER, children=kids)

# 3 — skills: router board. One router, branches to the skills it routes to.
def skills(i):
    branches = [('copywriting-voice', 70, 300), ('brand-identity', 70, 470), ('figcraft-design', 70, 620),
                ('frontend-code-review', 850, 300), ('css-frameworks', 850, 470), ('quality-gates', 850, 620)]
    kids = [topbar('Skills', 'router-board')] + title('Skills', 'Routers first: the board sends work to the skill that owns it.')
    for name, bx, by in branches:
        left = bx < 600
        kids.append(rect('branch-' + name, 350 if left else 720, by + 20, 130, 4, MUT))
        kids.append(chip('skill-' + name, bx, by, 280, name, WHITE, INK, h=48))
    kids.append(frame('section-router', 480, 380, 240, 150, fill=COAL, radius=14, children=[
        text('router-label', 0, 34, 240, 'ROUTER', size=26, weight=700, color=AMBER, align='center'),
        text('router-note', 20, 78, 200, 'census first, no silent skips', size=13, color=PAPER, align='center')]))
    x, y = pos(i)
    return frame('skills-router-board', x, y, W, H, fill=PAPER, children=kids)

# 4 — tools: terminal belt. A terminal window over a belt of tool tiles.
def tools(i):
    lines = [('$ agent_doctor.py --harness <name>', AMBER), ('doctor: READY — restart in kit root only', PAPER),
             ('$ figcraft-cli run build.json --out design.figcraft', AMBER),
             ('9 frames · variables mirrored · render written', PAPER),
             ('$ detector.py . --summary', AMBER), ('floor 0 · reflex justified in writing', PAPER)]
    kids = [topbar('Tools', 'terminal-belt', dark=True)] + title('Tools', 'Commands you can run, output you can check.', dark=True)
    kids.append(frame('section-terminal', 40, 276, 1120, 300, fill=COAL2, radius=12, children=[
        ellipse('dot-red', 24, 20, 14, 14, RED), ellipse('dot-amber', 48, 20, 14, 14, AMBER),
        ellipse('dot-paper', 72, 20, 14, 14, PAPER)] + [
        text('term-line-' + str(k), 28, 58 + k * 38, 1060, s, size=17, color=c)
        for k, (s, c) in enumerate(lines)]))
    for k, name in enumerate(['fcbuild', 'detector', 'gate', 'design-lint', 'overflow-check']):
        kids.append(chip('tool-' + name, 40 + k * 228, 624, 208, name, AMBER if k == 1 else PAPER, COAL, h=56, size=16))
    x, y = pos(i)
    return frame('tools-terminal-belt', x, y, W, H, fill=COAL, children=kids)

# 5 — search: command center. One big command bar, facets, results, shortcuts.
def search(i):
    kids = [topbar('Search', 'command-center')] + title('Search', 'Find a page, skill or proof without digging.')
    kids.append(frame('section-command-bar', 40, 272, 1120, 76, fill=WHITE, radius=12, children=[
        text('search-query', 28, 24, 760, 'design2code provenance…', size=21, color=MUT),
        button('button-search', 880, 14, 212, 48, 'Search', RED, size=16, radius=8)],
        stroke=LINE, strokeWeight=1))
    kids.append(frame('section-facets', 40, 384, 240, 316, fill=PAPER2, radius=10, children=[
        text('facets-h', 24, 20, 192, 'Narrow by', size=17, weight=700, color=INK)] + [
        chip('facet-' + s.lower(), 24, 62 + k * 56, 192, s, WHITE, INK)
        for k, s in enumerate(['Pages', 'Skills', 'Proof', 'Plugins'])]))
    results = [('Page archetypes — FigCraft provenance', 'proof'), ('Nav cycle — canvas to partial', 'proof'),
               ('Design to code — plugin export', 'plugins'), ('Router board — skills', 'skills')]
    kids.append(frame('section-results', 308, 384, 560, 316, fill=WHITE, radius=10, children=[
        item for k, (n, kind) in enumerate(results) for item in (
            text('result-' + str(k), 24, 26 + k * 72, 400, n, size=16, weight=600, color=INK),
            text('result-kind-' + str(k), 440, 26 + k * 72, 96, kind, size=13, weight=700, color=RED),
            rect('result-rule-' + str(k), 24, 62 + k * 72, 512, 1, LINE))]))
    kids.append(frame('section-shortcuts', 896, 384, 264, 316, fill=COAL, radius=10, children=[
        text('keys-h', 24, 20, 216, 'Keys', size=17, weight=700, color=AMBER)] + [
        text('key-' + str(k), 24, 64 + k * 52, 216, s, size=15, color=PAPER)
        for k, s in enumerate(['/  focus search', '↑ ↓  move', '↵  open result', 'esc  clear'])]))
    x, y = pos(i)
    return frame('search-command-center', x, y, W, H, fill=PAPER, children=kids)

# 6 — gallery: wall. Varied tiles hung at varied heights, captions under.
def gallery(i):
    tiles = [(40, 280, 340, 300, COAL, 'Mix identity', PAPER), (404, 280, 340, 190, RED, 'Pick frame', WHITE),
             (768, 280, 392, 240, AMBER, 'Shown stack', COAL), (404, 518, 340, 182, PAPER2, 'Banners', INK),
             (768, 544, 392, 156, WHITE, 'Gallery proof', INK)]
    kids = [topbar('Gallery', 'wall')] + title('Gallery', 'Work hung on the wall, captioned, nothing invented.')
    for k, (tx, ty, tw, th, fill, cap, fg) in enumerate(tiles):
        kids.append(frame('section-tile-' + str(k), tx, ty, tw, th, fill=fill, radius=10, children=[
            text('tile-mark-' + str(k), 24, 20, tw - 48, 'PS', size=34, weight=700, color=fg),
            text('tile-caption-' + str(k), 24, th - 48, tw - 48, cap, size=17, weight=600, color=fg)],
            stroke=LINE, strokeWeight=1))
    kids.append(text('wall-note', 40, 640, 340, 'Real pages, rendered —\nnot direction boards.', size=16, color=MUT))
    x, y = pos(i)
    return frame('gallery-wall', x, y, W, H, fill=PAPER, children=kids)

# 7 — proof: exhibit. Claim on a plinth, evidence panels beside it.
def proof(i):
    kids = [topbar('Proof', 'exhibit')] + title('Proof', 'Claims exhibited with the evidence that backs them.')
    kids.append(frame('section-plinth', 40, 292, 520, 330, fill=COAL, radius=12, children=[
        text('exhibit-label', 32, 28, 456, 'EXHIBIT', size=14, weight=700, color=AMBER),
        text('claim', 32, 66, 456, 'Canvas first.\nCode from the\ncanvas, losses\nnamed.', size=40, weight=700, color=PAPER),
        rect('plinth-rule', 32, 286, 120, 6, RED)]))
    panels = [('Canvas', '9 archetype frames, mix identity variables'),
              ('Codegen', 'design2code plugin.run, HTML + CSS'),
              ('Hashes', 'sha256 recorded in PROOF.md')]
    for k, (h, b) in enumerate(panels):
        kids.append(card('section-evidence-' + h.lower(), 596, 292 + k * 116, 564, 100, [
            text('evidence-h', 24, 16, 516, h, size=19, weight=700, color=INK),
            text('evidence-b', 24, 50, 516, b, size=15, color=MUT)], fill=WHITE, radius=10, border=LINE))
    kids.append(frame('section-sha-strip', 40, 652, 1120, 56, fill=COAL2, radius=8, children=[
        text('sha-text', 24, 16, 1072, 'sha256 · page-archetypes.figcraft · generated.html · canvas.png — see PROOF.md',
             size=15, color=AMBER)]))
    x, y = pos(i)
    return frame('proof-exhibit', x, y, W, H, fill=PAPER, children=kids)

# 8 — plugins: pack shelf. Plugin boxes standing on shelves.
def plugins(i):
    shelves = [[('design-lint', COAL, PAPER), ('design2code', RED, WHITE), ('token-binder', AMBER, COAL)],
               [('redraw', PAPER2, INK), ('tidy-names', COAL, PAPER), ('swatch-grid', WHITE, INK)]]
    kids = [topbar('Plugins', 'pack-shelf')] + title('Plugins', 'The pack, shelved: import and run in the same session.')
    for r, row in enumerate(shelves):
        sy = 452 + r * 196
        for k, (name, fill, fg) in enumerate(row):
            bx = 70 + k * 380
            kids.append(frame('section-plugin-' + name, bx, sy - 140, 320, 140, fill=fill, radius=8, children=[
                text('plugin-name', 24, 24, 272, name, size=22, weight=700, color=fg),
                text('plugin-note', 24, 92, 272, 'FigCraft plugin', size=14, color=fg)],
                stroke=LINE, strokeWeight=1))
        kids.append(rect('shelf-' + str(r), 40, sy, 1120, 14, COAL, radius=4))
    x, y = pos(i)
    return frame('plugins-pack-shelf', x, y, W, H, fill=PAPER, children=kids)

# 9 — pulled: library shelves. Vendor sections, book spines of varied height.
def pulled(i):
    groups = [('Impeccable', [RED, COAL, AMBER, PAPER2, COAL2, RED]),
              ('Hallmark', [AMBER, PAPER2, COAL, RED, PAPER2]),
              ('Community', [COAL2, AMBER, WHITE, COAL, RED, AMBER, PAPER2])]
    kids = [topbar('Pulled', 'library-shelves')] + title('Pulled', 'Third-party skills, fetched pinned at install — never vendored.')
    for r, (vendor, spines) in enumerate(groups):
        sy = 300 + r * 152
        kids.append(text('vendor-' + vendor.lower(), 40, sy, 220, vendor, size=19, weight=700, color=INK))
        bx = 290
        for k, fill in enumerate(spines):
            bh = 78 + ((k * 17 + r * 11) % 34)
            kids.append(rect('spine-' + vendor.lower() + '-' + str(k), bx, sy + 96 - bh, 52, bh, fill, radius=4))
            bx += 66
        kids.append(rect('library-shelf-' + str(r), 280, sy + 96, 880, 10, COAL, radius=3))
    x, y = pos(i)
    return frame('pulled-library-shelves', x, y, W, H, fill=PAPER, children=kids)

BUILDERS = [flows, catalog, skills, tools, search, gallery, proof, plugins, pulled]
NAMES = ['flows-journey-map', 'catalog-ledger-rail', 'skills-router-board',
         'tools-terminal-belt', 'search-command-center', 'gallery-wall',
         'proof-exhibit', 'plugins-pack-shelf', 'pulled-library-shelves']

def run_cli(args, script=None):
    with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False) as f:
        if script is not None:
            json.dump(script, f)
        path = f.name
    try:
        cmd = [CLI] + [a.replace('{script}', path) for a in args]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0:
            raise SystemExit(f"{' '.join(cmd)} failed ({r.returncode}):\n{r.stdout}\n{r.stderr}")
        return r.stdout
    finally:
        os.unlink(path)

def sha(path):
    return hashlib.sha256(open(path, 'rb').read()).hexdigest()

def main():
    frames = [b(i) for i, b in enumerate(BUILDERS)]
    script = build('Pick Shown page archetypes', [('Page archetypes', frames)],
                   variables={'color/coal': COAL, 'color/paper': PAPER,
                              'color/red': RED, 'color/amber': AMBER},
                   page_bg='#E9E1CF')
    canvas = f'{OUT}/page-archetypes.figcraft'
    run_cli(['run', '{script}', '--out', canvas], script)
    print(run_cli(['info', canvas]).strip())

    exports = []
    for name in NAMES:
        found = json.loads(run_cli(['run', '{script}', '--in', canvas],
                                   [{'command': 'node.find',
                                     'params': {'name': name, 'type': 'frame'}}]).strip())
        fid = found['result']['ids'][0]
        out = run_cli(['run', '{script}', '--in', canvas], [
            {'command': 'select.set', 'params': {'ids': [fid]}},
            {'command': 'plugin.import', 'params': {
                'path': 'figcraft-plugins/design2code/figcraft-plugin.json', 'confirm': True}},
            {'command': 'plugin.run', 'params': {
                'id': 'dev.hady.design2code', 'command': 'export',
                'params': {'target': 'HTML + CSS', 'tokens': True}}}])
        steps = [json.loads(line) for line in out.strip().splitlines()]
        run = [s for s in steps if s['command'] == 'plugin.run'][0]
        assert run['ok'], run
        exports.append((name, run['result']['output']))
        print(name, 'bytes', run['result']['output'].get('bytes'))

    gen = f'{OUT}/generated.html'
    with open(gen, 'w') as f:
        f.write('<!-- Page-archetype design2code proof: the nine verbatim plugin.run\n'
                '     "HTML + CSS" outputs concatenated with markers. NOT a valid\n'
                '     single page, never shipped; hand layer restores semantics/\n'
                '     RTL/motion/states per PROOF.md before any partial ships. -->\n')
        for name, output in exports:
            f.write(f'\n<!-- ===== frame: {name} ===== -->\n')
            f.write(output['code'].rstrip() + '\n')

    png = f'{OUT}/canvas.png'
    run_cli(['render', canvas, '--out', png, '--scale', '0.5'])

    code = open(gen).read()
    stats = {tag: len(re.findall(r'<' + tag + r'[\s>]', code))
             for tag in ('div', 'p', 'h1', 'h2', 'button', 'nav', 'header', 'section', 'a', 'ul', 'li')}
    losses = {
        'physical margin-left/right': len(re.findall(r'margin-(?:left|right)\s*:', code)),
        'logical margin-inline': len(re.findall(r'margin-inline', code)),
        'href attributes': len(re.findall(r'href=', code)),
        'aria- attributes': len(re.findall(r'aria-', code)),
        'data-layer attributes': len(re.findall(r'data-layer=', code)),
        'TODO(agent) markers': len(re.findall(r'TODO\(agent\)', code)),
        'prefers-reduced-motion': len(re.findall(r'prefers-reduced-motion', code)),
        '@media blocks': len(re.findall(r'@media', code)),
    }
    ver = subprocess.run([CLI, '--version'], capture_output=True, text=True).stdout.strip()
    rows = '\n'.join(f'| {n} | {o.get("bytes")} | {o.get("buttons")} | {o.get("absolute")} |'
                     for n, o in exports)
    hashes = '\n'.join(f'| `{p}` | `{sha(p)}` |' for p in
                       [f'{OUT}/build.py', canvas, gen, png])
    with open(f'{OUT}/PROOF.md', 'w') as f:
        f.write(f"""# Page-archetype proof: FigCraft -> design2code

Built 2026-12-24 headless {ver} (`build.py`, fcbuild, same pattern as
`components/proof/nav/build.py`) -> `page-archetypes.figcraft`, one page
"Page archetypes", 9 frames in a 3x3 grid, mix identity variables
color/coal `{COAL}` / color/paper `{PAPER}` / color/red `{RED}` /
color/amber `{AMBER}` (values from `docs/assets/site.css` :root) ->
per frame: `node.find` + `select.set` + `plugin.import`
(figcraft-plugins/design2code) + `plugin.run` export target
"HTML + CSS" -> the nine verbatim outputs concatenated with markers in
`generated.html` (proof artefact, not a valid single page, never
shipped) -> `canvas.png` whole-page render at 0.5x.

| frame | design2code bytes | buttons | absolute |
|---|---|---|---|
{rows}

## sha256

| file | sha256 |
|---|---|
{hashes}

(PROOF.md itself excluded; regenerate with `build.py` from repo root.
build.py/generated.html/canvas.png are byte-stable across reruns;
the .figcraft binary is not — its hash changes per build, so PROOF.md
must be regenerated with it, never copied across builds.)

## What survived (measured in generated.html)

Element counts across the nine exports: {stats}.
Other markers: {losses}.
Tokens as CSS variables (value-matched to the four mix variables),
text, colours, radii, button elements with focus/hover/active, and
whatever semantics layer naming earned (see counts above — compare
nav proof, where naming alone earned none).

## What codegen lost (hand layer must restore, never silently)

- Semantics/landmarks and real links: no href is invented by design;
  interactive-looking chips/filters/tiles stayed div/p — only the one
  layer named button-* became a <button>, and no <nav>/<a> was emitted
  (h1/header/section naming did survive: see counts).
  heading order, nav/header/section truth and aria state must be
  checked against the counts above after assembly, per page.
- RTL/Arabic: check the physical-vs-logical counts above; Arabic copy,
  dir handling and native review are not in canvas or code (UNVERIFIED).
- Motion: canvas is static; transitions/reveal/reduced-motion beyond
  any generated guard are hand-layer work.
- States/variants: hover/focus only where generated; en/ar/dark
  variants and disabled/empty/error/loading states are not in canvas.
- Responsive: frames are fixed 1200x760 archetypes; breakpoint
  behaviour, overflow at 320/390 and text scaling must be proven in
  the shipped pages, not assumed from fluid shell code.
- Data truth: canvas labels are archetype specimens (real page/skill/
  plugin names, no invented counts); shipped pages must derive counts
  and lists from source data, never copy specimen text as fact.
- Search/forms/interaction wiring, SEO/head, internal-link truth:
  assembled-page responsibilities, absent here.

Verdict: design2code output is a starting skeleton per archetype, not
the shipped page. Shipped page = generated skeleton + semantic/RTL/
motion/state/data layer, with every hand addition listed here or in a
registry waiver. inspect.code is not used as proof (empty on nav).
""")
    print('wrote', canvas, gen, png, f'{OUT}/PROOF.md')

if __name__ == '__main__':
    main()
