#!/usr/bin/env python3
"""Skipped-stage detector: stage artefacts must exist or be waived.

Copy was skipped in the Sofax recreate because nothing forced the
routing. This generalises that lesson: for a project/site target,
every e2e stage artefact (intake, inventory, strategy, tone/copy,
identity, design brief, tokens, imagery manifest, motion, a11y/SEO/
analytics/launch evidence) must be present in the project tree, or
explicitly waived in STAGES.md with a reason / deferred-human
decision. Missing + unwaived = FLOOR. Waived with reason passes:
the gate forces a decision, not busywork.

Copy approval: tone-copy `done`, or COPY.md existing alongside a
design artefact (DESIGN.md / *.figcraft / design/*.md / index.html),
requires a recorded human verdict — `copy-approved: <human>
YYYY-MM-DD` in COPY.md or STAGES.md, or `copy-deferred-human:
<reason>` (a tone-copy `deferred-human` row with reason also
counts). No verdict = Floor: copy is approved before layout.
Canvas/codegen: code artefact (index.html/src) or design marked
done requires an existing *.figcraft canvas + design2code route
recorded in STAGES.md (`design2code: used <target> <output>`), or a
human `design2code-waiver: <human> YYYY-MM-DD <reason>`; hand-written
HTML skipping canvas/plugin floors (Lahza). Pre-code consultation
stages are untouched.
Brief identity: when STAGES.md carries a concrete `brief-hash:
<hash8>` header or BRIEF.md is present, every `done` row's evidence
must carry `brief:<hash8> YYYY-MM-DD` matching the current brief
(first 8 hex of sha256(BRIEF.md), else sha256(INTAKE.md)). A brief
edit makes old done rows stale Floors until re-evidenced (or old
artefacts are moved aside with tools/brief_reset.py). Projects with
neither header nor BRIEF.md are untouched by the hash gate.
Usage: stage_check.py <project-or-site-dir> [--json]
       stage_check.py --brief-hash <project-or-site-dir>
Site dirs resolve artefacts in the dir and its parent (project root).
Exit 1 on Floor findings.
"""
import hashlib, json, re, sys, tempfile
from datetime import date
from pathlib import Path

# stage -> (artefact globs, owner skill/tool, fix guidance)
STAGES = [
    ("intake", ["INTAKE.md"], "human checkpoint (AGENTS step 0)",
     "Stamp templates/INTAKE.md via project_init; record path pick"),
    ("inventory", ["INVENTORY*.md", "audit/INVENTORY*.md"], "site_audit.py + inventory process",
     "Run tools/site_audit.py or write INVENTORY.md from observed facts"),
    ("strategy", ["STRATEGY.md"], "copywriting-voice positioning",
     "One-page STRATEGY.md before visuals (templates/STRATEGY.md)"),
    ("tone-copy", ["TONE.md", "COPY.md"], "copywriting-voice",
     "TONE.md + COPY.md text-first, approved before layout"),
    ("identity", ["IDENTITY.md", "identity/*.md", "logo*.svg", "assets/logo*.svg"],
     "brand-identity + svg-icon-logo/logo-design helpers",
     "IDENTITY.md or mark assets from identity stage"),
    ("design", ["DESIGN.md", "*.figcraft", "design/*.md"], "figcraft-design",
     "DESIGN.md brief + rendered proof"),
    ("tokens", ["tokens/*.json", "**/*.tokens.json", "assets/tokens.css", "tokens.css"],
     "css-frameworks + tokens_compile.py",
     "DTCG tokens or generated tokens.css wired into build"),
    ("imagery", ["**/manifest.json", "IMAGERY.md", "assets/img/*", "assets/*.png", "assets/*.jpg"],
     "artcraft-production / brand-assets (VC/PC route)",
     "Imagery manifest (per-asset licence/route) or IMAGERY.md"),
    ("motion", ["MOTION.md", "motion/*.md"], "motion-design",
     "MOTION.md: what moves, reduced-motion behaviour — or waive"),
    ("stack", ["STACK.md"], "stack-router",
     "STACK.md layers decided/sourced/pinned/verified (templates/STACK.md), or waive for static/no-code"),
    ("routing", ["ROUTING.md"], "routing_check.py",
     "ROUTING.md routing every canonical skill (used/n-a/deferred)"),
    ("launch", ["LAUNCH-CHECKLIST.md", "sitemap.xml", "robots.txt"], "launch + deploy + analytics",
     "LAUNCH-CHECKLIST.md + sitemap/robots/OG evidence"),
]

