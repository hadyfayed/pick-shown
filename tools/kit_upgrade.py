#!/usr/bin/env python3
"""Decent kit upgrade for receiving agents (never unzip-over-live).

Why: sessions kept extracting each new zip into a sibling folder
(v4/v5/v6-test), stranding projects/vendor/apps and MCP roots in the
old tree, or updating inside a live session whose skills/MCP had
already registered. Upgrade in place, from a terminal, then restart.

  # HASH must come OUT-OF-BAND (download page / publisher sidecar).
  # Hashing the zip you already have and passing it back proves
  # nothing about origin — check/apply refuse a missing --sha256.
  kit_upgrade.py check  --archive NEW.zip --sha256 <hash-from-download-page> [--target DIR]
  kit_upgrade.py apply  --archive NEW.zip --sha256 <hash-from-download-page>
                        [--dry-run] [--allow-unverified] [--target DIR]
  (--sums FILE only when a SIDECAR sums file lists the archive
  itself; the in-zip SHA256SUMS.txt hashes extracted contents,
  never the containing zip, so --sums on it is refused.)
  kit_upgrade.py rollback [--backup DIR] [--target DIR]

Bootstrap (live kit predates this tool) — the zip is SELF-CONTAINED:
extract the candidate zip to a TEMP folder (never over live); inside it
kit-upgrade.py (root) + SHA256SUMS.txt (hash of every extracted file,
verify: shasum -a 256 -c SHA256SUMS.txt) need no sidecar download.
Run the CANDIDATE's copy against the live folder:
  python3 /tmp/candidate/kit-upgrade.py check --archive NEW.zip --sha256 <hash-from-download-page> --target ~/live-kit-folder
  python3 /tmp/candidate/kit-upgrade.py apply --archive NEW.zip --sha256 <hash-from-download-page> --target ~/live-kit-folder
--target is the live kit folder (alias --root). The containing zip's
own hash cannot live inside it, so the expected hash must come
out-of-band (download page / publisher sidecar).
  kit_upgrade.py --fixtures

check: current VERSION+fingerprint vs candidate, SHA-256 verify
(required — no --sha256 exits 1, never an unverified pass),
diff summary (added/changed/removed kit-managed files). Writes
nothing. apply: verify SHA (required unless --allow-unverified),
validate archive shape, back up every replaced/removed file to
.kit-backup/<utc>-<from>-to-<to>/, replace kit-managed files only
(shipped plugins and components included; your own files beside them
stay),
delete managed files the new kit dropped (all writes/deletes
contained in the kit root; any symlink in a managed path refuses
the whole upgrade before anything moves; a journal
.kit-upgrade-journal.json is written before the first mutation so
an interrupted apply rolls back cleanly), PRESERVE projects/ vendor/
apps/ figcraft/ examples/ .env .kit-session.json .kit-mcp.json and
any file the kit does not manage (local config, notes). Writes
.kit-upgrade.json record. Then: re-run install, RESTART the agent
session (skills/MCP register at session start; session_start --check
will report STALE until then). rollback restores the backup
(managed files only, backup must live under .kit-backup/) and
removes files the upgrade added.
Exit: 0 ok, 1 refused/failed (nothing half-applied on refusal),
2 usage.
"""
import hashlib, json, os, re, shutil, sys, tempfile, zipfile
from datetime import datetime, timezone
from pathlib import Path

VERSION_RE = re.compile(
    r"^[0-9]+\.[0-9]+\.[0-9]+(?:-[0-9A-Za-z]+(?:\.[0-9A-Za-z]+)*)?$")
SHA256_RE = re.compile(r"^[0-9a-fA-F]{64}$")
JOURNAL = ".kit-upgrade-journal.json"
MAX_ENTRIES = 10000
MAX_FILE_BYTES = 128 * 1024 * 1024
MAX_TOTAL_BYTES = 512 * 1024 * 1024
PRESERVE_TOP = {"projects", "vendor", "apps", "figcraft", "examples",
                ".git", ".kit-backup", ".venv", "node_modules"}
PRESERVE_FILES = {".env", ".kit-session.json", ".kit-mcp.json",
                  ".kit-upgrade.json"}
# Kit-managed: replaced/deleted on upgrade. Anything else on disk is
# the user's and is never touched.
MANAGED_TOP = {"skills", "tools", "references", "templates",
               "scaffolds", "evals", "catalog", "tokens",
               ".agents", ".claude", ".grok", ".cursor", ".codex",
               ".gemini"}
MANAGED_FILES = {"AGENTS.md", "CLAUDE.md", "GEMINI.md", "README.md",
                 "CHANGELOG.md", "EVIDENCE.md", "FINDINGS.md",
                 "LICENSES.md", "CONTRIBUTING.md", "VERSION",
                 "llms.txt", "bundles.json", "harness.json",
                 "profiles.json", "skills-lock.json", "stage-map.json",
                 "install.sh", "get.sh", ".mcp.json", ".gitignore",
                 ".ignore", ".cursorignore", "COMMITS.txt",
                 "RELEASE.txt", "SHA256SUMS.txt", "kit-upgrade.py"}

