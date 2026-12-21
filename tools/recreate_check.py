#!/usr/bin/env python3
"""Recreate-loop gate: a clone must teach the kit, mechanically.

Triggered only for recreate builds: RECREATE.md present, or
ROUTING.md routes `recreate-loop` as used. Non-recreate projects
pass untouched. When triggered, Floor when:
- RECREATE.md missing (routed used but no loop artefact);
- a loop section (licence fence, brief framing, target score,
  inventory, skills inventory, identity + logo, style extract,
  backgrounds, motion, transitions, canvas + codegen, demo, copy,
  imagery, navigation, fidelity diff, detector, gap ledger, kit
  commit, retest) is missing, near-empty, or placeholder/TODO;
- brief framing lacks observed/inferred/missing depth, audience +
  purpose, or open questions (or none + reason) — a recreate passed
  with no framing at all (KIT-059);
- identity + logo cites no existing numbered-options sheet and no
  human identity/logo-waiver, states no pick status (pending
  allowed), or no favicon (existing file, pending-with-pick, or
  waiver naming it) — text wordmark by default is a skip;
- demo cites no existing runnable entry, no run command, or no
  seeded demo evidence — loose HTML nobody can run is not a demo;
- transitions names no mechanism (View Transitions/equivalent/none
  stated), no unsupported fallback, or no reduced-motion parity;
- skills inventory omits motion-design (Emil+LottieFiles vendor
  route), copywriting-voice, design-review, figcraft-design,
  brand-identity, svg-icon-logo, or logo-design, or names one
  without used+evidence / not-applicable+reason;
- canvas + codegen: no existing .figcraft canvas cited, or no
  design2code route (target+output+token/call evidence) and no
  human design2code-waiver (named human+date+reason+cost accepted)
  — hand-written HTML skipping the canvas/plugin the kit built to
  save agent tokens is the Lahza failure, not a shortcut;
- licence fence does not state own copy + own assets + never
  shipped (capability proof, not a clone deliverable);
- target score has no numeric Total;
- gap ledger has no row, or a row lacks a disposition
  (kit-fix/project-only/deferred-human/rejected) or evidence;
- a kit-fix row cites no commit hash (gap claimed fixed in kit
  without the commit is a claim, not evidence);
- retest section does not mention the detector rerun.
Loop + rubric: references/recreate-loop.md; artefact template:
templates/RECREATE.md.
Usage: recreate_check.py <project-or-site-dir> [--json] [--fixtures]
Exit 1 on Floor findings.
"""
import json, re, sys
from datetime import date
from pathlib import Path

SECTIONS = ["licence fence", "brief framing", "target score",
            "inventory", "skills inventory", "identity + logo",
            "style extract", "backgrounds", "motion",
            "transitions", "canvas + codegen", "demo", "copy", "imagery",
            "navigation",
            "fidelity diff", "detector", "gap ledger",
            "kit commit", "retest"]
DISPOSITIONS = {"kit-fix", "project-only", "deferred-human", "rejected"}
HASH = re.compile(r"\b[0-9a-f]{7,40}\b")
GENERIC_HUMANS = {"human", "team", "agent", "ai", "executor", "owner",
                  "user", "client", "reviewer", "someone", "none"}
PLACEHOLDER = re.compile(r"\[PLACEHOLDER|\bTODO\b|\bTBD\b")

def human_waiver(body, kind):
    """`<kind>-waiver: <named human> YYYY-MM-DD <reason>` or None.
    Agent/generic self-waiver never counts."""
    m = re.search(rf"{kind}-waiver:\s*(\S+)\s+"
                  r"(\d{4}-\d{2}-\d{2})\s+(.+)", body, re.I)
    if not m or m.group(1).lower() in GENERIC_HUMANS \
            or len(m.group(3)) < 20:
        return None
    try:
        return m if date.fromisoformat(m.group(2)) <= date.today() else None
    except ValueError:
        return None

def cited_paths(body, exts):
    return re.findall(r"[\w./-]+\.(?:" + exts + r")\b", body)

def existing_cited(target, paths):
    return any((base / c).is_file() and (base / c).stat().st_size > 0
               for c in paths for base in roots(target))

