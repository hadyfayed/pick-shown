#!/usr/bin/env python3
"""Spec-layer checker: capability specs, delta changes, traceability.

Layout (references/spec-layer.md, templates/CAPABILITY-SPEC.md,
templates/CHANGE-SPEC.md):

  specs/<capability>/spec.md       EN normative capability spec
  specs/<capability>/spec.ar.md    optional Arabic mirror, same IDs
  changes/<change>/specs/<cap>/spec.md   delta spec for one change
  tests/… evidence/…               ID tags proving coverage

A capability spec states Requirements with stable IDs
(REQ-<CAP>-<NNN>), a SHALL/MUST sentence each, and Scenarios
(SCN-<CAP>-<NNN>) written GIVEN/WHEN/THEN. A delta spec says how a
change alters the base specs under ADDED / MODIFIED / REMOVED /
RENAMED headings instead of rewriting history. Status drives the
gates: draft/clarifying specs collect REFLEX findings; once status
is approved/ready, open clarification questions, placeholders,
uncovered requirements, AR-mirror drift and an unfinished or
self-reviewed checklist are FLOOR.

Coverage is literal: a requirement counts as covered only when its
ID appears in a test/evidence file (tests/, test/, evidence/,
checks/, e2e/, __tests__/, or a *test*/*evidence* filename) inside
the target tree. Tag tests with the ID in a comment or test name.
IDs tagged there but defined in no spec are orphans.

Usage: spec_check.py TARGET... [--json] | --fixtures
TARGET is a project root (preferred, so tests/ are in scope), a
specs/ or changes/ subtree, or a single spec file.
Exit 1 on FLOOR findings, 2 on usage errors. Stdlib only.
"""
import argparse
import json
import re
import sys
import tempfile
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

REQ = r"REQ-[A-Z0-9]+(?:-[A-Z0-9]+)*"
SCN = r"SCN-[A-Z0-9]+(?:-[A-Z0-9]+)*"
ID_RE = re.compile(rf"\b(?:{REQ}|{SCN})\b")
REQ_RE = re.compile(rf"\b{REQ}\b")
STATUSES = {"draft", "clarifying", "in-review", "approved", "ready",
            "superseded", "archived"}
APPROVED = {"approved", "ready"}
DELTA_KINDS = ("ADDED", "MODIFIED", "REMOVED", "RENAMED")
FIELD_RE = re.compile(
    r"^\s*(?:[-*]\s*)?\**\s*(status|capability|change|author|reviewer|"
    r"locales|ar-mirror|normative|kind|type)\**\s*:\s*(.+?)\s*$", re.I)
REQ_HEAD = re.compile(
    rf"^#{{2,4}}\s+(?:Requirement\b\s*[:—-]?\s*)?({REQ})?\b(.*)$")
SCN_HEAD = re.compile(
    rf"^#{{3,5}}\s+(?:Scenario\b\s*[:—-]?\s*)?({SCN})?\b(.*)$")
H2 = re.compile(r"^##\s+(.+?)\s*$")
ANY_HEAD = re.compile(r"^#{1,6}\s+")
DELTA_HEAD = re.compile(
    r"^(ADDED|MODIFIED|REMOVED|RENAMED)\b(?:\s+Requirements?)?\b", re.I)
PLACEHOLDER = re.compile(
    r"\[PLACEHOLDER|\{\{[^}]+\}\}|\[مؤقت|\blorem\s+ipsum\b|"
    r"\b(?:TODO|TBD|XXX)\b", re.I)
FIELD_PLACEHOLDER = re.compile(r"^<[^>]+>$|^\[[^\]]*\]$|^-+$")
OPEN_MARK = re.compile(r"\[NEEDS CLARIFICATION", re.I)
IGNORED_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv",
                "dist", "build", ".next", "target"}
EVIDENCE_DIRS = {"tests", "test", "evidence", "checks", "e2e",
                 "__tests__"}
TEXT_EXTS = {".py", ".js", ".ts", ".tsx", ".jsx", ".mjs", ".rs", ".go",
             ".rb", ".php", ".java", ".kt", ".swift", ".c", ".h", ".cpp",
             ".cs", ".sh", ".md", ".txt", ".json", ".yaml", ".yml",
             ".toml", ".html", ".feature"}


def finding(rule, severity, message, path):
    return {"rule": rule, "severity": severity,
            "message": message, "path": str(path)}


def _blank(m):
    return "".join("\n" if c == "\n" else " " for c in m.group(0))


def strip_examples(text):
    """Fenced code and HTML comments are guidance, not spec text."""
    text = re.sub(r"```.*?```", _blank, text, flags=re.S)
    return re.sub(r"<!--.*?-->", _blank, text, flags=re.S)


