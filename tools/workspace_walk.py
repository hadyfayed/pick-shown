#!/usr/bin/env python3
"""Workspace walk test — own-code gate (ICM class, folded).

Audits a folder-as-architecture workspace cold, the way a fresh
agent meets it: entry file routes, every CONTEXT.md contract names
Inputs/Process/Outputs/Check, links and contract input paths
resolve, no case-fold collisions, check.md verdicts are honoured,
one step's load stays ~8k tokens, numbered sequences have no
gaps/dupes, and no fact is stored twice verbatim.

Usage: workspace_walk.py TARGET [--json] [--exclude NAME ...]
       | --fixtures | --help
--exclude NAME (repeatable) skips a subtree: a bare NAME matches
any path component under TARGET (kit self-walk excludes the
local-only product trees: --exclude projects --exclude examples);
NAME with a slash matches that relative path prefix.
Exit 1 on Floor, 0 otherwise, 2 usage. Stdlib only, read-only.
Method folded own-words from ICM (references/workspace-architecture.md);
no upstream code copied or run.
"""
import hashlib
import json
import re
import sys
import tempfile
import urllib.parse
from pathlib import Path

SKIP = {".git", "node_modules", "vendor", "__pycache__", ".venv"}
LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
BACKTICK = re.compile(r"`([^`]+)`")
NUMBERED = re.compile(r"^(\d{2})[_-]")
SECTIONS = ("inputs", "process", "outputs", "check")


def finding(sev, rule, msg, path):
    return {"severity": sev, "rule": rule, "message": msg,
            "path": str(path)}


def _excluded(rel_parts, exclude):
    rel = "/".join(rel_parts)
    for name in exclude:
        name = name.strip().strip("/")
        if not name:
            continue
        if "/" in name:
            if rel == name or rel.startswith(name + "/"):
                return True
        elif name in rel_parts:
            return True
    return False


def walk_files(root, exclude=frozenset()):
    for p in sorted(root.rglob("*")):
        parts = p.relative_to(root).parts
        if any(part in SKIP for part in parts):
            continue
        if exclude and _excluded(parts, exclude):
            continue
        yield p


def sections_of(text):
    found, current, body = {}, None, []
    for line in text.splitlines():
        m = re.match(r"^#{1,3}\s+(.*)$", line)
        if m:
            if current:
                found[current] = "\n".join(body)
            current = m.group(1).strip().lower()
            if current.startswith("human check"):
                current = "check"
            body = []
        elif current:
            body.append(line)
    if current:
        found[current] = "\n".join(body)
    return found


def resolve(base, root, target):
    target = urllib.parse.unquote(target.split("#")[0])
    if not target:
        return True
    return (base / target).exists() or (root / target).exists()


def casefold_collisions(by_parent):
    """[(parent, [names])] where names differ only by case.

    Pure name-list logic, separate from the filesystem walk: on a
    case-insensitive volume (default APFS, Windows) CONTEXT.md and
    context.md cannot coexist, so a fixture that writes both files
    silently keeps one and can never observe the collision. The
    fixture therefore tests this function on synthetic names and
    only audits on disk when the volume allows both files."""
    out = []
    for parent, names in by_parent.items():
        seen = {}
        for n in names:
            seen.setdefault(n.lower(), []).append(n)
        for group in seen.values():
            if len(group) > 1:
                out.append((parent, group))
    return out