def label_text(body, label):
    m = re.search(rf"\b{label}\b\**\s*:\s*(.+)", body, re.I)
    return m.group(1).strip() if m else ""

def roots(target):
    p = Path(target).expanduser()
    return [p, p.parent] if p.is_dir() else [p.parent]

def find(target, name):
    for r in roots(target):
        if (r / name).exists():
            return r / name
    return None

def triggered(target):
    if find(target, "RECREATE.md"):
        return True
    routing = find(target, "ROUTING.md")
    if routing:
        for line in routing.read_text(errors="ignore").splitlines():
            m = re.match(r"\|\s*`?recreate-loop`?\s*\|\s*`?([a-z-]+)`?\s*\|", line)
            if m and m.group(1) == "used":
                return True
    return False

def sections(text):
    out, cur, buf = {}, None, []
    for line in text.splitlines():
        m = re.match(r"##\s+(.+)", line)
        if m:
            if cur:
                out[cur] = "\n".join(buf)
            cur, buf = m.group(1).strip().lower(), []
        elif cur:
            buf.append(line)
    if cur:
        out[cur] = "\n".join(buf)
    return out

def check_brief(bf):
    out = []
    def floor(rule, msg):
        out.append((rule, msg))
    if bf and not PLACEHOLDER.search(bf):
        for label in ("observed", "inferred", "missing"):
            if len(re.findall(r"[A-Za-z0-9]+", label_text(bf, label))) < 4:
                floor("recreate.loop",
                      f"brief framing: '{label}:' missing or shallow — frame "
                      "the brief before build: what was observed (source), "
                      "inferred (from what), and missing (unknowns), each "
                      "with substance, not a one-line summary")
        if not re.search(r"audience|users?|customers?|visitors?|readers?",
                         bf, re.I) or not re.search(
                r"purpose|goal|success|outcome|job to be done", bf, re.I):
            floor("recreate.loop",
                  "brief framing names no audience + purpose/success — who "
                  "the rebuild serves and what it must prove, or framing "
                  "did not happen")
        questions = label_text(bf, "questions")
        if "?" not in bf and not (re.search(r"\bnone\b", questions, re.I)
                and len(re.findall(r"[A-Za-z0-9]+", questions)) >= 5):
            floor("recreate.loop",
                  "brief framing asks no questions — list open questions "
                  "for the human (pick/scope/facts), or 'questions: none' "
                  "with the reason the brief is complete")
        if len(re.findall(r"\S+", bf)) < 40:
            floor("recreate.loop",
                  "brief framing under 40 words — framing depth, not a "
                  "caption: observed/inferred/missing + questions filled "
                  "before inventory hardens into assumptions")
    return out

def check_identity(target, idn):
    out = []
    def floor(rule, msg):
        out.append((rule, msg))
    if idn and not PLACEHOLDER.search(idn):
        waiver = human_waiver(idn, r"(?:identity|logo)")
        sheet = [c for c in cited_paths(idn, r"png|jpe?g|svg|html|pdf")
                 if not Path(c).name.lower().startswith("favicon")]
        if not existing_cited(target, sheet) and not waiver:
            floor("recreate.loop",
                  "identity + logo cites no existing options sheet and no "
                  "human identity-waiver/logo-waiver (named+date+reason) "
                  "— show numbered logo/icon options as a rendered sheet "
                  "file; a default text wordmark skips identity")
        if not waiver and not re.search(
                r"\b[2-9]\d?\s+(?:numbered\s+)?(?:logo\s+|mark\s+|icon\s+)?"
                r"options?\b|numbered options|options?\s+1\s*[-\u2013\u2014]",
                idn, re.I):
            floor("recreate.loop",
                  "identity + logo states no numbered options count — "
                  "options are numbered for the human pick (recommendation "
                  "labelled only), one unnumbered mark is a commitment")
        pick_pending = bool(re.search(
            r"pick\s*[:\-\u2014]?\s*pending|pending\s+(?:human\s+)?pick",
            idn, re.I))
        if not waiver and not (pick_pending or re.search(
                r"pick\s*[:\-\u2014]\s*(?:#?\d|option\s*\d|picked|chosen)",
                idn, re.I)):
            floor("recreate.loop",
                  "identity + logo states no pick status — 'pick: pending' "
                  "(waiting-human, allowed) or the picked option number; "
                  "silence commits a mark nobody chose")
        favicon_files = [c for c in cited_paths(idn, r"svg|png|ico")
                         if Path(c).name.lower().startswith("favicon")]
        favicon_ok = existing_cited(target, favicon_files) \
            or (pick_pending and re.search(r"favicon\s*:\s*pending", idn, re.I)) \
            or (waiver and "favicon" in waiver.group(3).lower())
        if not favicon_ok:
            floor("recreate.loop",
                  "identity + logo has no favicon — cite an existing "
                  "favicon.svg/png/ico derived from the mark, state "
                  "'favicon: pending' while the pick is pending, or the "
                  "human waiver names the favicon too")
        depth = sum(bool(re.search(pat, idn, re.I)) for pat in
                    (r"wordmark|brand name|naming", r"palette|colou?r",
                     r"typography|typeface|font", r"fictional brand"))
        if depth < 2:
            floor("recreate.loop",
                  "identity + logo is logo-only — identity depth needs at "
                  "least two of wordmark/naming, palette, typography, "
                  "fictional-brand framing (brand-identity route)")
    return out