# Shipped, but people keep their own files beside them (own plugins,
# an SDK clone): replaced from the release with a backup, never
# deleted and never walked.
REPLACED_TOP = {"figcraft-plugins", "plugins-vcpc", "components",
                "gallery", "brand", "diagrams", "benchmarks",
                "docs", ".claude-plugin"}
REPLACED_FILES = {"plugins.json", "opencode.json", "giant.toml",
                  "LICENSE", "NOTICE", "SECURITY.md", "README.ar.md"}
# Shipped but left alone on purpose: repo CI, kit tests,
# maintainer queue and the .env template do not run in an
# installed kit, and a repo built on the kit may own these names.
NOT_UPGRADED = {".github", "tests", "IMPROVEMENT-BACKLOG.md",
                ".env.example"}


def safe_rel(rel):
    """A plain relative path: no absolute/drive/backslash/control
    chars, no empty/./.. components. Anything else is refused
    before it can reach a write or delete."""
    if not rel or not isinstance(rel, str):
        return False
    if rel.startswith("/") or "\\" in rel or ":" in rel.split("/")[0]:
        return False
    if any(ord(c) < 32 or ord(c) == 127 for c in rel):
        return False
    return all(part not in ("", ".", "..")
               for part in rel.split("/"))


def managed(rel):
    if not safe_rel(rel):
        return False
    parts = Path(rel).parts
    if parts[0] in PRESERVE_TOP or rel in PRESERVE_FILES:
        return False
    if "vendor" in parts:  # fetched trees inside skills stay
        return False
    if "__pycache__" in parts or ".kit-cache" in parts:
        return False
    return parts[0] in MANAGED_TOP or rel in MANAGED_FILES \
        or replaced_only(rel)


def replaced_only(rel):
    return Path(rel).parts[0] in REPLACED_TOP or rel in REPLACED_FILES


def contained(root, rel):
    """root/rel, refusing any symlinked component (dir or file)
    and any escape from root. Every write/delete/copy destination
    goes through here first — a symlinked tools/ or AGENTS.md in
    the live tree must never redirect an upgrade outside the kit."""
    root = Path(root).resolve()
    if not safe_rel(rel):
        raise ValueError(f"unsafe path refused: {rel!r}")
    cur = root
    for part in rel.split("/"):
        cur = cur / part
        if cur.is_symlink():
            raise ValueError(
                f"symlink refused in upgrade path: "
                f"{cur.relative_to(root)} -> {cur.readlink()}; "
                "remove the link (or restore the real file), "
                "then retry — upgrade never writes/deletes "
                "through symlinks")
    if root not in cur.parents:
        raise ValueError(f"path escapes kit root refused: {rel!r}")
    return cur


def preflight(root, rels):
    for rel in rels:
        contained(root, rel)


def atomic_write(dst, data, mode=0o644):
    fd, tmp = tempfile.mkstemp(dir=str(dst.parent),
                               prefix=".kit-upgrade-")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        os.chmod(tmp, mode)
        os.replace(tmp, dst)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fingerprint(root):
    here = Path(__file__).parent
    for cand in (here, here / "tools", Path(root) / "tools"):
        if (cand / "session_start.py").exists():
            sys.path.insert(0, str(cand))
    try:
        import session_start
        return session_start.fingerprint(root)[1]
    except Exception:
        return "unknown"


def read_archive(path):
    """Return {relpath: bytes} with the single top folder stripped.
    Refuses absolute/.. /backslash/link/non-regular/duplicate
    entries and oversized archives (zip-slip + zip-bomb), and a
    VERSION that is not a plain version string (it becomes part of
    the backup directory name — "../../x" must never reach it)."""
    out = {}
    total = 0
    with zipfile.ZipFile(path) as z:
        infos = z.infolist()
        if len(infos) > MAX_ENTRIES:
            raise ValueError(
                f"archive refused: {len(infos)} entries "
                f"(limit {MAX_ENTRIES})")
        names = [i.filename for i in infos
                 if not i.filename.endswith("/")]
        tops = {n.split("/")[0] for n in names}
        strip = (list(tops)[0] + "/") if len(tops) == 1 else ""
        for info in infos:
            name = info.filename
            mode_type = (info.external_attr >> 16) & 0o170000
            if info.flag_bits & 0x1:
                raise ValueError(f"encrypted archive entry refused: {name}")
            if mode_type not in (0, 0o100000, 0o040000):
                raise ValueError(
                    f"non-regular entry in archive refused "
                    f"(symlink/device/fifo): {name}")
            if name.endswith("/"):
                if not safe_rel(name.rstrip("/")):
                    raise ValueError(f"unsafe archive entry: {name}")
                continue
            rel = name[len(strip):] if strip and \
                name.startswith(strip) else name
            if not safe_rel(rel):
                raise ValueError(f"unsafe archive entry: {name}")
            if rel in out:
                raise ValueError(f"duplicate archive entry refused: {rel}")
            if info.file_size > MAX_FILE_BYTES:
                raise ValueError(
                    f"archive entry too large refused: {rel} "
                    f"({info.file_size} bytes)")
            total += info.file_size
            if total > MAX_TOTAL_BYTES:
                raise ValueError(
                    "archive refused: uncompressed size over "
                    f"{MAX_TOTAL_BYTES} bytes (zip-bomb guard)")
            out[rel] = z.read(info)
            if len(out[rel]) != info.file_size:
                raise ValueError(f"archive entry size mismatch: {rel}")
    if "VERSION" not in out or "AGENTS.md" not in out:
        raise ValueError("not a kit archive: VERSION/AGENTS.md missing")
    version_of(out)  # raises on a non-version VERSION
    return out