@dataclass
class Spec:
    path: Path
    kind: str                      # capability | delta | mirror
    text: str = ""
    fields: dict = field(default_factory=dict)
    reqs: list = field(default_factory=list)      # dicts, see parse_spec
    removed: list = field(default_factory=list)   # {id, lines}
    renamed: list = field(default_factory=list)   # {from, to, lines}
    section_lines: list = field(default_factory=list)  # (section, line)
    headings: list = field(default_factory=list)
    delta_sections: list = field(default_factory=list)
    bad_delta_sections: list = field(default_factory=list)
    loose_scenarios: list = field(default_factory=list)

    @property
    def status(self):
        return self.fields.get("status", "").split()[0].lower() \
            if self.fields.get("status") else ""

    @property
    def approved(self):
        return self.status in APPROVED

    @property
    def defined_ids(self):
        ids = set()
        for r in self.reqs:
            if r["id"]:
                ids.add(r["id"])
            ids.update(s["id"] for s in r["scenarios"] if s["id"])
        return ids

    @property
    def token_ids(self):
        return set(ID_RE.findall(self.text))


def parse_spec(path, kind):
    spec = Spec(path=Path(path), kind=kind)
    raw = Path(path).read_text(errors="replace")
    spec.text = strip_examples(raw)
    section, delta = "", None
    req = scn = entry = None       # current requirement/scenario/entry
    for line in spec.text.splitlines():
        fm = FIELD_RE.match(line)
        if fm and fm.group(1).lower() not in spec.fields:
            val = fm.group(2).strip().strip("`*").strip()
            spec.fields[fm.group(1).lower()] = val
        h2 = H2.match(line)
        if h2:
            section = h2.group(1).strip()
            spec.headings.append(section)
            req = scn = entry = None
            dm = DELTA_HEAD.match(section)
            delta = dm.group(1).upper() if dm else None
            if delta:
                spec.delta_sections.append(delta)
            elif re.search(r"\bRequirements?\b", section) and \
                    section.split()[0].isupper() and \
                    section.split()[0] not in ("Requirements",):
                # e.g. "## CHANGED Requirements" — not a delta verb.
                spec.bad_delta_sections.append(section)
            continue
        rm = REQ_HEAD.match(line)
        if rm and ("Requirement" in line or rm.group(1)):
            scn = entry = None
            rid = rm.group(1)
            if kind == "delta" and delta == "REMOVED":
                entry = {"id": rid, "lines": [line]}
                spec.removed.append(entry)
                req = None
            elif kind == "delta" and delta == "RENAMED":
                entry = {"from": None, "to": None, "lines": [line],
                         "malformed": line.strip()}
                spec.renamed.append(entry)
                req = None
            else:
                req = {"id": rid, "delta": delta if kind == "delta"
                       else None, "head": line.strip(), "lines": [],
                       "scenarios": []}
                spec.reqs.append(req)
            continue
        sm = SCN_HEAD.match(line)
        if sm and ("Scenario" in line or sm.group(1)):
            scn = {"id": sm.group(1), "head": line.strip(), "lines": []}
            if req is not None:
                req["scenarios"].append(scn)
            else:
                spec.loose_scenarios.append(scn)
            continue
        if kind == "delta" and delta in ("REMOVED", "RENAMED") and \
                re.match(r"^\s*[-*]\s+", line) and REQ_RE.search(line):
            ids = REQ_RE.findall(line)
            if delta == "REMOVED":
                entry = {"id": ids[0], "lines": [line]}
                spec.removed.append(entry)
            else:
                pair = re.search(
                    rf"({REQ})\s*(?:->|→|=>|\bto\b)\s*({REQ})", line)
                entry = {"from": pair.group(1) if pair else None,
                         "to": pair.group(2) if pair else None,
                         "lines": [line],
                         "malformed": None if pair else line.strip()}
                spec.renamed.append(entry)
            req = scn = None
            continue
        if ANY_HEAD.match(line):
            spec.headings.append(line.lstrip("# ").strip())
            req = scn = entry = None
            continue
        spec.section_lines.append((section, line))
        if entry is not None:
            entry["lines"].append(line)
        elif scn is not None:
            scn["lines"].append(line)
        elif req is not None:
            req["lines"].append(line)
    return spec


# ---------------------------------------------------------------- gates

def _gate(spec):
    """Severity for status-dependent gates."""
    return "FLOOR" if spec.approved else "REFLEX"


def _field_value(spec, name):
    val = spec.fields.get(name, "").strip()
    if not val or FIELD_PLACEHOLDER.match(val) or \
            PLACEHOLDER.search(val):
        return ""
    return val


