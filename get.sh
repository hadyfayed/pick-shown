#!/bin/sh
# get.sh — one-line front door for Pick Shown.
#
# STATUS: NOT LIVE until the v0.15.0 tag + GitHub release assets exist.
# The download URL below is the real pinned release URL
# (hadyfayed/pick-shown), but DEFAULT_ARCHIVE_SHA256 is intentionally
# empty in the repo copy: the release archive contains this file, so
# a hash embedded here cannot match an archive built from this same
# tree (self-reference). tools/publish.sh builds the archive first,
# then fills the SHA pin into the tagged copy of get.sh (and
# tools/make_release.py fills the release-asset copy), so the tagged
# one-liner verifies the exact uploaded archive. Until that release
# step runs, remote mode fails closed; clone or a local archive work.
#
# After the v0.15.0 release exists, the front-door command is:
#
#   curl -fsSL https://raw.githubusercontent.com/hadyfayed/pick-shown/v0.15.0/get.sh | sh -s -- --profile=core
#
# Safer inspect-first alternative (recommended):
#
#   curl -fsSLO https://raw.githubusercontent.com/hadyfayed/pick-shown/v0.15.0/get.sh
#   less get.sh            # read it before running anything
#   sh get.sh --dry-run    # prints the full plan, writes nothing
#   sh get.sh --profile=core
#
# Local archive (works today, before any release):
#
#   sh get.sh --archive ./pick-shown-0.11.0.zip \
#             --sha256 <hash from pick-shown-0.11.0-SHA256SUMS.txt> \
#             --dir ./pick-shown --dry-run
#
# Safety design:
#   - No sudo, nothing system-wide, never deletes or overwrites:
#     --dir must not exist yet, or be an empty directory.
#   - Remote archives REQUIRE a pinned SHA-256 (embedded at release,
#     or --sha256/KIT_SHA256); mismatch = refuse, extract nothing.
#   - Local archives also require --sha256, unless you explicitly
#     pass --allow-unverified-local (prints the computed hash).
#   - Extraction PREVALIDATES every entry (paths, types, duplicates,
#     sizes) before writing anything; absolute/".."/backslash/link/
#     non-regular entries refuse the whole archive, nothing partial.
#   - --dir must not be a symlink; list/stack args are charset-
#     validated before they can reach install.sh argument splitting.
#   - Wraps ./install.sh, which fetches third-party skills at pinned
#     commits (rules-only, upstream code never executed) and verifies
#     FigCraft's pinned checksum. Default profile is core — never
#     all-on. --profile/--path are the human's stated pick; intake
#     (AGENTS.md step 0) still runs first after install.
#   - Versioning (references/versioning.md, Sidra owns it): this
#     script defaults to its own tagged version (KIT_VERSION =
#     latest release when fetched from the latest tag) with the
#     archive SHA pinned. --version=X.Y.Z pins another release and
#     then requires --sha256 from that release's SHA256SUMS, since
#     the embedded pin only covers the default version.
#   - Test hook only: KIT_ALLOW_LOOPBACK_HTTP=1 additionally allows
#     http://127.0.0.1 / http://localhost archive URLs so the release
#     flow can be simulated against a local server before publishing.
#     Off by default; never enables non-loopback http.
set -eu

KIT_VERSION="0.15.0"
# Real pinned release URL. SHA pin is filled by tools/publish.sh into
# the tagged copy after the archive is built (see header: embedding
# it in the repo copy would invalidate the archive that contains
# this file). Empty pin = remote mode fails closed, by design.
DEFAULT_ARCHIVE_URL="https://github.com/hadyfayed/pick-shown/releases/download/v${KIT_VERSION}/pick-shown-${KIT_VERSION}.zip"
DEFAULT_ARCHIVE_SHA256="acc6d30f9d29d62e7847e6f1742517066829268a19ef8e35a8fa826d8d405bf8"

DRY_RUN=0
NO_INSTALL=0
ALLOW_UNVERIFIED_LOCAL=0
FROZEN=0
PROFILE=""
PROFILE_SET=0
VERSION_PICK=""
PATH_PICK=""
DEST="./pick-shown"
ARCHIVE="${KIT_ARCHIVE:-}"
URL="${KIT_URL:-}"
SHA256="${KIT_SHA256:-}"
ARTCRAFT=""
EXTRAS=""
FRAMEWORKS=""
STACK=""