def current_managed(root):
    """Managed files on disk. A symlink anywhere in the managed
    tree (file or directory) refuses the whole upgrade: following
    it could write/delete outside the kit. Preserved trees
    (projects/vendor/...) are never descended into."""
    root = Path(root).resolve()
    out = {}
    for dirpath, dirnames, filenames in os.walk(root):
        rel_dir = Path(dirpath).relative_to(root)
        keep = []
        for d in dirnames:
            rel = str(rel_dir / d) if str(rel_dir) != "." else d
            if rel.split("/")[0] in PRESERVE_TOP | REPLACED_TOP or \
                    "vendor" in Path(rel).parts or \
                    "__pycache__" in Path(rel).parts:
                continue
            if (Path(dirpath) / d).is_symlink():
                raise ValueError(
                    f"symlink in managed tree refused: {rel} -> "
                    f"{(Path(dirpath) / d).readlink()}; remove the "
                    "link, then retry")
            keep.append(d)
        dirnames[:] = keep
        for fn in filenames:
            rel = str(rel_dir / fn) if str(rel_dir) != "." else fn
            if not managed(rel) or replaced_only(rel):
                continue
            p = Path(dirpath) / fn
            if p.is_symlink():
                raise ValueError(
                    f"symlink in managed tree refused: {rel} -> "
                    f"{p.readlink()}; remove the link, then retry")
            out[rel] = p
    return dict(sorted(out.items()))


def diff(root, new):
    cur = current_managed(root)
    removed = sorted(r for r in cur if r not in new)
    cur.update({r: contained(root, r) for r in new if managed(r)
                and replaced_only(r) and (Path(root) / r).is_file()})
    added = sorted(r for r in new if managed(r) and r not in cur)
    changed = sorted(r for r in new if r in cur
                     and hashlib.sha256(new[r]).hexdigest()
                     != sha256_file(cur[r]))
    return added, changed, removed


def version_of(files_or_root):
    if isinstance(files_or_root, dict):
        raw = files_or_root.get("VERSION", b"?")
        try:
            v = raw.decode("utf-8").strip()
        except (UnicodeDecodeError, AttributeError):
            raise ValueError("VERSION is not UTF-8 text — refused")
    else:
        p = Path(files_or_root) / "VERSION"
        if p.is_symlink():
            raise ValueError("VERSION is a symlink — refused")
        v = p.read_text().strip() if p.is_file() else "unknown"
    if v != "unknown" and not VERSION_RE.match(v):
        raise ValueError(
            f"VERSION {v!r} is not a plain version "
            "(want e.g. 0.2.0 or 0.2.0-prep) — refused; it is "
            "used in backup paths and must never carry path "
            "separators or traversal")
    return v


def _require_kit_root(root):
    if not root.is_dir() or not (root / "VERSION").is_file() \
            or not (root / "AGENTS.md").is_file():
        raise ValueError(
            f"target {root} is not an existing kit folder "
            "(VERSION/AGENTS.md missing) — refusing; a typo'd "
            "--target must never create a fresh tree")


def _sha_gate(archive, sha, allow_unverified=False):
    """(actual, error_rc_or_None). Missing/malformed/mismatched
    SHA refuses — check included: an unverified archive must not
    exit 0. The expected hash must come out-of-band (download
    page / publisher sidecar); hashing the zip you already have
    and passing it back proves nothing about its origin."""
    actual = sha256_file(archive)
    if not sha:
        if allow_unverified:
            print(f"warning: UNVERIFIED archive sha256 {actual} "
                  "(--allow-unverified: origin not proven)")
            return actual, None
        print(f"REFUSED --sha256 required (archive sha256 is "
              f"{actual}). Pass the hash from the download page / "
              "publisher sidecar — out-of-band, not computed from "
              "this same zip: kit_upgrade.py apply --archive <zip> "
              "--sha256 <hash-from-download-page> --target <live>")
        return actual, 1
    if not SHA256_RE.match(str(sha).strip()):
        print("REFUSED --sha256 must be 64 hex characters")
        return actual, 1
    if actual != str(sha).strip().lower():
        print(f"REFUSED sha256 mismatch: archive {actual} "
              f"!= expected {sha}")
        return actual, 1
    return actual, None