def check_demo(target, demo):
    out = []
    def floor(rule, msg):
        out.append((rule, msg))
    if demo and not PLACEHOLDER.search(demo):
        entry = cited_paths(demo, r"html|py|mjs|js|ts|tsx|sh|json")
        if not existing_cited(target, entry):
            floor("recreate.loop",
                  "demo cites no existing runnable entry — cite the entry "
                  "file (index.html/app/package.json/…) that exists in the "
                  "tree; loose HTML with no entry is not a demo")
        run = re.search(r"(?im)^[^\n]*\brun\b[^\n:]*:\s*`?([^\n`]+)", demo)
        if not run or not re.search(
                r"python3?|node|npm|pnpm|yarn|bun|npx|\bopen\b|serve|"
                r"http\.server|vite|\./|localhost|127\.0\.0\.1",
                run.group(1), re.I):
            floor("recreate.loop",
                  "demo states no run command — 'run: <command>' that "
                  "serves/launches the entry (server, dev command, open), "
                  "so a human can run it without archaeology")
        if not re.search(r"seed(?:ed)?\b|demo data|fixture data", demo, re.I):
            floor("recreate.loop",
                  "demo has no seeded content — seed fictional demo data "
                  "(records/accounts/content labelled demo) so flows are "
                  "exercisable, empty shells prove nothing")
        if not re.search(r"screenshot|smoke|curl|\b200\b|checks/|verified|"
                         r"exercised|walkthrough|tested", demo, re.I):
            floor("recreate.loop",
                  "demo has no seeded-demo evidence — record the run being "
                  "exercised (smoke/curl/screenshot/walkthrough in checks/), "
                  "a run command nobody ran is a claim")
    return out

