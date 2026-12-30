#!/usr/bin/env python3
"""skills-lock.json: pinned third-party skill inventory + verification.

The lockfile is the machine-readable companion to LICENSES.md. Every
third-party skill source fetched at install has one entry:
  id, source (repo URL), path (upstream skill folders), installPath
  (where rules land, relative to a mirror skill dir or the mirror root),
  pin (40-hex commit), computedHash, licence, optIn.

computedHash: SHA-256 over the installed rules tree — for each file in
sorted relative-path order: relpath + NUL + file bytes + NUL. Excludes
.pinned-commit and LOCAL-OVERRIDES.md (kit-written). null means "not yet
recorded": the tree has never been fetched+reviewed on a machine that
ran `record`. Recording is a human-reviewed step (see
references/pin-bump-review.md), never automatic.

Commands:
  verify [--frozen]   schema-check the lockfile; with --frozen also
                      require every non-opt-in entry's installed tree
                      (in .agents/skills mirror) to exist and match
                      its computedHash. Missing/null hash = failure.
  record [--only ID]  compute hashes from installed trees and write
                      them into the lockfile (review the diff after).
  check-updates [--fixture FILE]
                      READ-ONLY: report upstream HEAD vs pin with a
                      GitHub compare (diff) link and last-commit date
                      (owner-activity signal). Never updates anything.
                      --fixture reads canned JSON instead of network
                      (tests/offline).
  profile-includes PROFILE ID
                      exit 0 if entry ID is in PROFILE (profiles.json),
                      1 if not. Used by the fetch scripts.
  script-gate [--only ID] [--exclude ID]
                      scan installed vendor trees (all mirrors) for
                      script/executable files. Every entry declares
                      scriptsAllowed (default false); a script file in
                      a false entry fails closed. True requires a
                      scriptsReason and still never runs at install —
                      execution is a separate explicit user step.
                      Present-vs-install separation: fetching rules
                      never implies permission to execute code.
  selftest            script-gate fixtures on a temp lock/root.
"""
import argparse
import stat
import hashlib
import json
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOCK = ROOT / "skills-lock.json"
PROFILES = ROOT / "profiles.json"
MIRROR = ".agents/skills"
EXCLUDE = {".pinned-commit", "LOCAL-OVERRIDES.md"}
MIRRORS = (".agents/skills", ".claude/skills", ".grok/skills")
SCRIPT_EXTS = {".py", ".sh", ".bash", ".zsh", ".js", ".mjs", ".cjs",
               ".ts", ".tsx", ".rb", ".pl", ".php", ".ps1", ".bat",
               ".cmd", ".exe", ".dll", ".so", ".dylib", ".wasm",
               ".jar", ".com", ".scr"}


def load_lock(path=LOCK):
    return json.loads(Path(path).read_text())


def tree_hash(tree: Path):
    h = hashlib.sha256()
    files = sorted(p for p in tree.rglob("*") if p.is_file() and p.name not in EXCLUDE)
    for p in files:
        h.update(str(p.relative_to(tree)).encode())
        h.update(b"\0")
        h.update(p.read_bytes())
        h.update(b"\0")
    return h.hexdigest(), len(files)


def installed_tree(entry, root=ROOT):
    return root / MIRROR / entry["installPath"]


def profile_entries(profile):
    profiles = json.loads(PROFILES.read_text())["profiles"]
    if profile not in profiles:
        raise SystemExit(f"error: unknown profile {profile!r}")
    return set(profiles[profile]["thirdParty"])


def cmd_verify(args):
    lock = load_lock(args.lock)
    errors, notes = [], []
    seen = set()
    for e in lock["entries"]:
        for field in ("id", "source", "path", "installPath", "pin", "licence"):
            if not e.get(field):
                errors.append(f"{e.get('id', '?')}: missing {field}")
        if e["id"] in seen:
            errors.append(f"{e['id']}: duplicate id")
        seen.add(e["id"])
        if not re.fullmatch(r"[0-9a-f]{40}", e.get("pin", "")):
            errors.append(f"{e['id']}: pin is not a 40-hex commit")
        if not isinstance(e.get("scriptsAllowed"), bool):
            errors.append(f"{e['id']}: scriptsAllowed must be explicit "
                          "true/false (default false; present != install)")
        elif e["scriptsAllowed"] and not e.get("scriptsReason"):
            errors.append(f"{e['id']}: scriptsAllowed=true requires "
                          "scriptsReason (why, and that install never runs it)")
        ch = e.get("computedHash")
        if ch is not None and not re.fullmatch(r"[0-9a-f]{64}", ch):
            errors.append(f"{e['id']}: computedHash is not sha256 hex or null")
        only_ids = (args.only or "").split(",")
        installed = installed_tree(e, Path(args.root)).is_dir()
        # opt-in entries verify too once installed or explicitly
        # --only-selected (tamper proof 2026-12-21: skipped opt-ins
        # passed frozen verify even when corrupted)
        if args.frozen and (not e.get("optIn") or installed or e["id"] in only_ids) and (
                not args.profile or e["id"] in profile_entries(args.profile)
                or e["id"] in only_ids) and (
                not args.only or e["id"] in only_ids) and (
                e["id"] not in (args.exclude or "").split(",")):
            tree = installed_tree(e, Path(args.root))
            if ch is None:
                errors.append(f"{e['id']}: computedHash not recorded yet "
                              "(fetch, review, then: tools/skills_lock.py record)")
            elif not tree.is_dir():
                errors.append(f"{e['id']}: installed tree missing: {tree}")
            else:
                actual, n = tree_hash(tree)
                if actual != ch:
                    errors.append(f"{e['id']}: hash mismatch ({n} files) "
                                  f"lock={ch[:12]}… actual={actual[:12]}…")
                else:
                    notes.append(f"{e['id']}: ok ({n} files)")
    for n in notes:
        print(n)
    if errors:
        for e in errors:
            print(f"FAIL {e}", file=sys.stderr)
        return 1
    mode = "frozen" if args.frozen else "schema"
    print(f"ok: skills-lock.json {mode} verify passed ({len(lock['entries'])} entries)")
    return 0


