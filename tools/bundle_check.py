#!/usr/bin/env python3
"""Bundle + spec-kernel gate (kit-original, stdlib only).

Kit mode (default): validates bundles.json composition —
  - bundle ids unique; every named skill exists in skills/
  - every canonical skill is in >=1 bundle (no unreachable skill)
  - conditional-router skills (skill.yaml kind) are conditional in
    every bundle, never always-on; each conditional names its
    intake trigger (`when`)
  - artefacts named are known: a templates/*.md stamp, a skill
    artefact (skill.yaml `artefact:` or SKILL.md Artefact line)
  - stages non-empty + unique per bundle; gates non-empty
  - templates/SPEC-KERNEL.md carries every required kernel section;
    templates/MEMLOG.md carries the append-only entry format
  - references/bundles.md mentions every bundle id + kernel/memlog
    (doc cannot drift from bundles.json silently)
Project mode (--project DIR --bundle ID): SPEC-KERNEL.md present
with required sections, MEMLOG.md present, bundle artefacts present
or waived/not-applicable/deferred-human named in SPEC-KERNEL.md,
STAGES.md or ROUTING.md. Conditional artefacts are not required
(their trigger decides; router_check gates them when present).
Usage: bundle_check.py [--project DIR --bundle ID] [--fixtures]
       [--summary] [--json]   Exit 1 on any Floor.
"""
import argparse, json, re, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KERNEL_SECTIONS = ["Identity & path/bundle", "Problem & audience",
                   "Scope / non-scope", "Decisions (human picks)",
                   "Artefacts & evidence", "Constraints & licences",
                   "Open placeholders/assumptions", "Verdict"]
WAIVER = re.compile(r"waived|not-applicable|deferred-human", re.I)


def skill_meta(root):
    """name -> {kind, artefact} from skill.yaml (subset) + SKILL.md."""
    out = {}
    sdir = root / "skills"
    for p in sorted(sdir.iterdir()) if sdir.is_dir() else []:
        if not (p / "SKILL.md").is_file():
            continue
        meta = {}
        y = p / "skill.yaml"
        if y.is_file():
            for line in y.read_text().splitlines():
                m = re.match(r"^(\w+):\s*(.+)$", line)
                if m:
                    meta[m.group(1)] = m.group(2).strip().strip('"')
        if "artefact" not in meta:
            m = re.search(r"Artefact:\s*`([\w.-]+\.md)`",
                          (p / "SKILL.md").read_text())
            if m:
                meta["artefact"] = m.group(1)
        out[p.name] = meta
    return out


def kernel_errors(text, where):
    return [f"{where}: SPEC-KERNEL missing section {s!r}"
            for s in KERNEL_SECTIONS
            if not re.search(rf"^##\s+{re.escape(s)}\s*$", text, re.M)]


def check_kit(root):
    errors = []
    meta = skill_meta(root)
    if not meta:
        return ["no canonical skills/ found"]
    bp = root / "bundles.json"
    if not bp.is_file():
        return ["bundles.json missing"]
    doc = json.loads(bp.read_text())
    bundles = doc.get("bundles", [])
    if not bundles:
        errors.append("bundles.json: no bundles")
    ids = [b.get("id") for b in bundles]
    if len(set(ids)) != len(ids):
        errors.append("bundles.json: duplicate bundle ids")
    templates = {p.name for p in (root / "templates").glob("*.md")}
    known_artefacts = templates | {m["artefact"] for m in meta.values()
                                   if m.get("artefact")}
    covered = set()
    for b in bundles:
        bid = b.get("id", "?")
        for field in ("title", "when"):
            if not b.get(field):
                errors.append(f"bundle {bid}: missing {field}")
        stages = b.get("stages", [])
        if not stages or len(set(stages)) != len(stages):
            errors.append(f"bundle {bid}: stages empty or duplicated")
        if not b.get("gates"):
            errors.append(f"bundle {bid}: no gates")
        for s in b.get("skills", []):
            covered.add(s)
            if s not in meta:
                errors.append(f"bundle {bid}: unknown skill {s}")
            elif meta[s].get("kind") == "conditional-router":
                errors.append(f"bundle {bid}: conditional-router {s} "
                              "listed always-on")
        for c in b.get("conditional", []):
            s = c.get("skill")
            covered.add(s)
            if s not in meta:
                errors.append(f"bundle {bid}: unknown conditional {s}")
            if not c.get("when"):
                errors.append(f"bundle {bid}: conditional {s} has no "
                              "intake trigger (when)")
            art = c.get("artefact")
            if art and art not in known_artefacts:
                errors.append(f"bundle {bid}: conditional {s} artefact "
                              f"{art} not a template/skill artefact")
        for art in b.get("artefacts", []):
            if art not in known_artefacts:
                errors.append(f"bundle {bid}: artefact {art} not a "
                              "template/skill artefact")
        if "SPEC-KERNEL.md" not in b.get("artefacts", []):
            errors.append(f"bundle {bid}: SPEC-KERNEL.md not in artefacts")
    for s in sorted(set(meta) - covered):
        errors.append(f"skill {s} in no bundle — unreachable by path")
    kt = root / "templates/SPEC-KERNEL.md"
    if not kt.is_file():
        errors.append("templates/SPEC-KERNEL.md missing")
    else:
        errors += kernel_errors(kt.read_text(), "templates")
    mt = root / "templates/MEMLOG.md"
    if not mt.is_file():
        errors.append("templates/MEMLOG.md missing")
    elif "Append-only" not in mt.read_text() or \
            "Supersedes:" not in mt.read_text():
        errors.append("templates/MEMLOG.md: append-only entry format "
                      "missing")
    ref = root / "references/bundles.md"
    if not ref.is_file():
        errors.append("references/bundles.md missing")
    else:
        text = ref.read_text()
        for bid in ids:
            if bid not in text:
                errors.append(f"references/bundles.md: bundle {bid} "
                              "undocumented")
        for needle in ("SPEC-KERNEL.md", "MEMLOG.md", "bundles.json",
                       "bundle_check.py"):
            if needle not in text:
                errors.append(f"references/bundles.md: {needle} "
                              "undocumented")
    return errors