def check(root, archive, sha):
    root = Path(root).resolve()
    try:
        _require_kit_root(root)
        actual, err = _sha_gate(archive, sha)
        if err is not None:
            return err
        new = read_archive(archive)
        added, changed, removed = diff(root, new)
        print(f"current {version_of(root)} "
              f"fingerprint {fingerprint(root)[:12]}")
        print(f"candidate {version_of(new)} sha256 {actual[:12]} verified")
        print(f"diff managed: +{len(added)} added, ~{len(changed)} "
              f"changed, -{len(removed)} removed; projects/vendor/"
              f"apps/figcraft/.env preserved")
        for label, items in (("added", added), ("changed", changed),
                             ("removed", removed)):
            for r in items[:15]:
                print(f"  {label} {r}")
            if len(items) > 15:
                print(f"  {label} … +{len(items) - 15} more")
        print("next: kit_upgrade.py apply --archive <zip> --sha256 "
              "<hash-from-download-page> (terminal, not inside a "
              "live agent session)")
        return 0
    except (ValueError, OSError, zipfile.BadZipFile) as e:
        print(f"REFUSED {e}")
        return 1


def apply(root, archive, sha, dry, allow_unverified):
    root = Path(root).resolve()
    try:
        _require_kit_root(root)
        actual, err = _sha_gate(archive, sha, allow_unverified)
        if err is not None:
            return err
        if (root / JOURNAL).exists() or (root / JOURNAL).is_symlink():
            print(f"REFUSED {JOURNAL} exists: a previous upgrade "
                  "did not finish. Run kit_upgrade.py rollback "
                  "first, then retry apply.")
            return 1
        new = read_archive(archive)
        added, changed, removed = diff(root, new)
        frm, to = version_of(root), version_of(new)
        managed_new = sorted(r for r in new if managed(r))
        # Preflight EVERY destination before writing anything:
        # writes, deletes, backup copies, journal and record.
        preflight(root, managed_new + removed +
                  [".kit-backup", JOURNAL, ".kit-upgrade.json"])
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        backup_rel = f".kit-backup/{stamp}-{frm}-to-{to}"
        n = 2
        while (root / backup_rel).exists():
            backup_rel = f".kit-backup/{stamp}-{frm}-to-{to}-{n}"
            n += 1
        preflight(root, [f"{backup_rel}/{r}"
                         for r in changed + removed])
        print(f"upgrade {frm} -> {to}: +{len(added)} "
              f"~{len(changed)} -{len(removed)} managed; preserved "
              "projects/vendor/apps/figcraft/examples/.env/local files")
        if dry:
            print(f"dry-run: would back up to {backup_rel}; "
                  "nothing written")
            return 0
        backup = root / backup_rel
        record = {"from": frm, "to": to, "archive_sha256": actual,
                  "backup": backup_rel, "added": added,
                  "changed": changed, "removed": removed,
                  "at": datetime.now(timezone.utc).isoformat()}
        # Journal BEFORE the first mutation: an interrupted apply
        # (crash/kill/power) is recoverable via rollback, and a
        # second apply refuses until it is resolved.
        atomic_write(root / JOURNAL, json.dumps(
            {**record, "state": "applying"}, indent=1).encode())
        try:
            backup.mkdir(parents=True)
            for rel in changed + removed:
                dst = contained(root, f"{backup_rel}/{rel}")
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(contained(root, rel), dst)
            for rel in managed_new:
                dst = contained(root, rel)
                dst.parent.mkdir(parents=True, exist_ok=True)
                mode = 0o755 if rel.endswith(".sh") or \
                    (rel.startswith("tools/") and
                     rel.endswith(".py")) else 0o644
                atomic_write(dst, new[rel], mode)
            for rel in removed:
                dst = contained(root, rel)
                if dst.is_file():
                    dst.unlink()
            atomic_write(root / ".kit-upgrade.json",
                         json.dumps(record, indent=1).encode())
        except BaseException as e:
            print(f"FAILED mid-apply ({e}); journal kept at "
                  f"{JOURNAL} — run kit_upgrade.py rollback to "
                  "restore the pre-upgrade tree, then retry.")
            return 1
        (root / JOURNAL).unlink()
        print(f"done. backup {backup_rel} "
              "(rollback: kit_upgrade.py rollback)")
        print("next: ./install.sh --profile=<your profile>  # refresh "
              "fetches/mirrors/stamps")
        print("then RESTART the agent session in this folder — "
              "skills/MCP register at session start; "
              "session_start.py --check reports STALE until you "
              "do. Projects/findings/templates in projects/ were "
              "not touched; new templates apply to new projects "
              "(project_init), existing artefacts migrate only "
              "via gate.py findings.")
        return 0
    except (ValueError, OSError, zipfile.BadZipFile) as e:
        print(f"REFUSED {e}")
        return 1