def check_common(spec, out):
    p, gate = spec.path, _gate(spec)
    if spec.status not in STATUSES:
        out.append(finding(
            "spec.structure", "FLOOR",
            f"missing/invalid status {spec.fields.get('status')!r} — "
            f"one of {sorted(STATUSES)}; status drives every gate", p))
    for i, line in enumerate(spec.text.splitlines(), 1):
        if PLACEHOLDER.search(line):
            out.append(finding(
                "spec.structure", gate,
                f"placeholder left in spec (line {i}): "
                f"{line.strip()[:70]!r} — fill it, or keep status "
                f"draft until a human supplies the fact", p))
    # Clarify gate: unresolved questions block approval.
    for section, line in spec.section_lines:
        s = line.strip()
        in_open = re.search(r"open questions|clarif|unresolved",
                            section, re.I)
        resolved = re.match(r"^[-*]\s*\[[xX]\]", s) or \
            re.match(r"^(RESOLVED|ANSWER)\b", s, re.I)
        open_q = bool(OPEN_MARK.search(s)) or (
            in_open and not resolved and (
                re.match(r"^[-*]\s*\[ \]", s) or
                re.match(r"^(OPEN|Q)\s*[:.)]", s, re.I) or
                (re.match(r"^[-*]\s+", s) and s.endswith("?"))))
        if open_q:
            out.append(finding(
                "spec.clarify", gate,
                f"open clarification question: {s[:80]!r} — answer "
                f"it with the human and record the pick before "
                f"status approved/ready", p))
    # Checklist + reviewer != author.
    items = [(s, l) for s, l in spec.section_lines
             if re.search(r"checklist", s, re.I)]
    boxes = [l.strip() for _, l in items
             if re.match(r"^\s*[-*]\s*\[[ xX]\]", l)]
    if not boxes:
        out.append(finding(
            "spec.checklist", gate,
            "no review checklist with checkbox items — add one "
            "(templates/CAPABILITY-SPEC.md) and have the reviewer "
            "tick it, not the author", p))
    for box in boxes:
        if re.match(r"^[-*]\s*\[ \]", box):
            out.append(finding(
                "spec.checklist", gate,
                f"checklist item unchecked: {box[:80]!r}", p))
    author, reviewer = _field_value(spec, "author"), \
        _field_value(spec, "reviewer")
    if not author or not reviewer:
        out.append(finding(
            "spec.checklist", gate,
            f"author/reviewer not both named (author={author!r}, "
            f"reviewer={reviewer!r}) — a spec is reviewed by "
            f"someone other than its author", p))
    elif author.lower().lstrip("@") == reviewer.lower().lstrip("@"):
        out.append(finding(
            "spec.checklist", "FLOOR",
            f"reviewer == author ({author!r}) — self-review is not "
            f"review; name a different reviewer (human or agent)", p))
    heads = " ".join(spec.headings).lower()
    if "human pick" not in heads and "decisions" not in heads:
        out.append(finding(
            "spec.structure", "REFLEX",
            "no Human picks / Decisions section — options presented, "
            "recommendation, and the human's pick belong in the spec, "
            "not in chat history", p))
    if "non-goal" not in heads and "out of scope" not in heads:
        out.append(finding(
            "spec.structure", "REFLEX",
            "no Non-goals / Out of scope section — say what this "
            "capability deliberately does not do", p))
    normative = spec.fields.get("normative", "").lower()
    if normative and not normative.startswith("en"):
        out.append(finding(
            "spec.parity", "FLOOR",
            f"normative: {normative!r} — EN spec.md is normative; "
            f"spec.ar.md mirrors it and never overrides it", p))


def check_requirement(spec, req, out):
    p = spec.path
    if not req["id"]:
        out.append(finding(
            "spec.structure", "FLOOR",
            f"requirement heading without a stable ID: "
            f"{req['head'][:70]!r} — use '### Requirement: "
            f"REQ-<CAP>-<NNN> — title'; IDs are never reused", p))
        label = req["head"][:40]
    else:
        label = req["id"]
    body = "\n".join(req["lines"])
    if not re.search(r"\b(SHALL|MUST)\b", body):
        hint = " (SHOULD/MAY is a recommendation, not a requirement)" \
            if re.search(r"\b(SHOULD|MAY)\b", body) else ""
        out.append(finding(
            "spec.structure", "FLOOR",
            f"{label}: no SHALL/MUST sentence in the requirement "
            f"body{hint}", p))
    if not req["scenarios"]:
        out.append(finding(
            "spec.structure", "FLOOR",
            f"{label}: no Scenario — every requirement needs at "
            f"least one '#### Scenario: SCN-<CAP>-<NNN>' with "
            f"GIVEN/WHEN/THEN", p))
    for scn in req["scenarios"]:
        if not scn["id"]:
            out.append(finding(
                "spec.structure", "FLOOR",
                f"{label}: scenario heading without a stable ID: "
                f"{scn['head'][:70]!r}", p))
        text = "\n".join(scn["lines"])
        missing = [kw for kw in ("GIVEN", "WHEN", "THEN")
                   if not re.search(rf"\b{kw}\b", text)]
        if missing:
            out.append(finding(
                "spec.structure", "FLOOR",
                f"{scn['id'] or label}: scenario missing "
                f"{'/'.join(missing)} — GIVEN context, WHEN action, "
                f"THEN observable outcome", p))