usage() {
  cat <<'EOF'
Usage: sh get.sh [options]
  --dry-run                 verify + print plan, write nothing
  --dir DIR                 install dir (default ./pick-shown;
                            must not exist or be empty; never overwritten)
  --version X.Y.Z           pin a specific release (default: this script's
                            tagged version = latest when fetched from the
                            latest tag; non-default requires --sha256)
  --profile NAME            core|design|marketing|marketing-site|motion|launch|all
                            (default core; 'all' explicit opt-in only)
  --path NAME               marketing-site|mobile-app|saas-rust|saas-typescript|
                            desktop-tool|api-product (your intake pick;
                            sets profile/extras per profiles.json paths)
  --archive FILE            local kit .zip/.tar.gz (works before publish)
  --url URL                 https archive URL (requires --sha256)
  --sha256 HEX              pinned SHA-256 of the archive (required remote)
  --allow-unverified-local  local archive without --sha256 (prints hash)
  --artcraft LIST           optional apps, e.g. vectorcraft,photocraft
  --extras LIST             optional trial extras, e.g. iconflow,deck,seamproof
  --frameworks LIST         optional framework skills, e.g. unocss,daisyui
  --stack NAME              record stack pick (passed to install.sh)
  --frozen                  verify fetched skills against skills-lock.json
  --no-install              extract only; do not run ./install.sh
  -h, --help                this text
Environment: KIT_ARCHIVE, KIT_URL, KIT_SHA256.
No sudo. Nothing deleted. Intake runs first after install (AGENTS.md step 0).
EOF
}

die() { printf 'error: %s\n' "$*" >&2; exit 1; }
log() { printf '%s\n' "$*"; }
warn() { printf 'warning: %s\n' "$*" >&2; }

while [ $# -gt 0 ]; do
  case "$1" in
    --dry-run) DRY_RUN=1 ;;
    --no-install) NO_INSTALL=1 ;;
    --allow-unverified-local) ALLOW_UNVERIFIED_LOCAL=1 ;;
    --frozen) FROZEN=1 ;;
    --version=*) VERSION_PICK="${1#--version=}" ;;
    --profile=*) PROFILE="${1#--profile=}"; PROFILE_SET=1 ;;
    --path=*) PATH_PICK="${1#--path=}" ;;
    --dir=*) DEST="${1#--dir=}" ;;
    --archive=*) ARCHIVE="${1#--archive=}" ;;
    --url=*) URL="${1#--url=}" ;;
    --sha256=*) SHA256="${1#--sha256=}" ;;
    --artcraft=*) ARTCRAFT="${1#--artcraft=}" ;;
    --extras=*) EXTRAS="${1#--extras=}" ;;
    --frameworks=*) FRAMEWORKS="${1#--frameworks=}" ;;
    --stack=*) STACK="${1#--stack=}" ;;
    --version|--profile|--path|--dir|--archive|--url|--sha256|--artcraft|--extras|--frameworks|--stack)
      [ $# -ge 2 ] || die "$1 needs a value"
      case "$1" in
        --version) VERSION_PICK="$2" ;;
        --profile) PROFILE="$2"; PROFILE_SET=1 ;;
        --path) PATH_PICK="$2" ;;
        --dir) DEST="$2" ;;
        --archive) ARCHIVE="$2" ;;
        --url) URL="$2" ;;
        --sha256) SHA256="$2" ;;
        --artcraft) ARTCRAFT="$2" ;;
        --extras) EXTRAS="$2" ;;
        --frameworks) FRAMEWORKS="$2" ;;
        --stack) STACK="$2" ;;
      esac
      shift ;;
    -h|--help) usage; exit 0 ;;
    *) die "unknown argument: $1 (see --help)" ;;
  esac
  shift
done

# --- Path pick -> profile/extras (mirrors profiles.json "paths") -------------
# The pick is the human's; this only translates it. Intake still runs
# after install and can revise the path at its checkpoint.
PATH_PROFILE=""
case "$PATH_PICK" in
  "") ;;
  marketing-site) PATH_PROFILE="marketing-site" ;;
  mobile-app) PATH_PROFILE="motion"; [ -n "$EXTRAS" ] || EXTRAS="iconflow" ;;
  saas-rust) PATH_PROFILE="design"; [ -n "$STACK" ] || STACK="rust" ;;
  saas-typescript) PATH_PROFILE="design"; [ -n "$STACK" ] || STACK="typescript" ;;
  desktop-tool) PATH_PROFILE="design" ;;
  api-product) PATH_PROFILE="core" ;;
  *) die "unknown --path: $PATH_PICK (marketing-site|mobile-app|saas-rust|saas-typescript|desktop-tool|api-product)" ;;