def rollback(root, backup_arg):
    """Restore a backup + remove added files. Managed files only:
    a tampered backup/record naming .env, projects/, or a ../
    escape refuses the whole rollback before anything moves.
    The backup must live under <root>/.kit-backup/."""
    root = Path(root).resolve()
    try:
        _require_kit_root(root)
        journal = root / JOURNAL
        rec = None
        if journal.is_file() and not journal.is_symlink():
            rec = json.loads(journal.read_text())
        elif (root / ".kit-upgrade.json").is_file():
            rec = json.loads(
                (root / ".kit-upgrade.json").read_text())
        if backup_arg:
            backup = Path(backup_arg)
            if not backup.is_absolute():
                backup = root / backup
            backup = backup.resolve()
            added = (rec or {}).get("added", [])
        elif rec:
            backup = (root / str(rec["backup"])).resolve()
            added = rec.get("added", [])
        else:
            print("REFUSED no .kit-upgrade.json/journal and no "
                  "--backup given")
            return 1
        if (root / ".kit-backup").is_symlink():
            print("REFUSED .kit-backup is a symlink — rollback "
                  "never follows it outside the kit")
            return 1
        backup_base = (root / ".kit-backup").resolve()
        if backup_base not in backup.parents:
            print(f"REFUSED backup {backup} is outside "
                  f"{backup_base} — rollback only restores "
                  "kit-made backups")
            return 1
        if not backup.is_dir() or backup.is_symlink():
            print(f"REFUSED backup not found: {backup}")
            return 1
        if not isinstance(added, list) or \
                any(not managed(r) for r in added):
            print(f"REFUSED record 'added' names non-managed or "
                  f"unsafe paths: {added!r} — refusing rollback")
            return 1
        restore = []
        for dirpath, dirnames, filenames in os.walk(backup):
            for d in dirnames:
                if (Path(dirpath) / d).is_symlink():
                    raise ValueError(
                        "symlink in backup refused: "
                        f"{Path(dirpath, d).relative_to(backup)}")
            for fn in filenames:
                p = Path(dirpath) / fn
                rel = str(p.relative_to(backup))
                if p.is_symlink():
                    raise ValueError(
                        f"symlink in backup refused: {rel}")
                if not managed(rel):
                    print(f"REFUSED backup contains non-managed "
                          f"file {rel} — rollback is managed-only; "
                          "refusing before touching anything")
                    return 1
                restore.append(rel)
        preflight(root, restore + list(added) + [JOURNAL])
        if journal.exists() and not journal.is_file():
            print(f"REFUSED {JOURNAL} is not a regular file")
            return 1
        # Journal the rollback itself (unless the apply journal is
        # already the record being rolled back).
        if not journal.exists():
            atomic_write(journal, json.dumps(
                {"state": "rolling-back",
                 "backup": str(backup.relative_to(root)),
                 "added": list(added)}, indent=1).encode())
        restored = removed_added = 0
        for rel in sorted(restore):
            dst = contained(root, rel)
            dst.parent.mkdir(parents=True, exist_ok=True)
            mode = 0o644 | ((backup / rel).stat().st_mode & 0o111)
            atomic_write(dst, (backup / rel).read_bytes(), mode)
            restored += 1
        for rel in added:
            dst = contained(root, rel)
            if dst.is_file():
                dst.unlink()
                removed_added += 1
        if journal.exists() and not journal.is_symlink():
            journal.unlink()
        print(f"rolled back: {restored} files restored, "
              f"{removed_added} added files removed; preserved "
              "trees untouched. Restart the agent session.")
        return 0
    except (ValueError, OSError, KeyError, TypeError,
            json.JSONDecodeError) as e:
        print(f"REFUSED {e}")
        return 1