def check_structure(spec, out):
    p = spec.path
    for bad in spec.bad_delta_sections:
        out.append(finding(
            "spec.structure", "FLOOR",
            f"unknown delta section '## {bad}' — delta verbs are "
            f"ADDED / MODIFIED / REMOVED / RENAMED only", p))
    for scn in spec.loose_scenarios:
        out.append(finding(
            "spec.structure", "FLOOR",
            f"scenario {scn['id'] or scn['head'][:40]!r} sits "
            f"outside any Requirement — nest it under its REQ", p))
    # Malformed lowercase IDs in headings.
    for line in spec.text.splitlines():
        if ANY_HEAD.match(line) and re.search(
                r"\b(?:req|scn)-[a-z0-9]", line):
            out.append(finding(
                "spec.structure", "FLOOR",
                f"malformed ID in heading (IDs are uppercase "
                f"REQ-/SCN-): {line.strip()[:70]!r}", p))
    ids = []
    for r in spec.reqs:
        if r["id"]:
            ids.append(r["id"])
        ids += [s["id"] for s in r["scenarios"] if s["id"]]
    ids += [e["id"] for e in spec.removed if e["id"]]
    for dup, n in Counter(ids).items():
        if n > 1:
            out.append(finding(
                "spec.structure", "FLOOR",
                f"duplicate ID {dup} defined {n} times in one spec "
                f"— IDs are stable and unique; renumber the copy", p))
    if spec.kind == "capability":
        if not spec.reqs:
            out.append(finding(
                "spec.structure", "FLOOR",
                "capability spec defines no Requirements", p))
        parts = p.parts
        if len(parts) < 3 or parts[-3] != "specs":
            out.append(finding(
                "spec.structure", "REFLEX",
                "capability spec not at specs/<capability>/spec.md "
                "— one directory per capability keeps deltas and "
                "AR mirrors addressable", p))
        else:
            cap = _field_value(spec, "capability")
            if cap and cap.lower() != parts[-2].lower():
                out.append(finding(
                    "spec.structure", "REFLEX",
                    f"capability: {cap!r} != directory "
                    f"{parts[-2]!r} — keep field and path in sync", p))
    else:  # delta
        entries = len(spec.reqs) + len(spec.removed) + \
            len(spec.renamed)
        if not spec.delta_sections or not entries:
            out.append(finding(
                "spec.structure", "FLOOR",
                "delta spec has no ADDED/MODIFIED/REMOVED/RENAMED "
                "entries — a change that alters no requirement "
                "needs no delta spec; one that does must say how", p))
        for verb in spec.delta_sections:
            n = {"REMOVED": len(spec.removed),
                 "RENAMED": len(spec.renamed)}.get(
                     verb, sum(1 for r in spec.reqs
                               if r["delta"] == verb))
            if not n:
                out.append(finding(
                    "spec.structure", "FLOOR",
                    f"delta section '## {verb}' is empty — fill it "
                    f"or delete the heading", p))
        for r in spec.reqs:
            if r["delta"] is None:
                out.append(finding(
                    "spec.structure", "FLOOR",
                    f"{r['id'] or r['head'][:40]}: requirement in a "
                    f"delta spec outside ADDED/MODIFIED — every "
                    f"entry declares its delta verb", p))
        for e in spec.removed:
            text = "\n".join(e["lines"])
            if not re.search(r"\breason\s*:", text, re.I):
                out.append(finding(
                    "spec.structure", "FLOOR",
                    f"REMOVED {e['id']}: no 'Reason:' — removing a "
                    f"requirement without a reason erases why it "
                    f"existed", p))
            if not re.search(r"\bmigration\s*:", text, re.I):
                out.append(finding(
                    "spec.structure", "REFLEX",
                    f"REMOVED {e['id']}: no 'Migration:' — say what "
                    f"happens to data/users/tests relying on it", p))
        for e in spec.renamed:
            if e["malformed"] or not e["from"]:
                out.append(finding(
                    "spec.structure", "FLOOR",
                    f"RENAMED entry not in 'REQ-OLD -> REQ-NEW' "
                    f"form: {(e['malformed'] or '')[:70]!r}", p))
            elif e["from"] == e["to"]:
                out.append(finding(
                    "spec.structure", "FLOOR",
                    f"RENAMED {e['from']} -> itself — a rename must "
                    f"change the ID (and IDs are otherwise stable, "
                    f"so rename rarely)", p))
            if not re.search(r"\breason\s*:", "\n".join(e["lines"]),
                             re.I):
                out.append(finding(
                    "spec.structure", "REFLEX",
                    f"RENAMED {e['from']} -> {e['to']}: no "
                    f"'Reason:' recorded", p))
        if not _field_value(spec, "change") and \
                not _field_value(spec, "capability"):
            out.append(finding(
                "spec.structure", "REFLEX",
                "delta spec names neither change: nor capability: "
                "— say which change and capability it alters", p))
    for req in spec.reqs:
        check_requirement(spec, req, out)


# ------------------------------------------------------------- discovery

def classify(path):
    """capability | delta | mirror | None for a markdown path."""
    path = Path(path)
    parts, name = path.parts, path.name.lower()
    if "templates" in parts or EVIDENCE_DIRS & set(parts):
        return None
    if name == "spec.ar.md":
        return "mirror"
    head = ""
    try:
        head = strip_examples(
            path.read_text(errors="replace"))[:4000]
    except OSError:
        return None
    kind_field = re.search(r"(?im)^(kind|type)\s*:\s*(change|delta)\b",
                           head)
    delta_head = re.search(
        r"(?im)^##\s+(ADDED|MODIFIED|REMOVED|RENAMED)\b", head)
    if name == "spec.md":
        return "delta" if ("changes" in parts or kind_field or
                           delta_head) else "capability"
    if name in ("change.md", "delta.md") or \
            name.endswith(("-change.md", "-delta.md")):
        return "delta"
    if "changes" in parts and kind_field:
        return "delta"
    return None