COPY_APPROVED = re.compile(
    r"copy-approved:\s*(\S+)\s+(\d{4}-\d{2}-\d{2})", re.I)
COPY_DEFERRED = re.compile(r"copy-deferred-human:\s*(.+)", re.I)
GENERIC_HUMAN = {"", "human", "team", "tbd", "todo", "someone",
                 "anyone", "unassigned", "[placeholder", "agent",
                 "ai", "executor", "assistant", "bot", "system",
                 "sidra", "claude", "grok", "none", "reviewer",
                 "owner", "user", "client"}
DESIGN_ARTEFACTS = ["DESIGN.md", "*.figcraft", "design/*.md",
                    "index.html", "INDEX.HTML", "index.htm",
                    "INDEX.HTM"]


def stage_rows(roots):
    """{stage: (status, evidence)} from STAGES.md in roots."""
    out = {}
    for base in roots:
        f = base / "STAGES.md"
        if f.exists():
            for line in f.read_text(errors="ignore").splitlines():
                m = re.match(
                    r"\|\s*([a-z][a-z0-9-]*)\s*\|\s*"
                    r"(waived|deferred-human|done)?\s*\|([^|]*)\|",
                    line)
                if m and m.group(2):
                    out[m.group(1)] = (m.group(2), m.group(3).strip())
    return out


def _valid_date(text):
    try:
        return date.fromisoformat(text) <= date.today()
    except ValueError:
        return False


def _strip(text):
    def blank(m):
        return "".join("\n" if c == "\n" else " " for c in m.group(0))
    text = re.sub(r"```.*?```|~~~.*?~~~", blank, text, flags=re.S)
    return re.sub(r"<!--.*?-->", blank, text, flags=re.S)


def _nonempty(path):
    """Artefact with real content: an empty/whitespace file is a
    skipped stage wearing a filename."""
    try:
        if not path.is_file() or path.stat().st_size == 0:
            return False
        if path.suffix.lower() in (".md", ".txt", ".json", ".css",
                                   ".html", ".xml", ".svg"):
            text = path.read_text(errors="ignore").strip()
            return bool(text) and text not in ("{}", "[]")
        return True
    except OSError:
        return False


def copy_verdict(roots, rows):
    """Recorded human copy verdict string, or None."""
    for base in roots:
        for name in ("COPY.md", "STAGES.md"):
            f = base / name
            if not f.exists():
                continue
            text = _strip(f.read_text(errors="ignore"))
            for m in re.finditer(
                    r"(?im)^\s*(?:[-*]\s*)?copy-approved:\s*(\S+)\s+"
                    r"(\d{4}-\d{2}-\d{2})\b", text):
                approver = m.group(1).strip(".,;:`'\"()[]{}<>")
                if len(approver) >= 2 and \
                        approver.lower() not in GENERIC_HUMAN and \
                        not re.search(r"PLACEHOLDER|\{\{|<|>",
                                      approver, re.I) and \
                        _valid_date(m.group(2)):
                    return f"copy-approved: {approver} {m.group(2)}"
            for m in re.finditer(
                    r"(?im)^\s*(?:[-*]\s*)?copy-deferred-human:"
                    r"\s*(.+)$", text):
                reason = m.group(1).strip()
                if len(reason) >= 8 and not re.search(
                        r"PLACEHOLDER|\{\{|<[^>]+>|\b(TODO|TBD)\b|"
                        r"^not\b.*\bdeferred\b", reason, re.I):
                    return f"copy-deferred-human: {reason}"
    status, reason = rows.get("tone-copy", ("", ""))
    if status == "deferred-human" and len(reason) >= 8 and \
            not reason.upper().startswith(("TODO", "TBD", "[PLACEHOLDER")):
        return f"tone-copy deferred-human: {reason}"
    return None