def audit(root, exclude=None):
    root = Path(root)
    exclude = frozenset(exclude or ())
    out = []
    if not root.is_dir():
        return [finding("FLOOR", "workspace.entry",
                        f"target is not a directory: {root}", root)]
    files = [p for p in walk_files(root, exclude) if p.is_file()]
    mds = [p for p in files if p.suffix == ".md"]

    entry = root / "AGENTS.md"
    if not entry.exists() and not (root / "CLAUDE.md").exists():
        out.append(finding("FLOOR", "workspace.entry",
                           "no AGENTS.md (or CLAUDE.md pointer) entry "
                           "file: a cold agent cannot route", root))
    elif entry.exists():
        lines = len(entry.read_text(errors="replace").splitlines())
        if lines > 60:
            out.append(finding("REFLEX", "workspace.entry",
                               f"entry AGENTS.md is {lines} lines "
                               "(ICM target ~60: route, don't hold "
                               "content; kit contract is a documented "
                               "exception)", entry))

    # case-fold collisions (macOS/Windows rename-overwrite trap)
    by_parent = {}
    for p in files:
        by_parent.setdefault(p.parent, []).append(p.name)
    for parent, group in casefold_collisions(by_parent):
        out.append(finding("FLOOR", "workspace.casefold",
                           f"case-fold collision {group} in "
                           f"{parent}: rename silently "
                           "overwrites on macOS/Windows",
                           parent))

    contracts = [p for p in mds if p.name == "CONTEXT.md"]
    for c in contracts:
        text = c.read_text(errors="replace")
        secs = sections_of(text)
        for s in SECTIONS:
            if s not in secs or not secs[s].strip():
                out.append(finding("FLOOR", "workspace.contract",
                                   f"contract missing/empty "
                                   f"'## {s.title()}' section", c))
        load = len(text)
        for tok in BACKTICK.findall(secs.get("inputs", "")):
            tok = tok.strip()
            if ("/" in tok or tok.endswith(".md")) and not any(
                    ch in tok for ch in "*<>[] "):
                if not resolve(c.parent, root, tok):
                    out.append(finding("FLOOR", "workspace.links",
                                       f"contract input path does not "
                                       f"resolve: {tok}", c))
                else:
                    p = (c.parent / tok)
                    if not p.exists():
                        p = root / tok
                    if p.is_file():
                        load += p.stat().st_size
        if load // 4 > 8000:
            out.append(finding("REFLEX", "workspace.load",
                               f"step load ~{load // 4} tokens "
                               "(contract+inputs; target <8000: "
                               "split or link, don't inline)", c))

    for md in mds:
        for target in LINK.findall(md.read_text(errors="replace")):
            if re.match(r"^(https?|mailto):", target) or \
                    target.startswith("#"):
                continue
            if not resolve(md.parent, root, target):
                out.append(finding("FLOOR", "workspace.links",
                                   f"broken relative link: {target}",
                                   md))

    for p in files:
        if p.name == "check.md":
            lines = [l.strip() for l in
                     p.read_text(errors="replace").splitlines()
                     if l.strip()]
            first = lines[0].lower() if lines else ""
            if first.startswith("fail"):
                out.append(finding("FLOOR", "workspace.check",
                                   f"check.md verdict is fail: "
                                   f"{lines[0]} — run stops here", p))
            elif first != "pass":
                out.append(finding("REFLEX", "workspace.check",
                                   "check.md first line is not "
                                   "'pass' or 'fail: <why>'", p))

    dirs = [p for p in walk_files(root, exclude) if p.is_dir()]
    by_parent = {}
    for d in dirs:
        m = NUMBERED.match(d.name)
        if m:
            by_parent.setdefault(d.parent, []).append(
                (int(m.group(1)), d.name))
    for parent, nums in by_parent.items():
        if len(nums) < 2:
            continue
        vals = sorted(n for n, _ in nums)
        if len(set(vals)) != len(vals):
            out.append(finding("REFLEX", "workspace.sequence",
                               f"duplicate sequence numbers {vals} "
                               f"under {parent}", parent))
        elif vals != list(range(vals[0], vals[0] + len(vals))):
            out.append(finding("REFLEX", "workspace.sequence",
                               f"sequence gap {vals} under {parent}: "
                               "numbering encodes order", parent))

    hashes = {}
    for md in mds:
        if "_templates" in md.parts or "templates" in md.parts:
            continue
        if any(p in md.parts for p in (".agents", ".claude", ".grok")):
            continue  # generated mirrors of canonical skills/
        data = md.read_bytes()
        if len(data) < 200:
            continue
        hashes.setdefault(hashlib.sha256(data).hexdigest(),
                          []).append(md)
    for group in hashes.values():
        if len(group) > 1:
            out.append(finding("REFLEX", "workspace.one-home",
                               "identical file stored twice (one home "
                               "per fact; link, don't copy): " +
                               ", ".join(str(g) for g in group),
                               group[0]))
    return out