esac
if [ -n "$PATH_PROFILE" ]; then
  if [ "$PROFILE_SET" -eq 1 ] && [ "$PROFILE" != "$PATH_PROFILE" ]; then
    die "--path=$PATH_PICK implies --profile=$PATH_PROFILE, but --profile=$PROFILE was given; pick one"
  fi
  PROFILE="$PATH_PROFILE"
fi
[ -n "$PROFILE" ] || PROFILE="core"
case "$PROFILE" in
  core|design|marketing|marketing-site|motion|launch|all) ;;
  *) die "unknown --profile: $PROFILE (core|design|marketing|marketing-site|motion|launch|all)" ;;
esac
[ "$PROFILE" = "all" ] && warn "profile 'all' is explicit opt-in only — kit rule is never all-on by default."

# --- Argument charset (values later word-split into install.sh) --------------
# INSTALL_ARGS below is built as a string and split; every value in it
# must be a plain token list first, or "--stack=x --extras=y" style
# injection would smuggle extra install.sh options.
valid_list_arg() {
  # $1 = flag name, $2 = value (may be empty)
  case "$2" in
    "") return 0 ;;
    -*|,*|*,|*,,*|*[!A-Za-z0-9,._+-]*)
      die "$1 value '$2' refused: want comma list of [A-Za-z0-9._+-] tokens" ;;
  esac
}
valid_list_arg --stack "$STACK"
valid_list_arg --artcraft "$ARTCRAFT"
valid_list_arg --extras "$EXTRAS"
valid_list_arg --frameworks "$FRAMEWORKS"
case "$URL" in
  *[[:space:]]*|*'"'*|*'`'*|*'$'*)
    die "--url contains whitespace/quote characters — refused" ;;
esac

# --- Destination safety -------------------------------------------------------
check_dest() {
  case "$DEST" in
    ""|"/"|"."|".."|"$HOME"|-*) die "refusing --dir '$DEST'" ;;
  esac
  if [ -L "$DEST" ]; then
    die "--dir is a symlink: $DEST -> $(readlink "$DEST") (refusing to extract through a link; pass the real path)"
  fi
  if [ -e "$DEST" ]; then
    [ -d "$DEST" ] || die "--dir exists and is not a directory: $DEST (refusing to overwrite)"
    if [ -n "$(ls -A "$DEST" 2>/dev/null)" ]; then
      die "--dir exists and is not empty: $DEST (refusing to overwrite or delete; pick a fresh dir)"
    fi
  fi
}
check_dest
case "$ARCHIVE" in
  -*) die "refusing --archive '$ARCHIVE' (leading dash)" ;;
esac

command -v python3 >/dev/null 2>&1 || die "python3 not found — needed for safe extraction and kit tools. This script installs no system packages."

sha256_of() {
  if command -v shasum >/dev/null 2>&1; then
    shasum -a 256 "$1" | awk '{print tolower($1)}'
  elif command -v sha256sum >/dev/null 2>&1; then
    sha256sum "$1" | awk '{print tolower($1)}'
  else
    python3 -c 'import hashlib,sys;print(hashlib.sha256(open(sys.argv[1],"rb").read()).hexdigest())' "$1"
  fi
}

valid_sha() {
  case "$1" in
    *[!0-9a-fA-F]*|"") return 1 ;;
  esac
  [ "${#1}" -eq 64 ]
}