def brief_file(roots):
    for name in ("BRIEF.md", "INTAKE.md"):
        for base in roots:
            if (base / name).is_file():
                return base / name
    return None


def brief_hash(roots):
    """(hash8, brief path) or (None, None)."""
    f = brief_file(roots)
    if f is None:
        return None, None
    return hashlib.sha256(f.read_bytes()).hexdigest()[:8], f


def waivers(root):
    """STAGES.md rows: | stage | waived/deferred-human | reason |"""
    out = {}
    for base in root:
        f = base / "STAGES.md"
        if f.exists():
            for line in f.read_text(errors="ignore").splitlines():
                m = re.match(r"\|\s*([a-z][a-z0-9-]*)\s*\|\s*(waived|deferred-human|done)\s*\|([^|]*)\|", line)
                if m:
                    out[m.group(1)] = (m.group(2), m.group(3).strip())
    return out

def check(target):
    p = Path(target).expanduser()
    roots = [p, p.parent] if p.is_dir() else [p.parent]
    w = waivers(roots)
    findings = []
    for stage, globs, owner, fix in STAGES:
        matches = [m for base in roots for g in globs
                   for m in base.glob(g)]
        if any(_nonempty(m) for m in matches):
            continue
        status, reason = w.get(stage, ("", ""))
        if status in ("waived", "deferred-human") and len(reason) >= 8 \
                and not re.search(r"PLACEHOLDER|\{\{|\b(TODO|TBD)\b",
                                  reason, re.I):
            continue
        if matches:
            findings.append(("FLOOR",
                f"stage {stage} artefact empty: "
                f"{', '.join(str(m) for m in matches[:3])} exists "
                "but carries no content — an empty file is a "
                f"skipped stage; owner {owner}; {fix}, or waive "
                "with reason", str(p)))
            continue
        findings.append(("FLOOR",
            f"stage {stage} skipped: no artefact ({'/'.join(globs)}) and no "
            f"STAGES.md waiver — owner {owner}; {fix}, or waive with reason",
            str(p)))
    rows = stage_rows(roots)
    # Copy approval gate (see module docstring).
    copy_exists = any(_nonempty(b / "COPY.md") for b in roots)
    design_exists = any(_nonempty(m) for base in roots
                        for g in DESIGN_ARTEFACTS
                        for m in base.glob(g))
    if (rows.get("tone-copy", ("", ""))[0] == "done" or
            (copy_exists and design_exists)) and \
            not copy_verdict(roots, rows):
        findings.append(("FLOOR",
            "stage tone-copy: copy has no recorded human verdict — "
            "add 'copy-approved: <human> YYYY-MM-DD' to COPY.md (or "
            "'copy-deferred-human: <reason>') before marking tone-copy "
            "done / starting design; copy is approved before layout, "
            "not retro-fitted after it",
            str(p)))
    # Brief-hash staleness gate (armed by concrete header or BRIEF.md).
    stages_text = ""
    for base in roots:
        if (base / "STAGES.md").exists():
            stages_text += (base / "STAGES.md").read_text(
                errors="ignore")
    header = re.search(r"(?im)^\s*brief-hash:\s*([0-9a-f]{8})\b",
                       stages_text)
    has_brief = any((b / "BRIEF.md").is_file() for b in roots)
    if header or has_brief:
        current, bfile = brief_hash(roots)
        if current is None:
            findings.append(("FLOOR",
                "stage brief-hash: STAGES.md stamps a brief-hash but "
                "no BRIEF.md/INTAKE.md exists to verify it against",
                str(p)))
        else:
            if header and header.group(1).lower() != current:
                findings.append(("FLOOR",
                    f"stage brief-hash stale: STAGES.md header "
                    f"brief-hash {header.group(1)} != current brief "
                    f"{current} ({bfile.name}) — brief changed; "
                    f"re-evidence done stages or brief_reset.py the "
                    f"old artefacts, then restamp the header",
                    str(p)))
            for stage, (status, evidence) in sorted(rows.items()):
                if status != "done":
                    continue
                m = re.search(r"brief:([0-9a-f]{8})\b", evidence, re.I)
                if not m or m.group(1).lower() != current or \
                        not re.search(r"\d{4}-\d{2}-\d{2}", evidence):
                    findings.append(("FLOOR",
                        f"stage {stage} done evidence is stale for "
                        f"the current brief: evidence must carry "
                        f"'brief:{current} YYYY-MM-DD' (found "
                        f"{evidence[:60]!r}) — re-verify this stage "
                        f"against {bfile.name} or brief_reset.py it",
                        str(p)))
    # Canvas + design2code gate (see docstring).
    code_exists = any(_nonempty(m) for base in roots
                      for g in ("index.html", "src/index.html",
                                "site/index.html")
                      for m in base.glob(g))
    design_done = rows.get("design", ("", ""))[0] == "done"
    if code_exists or design_done:
        cbases = roots if p.name in ("site", "src") else [p]
        canvas = [m for base in cbases for m in base.rglob("*.figcraft")
                  if _nonempty(m) and "vendor" not in m.parts]
        stext = ""
        for base in roots:
            if (base / "STAGES.md").exists():
                stext += _strip((base / "STAGES.md").read_text(errors="ignore"))
        wm = re.search(r"(?im)design2code-waiver:\s*(\S+)\s+"
                       r"(\d{4}-\d{2}-\d{2})\s+(.+)$", stext)
        waiver_ok = bool(wm) and wm.group(1).lower() not in GENERIC_HUMAN \
            and len(wm.group(3)) >= 20 and _valid_date(wm.group(2))
        route_ok = bool(re.search(
            r"(?im)design2code:\s*used\b.*"
            r"(react|html|tailwind|vue|svelte|swiftui|astro)", stext))
        if not waiver_ok and not canvas:
            findings.append(("FLOOR",
                "stage design canvas: code/design-done but no *.figcraft "
                "canvas in project and no human design2code-waiver in "
                "STAGES.md — design in FigCraft first (site_frames/"
                "fc_build) or record waiver (named human+date+reason); "
                "hand-written HTML skips the token-saving route",
                str(p)))
        elif not waiver_ok and not route_ok:
            findings.append(("FLOOR",
                "stage design codegen: canvas exists but STAGES.md records "
                "no 'design2code: used <target> <output>' route and no "
                "human design2code-waiver — frame→code via the plugin is "
                "the default, hand-code is a recorded waiver",
                str(p)))
    # recreate-loop stage is conditional: only recreate builds carry it
    # (RECREATE.md present or recreate-loop routed used). Then STAGES.md
    # must mark it done; non-recreate projects untouched. Deep gate:
    # tools/recreate_check.py.
    triggered = any((b / "RECREATE.md").exists() for b in roots)
    if not triggered:
        for base in roots:
            r = base / "ROUTING.md"
            if r.exists() and re.search(r"\|\s*`?recreate-loop`?\s*\|\s*`?used`?\s*\|",
                                        r.read_text(errors="ignore")):
                triggered = True
    if triggered and w.get("recreate-loop", ("", ""))[0] != "done":
        findings.append(("FLOOR",
            "stage recreate-loop: recreate build but STAGES.md does not "
            "mark recreate-loop done — run references/recreate-loop.md "
            "loop and record RECREATE.md evidence",
            str(p)))
    return findings