def coverage_root(path):
    """Project root for a spec file/dir, so tests/ stay in scope."""
    path = Path(path)
    parts = path.parts
    if "changes" in parts:
        i = len(parts) - 1 - parts[::-1].index("changes")
        return Path(*parts[:i]) if i else Path(".")
    if path.is_dir():
        if parts and parts[-1] == "specs":
            return path.parent
        if len(parts) >= 2 and parts[-2] == "specs":
            return path.parent.parent
        return path
    if len(parts) >= 3 and parts[-3] == "specs":
        return Path(*parts[:-3]) if len(parts) > 3 else Path(".")
    return path.parent


def discover(targets):
    """Returns (specs, mirrors, roots, errors)."""
    found, roots, errors = {}, [], []
    for target in targets:
        p = Path(target)
        if not p.exists():
            errors.append(f"{target}: not found")
            continue
        roots.append(coverage_root(p))
        candidates = []
        if p.is_file():
            candidates = [p]
            sibling = p.with_name(
                "spec.md" if p.name.lower() == "spec.ar.md"
                else "spec.ar.md")
            if sibling.is_file():
                candidates.append(sibling)
        else:
            candidates = [f for f in sorted(p.rglob("*.md"))
                          if not IGNORED_DIRS & set(f.parts)]
        for f in candidates:
            kind = classify(f)
            if kind is None:
                if p.is_file() and f == p:
                    kind = "capability"   # explicit file: check it
                else:
                    continue
            found[str(f.resolve())] = (f, kind)
    specs, mirrors = [], []
    for f, kind in found.values():
        (mirrors if kind == "mirror" else specs).append(
            parse_spec(f, kind))
    roots = sorted({str(r) for r in roots})
    return specs, mirrors, [Path(r) for r in roots], errors


def scan_evidence(roots, exclude):
    """ID -> [evidence paths] from tests/evidence files only."""
    tagged = {}
    for root in roots:
        if not root.is_dir():
            continue
        for f in sorted(root.rglob("*")):
            if not f.is_file() or IGNORED_DIRS & set(f.parts):
                continue
            if str(f.resolve()) in exclude:
                continue
            rel_parts = set(f.relative_to(root).parts[:-1]) \
                if f.is_relative_to(root) else set(f.parts)
            name = f.name.lower()
            if not (EVIDENCE_DIRS & rel_parts or "test" in name or
                    "evidence" in name or ".spec." in name):
                continue
            if f.suffix.lower() not in TEXT_EXTS or \
                    f.stat().st_size > 1_000_000:
                continue
            for id_ in ID_RE.findall(f.read_text(errors="replace")):
                tagged.setdefault(id_, [])
                if str(f) not in tagged[id_]:
                    tagged[id_].append(str(f))
    return tagged


# ----------------------------------------------------------------- check