def check_project(root, project, bundle_id):
    errors = []
    doc = json.loads((root / "bundles.json").read_text())
    bundle = None
    if bundle_id:
        bundle = next((b for b in doc["bundles"]
                       if b["id"] == bundle_id), None)
        if bundle is None:
            return [f"unknown bundle {bundle_id!r}"]
    project = Path(project)
    kernel = project / "SPEC-KERNEL.md"
    if not kernel.is_file():
        errors.append(f"{project}: SPEC-KERNEL.md missing "
                      "(single source of truth)")
        kernel_text = ""
    else:
        kernel_text = kernel.read_text(errors="ignore")
        errors += kernel_errors(kernel_text, str(project))
    if not (project / "MEMLOG.md").is_file():
        errors.append(f"{project}: MEMLOG.md missing (append-only log)")
    waiver_text = kernel_text
    for name in ("STAGES.md", "ROUTING.md"):
        p = project / name
        if p.is_file():
            waiver_text += "\n" + p.read_text(errors="ignore")
    for art in (bundle or {}).get("artefacts", []):
        if (project / art).is_file():
            continue
        waived = any(art in line and WAIVER.search(line)
                     for line in waiver_text.splitlines())
        if not waived:
            errors.append(f"{project}: bundle {bundle_id} artefact "
                          f"{art} missing and not waived")
    return errors


def run_fixtures():
    """Bad bundle (unknown skill) + kernel missing section rejected."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "skills/alpha").mkdir(parents=True)
        (root / "skills/alpha/SKILL.md").write_text(
            "---\nname: alpha\ndescription: \"Use when x. Use alpha.\"\n"
            "---\n# alpha\n")
        (root / "templates").mkdir()
        (root / "templates/SPEC-KERNEL.md").write_text("# kernel\n")
        (root / "templates/MEMLOG.md").write_text("Append-only\n"
                                                  "Supersedes:\n")
        (root / "references").mkdir()
        (root / "references/bundles.md").write_text(
            "b1 SPEC-KERNEL.md MEMLOG.md bundles.json bundle_check.py\n")
        (root / "bundles.json").write_text(json.dumps({"bundles": [
            {"id": "b1", "title": "B", "when": "w", "skills": ["ghost"],
             "conditional": [], "stages": ["0"], "gates": ["g"],
             "artefacts": ["SPEC-KERNEL.md"]}]}))
        errors = check_kit(root)
    ok = any("unknown skill ghost" in e for e in errors) and \
        any("missing section" in e for e in errors)
    print(f"fixture bad-bundle: {'PASS (rejected)' if ok else 'FAIL ' + str(errors)}")
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--project", help="project dir to check")
    ap.add_argument("--bundle", help="bundle id for --project")
    ap.add_argument("--fixtures", action="store_true")
    ap.add_argument("--summary", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    if args.fixtures:
        return run_fixtures()
    if args.project:
        # --bundle optional: without it, kernel sections + memlog only
        # (detector wiring); with it, bundle artefacts present-or-waived
        errors = check_project(ROOT, args.project, args.bundle)
        label = f"bundle {args.bundle or '(kernel only)'} " \
                f"project {args.project}"
    else:
        errors = check_kit(ROOT)
        n = len(json.loads((ROOT / "bundles.json").read_text())
                ["bundles"]) if (ROOT / "bundles.json").is_file() else 0
        label = f"{n} bundles, all skills covered"
    if args.json:
        print(json.dumps([{"severity": "FLOOR", "message": e}
                          for e in errors]))
    else:
        for e in errors:
            print(f"FLOOR {e}", file=sys.stderr)
        if not errors:
            print(f"ok: bundle_check ({label})")
        elif not args.summary:
            print(f"bundle_check: {len(errors)} floor")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