def fixtures():
    cases = []
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        # All artefacts present but empty: every stage floors.
        proj = root / "empty"
        proj.mkdir()
        for name in ("INTAKE.md", "INVENTORY.md", "STRATEGY.md",
                     "COPY.md", "IDENTITY.md", "DESIGN.md",
                     "IMAGERY.md", "MOTION.md", "STACK.md",
                     "ROUTING.md", "LAUNCH-CHECKLIST.md"):
            (proj / name).write_text("   \n")
        (proj / "tokens").mkdir()
        (proj / "tokens" / "t.tokens.json").write_text("")
        found = check(proj)
        cases.append(("empty artefacts floor every stage",
                      len(found) >= 12 and
                      any("artefact empty" in m for _, m, _ in found)))
        # Waived stages + real copy verdict passes the artefact gate.
        proj2 = root / "waived"
        proj2.mkdir()
        rows = "\n".join(
            f"| {st} | waived | fixture, not a real build |"
            for st, *_ in STAGES)
        (proj2 / "STAGES.md").write_text(
            "# Stages\n| Stage | Status | Evidence |\n"
            "|---|---|---|\n" + rows + "\n")
        cases.append(("waived stages pass", check(proj2) == []))
        # Copy approver/date validation (agent/future/comment).
        for label, body, want in (
                ("agent approver", "copy-approved: agent 2026-12-20",
                 False),
                ("future date", "copy-approved: hady 2999-01-01",
                 False),
                ("impossible date", "copy-approved: hady 2026-99-99",
                 False),
                ("commented", "<!-- copy-approved: hady 2026-12-20 -->",
                 False),
                ("real", "copy-approved: hady 2026-12-20", True)):
            d = root / label.replace(" ", "-")
            d.mkdir()
            (d / "COPY.md").write_text("# Copy\n" + body + "\n")
            cases.append((f"copy verdict {label}",
                          bool(copy_verdict([d], {})) == want))
        # Canvas/codegen: hand HTML floors; canvas+route and waiver pass.
        for label, files, stages, want in (
                ("hand-html no canvas", {"index.html": "<h1>x</h1>"}, "", True),
                ("canvas+design2code route",
                 {"index.html": "<h1>x</h1>", "design.figcraft": "{}"},
                 "design2code: used react src/App.tsx\n", False),
                ("canvas no route",
                 {"index.html": "<h1>x</h1>", "design.figcraft": "{}"}, "", True),
                ("human waiver", {"index.html": "<h1>x</h1>"},
                 "design2code-waiver: hady 2026-12-21 single-file proof, "
                 "token cost accepted\n", False),
                ("agent waiver refused", {"index.html": "<h1>x</h1>"},
                 "design2code-waiver: agent 2026-12-21 faster to hand-write "
                 "the whole page myself\n", True)):
            d = root / label.replace(" ", "-").replace("+", "")
            d.mkdir()
            for n, body in files.items():
                (d / n).write_text(body)
            if stages:
                (d / "STAGES.md").write_text(stages)
            got = [m for _, m, _ in check(d)
                   if "canvas" in m or "codegen" in m]
            cases.append((f"canvas gate {label}", bool(got) == want))
    ok = True
    for name, passed in cases:
        print(f"{'ok  ' if passed else 'FAIL'} {name}")
        ok = ok and passed
    print(f"stage_check fixtures: "
          f"{sum(p for _, p in cases)}/{len(cases)}")
    return 0 if ok else 1