def script_files(tree: Path):
    """Script/executable files under an installed vendor tree.

    Extension, executable bit, or shebang — any one marks a file as
    code a harness/agent could be talked into running. Symlinks are
    flagged too: a link out of the tree is an execution escape."""
    out = []
    if not tree.is_dir():
        return out
    for p in sorted(tree.rglob("*")):
        if p.name in EXCLUDE:
            continue
        if p.is_symlink():
            out.append(p)
            continue
        if not p.is_file():
            continue
        if p.suffix.lower() in SCRIPT_EXTS:
            out.append(p)
            continue
        try:
            if p.stat().st_mode & (stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH):
                out.append(p)
                continue
            with p.open("rb") as fh:
                if fh.read(2) == b"#!":
                    out.append(p)
        except OSError:
            out.append(p)  # unreadable in a vendor tree: fail closed
    return out


def script_gate_findings(root=ROOT, lock=None, only=None, exclude=None):
    """(violations, notes): scripts in scriptsAllowed=false trees.

    Uninstalled entries are skipped (opt-in not taken / not fetched
    yet is not a violation); installed trees in every mirror are
    scanned, because a script in any mirror is reachable."""
    lock = lock if lock is not None else load_lock(Path(root) / "skills-lock.json")
    violations, notes = [], []
    for e in lock["entries"]:
        if (only and e["id"] != only) or e["id"] == exclude:
            continue
        found, trees = [], 0
        for mirror in MIRRORS:
            tree = Path(root) / mirror / e["installPath"]
            if tree.is_dir():
                trees += 1
                found += [str(p.relative_to(Path(root)))
                          for p in script_files(tree)]
        if not trees:
            notes.append(f"{e['id']}: not installed, skipped")
        elif found and not e.get("scriptsAllowed"):
            violations.append(
                f"{e['id']}: {len(found)} script/executable file(s) in "
                f"fetched tree but scriptsAllowed=false: "
                + ", ".join(found[:8])
                + (" …" if len(found) > 8 else "")
                + " — do not run them; remove/re-fetch rules-only or "
                  "record a reviewed scriptsAllowed exception")
        elif found:
            notes.append(f"{e['id']}: {len(found)} script file(s) under "
                         f"reviewed exception ({e.get('scriptsReason', '')}); "
                         "never run by install")
        else:
            notes.append(f"{e['id']}: ok, no script files ({trees} mirror tree(s))")
    return violations, notes


def cmd_script_gate(args):
    lock = load_lock(args.lock)
    violations, notes = script_gate_findings(Path(args.root), lock, args.only, args.exclude)
    for n in notes:
        print(n)
    for v in violations:
        print(f"FAIL {v}", file=sys.stderr)
    if violations:
        return 1
    print("ok: script gate passed (fetched rules carry no unapproved code)")
    return 0


def cmd_selftest(args):
    import tempfile
    cases = []
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        lock = {"entries": [
            {"id": "rules", "installPath": "x/vendor/rules",
             "scriptsAllowed": False},
            {"id": "decky", "installPath": "y/vendor/decky",
             "scriptsAllowed": True, "scriptsReason": "fixture exception"},
            {"id": "absent", "installPath": "z/vendor/absent",
             "scriptsAllowed": False}]}
        clean = root / ".agents/skills/x/vendor/rules"
        clean.mkdir(parents=True); (clean / "RULES.md").write_text("# rules\n")
        v, _ = script_gate_findings(root, lock)
        cases.append(("clean rules tree passes, absent skipped", not v))
        (clean / "run.py").write_text("print(1)\n")
        v, _ = script_gate_findings(root, lock)
        cases.append(("script in false entry floors", len(v) == 1 and "run.py" in v[0]))
        (clean / "run.py").unlink()
        sneaky = clean / "helper"; sneaky.write_text("#!/bin/sh\necho hi\n")
        v, _ = script_gate_findings(root, lock)
        cases.append(("extensionless shebang floors", len(v) == 1))
        sneaky.unlink()
        exe = clean / "data.bin"; exe.write_bytes(b"x"); exe.chmod(0o755)
        v, _ = script_gate_findings(root, lock)
        cases.append(("executable bit floors", len(v) == 1))
        deck = root / ".claude/skills/y/vendor/decky/scripts"
        deck.mkdir(parents=True); (deck / "build.js").write_text("1\n")
        v, n = script_gate_findings(root, lock, only="decky")
        (clean / "run.py").write_text("print(1)\n")
        x, _ = script_gate_findings(root, lock, exclude="rules")
        cases.append(("excluded entry is left to its own fetcher", not x))
        cases.append(("reviewed exception passes with note",
                      not v and any("exception" in x for x in n)))
    for name, ok in cases:
        print(f"{'ok' if ok else 'FAIL'} {name}")
    print(f"skills_lock selftest {sum(ok for _, ok in cases)}/{len(cases)}")
    return 0 if all(ok for _, ok in cases) else 1