def _fixtures_security(ok):
    # Security refusals: traversal VERSION, duplicate/link/fifo
    # entries, symlinked managed paths, tampered rollback, journal.
    with tempfile.TemporaryDirectory() as td3:
        td3 = Path(td3)
        live = td3 / "live"
        (live / "tools").mkdir(parents=True)
        (live / "projects/p").mkdir(parents=True)
        (live / "VERSION").write_text("0.1.0\n")
        (live / "AGENTS.md").write_text("old\n")
        (live / "projects/p/keep.md").write_text("mine\n")
        outside = td3 / "outside.txt"
        outside.write_text("outside\n")

        def make_zip(name, files, raw=None):
            zp = td3 / name
            with zipfile.ZipFile(zp, "w") as z:
                for rel, data in files.items():
                    z.writestr(f"kit-0.2.0/{rel}", data)
                for info, data in (raw or []):
                    z.writestr(info, data)
            return zp, sha256_file(zp)

        base = {"VERSION": "0.2.0\n", "AGENTS.md": "new\n"}
        zp, zsha = make_zip("badver.zip",
                            {**base, "VERSION": "../../evil\n"})
        ok.append(("traversal VERSION refused, nothing written",
                   apply(live, zp, zsha, False, False) == 1
                   and (live / "AGENTS.md").read_text() == "old\n"
                   and not (td3 / "evil").exists()
                   and not (live / ".kit-backup").exists()))
        zp, zsha = make_zip("dup.zip", base, raw=[
            ("kit-0.2.0/AGENTS.md", "second\n")])
        ok.append(("duplicate entry refused",
                   apply(live, zp, zsha, False, False) == 1))
        link = zipfile.ZipInfo("kit-0.2.0/tools/link.py")
        link.external_attr = 0o120777 << 16
        zp, zsha = make_zip("link.zip", base,
                            raw=[(link, "/etc/passwd")])
        ok.append(("symlink entry refused",
                   apply(live, zp, zsha, False, False) == 1))
        fifo = zipfile.ZipInfo("kit-0.2.0/tools/fifo")
        fifo.external_attr = 0o010644 << 16
        zp, zsha = make_zip("fifo.zip", base, raw=[(fifo, "")])
        ok.append(("fifo entry refused",
                   apply(live, zp, zsha, False, False) == 1))
        zp, zsha = make_zip("slip.zip", base, raw=[
            ("kit-0.2.0/tools/../../outside.txt", "pwned\n")])
        ok.append(("zip-slip entry refused, outside intact",
                   apply(live, zp, zsha, False, False) == 1
                   and outside.read_text() == "outside\n"))
        # Symlinked managed file in live tree.
        (live / "AGENTS.md").unlink()
        (live / "AGENTS.md").symlink_to(outside)
        zp, zsha = make_zip("good.zip",
                            {**base, "tools/new_tool.py": "x\n"})
        ok.append(("symlinked managed file refused, target intact",
                   apply(live, zp, zsha, False, False) == 1
                   and outside.read_text() == "outside\n"))
        (live / "AGENTS.md").unlink()
        (live / "AGENTS.md").write_text("old\n")
        # Symlinked managed directory.
        (live / "tools/sub").symlink_to(td3, target_is_directory=True)
        zp2, zsha2 = make_zip("good2.zip",
                              {**base, "tools/sub/evil.py": "x\n"})
        ok.append(("symlinked managed dir refused, outside intact",
                   apply(live, zp2, zsha2, False, False) == 1
                   and not (td3 / "evil.py").exists()))
        (live / "tools/sub").unlink()
        # Clean apply, then tamper record + backup.
        ok.append(("clean apply after refusals",
                   apply(live, zp, zsha, False, False) == 0
                   and (live / "tools/new_tool.py").exists()
                   and not (live / JOURNAL).exists()))
        rec = json.loads((live / ".kit-upgrade.json").read_text())
        good_rec = dict(rec)
        rec["added"] = ["tools/../../outside.txt",
                        "projects/p/keep.md"]
        (live / ".kit-upgrade.json").write_text(json.dumps(rec))
        ok.append(("tampered added list rollback refused",
                   rollback(live, None) == 1
                   and outside.read_text() == "outside\n"
                   and (live / "projects/p/keep.md").exists()))
        (live / ".kit-upgrade.json").write_text(json.dumps(good_rec))
        backup = live / good_rec["backup"]
        (backup / ".env").write_text("pwned\n")
        (live / ".env").write_text("SECRET=1\n")
        ok.append(("non-managed file in backup rollback refused",
                   rollback(live, None) == 1
                   and (live / ".env").read_text() == "SECRET=1\n"))
        (backup / ".env").unlink()
        ok.append(("rollback outside .kit-backup refused",
                   rollback(live, str(td3)) == 1))
        # Interrupted apply: journal present, tree half-updated.
        (live / JOURNAL).write_text(json.dumps(
            {**good_rec, "state": "applying"}))
        ok.append(("apply refuses while journal present",
                   apply(live, zp, zsha, False, False) == 1))
        ok.append(("rollback via journal restores + clears journal",
                   rollback(live, None) == 0
                   and (live / "AGENTS.md").read_text() == "old\n"
                   and not (live / "tools/new_tool.py").exists()
                   and not (live / JOURNAL).exists()
                   and (live / "projects/p/keep.md").exists()))