def main():
    if "--fixtures" in sys.argv:
        return fixtures()
    if "--help" in sys.argv or "-h" in sys.argv:
        print(__doc__); return 0
    if "--brief-hash" in sys.argv:
        rest = [a for a in sys.argv[1:] if a != "--brief-hash"]
        if not rest:
            print(__doc__); return 2
        p = Path(rest[0]).expanduser()
        roots = [p, p.parent] if p.is_dir() else [p.parent]
        h, f = brief_hash(roots)
        if h is None:
            print("stage_check: no BRIEF.md/INTAKE.md to hash",
                  file=sys.stderr)
            return 1
        print(f"brief-hash: {h}  ({f})")
        print(f"stamp STAGES.md header 'brief-hash: {h}' and done-row "
              f"evidence 'brief:{h} YYYY-MM-DD'")
        return 0
    args = [a for a in sys.argv[1:] if a != "--json"]
    if not args:
        print(__doc__); return 2
    findings = [x for a in args for x in check(a)]
    if "--json" in sys.argv:
        print(json.dumps([{"severity": s, "message": m, "file": f}
                          for s, m, f in findings]))
    else:
        for s, m, f in findings:
            print(f"{s} {f}: {m}")
        print(f"stage_check: {len(findings)} floor")
    return 1 if findings else 0

if __name__ == "__main__":
    sys.exit(main())