def check_targets(targets):
    specs, mirrors, roots, errors = discover(targets)
    out = [finding("spec.structure", "FLOOR", e, targets[0])
           for e in errors]
    if errors:
        return out
    if not specs and not mirrors:
        return [finding(
            "spec.structure", "FLOOR",
            "no capability or delta spec found (specs/<cap>/spec.md "
            "or changes/<change>/specs/<cap>/spec.md) — nothing to "
            "gate is not a pass", targets[0])]
    base = [s for s in specs if s.kind == "capability"]
    deltas = [s for s in specs if s.kind == "delta"]
    for spec in specs:
        check_common(spec, out)
        check_structure(spec, out)
    # Duplicate IDs across base capability specs.
    owner = {}
    for spec in base:
        for id_ in spec.defined_ids:
            if id_ in owner:
                out.append(finding(
                    "spec.structure", "FLOOR",
                    f"ID {id_} defined in two capability specs "
                    f"({owner[id_]} and {spec.path}) — one ID, one "
                    f"home capability", spec.path))
            owner.setdefault(id_, str(spec.path))
    base_ids = set(owner)
    # Delta references against the base, when the base is in scope.
    for d in deltas:
        if not base:
            out.append(finding(
                "spec.traceability", "REFLEX",
                "base specs not in target — ADDED/MODIFIED/REMOVED/"
                "RENAMED references unverified; pass the project "
                "root to check them", d.path))
            continue
        for r in d.reqs:
            if not r["id"]:
                continue
            if r["delta"] == "ADDED" and r["id"] in base_ids:
                out.append(finding(
                    "spec.traceability", "FLOOR",
                    f"ADDED {r['id']} already exists in the base "
                    f"specs — use MODIFIED, or pick a fresh ID",
                    d.path))
            if r["delta"] == "MODIFIED" and r["id"] not in base_ids:
                out.append(finding(
                    "spec.traceability", "FLOOR",
                    f"MODIFIED {r['id']} not found in the base specs "
                    f"— use ADDED for a new requirement", d.path))
        for e in d.removed:
            if e["id"] and e["id"] not in base_ids:
                out.append(finding(
                    "spec.traceability", "FLOOR",
                    f"REMOVED {e['id']} not found in the base specs",
                    d.path))
        for e in d.renamed:
            if e["from"] and e["from"] not in base_ids:
                out.append(finding(
                    "spec.traceability", "FLOOR",
                    f"RENAMED from {e['from']}, not in the base "
                    f"specs", d.path))
            if e["to"] and e["to"] in base_ids and \
                    e["to"] != e["from"]:
                out.append(finding(
                    "spec.traceability", "FLOOR",
                    f"RENAMED to {e['to']}, which already exists in "
                    f"the base specs — IDs are never reused", d.path))
    # AR mirror parity: same ID set, Arabic present, no placeholders
    # once the EN spec is approved.
    mirror_by_dir = {str(m.path.parent): m for m in mirrors}
    spec_dirs = {str(s.path.parent) for s in specs}
    for m in mirrors:
        if str(m.path.parent) not in spec_dirs:
            out.append(finding(
                "spec.parity", "FLOOR",
                "spec.ar.md with no sibling EN spec.md — the mirror "
                "mirrors a normative EN spec, it never stands alone",
                m.path))
    for spec in specs:
        mirror = mirror_by_dir.get(str(spec.path.parent))
        wants_ar = "ar" in spec.fields.get("locales", "").lower() \
            or spec.fields.get("ar-mirror", "").lower() \
            .startswith(("yes", "required", "true"))
        if mirror is None:
            if wants_ar:
                out.append(finding(
                    "spec.parity", _gate(spec),
                    "spec declares Arabic (locales/ar-mirror) but no "
                    "spec.ar.md sibling — mirror the EN spec with "
                    "the same IDs, or drop ar from locales",
                    spec.path))
            continue
        en_ids, ar_ids = spec.token_ids, mirror.token_ids
        if en_ids != ar_ids:
            out.append(finding(
                "spec.parity", _gate(spec),
                f"AR mirror ID drift — missing in spec.ar.md: "
                f"{sorted(en_ids - ar_ids) or '[]'}; extra in "
                f"spec.ar.md: {sorted(ar_ids - en_ids) or '[]'}; "
                f"EN is normative, mirror carries the same IDs",
                mirror.path))
        if not re.search(r"[؀-ۿ]", mirror.text):
            out.append(finding(
                "spec.parity", _gate(spec),
                "spec.ar.md contains no Arabic script — an English "
                "copy is not an AR mirror", mirror.path))
        if spec.approved and PLACEHOLDER.search(mirror.text):
            out.append(finding(
                "spec.parity", "FLOOR",
                "placeholder left in spec.ar.md while the EN spec "
                "is approved — mirror is finished or the spec is "
                "not approved", mirror.path))
    # Traceability: coverage tags in tests/evidence.
    exclude = {str(s.path.resolve()) for s in specs + mirrors}
    tagged = scan_evidence(roots, exclude)
    defined = set(base_ids)
    for d in deltas:
        defined |= d.defined_ids
        defined |= {e["to"] for e in d.renamed if e["to"]}
    retired = set()
    for d in deltas:
        retired |= {e["id"] for e in d.removed if e["id"]}
        retired |= {e["from"] for e in d.renamed if e["from"]}
    # Uncovered REQ: floor once its spec is approved/ready.
    worst = {}
    for spec in specs:
        for r in spec.reqs:
            if r["id"]:
                sev = _gate(spec)
                if worst.get(r["id"], (None,))[0] != "FLOOR":
                    worst[r["id"]] = (sev, spec.path)
    for id_, (sev, path) in sorted(worst.items()):
        if id_ not in tagged and id_ not in retired:
            out.append(finding(
                "spec.traceability", sev,
                f"{id_} has no ID tag in tests/evidence — tag the "
                f"test or evidence that proves it (comment or test "
                f"name), or the requirement is unverified", path))
    any_approved = any(s.approved for s in specs)
    for id_, paths in sorted(tagged.items()):
        if id_ not in defined:
            out.append(finding(
                "spec.traceability",
                "FLOOR" if any_approved else "REFLEX",
                f"orphan ID {id_} tagged in tests/evidence but "
                f"defined in no spec — typo, deleted requirement, "
                f"or a spec that was never written", paths[0]))
    out.sort(key=lambda f: (f["severity"] != "FLOOR", f["rule"],
                            f["path"], f["message"]))
    return out


# --------------------------------------------------------------- fixtures

def _spec(cap, status, body, author="sam", reviewer="lee",
          locales="en", extra=""):
    return (f"# {cap} — capability spec\n\ncapability: {cap}\n"
            f"status: {status}\nauthor: {author}\n"
            f"reviewer: {reviewer}\nlocales: {locales}\n"
            f"normative: en\n{extra}\n"
            f"## Purpose\n\nDoes the thing.\n\n"
            f"## Non-goals\n\n- Everything else.\n\n"
            f"## Human picks\n\n| Decision | Options | Pick |\n"
            f"|---|---|---|\n| Scope | A/B | A (human) |\n\n"
            f"## Requirements\n\n{body}\n\n"
            f"## Open questions\n\n- [x] RESOLVED: scope? — A.\n\n"
            f"## Review checklist\n\n- [x] IDs stable\n"
            f"- [x] Scenarios observable\n")


GOOD_BODY = """### Requirement: REQ-CHECKOUT-001 — Pay by card

The system SHALL accept card payment for a confirmed basket.

#### Scenario: SCN-CHECKOUT-001 — Card accepted

- GIVEN a confirmed basket
- WHEN the buyer pays by card
- THEN the order is marked paid
"""