def fixtures():
    import re, subprocess
    ok = []
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        root = td / "kit"
        (root / "tools").mkdir(parents=True)
        (root / "projects/safa").mkdir(parents=True)
        (root / "skills/x/vendor/dep").mkdir(parents=True)
        (root / "VERSION").write_text("0.1.0\n")
        (root / "AGENTS.md").write_text("old\n")
        (root / "tools/old_tool.py").write_text("old\n")
        (root / "tools/gone.py").write_text("gone\n")
        (root / "projects/safa/FINDINGS.md").write_text("mine\n")
        (root / "skills/x/vendor/dep/RULES.md").write_text("fetched\n")
        (root / ".env").write_text("SECRET=1\n")
        (root / "NOTES.local.md").write_text("local\n")
        plug = root / "figcraft-plugins"
        (plug / "d2c").mkdir(parents=True)
        (plug / "d2c/d2c.wasm").write_text("unsafe\n")
        (plug / "my-own").mkdir()
        (plug / "my-own/own.wasm").write_text("mine\n")
        (plug / "upstream").symlink_to(td)  # local SDK clone or link
        (root / "plugins.json").write_text("old\n")
        new_files = {"figcraft-plugins/d2c/d2c.wasm": "fixed\n",
                     "plugins.json": "new\n", "VERSION": "0.2.0\n", "AGENTS.md": "new\n",
                     "tools/old_tool.py": "newer\n",
                     "tools/kit_upgrade.py": "self\n"}
        zpath = td / "new.zip"
        with zipfile.ZipFile(zpath, "w") as z:
            for rel, data in new_files.items():
                z.writestr(f"pick-shown-0.2.0/{rel}", data)
        sha = sha256_file(zpath)
        ok.append(("check ok", check(root, zpath, sha) == 0))
        ok.append(("check no-sha refused rc1",
                   check(root, zpath, None) == 1))
        ok.append(("check malformed sha refused rc1",
                   check(root, zpath, "xyz") == 1))
        sums = td / "SHA256SUMS.txt"
        sums.write_text(f"{sha}  {zpath.name}\n")
        ok.append(("sums lookup", sha_from_sums(sums, zpath) == sha))
        ok.append(("sha mismatch refused",
                   apply(root, zpath, "0" * 64, False, False) == 1
                   and (root / "AGENTS.md").read_text() == "old\n"))
        ok.append(("no sha refused",
                   apply(root, zpath, None, False, False) == 1))
        ok.append(("dry-run writes nothing",
                   apply(root, zpath, sha, True, False) == 0
                   and (root / "VERSION").read_text() == "0.1.0\n"
                   and not (root / ".kit-backup").exists()))
        ok.append(("apply ok", apply(root, zpath, sha, False, False) == 0))
        ok.append(("managed replaced",
                   (root / "AGENTS.md").read_text() == "new\n"
                   and (root / "tools/old_tool.py").read_text() == "newer\n"))
        ok.append(("dropped managed removed",
                   not (root / "tools/gone.py").exists()))
        ok.append(("shipped plugins replaced (a security fix must land)",
                   (plug / "d2c/d2c.wasm").read_text() == "fixed\n"
                   and (root / "plugins.json").read_text() == "new\n"))
        ok.append(("own files beside shipped plugins kept",
                   (plug / "my-own/own.wasm").read_text() == "mine\n"
                   and (plug / "upstream").is_symlink()))
        ok.append(("project preserved",
                   (root / "projects/safa/FINDINGS.md").read_text() == "mine\n"))
        ok.append(("vendor+env+local preserved",
                   (root / "skills/x/vendor/dep/RULES.md").exists()
                   and (root / ".env").exists()
                   and (root / "NOTES.local.md").exists()))
        ok.append(("backup+record written",
                   (root / ".kit-upgrade.json").is_file()
                   and list((root / ".kit-backup").rglob("AGENTS.md"))))
        ok.append(("rollback ok", rollback(root, None) == 0))
        ok.append(("rollback restores",
                   (root / "AGENTS.md").read_text() == "old\n"
                   and (plug / "d2c/d2c.wasm").read_text() == "unsafe\n"
                   and (plug / "my-own/own.wasm").exists()
                   and (root / "tools/gone.py").exists()
                   and not (root / "tools/kit_upgrade.py").exists()
                   and (root / "projects/safa/FINDINGS.md").exists()))
    # Exact AGENTS.md contract command vs self-contained zip, and
    # the --sums-on-in-zip-sums failing case (host review v10).
    with tempfile.TemporaryDirectory() as td2:
        td2 = Path(td2)
        live = td2 / "live"; (live / "projects/p").mkdir(parents=True)
        (live / "VERSION").write_text("0.1.0\n")
        (live / "AGENTS.md").write_text("old\n")
        (live / "projects/p/keep.md").write_text("mine\n")
        cand_files = {"VERSION": "0.2.0\n", "AGENTS.md": "new\n",
                      "kit-upgrade.py": Path(__file__).read_text(),
                      "RELEASE.txt": "self-contained\n"}
        cand_files["SHA256SUMS.txt"] = "".join(
            f"{hashlib.sha256(v.encode()).hexdigest()}  {k}\n"
            for k, v in sorted(cand_files.items()))
        z2 = td2 / "pick-shown.zip"
        with zipfile.ZipFile(z2, "w") as z:
            for rel, data in cand_files.items():
                z.writestr(f"pick-shown-0.2.0/{rel}", data)
        cand = td2 / "candidate"
        with zipfile.ZipFile(z2) as z:
            z.extractall(cand)
        cand = cand / "pick-shown-0.2.0"
        sums_ok = all(
            hashlib.sha256((cand / rel).read_bytes()).hexdigest() == h
            for h, rel in (l.split() for l in
                           (cand / "SHA256SUMS.txt").read_text().splitlines()))
        ok.append(("self-contained content sums verify", sums_ok))
        agents = None
        for base in (Path(__file__).resolve().parent.parent,
                     Path(__file__).resolve().parent):
            if (base / "AGENTS.md").is_file() and \
                    "kit-upgrade.py apply" in (base / "AGENTS.md").read_text():
                agents = (base / "AGENTS.md").read_text(); break
        m = re.search(r"`(python3 kit-upgrade\.py apply.*?)`",
                      agents or "", re.S)
        cmd = " ".join(m.group(1).split()) if m else ""
        # Out-of-band hash: here the "download page" is this
        # fixture's own recorded digest of the candidate zip.
        cmd = cmd.replace("ZIP", str(z2)) \
            .replace("<hash>", sha256_file(z2)) \
            .replace("<live>", str(live))
        r = subprocess.run(cmd, shell=True, cwd=cand,
                           capture_output=True, text=True)
        ok.append(("exact AGENTS.md upgrade line applies",
                   r.returncode == 0
                   and (live / "AGENTS.md").read_text() == "new\n"
                   and (live / "projects/p/keep.md").exists()))
        r2 = subprocess.run(
            [sys.executable, "kit-upgrade.py", "apply", "--archive",
             str(z2), "--sums", "SHA256SUMS.txt", "--target", str(live)],
            cwd=cand, capture_output=True, text=True)
        ok.append(("--sums in-zip refused with --sha256 guidance",
                   r2.returncode == 1 and "--sha256" in r2.stdout
                   and "extracted contents" in r2.stdout))
    # Hash-contract drift (host review 2026-12-21): every doc that
    # quotes the upgrade command must say out-of-band; none may
    # tell the agent to hash the zip it already has.
    kit_root = Path(__file__).resolve().parent.parent
    drift_docs = ["AGENTS.md", "README.md", "references/tools.md",
                  "tools/make_release.py", "tools/kit_upgrade.py"]
    drift_ok = True
    for rel in drift_docs:
        p = kit_root / rel
        if not p.is_file():
            continue
        text = p.read_text(errors="replace")
        if "HASH=$" + "(shasum" in text or \
                "hash-from-" + "check" in text:
            drift_ok = False
        if rel != "tools/kit_upgrade.py" and \
                "out-of-band" not in text.lower():
            drift_ok = False
    ok.append(("upgrade hash contract unified out-of-band", drift_ok))
    # Nothing shipped may be skipped silently: figcraft-plugins/ was,
    # so v0.18.0 -> v0.19.0 upgrades kept the unsafe plugin (KIT-133).
    r3 = subprocess.run(["git", "-C", str(kit_root), "ls-files"],
                        capture_output=True, text=True)
    unknown = {f.split("/")[0] for f in r3.stdout.splitlines()
               if not managed(f) and f.split("/")[0] not in PRESERVE_TOP
               and f.split("/")[0] not in NOT_UPGRADED
               and "vendor" not in Path(f).parts}
    # An upgraded page may not link to a file the upgrade left out.
    dead = sorted({f"{f} -> {m}" for f in r3.stdout.splitlines()
                   if f.endswith(".md") and "/" not in f and managed(f)
                   for m in re.findall(r"\]\(([^)#:\s]+)", (kit_root / f).read_text())
                   if m.split("/")[0] in NOT_UPGRADED})
    ok.append((f"upgraded pages link only to upgraded files {dead[:3]}",
               not dead))
    ok.append((f"every shipped path is upgraded or listed {sorted(unknown)}",
               not unknown))
    _fixtures_security(ok)
    for name, passed in ok:
        print(f"{'ok  ' if passed else 'FAIL'} {name}")
    print(f"kit_upgrade fixtures: {sum(1 for _, p in ok if p)}/{len(ok)} passed")
    return 0 if all(p for _, p in ok) else 1