def cmd_record(args):
    lock = load_lock(args.lock)
    changed = 0
    for e in lock["entries"]:
        if args.only and e["id"] != args.only:
            continue
        tree = installed_tree(e, Path(args.root))
        if not tree.is_dir():
            print(f"skip {e['id']}: not installed ({tree})")
            continue
        digest, n = tree_hash(tree)
        if e.get("computedHash") != digest:
            print(f"record {e['id']}: {digest} ({n} files) — review before committing")
            e["computedHash"] = digest
            changed += 1
        else:
            print(f"ok {e['id']}: hash unchanged")
    if changed:
        Path(args.lock).write_text(json.dumps(lock, indent=2) + "\n")
    return 0


def upstream_head(entry):
    """Read-only: (head_sha, last_commit_date_iso) via git ls-remote + GitHub API."""
    out = subprocess.run(["git", "ls-remote", entry["source"], "HEAD"],
                         capture_output=True, text=True, timeout=30)
    head = out.stdout.split()[0] if out.returncode == 0 and out.stdout.split() else None
    date = None
    m = re.search(r"github\.com[/:]([^/]+)/([^/.]+)", entry["source"])
    if m and head:
        url = f"https://api.github.com/repos/{m.group(1)}/{m.group(2)}/commits/{head}"
        req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json",
                                                    "User-Agent": "pick-shown-check"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                date = json.load(r)["commit"]["committer"]["date"]
        except Exception as exc:  # activity signal only; never fatal
            date = f"unknown ({exc.__class__.__name__})"
    return head, date


def cmd_check_updates(args):
    lock = load_lock(args.lock)
    fixture = json.loads(Path(args.fixture).read_text()) if args.fixture else {}
    print("Update check (read-only — nothing is fetched, changed, or auto-updated).")
    print("Pin bumps follow references/pin-bump-review.md (human diff review).")
    for e in lock["entries"]:
        if args.fixture:
            info = fixture.get(e["id"], {})
            head, date = info.get("head"), info.get("date")
        else:
            head, date = upstream_head(e)
        repo = e["source"].removesuffix(".git")
        if not head:
            print(f"{e['id']}: UNVERIFIED (upstream HEAD unreachable) pin={e['pin'][:12]}")
        elif head == e["pin"]:
            print(f"{e['id']}: up to date at pin {e['pin'][:12]} (last commit {date})")
        else:
            print(f"{e['id']}: pin {e['pin'][:12]} -> upstream {head[:12]} "
                  f"(last commit {date}; owner-activity check: is this recent "
                  f"and by the expected owner?)")
            print(f"  diff: {repo}/compare/{e['pin']}...{head}")
    return 0


def cmd_profile_includes(args):
    profiles = json.loads(PROFILES.read_text())["profiles"]
    if args.profile not in profiles:
        print(f"error: unknown profile {args.profile!r} "
              f"(known: {', '.join(sorted(profiles))})", file=sys.stderr)
        return 2
    return 0 if args.entry in profiles[args.profile]["thirdParty"] else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--lock", default=str(LOCK))
    ap.add_argument("--root", default=str(ROOT))
    sub = ap.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("verify"); v.add_argument("--frozen", action="store_true")
    v.add_argument("--profile", help="scope frozen verify to this profile")
    v.add_argument("--only", help="comma-separated entry ids to verify")
    v.add_argument("--exclude", help="comma-separated entry ids to skip")
    v.set_defaults(fn=cmd_verify)
    r = sub.add_parser("record"); r.add_argument("--only")
    r.set_defaults(fn=cmd_record)
    c = sub.add_parser("check-updates"); c.add_argument("--fixture")
    c.set_defaults(fn=cmd_check_updates)
    p = sub.add_parser("profile-includes")
    p.add_argument("profile"); p.add_argument("entry")
    p.set_defaults(fn=cmd_profile_includes)
    g = sub.add_parser("script-gate"); g.add_argument("--only")
    g.add_argument("--exclude", help="one entry id, gated by its own fetcher")
    g.set_defaults(fn=cmd_script_gate)
    st = sub.add_parser("selftest"); st.set_defaults(fn=cmd_selftest)
    args = ap.parse_args()
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