AUTH_BODY = """### Requirement: REQ-AUTH-001 — Sign in

The system SHALL sign a user in with email and password.

#### Scenario: SCN-AUTH-001 — Valid credentials

- GIVEN a registered user
- WHEN they submit valid credentials
- THEN a session starts

### Requirement: REQ-AUTH-002 — Legacy token

The system SHALL accept legacy tokens.

#### Scenario: SCN-AUTH-002 — Legacy token accepted

- GIVEN a legacy token
- WHEN it is presented
- THEN a session starts

### Requirement: REQ-AUTH-003 — Password reset

The system SHALL email a password-reset link.

#### Scenario: SCN-AUTH-003 — Reset requested

- GIVEN a registered email
- WHEN reset is requested
- THEN a reset link is emailed
"""

DELTA_GOOD = """# Change: add-mfa

change: add-mfa
capability: auth
status: approved
author: sam
reviewer: lee
locales: en
normative: en

## Why

MFA was the human pick for this quarter.

## Non-goals

- Social sign-in.

## Human picks

| Decision | Options | Pick |
|---|---|---|
| MFA factor | TOTP/SMS | TOTP (human) |

## ADDED Requirements

### Requirement: REQ-AUTH-004 — TOTP enrolment

The system SHALL let a signed-in user enrol a TOTP factor.

#### Scenario: SCN-AUTH-004 — Enrol TOTP

- GIVEN a signed-in user
- WHEN they confirm a TOTP code
- THEN MFA is enabled on the account

## MODIFIED Requirements

### Requirement: REQ-AUTH-001 — Sign in

The system SHALL sign a user in with email, password, and MFA
when enrolled.

#### Scenario: SCN-AUTH-001 — Valid credentials

- GIVEN a registered user with MFA enrolled
- WHEN they submit valid credentials and TOTP
- THEN a session starts

## REMOVED Requirements

- REQ-AUTH-002 — Reason: legacy tokens retired.
  Migration: token holders re-register; tests retagged.

## RENAMED Requirements

- REQ-AUTH-003 -> REQ-AUTH-103 — Reason: reset moved to the
  account-recovery capability numbering.

## Open questions

- [x] RESOLVED: factor? — TOTP.

## Review checklist

- [x] Delta folds into base spec on archive
- [x] Tests retagged
"""


def _tree(files):
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name)
    for rel, content in files.items():
        f = root / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(content)
    return tmp, root