# --- Safe extraction: prevalidate ALL entries, then write ---------------------
# $1 archive, $2 dest, $3 validate|extract. Validate mode (dry-run,
# local archive) reads + checks every entry and writes nothing.
# Extract mode runs the same prevalidation first: a bad entry late in
# the archive refuses everything, never a partial extraction.
extract_archive() {
  python3 - "$1" "$2" "$3" <<'PYEOF'
import os, sys, tarfile, zipfile
from pathlib import Path, PurePosixPath

archive, dest_arg, mode = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
MAX_ENTRIES, MAX_FILE, MAX_TOTAL = 10000, 64 << 20, 256 << 20

def die(msg):
    sys.exit(f"error: {msg}")

if dest_arg.is_symlink():
    die(f"refusing symlinked --dir: {dest_arg}")
dest = dest_arg.resolve()

# Collect (name, data-or-None-for-dir, mode) — reading data here also
# surfaces CRC/truncation errors BEFORE anything is written.
raw = []
if zipfile.is_zipfile(archive):
    with zipfile.ZipFile(archive) as z:
        infos = z.infolist()
        if len(infos) > MAX_ENTRIES:
            die(f"archive refused: {len(infos)} entries (limit {MAX_ENTRIES})")
        for info in infos:
            mtype = (info.external_attr >> 16) & 0o170000
            if info.flag_bits & 0x1:
                die(f"refusing encrypted entry: {info.filename}")
            if mtype not in (0, 0o100000, 0o040000):
                die(f"refusing non-regular entry (symlink/device/fifo): {info.filename}")
            if info.file_size > MAX_FILE:
                die(f"refusing oversized entry: {info.filename} ({info.file_size} bytes)")
            raw.append((info.filename,
                        None if info.is_dir() else z.read(info),
                        (info.external_attr >> 16) & 0o777))
else:
    with tarfile.open(archive, "r:gz") as t:
        members = t.getmembers()
        if len(members) > MAX_ENTRIES:
            die(f"archive refused: {len(members)} entries (limit {MAX_ENTRIES})")
        for m in members:
            if m.issym() or m.islnk():
                die(f"refusing link entry in archive: {m.name}")
            if not (m.isfile() or m.isdir()):
                die(f"refusing non-regular entry in archive: {m.name}")
            if m.size > MAX_FILE:
                die(f"refusing oversized entry: {m.name} ({m.size} bytes)")
            raw.append((m.name,
                        None if m.isdir() else t.extractfile(m).read(),
                        m.mode & 0o777))

total = sum(len(d) for _, d, _ in raw if d is not None)
if total > MAX_TOTAL:
    die(f"archive refused: uncompressed {total} bytes (limit {MAX_TOTAL}, zip-bomb guard)")

# Strip a single shared top-level folder (release archives have one).
tops = {PurePosixPath(n).parts[0] for n, _, _ in raw if PurePosixPath(n).parts}
strip = tops.pop() if len(tops) == 1 and all(
    len(PurePosixPath(n).parts) > 1 for n, d, _ in raw if d is not None) else None

entries, seen_files, seen_dirs = [], set(), set()
for name, data, emode in raw:
    if "\\" in name or any(ord(c) < 32 or ord(c) == 127 for c in name):
        die(f"refusing unsafe path in archive: {name!r}")
    parts = PurePosixPath(name).parts
    if PurePosixPath(name).is_absolute() or (parts and ":" in parts[0]):
        die(f"refusing unsafe path in archive: {name}")
    if strip and parts and parts[0] == strip:
        parts = parts[1:]
    if not parts:
        continue
    if any(p in ("", ".", "..") for p in parts):
        die(f"refusing unsafe path in archive: {name}")
    rel = "/".join(parts)
    if data is None:
        if rel in seen_files:
            die(f"refusing file/dir conflict in archive: {rel}")
        seen_dirs.add(rel)
    else:
        if rel in seen_files or rel in seen_dirs:
            die(f"refusing duplicate/conflicting entry in archive: {rel}")
        seen_files.add(rel)
    entries.append((parts, data, emode))
for rel in seen_files:
    parts = rel.split("/")
    for i in range(1, len(parts)):
        if "/".join(parts[:i]) in seen_files:
            die(f"refusing file/dir conflict in archive: {rel}")

if mode == "validate":
    print(f"ok: archive entries prevalidated ({len(seen_files)} files, "
          f"{total} bytes; no unsafe/link/duplicate entries)")
    sys.exit(0)

if dest_arg.is_symlink():
    die(f"refusing symlinked --dir: {dest_arg}")
dest.mkdir(parents=True, exist_ok=True)
count = 0
for parts, data, emode in entries:
    target = dest.joinpath(*parts)
    cur = dest
    for part in parts[:-1]:
        cur = cur / part
        if cur.is_symlink():
            die(f"refusing symlinked path component: {cur}")
    if data is None:
        target.mkdir(parents=True, exist_ok=True)
    else:
        target.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        # Only the exec bit survives from the archive mode: never
        # group/world-writable, never setuid.
        target.chmod(0o755 if emode & 0o111 else 0o644)
        count += 1
print(f"ok: extracted {count} files into {dest}")
PYEOF
}