def check(target):
    if not triggered(target):
        return []
    out = []
    def floor(rule, msg, path):
        out.append(("FLOOR", msg, str(path), rule))
    f = find(target, "RECREATE.md")
    if not f:
        floor("recreate.loop",
              "recreate-loop routed used but RECREATE.md missing — stamp "
              "templates/RECREATE.md (project_init --recreate) and run the loop",
              target)
        return out
    secs = sections(f.read_text(errors="ignore"))
    def sec(name):
        if name in secs:
            return secs[name]
        return next((v for k, v in secs.items() if k.startswith(name)), None)
    for name in SECTIONS:
        body = sec(name)
        if body is None:
            floor("recreate.loop", f"RECREATE.md missing section '{name}'", f)
            continue
        stripped = re.sub(r"[\s|:-]+", "", body)
        if len(stripped) < 20:
            floor("recreate.loop", f"RECREATE.md section '{name}' near-empty — fill it or the loop did not happen", f)
        elif re.search(r"\[PLACEHOLDER|\bTODO\b|\bTBD\b", body):
            floor("recreate.loop", f"RECREATE.md section '{name}' still placeholder/TODO — loop step not done", f)
    bg = sec("backgrounds") or ""
    if bg and not re.search(r"layer|gradient|texture|grain|image|video|canvas|pattern|flat|none", bg, re.I):
        floor("recreate.loop",
              "backgrounds section names no background layers — inventory the target's "
              "background system (layers/gradient/texture/media) or state flat/none with evidence; "
              "a flat rebuild of a layered target is a fidelity defect (Lahza v1)", f)
    mo = sec("motion") or ""
    if mo and not re.search(r"reduced-motion|prefers-reduced-motion", mo, re.I):
        floor("recreate.loop",
              "motion section does not state reduced-motion parity — inventory target motion "
              "(ambient/entrance/scroll/hover/state) and prove the rebuild honours "
              "prefers-reduced-motion, or state no-motion with evidence", f)
    tr = sec("transitions") or ""
    if tr and not re.search(r"\[PLACEHOLDER|\bTODO\b|\bTBD\b", tr):
        if not re.search(r"view transitions?|css transition|flip|equivalent|"
                         r"no transitions?|instant (swap|cut)", tr, re.I):
            floor("recreate.loop",
                  "transitions names no mechanism — inventory page/state/language/"
                  "filter/reveal transitions and name View Transitions or the "
                  "equivalent built, or state none/instant with evidence", f)
        if not re.search(r"fallback|unsupported|no-support|progressive", tr, re.I):
            floor("recreate.loop",
                  "transitions states no fallback — unsupported browsers get a "
                  "named fallback (instant swap, no broken state), not a gap", f)
        if not re.search(r"reduced-motion|prefers-reduced-motion", tr, re.I):
            floor("recreate.loop",
                  "transitions states no reduced-motion parity — page/state/"
                  "language/filter/reveal transitions go instant/fade-only "
                  "under prefers-reduced-motion, RTL direction mirrored", f)
    inv = sec("skills inventory")
    if inv is not None and not re.search(r"\[PLACEHOLDER|\bTODO\b|\bTBD\b", inv):
        for skill in ("motion-design", "copywriting-voice", "design-review",
                      "figcraft-design", "brand-identity", "svg-icon-logo",
                      "logo-design"):
            line = next((ln for ln in inv.splitlines() if skill in ln.lower()), "")
            status = re.search(r"\bused\b|not-applicable|not applicable|\bn/a\b",
                               line, re.I)
            words = re.findall(r"[A-Za-z0-9_./-]+", line)
            if not status or len(words) < 5:
                floor("recreate.loop",
                      f"skills inventory: {skill} not routed used+evidence-path / "
                      "not-applicable+reason — applicable canonical+third-party "
                      "skills are inventoried before build, silent skip floors", f)
        if not (re.search(r"emil", inv, re.I) and re.search(r"lottie", inv, re.I)):
            floor("recreate.loop",
                  "skills inventory: motion-design vendor route unnamed — name "
                  "Emil (implementation) + LottieFiles (personality/emotion) "
                  "fetched route, or not-applicable with reason", f)
    cc = sec("canvas + codegen") or ""
    if cc and not re.search(r"\[PLACEHOLDER|\bTODO\b|\bTBD\b", cc):
        valid_waiver = human_waiver(cc, "design2code") is not None
        cited = re.findall(r"[\w./-]+\.figcraft\b", cc)
        canvas_ok = any((base / c).is_file() and (base / c).stat().st_size > 0
                        for c in cited for base in roots(target))
        if not canvas_ok and not valid_waiver:
            floor("recreate.loop",
                  "canvas + codegen cites no existing .figcraft canvas — "
                  "design in FigCraft first (site_frames/fc_build, proof "
                  "sheet), cite the file, or record a human "
                  "design2code-waiver; hand-written HTML with no canvas "
                  "skips the token-saving route (Lahza)", f)
        if not valid_waiver:
            if not re.search(r"design2code", cc, re.I):
                floor("recreate.loop",
                      "canvas + codegen names no design2code route and no "
                      "human design2code-waiver — plugin frame→code is "
                      "the default; waiver needs named human+date+reason", f)
            elif not re.search(r"react|html\+css|tailwind|vue|svelte|"
                               r"swiftui|astro|manifest", cc, re.I):
                floor("recreate.loop",
                      "design2code route names no target — state target "
                      "(React/HTML+CSS/Tailwind/Vue/Svelte/SwiftUI/Astro) "
                      "and output path", f)
        if not re.search(r"\d[\d,]*\s*(tok|token|calls?|bytes?|kb|steps?)",
                         cc, re.I):
            floor("recreate.loop",
                  "canvas + codegen has no token-saving evidence — record "
                  "measured numbers (fc_build/design2code calls, tokens or "
                  "bytes vs hand-written/per-node route; waiver: cost "
                  "accepted in numbers), claims are not evidence", f)
    for rule, msg in (check_brief(sec("brief framing") or "")
                      + check_identity(target, sec("identity + logo") or "")
                      + check_demo(target, sec("demo") or "")):
        floor(rule, msg, f)
    fence = sec("licence fence") or ""
    for label, pat in (("own copy", r"own copy"), ("own assets", r"own assets"),
                       ("never shipped", r"never shipped|not shipped|capability proof")):
        if not re.search(pat, fence, re.I):
            floor("recreate.licence",
                  f"licence fence does not state '{label}' — own copy/assets, "
                  "capability proof never shipped as the target", f)
    score = sec("target score") or ""
    if not re.search(r"total[^|\n]*\|[^|\n]*\|\s*\*{0,2}\d+", score, re.I):
        floor("recreate.loop", "target score has no numeric Total — score the target with the rubric before build", f)
    ledger = sec("gap ledger") or ""
    rows = []
    for line in ledger.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 5 and cells[0] and cells[0].lower() != "gap" \
                and not set(cells[0]) <= set("-: "):
            rows.append(cells)
    if not rows:
        floor("recreate.ledger",
              "gap ledger empty — a recreate that taught the kit nothing "
              "was too easy or unaudited; log every gap with a disposition", f)
    for cells in rows:
        gap, evidence, disposition, commit = cells[0], cells[2], cells[3].strip("`").lower(), cells[4]
        if disposition not in DISPOSITIONS:
            floor("recreate.ledger",
                  f"gap {gap!r} disposition {disposition!r} invalid — "
                  "kit-fix | project-only | deferred-human | rejected", f)
        if len(evidence) < 8:
            floor("recreate.ledger", f"gap {gap!r} has no evidence/reason", f)
        if disposition == "kit-fix" and not HASH.search(commit):
            floor("recreate.ledger",
                  f"gap {gap!r} is kit-fix but cites no kit commit hash — "
                  "fix at root, commit, cite it", f)
    retest = sec("retest") or ""
    if retest and "detector" not in retest.lower():
        floor("recreate.loop", "retest does not mention detector rerun — before/after counts are the loop proof", f)
    return out

def fixtures():
    base = Path(__file__).resolve().parent / "fixtures" / "recreate"
    cases = [("good", 0), ("bad", 1), ("plain", 0)]
    ok = True
    for name, want_floor in cases:
        got = check(base / name)
        passed = (len(got) > 0) == bool(want_floor)
        ok &= passed
        print(f"fixture {name}: {len(got)} floor (want {'≥1' if want_floor else '0'}) "
              f"{'ok' if passed else 'FAIL'}")
        for sev, msg, path, rule in got:
            print(f"  {sev} [{rule}] {msg}")
    return 0 if ok else 1

def main():
    if "--help" in sys.argv or "-h" in sys.argv:
        print(__doc__); return 0
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--fixtures" in sys.argv:
        return fixtures()
    if not args:
        print(__doc__); return 2
    findings = [x for a in args for x in check(a)]
    if "--json" in sys.argv:
        print(json.dumps([{"severity": s, "message": m, "file": f, "rule": r}
                          for s, m, f, r in findings]))
    else:
        for sev, msg, path, rule in findings:
            print(f"{sev} [{rule}] {path}: {msg}")
        print(f"recreate_check: {len(findings)} floor")
    return 1 if findings else 0

if __name__ == "__main__":
    sys.exit(main())