def sha_from_sums(sums_path, archive):
    """Hash for archive basename from a SHA256SUMS sidecar."""
    for line in Path(sums_path).read_text().splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[-1].lstrip("*") == Path(archive).name:
            return parts[0]
    raise ValueError(
        f"{Path(archive).name} not listed in {sums_path} — the "
        "in-zip SHA256SUMS.txt hashes extracted contents, not the "
        "zip; pass the out-of-band hash instead: kit-upgrade.py "
        f"apply --archive {archive} "
        "--sha256 <hash-from-download-page> --target <live>")


def main(argv):
    if "--fixtures" in argv:
        return fixtures()
    if "--help" in argv or "-h" in argv or not argv:
        print(__doc__)
        return 0
    cmd, args = argv[0], argv[1:]
    if cmd not in ("check", "apply", "rollback"):
        print(__doc__)
        return 2
    value_opts = {"--archive", "--sha256", "--sums", "--target",
                  "--root", "--backup"}
    flag_opts = {"--dry-run", "--allow-unverified"}
    opts, i = {}, 0
    while i < len(args):
        a = args[i]
        if a in value_opts:
            if i + 1 >= len(args) or args[i + 1].startswith("--"):
                print(f"REFUSED {a} needs a value")
                return 2
            opts[a] = args[i + 1]
            i += 2
        elif a in flag_opts:
            opts[a] = True
            i += 1
        else:
            print(f"REFUSED unknown argument: {a}")
            return 2
    if cmd in ("check", "apply") and "--archive" not in opts:
        print("REFUSED --archive required")
        return 2
    here = Path(__file__).resolve().parent
    # tools/kit_upgrade.py -> kit root is parent; standalone
    # kit-upgrade.py at kit root -> kit root is here itself.
    default_root = here if (here / "VERSION").exists() else here.parent
    root = Path(opts.get("--target") or opts.get("--root")
                or default_root)
    try:
        sha = opts.get("--sha256")
        if not sha and opts.get("--sums"):
            sha = sha_from_sums(opts["--sums"], opts["--archive"])
        if cmd == "check":
            return check(root, Path(opts["--archive"]), sha)
        if cmd == "apply":
            return apply(root, Path(opts["--archive"]), sha,
                         bool(opts.get("--dry-run")),
                         bool(opts.get("--allow-unverified")))
        return rollback(root, opts.get("--backup"))
    except (ValueError, OSError, zipfile.BadZipFile) as e:
        print(f"REFUSED {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