# --- Version pin ---------------------------------------------------------------
if [ -n "$VERSION_PICK" ] && [ "$VERSION_PICK" != "$KIT_VERSION" ]; then
  case "$VERSION_PICK" in
    *[!0-9.]*|.*|*.|*..*) die "--version must be X.Y.Z (got: $VERSION_PICK)" ;;
  esac
  [ "$(printf '%s' "$VERSION_PICK" | tr -cd '.' | wc -c | tr -d ' ')" = "2" ] || die "--version must be X.Y.Z (got: $VERSION_PICK)"
  if [ -z "$URL" ]; then
    DEFAULT_ARCHIVE_URL="https://github.com/hadyfayed/pick-shown/releases/download/v${VERSION_PICK}/pick-shown-${VERSION_PICK}.zip"
  fi
  # Embedded pin covers only the default version; never reuse it.
  DEFAULT_ARCHIVE_SHA256="acc6d30f9d29d62e7847e6f1742517066829268a19ef8e35a8fa826d8d405bf8"
  KIT_VERSION="$VERSION_PICK"
  log "Version pin: v$KIT_VERSION (non-default; --sha256 from that release's SHA256SUMS required)"
fi

# --- Source selection ---------------------------------------------------------
SOURCE_KIND=""
if [ -n "$ARCHIVE" ] && [ -n "$URL" ]; then
  die "give only one of --archive / --url"
elif [ -n "$ARCHIVE" ]; then
  SOURCE_KIND="local"
  [ -f "$ARCHIVE" ] || die "archive not found: $ARCHIVE"
  case "$ARCHIVE" in
    *.zip|*.tar.gz|*.tgz) ;;
    *) die "archive must be .zip or .tar.gz: $ARCHIVE" ;;
  esac
  if [ -z "$SHA256" ] && [ "$ALLOW_UNVERIFIED_LOCAL" -eq 0 ]; then
    die "local archive needs --sha256 HEX (from the release SHA256SUMS file), or explicit --allow-unverified-local"
  fi
else
  SOURCE_KIND="remote"
  [ -n "$URL" ] || URL="$DEFAULT_ARCHIVE_URL"
  [ -n "$SHA256" ] || SHA256="$DEFAULT_ARCHIVE_SHA256"
  case "$URL" in
    *"<"*|*">"*|"")
      die "refusing placeholder/empty archive URL ($URL). Use --archive FILE --sha256 HEX with a local release archive." ;;
    https://*) ;;
    http://127.0.0.1:*|http://127.0.0.1/*|http://localhost:*|http://localhost/*)
      [ "${KIT_ALLOW_LOOPBACK_HTTP:-}" = "1" ] || die "loopback http archive URL refused (test hook: set KIT_ALLOW_LOOPBACK_HTTP=1 to simulate the release locally)"
      warn "loopback http test hook active (KIT_ALLOW_LOOPBACK_HTTP=1): $URL" ;;
    *) die "remote archive URL must be https:// (got: $URL)" ;;
  esac
  if [ -z "$SHA256" ]; then
    die "no pinned archive SHA-256: the v$KIT_VERSION release pin is filled into the tagged get.sh by tools/publish.sh and does not exist until that release is cut. Use --archive FILE --sha256 HEX locally, or pass --sha256 HEX from the release SHA256SUMS."
  fi
  valid_sha "$SHA256" || die "remote archive requires a pinned --sha256 (64 hex chars); refusing unverified download"
fi
if [ -n "$SHA256" ]; then
  valid_sha "$SHA256" || die "--sha256 must be 64 hex characters"
  SHA256="$(printf '%s' "$SHA256" | tr 'A-F' 'a-f')"
fi

INSTALL_ARGS="--profile=$PROFILE"
[ -n "$STACK" ] && INSTALL_ARGS="$INSTALL_ARGS --stack=$STACK"
[ -n "$ARTCRAFT" ] && INSTALL_ARGS="$INSTALL_ARGS --artcraft=$ARTCRAFT"
[ -n "$EXTRAS" ] && INSTALL_ARGS="$INSTALL_ARGS --extras=$EXTRAS"
[ -n "$FRAMEWORKS" ] && INSTALL_ARGS="$INSTALL_ARGS --frameworks=$FRAMEWORKS"
[ "$FROZEN" -eq 1 ] && INSTALL_ARGS="$INSTALL_ARGS --frozen"