def run_fixtures():
    cases = []

    def case(name, files, expect):
        """expect(findings) -> bool; findings checked at tree root."""
        cases.append((name, files, expect))

    def floors(fs, rule=None):
        return [f for f in fs if f["severity"] == "FLOOR"
                and (rule is None or f["rule"] == rule)]

    ar_good = ("# الدفع — مواصفة القدرة\n\n"
               "### Requirement: REQ-CHECKOUT-001 — الدفع بالبطاقة\n\n"
               "يجب قبول الدفع بالبطاقة.\n\n"
               "#### Scenario: SCN-CHECKOUT-001 — قبول البطاقة\n\n"
               "- GIVEN سلة مؤكدة\n- WHEN يدفع المشتري بالبطاقة\n"
               "- THEN يُعلَّم الطلب مدفوعًا\n")
    case("good approved + AR mirror + coverage",
         {"specs/checkout/spec.md": _spec(
              "checkout", "approved", GOOD_BODY, locales="en, ar"),
          "specs/checkout/spec.ar.md": ar_good,
          "tests/test_checkout.py":
              "# REQ-CHECKOUT-001 SCN-CHECKOUT-001\n"
              "def test_card(): pass\n"},
         lambda fs: fs == [])
    case("bad structure: no SHALL, missing THEN, no IDs, duplicate",
         {"specs/x/spec.md": _spec("x", "draft", """### Requirement: REQ-X-001 — Vague

The system should probably do stuff.

#### Scenario: SCN-X-001 — Vague

- GIVEN stuff
- WHEN stuff happens

### Requirement: REQ-X-001 — Duplicate

The system SHALL duplicate.

#### Scenario: Anonymous

- GIVEN a
- WHEN b
- THEN c

### Requirement: No ID here

The system SHALL exist.

#### Scenario: SCN-X-002 — Fine

- GIVEN a
- WHEN b
- THEN c
""")},
         lambda fs: len(floors(fs, "spec.structure")) >= 4)
    bad_gates = _spec(
        "checkout", "approved",
        GOOD_BODY + "\n[PLACEHOLDER: refund window]\n",
        author="sam", reviewer="sam").replace(
            "- [x] RESOLVED: scope? — A.",
            "- [ ] OPEN: refund window?").replace(
            "- [x] IDs stable", "- [ ] IDs stable")
    case("approved gates: clarify+placeholder+checklist+self-review",
         {"specs/checkout/spec.md": bad_gates,
          "tests/test_c.py": "# REQ-CHECKOUT-001\n"},
         lambda fs: bool(floors(fs, "spec.clarify")) and
         bool(floors(fs, "spec.checklist")) and
         bool(floors(fs, "spec.structure")))
    case("draft gates are reflex, not floor",
         {"specs/checkout/spec.md": bad_gates.replace(
              "status: approved", "status: draft").replace(
              "reviewer: sam", "reviewer: lee")},
         lambda fs: not floors(fs) and
         any(f["rule"] == "spec.clarify" for f in fs) and
         any(f["rule"] == "spec.traceability" for f in fs))
    case("AR parity drift floors when approved",
         {"specs/checkout/spec.md": _spec(
              "checkout", "approved", GOOD_BODY, locales="en, ar"),
          "specs/checkout/spec.ar.md":
              "# الدفع\n\n### Requirement: REQ-CHECKOUT-001\n\n"
              "### Requirement: REQ-CHECKOUT-099\n",
          "tests/test_c.py": "# REQ-CHECKOUT-001\n"},
         lambda fs: bool(floors(fs, "spec.parity")))
    case("AR mirror declared but missing",
         {"specs/checkout/spec.md": _spec(
              "checkout", "approved", GOOD_BODY, locales="en, ar"),
          "tests/test_c.py": "# REQ-CHECKOUT-001\n"},
         lambda fs: bool(floors(fs, "spec.parity")))
    case("delta good: ADDED/MODIFIED/REMOVED/RENAMED vs base",
         {"specs/auth/spec.md": _spec("auth", "approved", AUTH_BODY),
          "changes/add-mfa/specs/auth/spec.md": DELTA_GOOD,
          "tests/test_auth.py":
              "# REQ-AUTH-001 REQ-AUTH-004 REQ-AUTH-103\n"},
         lambda fs: fs == [])
    delta_bad = DELTA_GOOD.replace(
        "REQ-AUTH-004 — TOTP enrolment", "REQ-AUTH-001 — Dup add") \
        .replace("SCN-AUTH-004", "SCN-AUTH-009") \
        .replace("### Requirement: REQ-AUTH-001 — Sign in\n\n"
                 "The system SHALL sign a user in with email, "
                 "password, and MFA\nwhen enrolled.",
                 "### Requirement: REQ-AUTH-777 — Ghost\n\n"
                 "The system SHALL haunt.") \
        .replace("- REQ-AUTH-002 — Reason: legacy tokens retired.\n"
                 "  Migration: token holders re-register; tests "
                 "retagged.", "- REQ-AUTH-002") \
        .replace("REQ-AUTH-003 -> REQ-AUTH-103",
                 "REQ-AUTH-003 -> REQ-AUTH-003") + \
        "\n## CHANGED Requirements\n\n- REQ-AUTH-001 tweaked.\n"
    case("delta bad: collisions, ghost modify, bare remove/rename",
         {"specs/auth/spec.md": _spec("auth", "approved", AUTH_BODY),
          "changes/add-mfa/specs/auth/spec.md": delta_bad,
          "tests/test_auth.py":
              "# REQ-AUTH-001 REQ-AUTH-002 REQ-AUTH-003\n"},
         lambda fs: bool(floors(fs, "spec.traceability")) and
         bool(floors(fs, "spec.structure")))
    case("coverage: uncovered REQ + orphan ID; src/ tag does not count",
         {"specs/checkout/spec.md": _spec(
              "checkout", "approved", GOOD_BODY),
          "src/app.py": "# REQ-CHECKOUT-001 mentioned in code\n",
          "tests/test_c.py": "# REQ-CHECKOUT-999 orphan\n"},
         lambda fs: len(floors(fs, "spec.traceability")) >= 2)
    case("no spec found is a floor, not a pass",
         {"README.md": "# hi\n"},
         lambda fs: bool(floors(fs, "spec.structure")))

    passed = 0
    for name, files, expect in cases:
        tmp, root = _tree(files)
        with tmp:
            findings = check_targets([str(root)])
        ok = bool(expect(findings))
        passed += ok
        print(f"fixture {name}: {'PASS' if ok else 'FAIL'} "
              f"({len(floors(findings))} floor, "
              f"{len(findings) - len(floors(findings))} reflex)")
        if not ok:
            for f in findings:
                print(f"  {f['severity']} {f['rule']} {f['path']}: "
                      f"{f['message']}")
    print(f"spec_check fixtures: {passed}/{len(cases)} passed")
    return 0 if passed == len(cases) else 1


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Capability/delta spec checker "
                    "(references/spec-layer.md).")
    ap.add_argument("targets", nargs="*",
                    help="project root(s), specs/changes subtree, "
                         "or spec file(s)")
    ap.add_argument("--json", action="store_true",
                    help="print findings as a JSON list of "
                         "{rule, severity, message, path}")
    ap.add_argument("--fixtures", action="store_true",
                    help="run embedded good/bad/AR/delta/clarify/"
                         "coverage fixtures")
    args = ap.parse_args(argv)
    if args.fixtures:
        return run_fixtures()
    if not args.targets:
        ap.print_help()
        return 2
    findings = check_targets(args.targets)
    if args.json:
        print(json.dumps(findings, ensure_ascii=False, indent=2))
    else:
        for f in findings:
            print(f"{f['severity']} {f['rule']} {f['path']}: "
                  f"{f['message']}")
        fl = sum(1 for f in findings if f["severity"] == "FLOOR")
        print(f"spec_check: {fl} floor, "
              f"{len(findings) - fl} reflex")
    return 1 if any(f["severity"] == "FLOOR" for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