def fixtures():
    cases = []

    def tree(files):
        d = Path(tempfile.mkdtemp(prefix="walk-"))
        for name, body in files.items():
            p = d / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(body)
        return d

    good = tree({
        "AGENTS.md": "# WS\nRoute: 01_draft/CONTEXT.md\n",
        "01_draft/CONTEXT.md": "# Draft\n## Inputs\n- `notes.md`\n"
        "## Process\nDraft it.\n## Outputs\n- output/draft.md\n"
        "## Check\nHuman reads it.\n",
        "01_draft/notes.md": "facts\n",
        "02_check/CONTEXT.md": "# Check\n## Inputs\n- `../01_draft/notes.md`\n"
        "## Process\nVerify.\n## Outputs\n- check.md\n"
        "## Check\nScript verdict.\n",
        "02_check/check.md": "pass\n",
    })
    cases.append(("good workspace 0 floor",
                  not any(f["severity"] == "FLOOR"
                          for f in audit(good))))
    bad = tree({"01_x/CONTEXT.md": "# X\n## Inputs\n- `gone.md`\n"})
    rules = {f["rule"] for f in audit(bad)
             if f["severity"] == "FLOOR"}
    cases.append(("missing entry floors", "workspace.entry" in rules))
    cases.append(("missing contract sections floor",
                  "workspace.contract" in rules))
    cases.append(("unresolved input floors",
                  "workspace.links" in rules))
    # Case-insensitive volumes (default APFS) cannot hold both
    # names, so the collision logic is tested on synthetic name
    # lists; the on-disk audit is asserted only where both files
    # actually coexist (case-sensitive volumes).
    cf_ok = bool(casefold_collisions(
        {"root": ["AGENTS.md", "context.md", "CONTEXT.md"]})) \
        and not casefold_collisions(
            {"root": ["AGENTS.md", "CONTEXT.md"]})
    cf = tree({"AGENTS.md": "# W\n", "context.md": "a\n",
               "CONTEXT.md": "# C\n## Inputs\na\n## Process\nb\n"
               "## Outputs\nc\n## Check\nd\n"})
    if len([p for p in cf.iterdir()
            if p.name.lower() == "context.md"]) > 1:
        cf_ok = cf_ok and any(f["rule"] == "workspace.casefold"
                              for f in audit(cf))
    cases.append(("case-fold collision floors", cf_ok))
    fail = tree({"AGENTS.md": "# W\n", "check.md": "fail: wrong\n"})
    cases.append(("check.md fail floors",
                  any(f["rule"] == "workspace.check"
                      and f["severity"] == "FLOOR"
                      for f in audit(fail))))
    big = tree({"AGENTS.md": "# W\n",
                "01_a/CONTEXT.md": "# A\n## Inputs\n- `big.md`\n"
                "## Process\nb\n## Outputs\nc\n## Check\nd\n",
                "01_a/big.md": "x" * 40000})
    cases.append(("step load >8k reflex",
                  any(f["rule"] == "workspace.load"
                      for f in audit(big))))
    gap = tree({"AGENTS.md": "# W\n", "01_a/x.md": "a\n",
                "03_c/x.md": "b\n"})
    cases.append(("sequence gap reflex",
                  any(f["rule"] == "workspace.sequence"
                      for f in audit(gap))))
    dup_body = "# Fact\n" + "same fact stored twice. " * 20 + "\n"
    dup = tree({"AGENTS.md": "# W\n", "a/fact.md": dup_body,
                "b/fact.md": dup_body})
    cases.append(("duplicate fact reflex",
                  any(f["rule"] == "workspace.one-home"
                      for f in audit(dup))))
    link = tree({"AGENTS.md": "# W\n[missing](nope.md)\n"})
    cases.append(("broken md link floors",
                  any(f["rule"] == "workspace.links"
                      for f in audit(link))))
    # Exclude: local-only product trees (kit projects/examples) are
    # not factory surface; without exclude they floor, with it the
    # same tree is clean. CLI --exclude must reach audit().
    excl = tree({
        "AGENTS.md": "# W\n",
        "projects/p1/CONTEXT.md": "# P\n## Inputs\n- `gone.md`\n",
        "examples/e1/check.md": "fail: stale example\n",
        "examples/e1/note.md": "[missing](nope.md)\n",
    })
    cases.append(("unexcluded product trees floor",
                  any(f["severity"] == "FLOOR"
                      for f in audit(excl))))
    cases.append(("exclude skips projects/examples",
                  not any(f["severity"] == "FLOOR"
                          for f in audit(
                              excl,
                              exclude={"projects", "examples"}))))
    import contextlib
    import io
    with contextlib.redirect_stdout(io.StringIO()):
        cli_rc = main([str(excl), "--exclude", "projects",
                       "--exclude=examples"])
        cli_bad = main([str(excl), "--exclude"])
    cases.append(("CLI --exclude repeatable + value required",
                  cli_rc == 0 and cli_bad == 2))
    passed = sum(1 for _, ok in cases if ok)
    for name, ok in cases:
        print(f"{'ok' if ok else 'FAIL'} {name}")
    print(f"workspace_walk fixtures: {passed}/{len(cases)} passed")
    return 0 if passed == len(cases) else 1


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0 if argv else 2
    if argv[0] == "--fixtures":
        return fixtures()
    as_json = "--json" in argv
    exclude, targets, i = [], [], 0
    while i < len(argv):
        a = argv[i]
        if a == "--exclude":
            if i + 1 >= len(argv):
                print(__doc__)
                return 2
            exclude.append(argv[i + 1])
            i += 2
        elif a.startswith("--exclude="):
            exclude.append(a.split("=", 1)[1])
            i += 1
        elif a.startswith("--"):
            i += 1
        else:
            targets.append(a)
            i += 1
    if not targets:
        print(__doc__)
        return 2
    findings = []
    for t in targets:
        findings += audit(t, exclude=set(exclude))
    if as_json:
        print(json.dumps(findings, indent=1))
    else:
        for f in findings:
            print(f"{f['severity']} {f['rule']}: {f['message']} "
                  f"({f['path']})")
        floors = sum(1 for f in findings
                     if f["severity"] == "FLOOR")
        print(f"workspace_walk: {floors} floor, "
              f"{len(findings) - floors} reflex")
    return 1 if any(f["severity"] == "FLOOR" for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