log "Pick Shown — get (front door, kit $KIT_VERSION)"
log "Source:   $SOURCE_KIND ${ARCHIVE:-$URL}"
log "SHA-256:  ${SHA256:-<none — unverified local, explicit opt-in>}"
log "Dir:      $DEST (must be new/empty; never overwritten)"
log "Profile:  $PROFILE${PATH_PICK:+ (path pick: $PATH_PICK)} — never all-on by default"
log "Install:  ./install.sh $INSTALL_ARGS$([ "$NO_INSTALL" -eq 1 ] && echo '  [skipped: --no-install]')"

# --- Verify local archive now (also in dry-run: it writes nothing) -----------
if [ "$SOURCE_KIND" = "local" ]; then
  ACTUAL="$(sha256_of "$ARCHIVE")"
  if [ -n "$SHA256" ]; then
    [ "$ACTUAL" = "$SHA256" ] || die "archive checksum mismatch: $ARCHIVE
  expected: $SHA256
  actual:   $ACTUAL
  Refusing to extract. Re-download / re-copy the archive and its SHA256SUMS."
    log "ok: local archive SHA-256 verified."
  else
    warn "UNVERIFIED local archive (explicit --allow-unverified-local). Computed SHA-256: $ACTUAL"
  fi
fi

if [ "$DRY_RUN" -eq 1 ]; then
  if [ "$SOURCE_KIND" = "local" ]; then
    extract_archive "$ARCHIVE" "$DEST" validate
  fi
  if [ "$SOURCE_KIND" = "remote" ]; then
    log "[dry-run] would download $URL to a temp file and verify SHA-256 $SHA256 before extracting"
  fi
  log "[dry-run] would extract safely (no absolute/.. /link entries) into $DEST"
  [ "$NO_INSTALL" -eq 0 ] && log "[dry-run] would run: (cd $DEST && ./install.sh $INSTALL_ARGS)"
  log "[dry-run] then intake first: cd $DEST && python3 tools/project_init.py <name> --path <pick>"
  log "Dry run complete: nothing downloaded, created, or extracted."
  exit 0
fi

# --- Download (remote) ---------------------------------------------------------
TMPDIR_WORK=""
ARCHIVE_FILE="$ARCHIVE"
if [ "$SOURCE_KIND" = "remote" ]; then
  TMPDIR_WORK="$(mktemp -d)"
  trap 'rm -rf "$TMPDIR_WORK"' EXIT INT TERM
  case "$URL" in
    *.tar.gz|*.tgz) ARCHIVE_FILE="$TMPDIR_WORK/kit.tar.gz" ;;
    *) ARCHIVE_FILE="$TMPDIR_WORK/kit.zip" ;;
  esac
  if command -v curl >/dev/null 2>&1; then
    curl -fsSL --retry 3 -o "$ARCHIVE_FILE.part" -- "$URL"
  elif command -v wget >/dev/null 2>&1; then
    wget -q -O "$ARCHIVE_FILE.part" -- "$URL"
  else
    die "neither curl nor wget found — install one first"
  fi
  mv "$ARCHIVE_FILE.part" "$ARCHIVE_FILE"
  ACTUAL="$(sha256_of "$ARCHIVE_FILE")"
  [ "$ACTUAL" = "$SHA256" ] || die "downloaded archive checksum mismatch
  expected: $SHA256
  actual:   $ACTUAL
  Refusing to extract."
  log "ok: download SHA-256 verified against pinned value."
fi

# --- Safe extraction (prevalidated above; dest rechecked) ---------------------
check_dest
extract_archive "$ARCHIVE_FILE" "$DEST" extract

[ -f "$DEST/install.sh" ] && [ -f "$DEST/AGENTS.md" ] || die "extracted archive does not look like the kit (install.sh/AGENTS.md missing in $DEST)"
chmod +x "$DEST/install.sh" "$DEST/get.sh" 2>/dev/null || true

if [ "$NO_INSTALL" -eq 1 ]; then
  log "Extracted only (--no-install). Next: cd $DEST && ./install.sh $INSTALL_ARGS"
else
  log "Running kit install (pinned fetches; upstream code never executed)…"
  # INSTALL_ARGS is built only from validated values above.
  # shellcheck disable=SC2086
  (cd "$DEST" && ./install.sh $INSTALL_ARGS)
fi

log ""
log "Intake first (human-in-the-loop, AGENTS.md step 0):"
log "  cd $DEST"
log "  python3 tools/project_init.py <project-name> --path <marketing-site|mobile-app|saas-rust|saas-typescript|desktop-tool|api-product>"
log "  # then open this folder in your agent harness and have it read AGENTS.md"
log "Done."
