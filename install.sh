#!/usr/bin/env bash
# install.sh — Pick Shown setup (macOS + Linux).
#
# What it does:
#   1. Checks python3 and git are available.
#   2. Downloads the official FigCraft 0.21.0 release asset for this
#      platform from GitHub, verifies its pinned SHA-256, and extracts
#      it into ./figcraft/ (gitignored).
#   3. Finds figcraft-cli in the extracted tree (layout is not assumed),
#      links the stable path ./figcraft/bin/figcraft-cli -> it (the path
#      every harness config points at), verifies --version via the link.
#   4. Smoke-tests tools/*.py with --help, for any tools present.
#   5. Fetches ALL third-party skills at pinned commits (kit rule:
#      fetched at install, never committed): design-review,
#      copywriting-voice and brand-identity upstream rules via
#      tools/fetch-third-party-skills.sh, and the kaankiziltug
#      logo-design skill via tools/fetch-logo-design-skill.sh (its
#      reference library logos are trademarks, study-only — see
#      LICENSES.md). Upstream code is never executed by this installer.
#   6. Prints the font contract (Inter + host Arabic; Plex opt-in),
#      Arabic-proof deps (marketing-site profile implies
#      --with-deps; --no-deps opts out), and next steps.
#
# What it never does: sudo, deleting files, installing anything
# system-wide, mounting/installing the macOS GUI .dmg, downloading model
# weights, or running opaque third-party scripts. It is idempotent:
# re-running skips a verified download/extraction that is already done.
#
# Usage: ./install.sh [--dry-run] [--profile=core|design|marketing|marketing-site|motion|launch|all]
#        [--with-deps|--no-deps] [--frozen] [--frameworks=unocss,daisyui,bootstrap]
#        [--artcraft=vectorcraft,photocraft]  (OPTIONAL = agent-decided
#        apps, not in any default profile; kit provides pinned fetch+
#        checksum, skills, vc/pc ops, plugins, fallbacks — agent fetches
#        when job criteria met, tools/artcraft_decide.py; no human pick)
# Profiles select third-party fetches (profiles.json; default core — never all-on; 'all' explicit only).
# Census first (KIT-081 A6): install reports the profile delta
# (profile minus already-have, skipped-with-reason, tokens saved)
# via tools/skill_census.py --profile; fetch skips vendor entries
# whose upstream skill is already available.
# --frozen verifies fetched trees against skills-lock.json hashes.
set -euo pipefail

VERSION="0.21.0"
BASE_URL="https://github.com/storytold/figcraft/releases/download/v${VERSION}"

# Verified release assets and their pinned SHA-256 checksums.
MAC_CLI_ASSET="figcraft-cli-0.21.0-macos-universal.zip"
MAC_CLI_SHA256="e07575ec28a6d822f2233983c6024c3457c151a453e27b486255443e1289a21f"
MAC_GUI_ASSET="figcraft-0.21.0-macos-universal.dmg"
MAC_GUI_SHA256="54dc8c49ae2e1231790d39db819ff59cfec293ee71fae25098b61b2ff1ee4fd4"
LINUX_X86_64_ASSET="figcraft-0.21.0-linux-x86_64.tar.gz"
LINUX_X86_64_SHA256="89efe1ee3cfdd1db99afe319428045041509a1dec1e64addcdd3e06662e567b7"
LINUX_AARCH64_ASSET="figcraft-0.21.0-linux-aarch64.tar.gz"
LINUX_AARCH64_SHA256="f289aa79c0720b2979a54aa8b8886fe1a7b86017c3d3ad086c16c6a6ca5fcd75"

# Pinned PyPI proof/data deps (trust-proof 2026-12-30: these were the
# only unpinned code-execution fetches in the install path). Exact
# versions only; bump deliberately after review, never float. The
# same pins are quoted in tools/screenshot.py, tools/data_export.py
# and tools/axe_perf.py setup hints — validate.yml floors drift.
PIP_DUCKDB="duckdb==2.0.1"
PIP_PROOF_DEPS="Pillow==13.0.0 playwright==1.66.1 fonttools==4.69.1"

DRY_RUN=0
FROZEN=0
WITH_DEPS=""  # tri-state: ""=unset (profile decides), 1, 0
WITH_DATA=0
QUIET="${KIT_QUIET:-0}"  # --quiet/KIT_QUIET=1: summary+warnings only (agent token economy)
PROFILE="${KIT_PROFILE:-core}"
FRAMEWORKS="${KIT_FRAMEWORK_SKILLS:-}"
ARTCRAFT="${KIT_ARTCRAFT_APPS:-}"
EXTRAS="${KIT_EXTRAS:-}"
for arg in "$@"; do
  case "$arg" in
    --dry-run) DRY_RUN=1 ;;
    --quiet) QUIET=1 ;;
    --frozen) FROZEN=1 ;;
    --with-deps) WITH_DEPS=1 ;;
    --no-deps|--without-deps) WITH_DEPS=0 ;;
    --with-data) WITH_DATA=1 ;;
    --profile=*) PROFILE="${arg#--profile=}" ;;
    --stack=*) echo "stack pick recorded: ${arg#--stack=} (no stack skill fetched yet — labelled GAP, references/e2e.md)" ;;
    --frameworks=*) FRAMEWORKS="${arg#--frameworks=}" ;;
    --artcraft=*) ARTCRAFT="${arg#--artcraft=}" ;;
    --extras=*) EXTRAS="${arg#--extras=}" ;;
    -h|--help)
      echo "Usage: ./install.sh [--dry-run] [--quiet] [--profile=core|design|marketing|marketing-site|motion|launch|all] [--frozen] [--frameworks=unocss,daisyui,bootstrap] [--artcraft=vectorcraft,photocraft] [--extras=iconflow,deck,seamproof,uxui,snapshot,animotion,superpowers,icm] [--with-deps|--no-deps] [--with-data]"
      echo ""
      echo "Apps (binaries are NOT in the kit zip — pinned + SHA-256 verified"
      echo "fetches from official GitHub releases; see README 'Apps'):"
      echo "  FigCraft ${VERSION}     canvas/screens/design system — fetched by"
      echo "                        default into ./figcraft/"
      echo "  VectorCraft 0.27.0    vector live-trace/Pathfinder/SVG — OPTIONAL"
      echo "                        (agent-decided): --artcraft=vectorcraft"
      echo "                        -> ./apps/vectorcraft/"
      echo "  PhotoCraft 0.24.6     layered raster/masks/PSD/batch — OPTIONAL"
      echo "                        (agent-decided): --artcraft=photocraft"
      echo "                        -> ./apps/photocraft/"
      echo "  Plugins: python3 tools/plugins.py list (FigCraft design-lint/token-binder/design2code/redraw/Tidy/Swatch shipped; VC/PC build-required, source+build in plugins-vcpc/)"
      echo "  Both: --artcraft=vectorcraft,photocraft (in no default profile;"
      echo "  alpha; optional = kit provides everything they need — pinned"
      echo "  fetch, skills, vc_ops/pc_ops, plugins, VTracer/redraw + PIL"
      echo "  fallbacks, doctor/census evidence — and the AGENT decides per"
      echo "  job whether to fetch/use them: python3 tools/artcraft_decide.py"
      echo "  <job>; no human pick at intake, decision recorded in ROUTING.md."
      echo "  Human decides design picks + budget/licence only.)"
      echo ""
      echo "  --with-deps: proof deps into ./.venv (Pillow, Playwright+Chromium,"
      echo "               fontTools) for render.py/proof_sheet/mark_sheet;"
      echo "               network, no sudo. --profile=marketing-site IMPLIES"
      echo "               --with-deps (proof/Arabic rendering is its job);"
      echo "               opt out with --no-deps (proof_sheet still writes"
      echo "               a pure-stdlib PNG; render.py then fails closed)."
      echo "  --with-data: DuckDB into ./.venv for tools/data_export.py"
      echo "               (JSONL logs -> Parquet export/query, opt-in;"
      echo "               references/data-formats.md). No sudo."
      echo "  --extras=uxui: plugin87 UX/UI skills direct-use subset (MIT,"
      echo "               pinned sparse critique/design-qa/a11y-audit/"
      echo "               design-doctrine + taste/ into design-review"
      echo "               vendor; corpus never fetched; opt-in only)."
      echo "  --extras=snapshot: FigCraft Snapshot 0.8.1 browser extension"
      echo "               (MIT, joaosantos99/figcraft-snapshot) pinned"
      echo "               chrome+firefox release zips, SHA-256 verified,"
      echo "               into apps/figcraft-snapshot/; never executed —"
      echo "               load-unpacked/store + MCP agent install are"
      echo "               human host steps (references/figcraft-"
      echo "               snapshot-adoption.md; capture-first inventory"
      echo "               for recreate-loop, third-party study-only)."
      echo "  --extras=superpowers: obra/superpowers v7.1.0 code-stage"
      echo "               subset (MIT, pinned sparse 8 skills into"
      echo "               quality-gates vendor, rules-only; bootstrap/"
      echo "               hook, mandatory brainstorming, TDD default,"
      echo "               visual companion, auto-update rejected;"
      echo "               opt-in only, references/superpowers-adoption.md)."
      echo "  --extras=icm: RinDig/icm-architect folder-architecture"
      echo "               skill (MIT, pinned rules-only into stack-"
      echo "               router vendor; upstream scripts rejected,"
      echo "               own tools/workspace_walk.py checks;"
      echo "               references/icm-architect-adoption.md)."
      echo "Also fetches pinned third-party skills per profile and smoke-tests"
      echo "tools/*.py. No sudo, no deletions, idempotent. --dry-run previews."
      exit 0
      ;;
    *)
      echo "error: unknown argument: $arg" >&2
      echo "Usage: ./install.sh [--dry-run] [--profile=NAME] [--frozen] [--frameworks=LIST] [--artcraft=vectorcraft,photocraft]  (see --help for apps)" >&2
      exit 2
      ;;
  esac
done

ROOT="$(cd "$(dirname "$0")" && pwd)"
DEST="$ROOT/figcraft"
DOWNLOAD_DIR="$DEST/downloads"

export KIT_QUIET="$QUIET"
log()  { [ "$QUIET" -eq 1 ] || printf '%s\n' "$*"; }
warn() { printf 'warning: %s\n' "$*" >&2; }
die()  { printf 'error: %s\n' "$*" >&2; exit 1; }
plan() {
  [ "$QUIET" -eq 1 ] && return 0
  if [ "$DRY_RUN" -eq 1 ]; then
    printf '[dry-run] would %s\n' "$*"
  else
    printf '%s\n' "$*"
  fi
}

# marketing-site implies proof deps unless explicitly opted out.
# Resolved after arg parsing so flag order does not matter; an
# explicit --with-deps/--no-deps (last one wins) always beats this.
DEPS_IMPLIED=0
if [ -z "$WITH_DEPS" ]; then
  if [ "$PROFILE" = "marketing-site" ]; then
    WITH_DEPS=1
    DEPS_IMPLIED=1
  else
    WITH_DEPS=0
  fi
fi

FAILURES=0
SMOKE_FAILURES=0

# --- 1. Prerequisites -------------------------------------------------------
check_cmd() {
  # $1 = command, $2 = why it is needed
  if command -v "$1" >/dev/null 2>&1; then
    log "ok: $1 found ($(command -v "$1"))"
  elif [ "$DRY_RUN" -eq 1 ]; then
    warn "$1 not found — a real run would stop here ($2)"
    FAILURES=$((FAILURES + 1))
  else
    die "$1 not found — install it first ($2). This script does not install system packages."
  fi
}

log "Pick Shown — install (FigCraft ${VERSION})"
[ "$DRY_RUN" -eq 1 ] && log "Dry run: nothing will be downloaded, created, or extracted."
log "Repo root: $ROOT"
[ "$DEPS_IMPLIED" -eq 1 ] && log "Profile marketing-site implies --with-deps (proof deps into ./.venv); opt out with --no-deps."
check_cmd python3 "runs tools/*.py checkers"
check_cmd git "version control for the kit and projects"

DOWNLOADER=""
if command -v curl >/dev/null 2>&1; then
  DOWNLOADER="curl"
elif command -v wget >/dev/null 2>&1; then
  DOWNLOADER="wget"
elif [ "$DRY_RUN" -eq 1 ]; then
  warn "neither curl nor wget found — a real run would stop here"
  FAILURES=$((FAILURES + 1))
else
  die "neither curl nor wget found — install one first."
fi
[ -n "$DOWNLOADER" ] && log "ok: downloader: $DOWNLOADER"

SHA_TOOL=""
if command -v shasum >/dev/null 2>&1; then
  SHA_TOOL="shasum"
elif command -v sha256sum >/dev/null 2>&1; then
  SHA_TOOL="sha256sum"
elif [ "$DRY_RUN" -eq 1 ]; then
  warn "neither shasum nor sha256sum found — a real run would stop here"
  FAILURES=$((FAILURES + 1))
else
  die "neither shasum nor sha256sum found — cannot verify checksums, refusing to continue."
fi
[ -n "$SHA_TOOL" ] && log "ok: checksum tool: $SHA_TOOL"

sha256_of() {
  # $1 = file; prints lowercase hex digest
  if [ "$SHA_TOOL" = "shasum" ]; then
    shasum -a 256 "$1" | awk '{print tolower($1)}'
  else
    sha256sum "$1" | awk '{print tolower($1)}'
  fi
}

# --- 2. Pick the platform asset ---------------------------------------------
OS="$(uname -s)"
ARCH="$(uname -m)"
ASSET=""
EXPECTED_SHA256=""
case "$OS" in
  Darwin)
    ASSET="$MAC_CLI_ASSET"
    EXPECTED_SHA256="$MAC_CLI_SHA256"
    check_cmd unzip "extracts the macOS CLI zip"
    ;;
  Linux)
    case "$ARCH" in
      x86_64|amd64)
        ASSET="$LINUX_X86_64_ASSET"
        EXPECTED_SHA256="$LINUX_X86_64_SHA256"
        ;;
      aarch64|arm64)
        ASSET="$LINUX_AARCH64_ASSET"
        EXPECTED_SHA256="$LINUX_AARCH64_SHA256"
        ;;
      *)
        die "unsupported Linux architecture: $ARCH (kit pins x86_64 and aarch64 assets only)"
        ;;
    esac
    check_cmd tar "extracts the Linux tarball"
    ;;
  *)
    die "unsupported operating system: $OS (this installer covers macOS and Linux)"
    ;;
esac

URL="$BASE_URL/$ASSET"
ARCHIVE="$DOWNLOAD_DIR/$ASSET"
STAMP="$DEST/.installed-${VERSION}-${ASSET}"

log "Platform: $OS $ARCH"
log "Asset:    $ASSET"
log "URL:      $URL"
log "SHA-256:  $EXPECTED_SHA256 (pinned; verified before extraction)"
log "Extract:  $DEST/"

# --- 3. Download (skip if a verified copy is already present) ---------------
NEED_EXTRACT=1
if [ -L "$DEST" ] || [ -L "$DOWNLOAD_DIR" ]; then
  die "figcraft install dir is a symlink ($DEST) — refusing to download/extract through a link; pass a real kit folder"
elif [ -L "$STAMP" ]; then
  die "FigCraft stamp is a symlink: $STAMP -> $(readlink "$STAMP") (refusing to trust/write through it; remove the link yourself, then re-run)"
elif [ -f "$STAMP" ]; then
  # Stamp contents must match this install exactly — a stale/foreign
  # stamp file must not skip download+extraction for a binary that
  # was never verified here.
  if grep -qxF "asset=$ASSET" "$STAMP" \
      && grep -qxF "sha256=$EXPECTED_SHA256" "$STAMP" \
      && grep -qxF "version=$VERSION" "$STAMP"; then
    log "ok: stamp verified ($STAMP: asset+sha256+version=${VERSION}) — FigCraft already installed; skipping download and extraction."
    NEED_EXTRACT=0
  else
    die "FigCraft stamp contents do not match this install: $STAMP (want asset=$ASSET sha256=$EXPECTED_SHA256 version=$VERSION). Refusing to trust it and refusing to delete it. Move it aside yourself, then re-run."
  fi
elif [ -f "$ARCHIVE" ]; then
  if [ "$DRY_RUN" -eq 1 ]; then
    plan "verify SHA-256 of existing $ARCHIVE and skip the download if it matches"
  else
    ACTUAL_SHA256="$(sha256_of "$ARCHIVE")"
    if [ "$ACTUAL_SHA256" = "$EXPECTED_SHA256" ]; then
      log "ok: existing archive verified ($ARCHIVE) — skipping download."
    else
      die "existing archive checksum mismatch: $ARCHIVE
  expected: $EXPECTED_SHA256
  actual:   $ACTUAL_SHA256
  Refusing to extract it and refusing to delete it. Move it aside yourself, then re-run."
    fi
  fi
else
  plan "create directories $DOWNLOAD_DIR and $DEST"
  plan "download $URL -> $ARCHIVE (via ${DOWNLOADER:-curl/wget})"
  plan "verify SHA-256 of $ARCHIVE equals $EXPECTED_SHA256 before extracting"
  if [ "$DRY_RUN" -eq 0 ]; then
    mkdir -p "$DOWNLOAD_DIR" "$DEST"
    PART="$ARCHIVE.part"
    if [ "$DOWNLOADER" = "curl" ]; then
      curl -fL --retry 3 -o "$PART" "$URL"
    else
      wget -O "$PART" "$URL"
    fi
    mv "$PART" "$ARCHIVE"
    ACTUAL_SHA256="$(sha256_of "$ARCHIVE")"
    if [ "$ACTUAL_SHA256" != "$EXPECTED_SHA256" ]; then
      die "downloaded archive checksum mismatch: $ARCHIVE
  expected: $EXPECTED_SHA256
  actual:   $ACTUAL_SHA256
  Refusing to extract it and refusing to delete it. Move it aside yourself, then re-run."
    fi
    log "ok: download verified (SHA-256 matches pinned value)."
  fi
fi

# --- 4. Extract --------------------------------------------------------------
if [ "$NEED_EXTRACT" -eq 1 ]; then
  case "$ASSET" in
    *.zip)    plan "extract with: unzip -o -q $ARCHIVE -d $DEST" ;;
    *.tar.gz) plan "extract with: tar -xzf $ARCHIVE -C $DEST" ;;
  esac
  if [ "$DRY_RUN" -eq 0 ]; then
    mkdir -p "$DEST"
    case "$ASSET" in
      *.zip)    unzip -o -q "$ARCHIVE" -d "$DEST" ;;
      *.tar.gz) tar -xzf "$ARCHIVE" -C "$DEST" ;;
    esac
    printf 'asset=%s\nsha256=%s\nversion=%s\n' "$ASSET" "$EXPECTED_SHA256" "$VERSION" > "$STAMP"
    log "ok: extracted to $DEST/ (stamp: $STAMP)"
  fi
fi

# --- 5. Verify figcraft-cli ---------------------------------------------------
CLI_PATH=""
if [ -d "$DEST" ]; then
  CLI_PATH="$(find "$DEST" -type f -name 'figcraft-cli' -print 2>/dev/null | head -n 1 || true)"
fi

if [ "$DRY_RUN" -eq 1 ]; then
  if [ -n "$CLI_PATH" ]; then
    plan "run: $CLI_PATH --version"
  else
    plan "search $DEST for figcraft-cli (layout not assumed), link $DEST/bin/figcraft-cli -> it, run: figcraft/bin/figcraft-cli --version"
  fi
elif [ -n "$CLI_PATH" ]; then
  if [ ! -x "$CLI_PATH" ]; then
    chmod +x "$CLI_PATH"
  fi
  log "Found figcraft-cli: $CLI_PATH"
  # Stable path contract: harness configs (.grok/config.toml,
  # .cursor/mcp.json) point at ./figcraft/bin/figcraft-cli. The
  # extracted layout varies by platform (macOS:
  # figcraft/figcraft-cli-0.21.0-macos-universal/figcraft-cli), so
  # link bin/figcraft-cli -> the real binary (relative target).
  # Grok host Phase 1 2026-12-20: config pointed at a path install
  # never created — MCP unreachable. Never again: create + verify.
  STABLE_CLI="$DEST/bin/figcraft-cli"
  mkdir -p "$DEST/bin"
  REL_TARGET="$(python3 -c 'import os,sys; print(os.path.relpath(sys.argv[1], sys.argv[2]))' "$CLI_PATH" "$DEST/bin")"
  if [ "$CLI_PATH" != "$STABLE_CLI" ]; then
    ln -sfn "$REL_TARGET" "$STABLE_CLI"
  fi
  log "Stable CLI path: $STABLE_CLI -> $REL_TARGET"
  if VERSION_OUT="$("$STABLE_CLI" --version 2>&1)"; then
    # Exact pinned version token: any-version output (stale binary,
    # prerelease, wrong asset) is a failed install, never ok.
    if printf '%s' "$VERSION_OUT" | grep -Eq "(^|[^0-9A-Za-z.])v?${VERSION//./\\.}([^0-9A-Za-z.-]|$)"; then
      log "ok: figcraft/bin/figcraft-cli --version -> $VERSION_OUT (pinned ${VERSION})"
      CLI_PATH="$STABLE_CLI"
    else
      warn "figcraft/bin/figcraft-cli --version -> $VERSION_OUT (want pinned ${VERSION})"
      warn "FigCraft install is UNVERIFIED: wrong/stale binary. Move figcraft/ aside yourself, then re-run ./install.sh."
      FAILURES=$((FAILURES + 1))
    fi
  else
    warn "figcraft/bin/figcraft-cli --version failed: $VERSION_OUT"
    warn "FigCraft install is UNVERIFIED. Check platform/glibc requirements upstream before relying on it."
    FAILURES=$((FAILURES + 1))
  fi
else
  warn "no file named figcraft-cli found under $DEST — install is UNVERIFIED."
  warn "Inspect the extracted tree; if the CLI has another name/path, set FIGCRAFT_CLI to it."
  FAILURES=$((FAILURES + 1))
fi

# --- 6. Smoke-test tools -------------------------------------------------------
shopt -s nullglob
TOOLS=("$ROOT"/tools/*.py)
shopt -u nullglob
if [ "${#TOOLS[@]}" -eq 0 ]; then
  warn "no tools/*.py present yet — skipping tool smoke test (UNVERIFIED until tools land)."
else
  for tool in "${TOOLS[@]}"; do
    if [ "$DRY_RUN" -eq 1 ]; then
      plan "run: python3 $tool --help"
    elif SMOKE_OUT="$(python3 "$tool" --help 2>&1)"; then
      log "ok: python3 tools/$(basename "$tool") --help"
    else
      # A smoke failure is a kit tool bug, NOT a fetch failure —
      # say so, and show the output (Grok host Phase 1: four tools
      # treated --help as a path and a healthy install read as
      # degraded fetches).
      warn "SMOKE FAIL (kit tool bug, not a fetch failure): python3 tools/$(basename "$tool") --help"
      printf '%s\n' "$SMOKE_OUT" | head -n 5 | sed 's/^/    /' >&2
      SMOKE_FAILURES=$((SMOKE_FAILURES + 1))
      FAILURES=$((FAILURES + 1))
    fi
  done
fi

# --- 6b. Generated mirrors + catalog check -------------------------------------
# Canonical skills/ -> .agents/.claude/.grok mirrors (committed; this
# re-syncs after local canonical edits and proves idempotency).
if [ "$DRY_RUN" -eq 1 ]; then
  plan "run: python3 tools/generate_mirrors.py --check (mirror drift gate)"
  plan "run: python3 tools/skill_catalog_check.py --fixtures"
else
  if python3 "$ROOT/tools/generate_mirrors.py"; then
    log "ok: skill mirrors generated from canonical skills/."
  else
    warn "mirror generation FAILED."
    FAILURES=$((FAILURES + 1))
  fi
  if python3 "$ROOT/tools/skill_catalog_check.py" --fixtures >/dev/null; then
    log "ok: skill catalog check passed."
  else
    warn "skill catalog check FAILED — run tools/skill_catalog_check.py to see why."
    FAILURES=$((FAILURES + 1))
  fi
fi

# --- 7. Third-party skills (ALL fetch-on-install, pinned) ---------------------
# Includes Emil Kowalski motion skills + framework skills (shadcn/Tailwind
# default; KIT_FRAMEWORK_SKILLS=unocss,daisyui,bootstrap for opt-in tiers).
# Kit rule: no third-party skill is committed to this repo. Fetches warn
# on failure instead of killing the install; affected skills are then
# UNVERIFIED until their fetch succeeds.
# Census delta report (read-only): what this profile would pull vs
# what the agent already has. Conflict = warn, never silent pull.
if [ "$DRY_RUN" -eq 1 ]; then
  plan "run: python3 tools/skill_census.py . --profile=$PROFILE (delta: pull vs already-have, tokens saved)"
elif [ "$QUIET" -eq 0 ]; then
  python3 "$ROOT/tools/skill_census.py" "$ROOT" --profile="$PROFILE" \
    || warn "skill census reported a conflict for profile $PROFILE — resolve the recorded decision before relying on fetched skills"
fi
FETCH_ARGS=(--profile="$PROFILE")
[ "$FROZEN" -eq 1 ] && FETCH_ARGS+=(--frozen)
[ -n "$FRAMEWORKS" ] && FETCH_ARGS+=(--frameworks="$FRAMEWORKS")
[ -n "$EXTRAS" ] && FETCH_ARGS+=(--extras="$EXTRAS")
for FETCH in fetch-third-party-skills.sh fetch-logo-design-skill.sh; do
  FETCH_PATH="$ROOT/tools/$FETCH"
  if [ -x "$FETCH_PATH" ]; then
    if [ "$DRY_RUN" -eq 1 ]; then
      plan "run: $FETCH_PATH --dry-run ${FETCH_ARGS[*]} (third-party skills, pinned commits)"
      if [ "$FETCH" = "fetch-logo-design-skill.sh" ]; then
        "$FETCH_PATH" --dry-run --profile="$PROFILE" $([ "$FROZEN" -eq 1 ] && echo --frozen) || FAILURES=$((FAILURES + 1))
      else
        "$FETCH_PATH" --dry-run "${FETCH_ARGS[@]}" || FAILURES=$((FAILURES + 1))
      fi
    elif { [ "$FETCH" = "fetch-logo-design-skill.sh" ] && "$FETCH_PATH" --profile="$PROFILE" $([ "$FROZEN" -eq 1 ] && echo --frozen); } || { [ "$FETCH" != "fetch-logo-design-skill.sh" ] && "$FETCH_PATH" "${FETCH_ARGS[@]}"; }; then
      log "ok: $FETCH complete."
    else
      warn "$FETCH FAILED — affected third-party skills are UNVERIFIED;"
      warn "kit-original skills still work. Re-run tools/$FETCH manually."
      FAILURES=$((FAILURES + 1))
    fi
  else
    warn "tools/$FETCH missing/not executable — third-party skills UNVERIFIED."
    FAILURES=$((FAILURES + 1))
  fi
done

# --- 7b. Optional ArtCraft apps (agent-decided, never default profile) -----
# Agent runs this fetch without asking when artcraft_decide.py job
# criteria are met; human pick is design/budget/licence only.
if [ -n "$ARTCRAFT" ]; then
  if [ "$DRY_RUN" -eq 1 ]; then
    "$ROOT/tools/fetch-artcraft-apps.sh" --dry-run --apps="$ARTCRAFT" || FAILURES=$((FAILURES + 1))
  elif "$ROOT/tools/fetch-artcraft-apps.sh" --apps="$ARTCRAFT"; then
    log "ok: ArtCraft apps ($ARTCRAFT) fetched+verified into ./apps/."
  else
    warn "ArtCraft app fetch FAILED — apps UNVERIFIED; kit still works without them."
    FAILURES=$((FAILURES + 1))
  fi
fi

# --- 7c. MCP automation roots: per-folder stamp --------------------------------
# Configs launch tools/figcraft-mcp.sh, which derives absolute roots
# from its own location (never "." — F-005 stale-folder roots).
# Regenerate the per-folder stamp on every install so a moved/copied
# kit is detected by agent_doctor/mcp_roots until reinstalled here.
if [ "$DRY_RUN" -eq 1 ]; then
  plan "run: python3 tools/mcp_roots.py --write --root $ROOT (per-folder MCP root stamp)"
elif python3 "$ROOT/tools/mcp_roots.py" --write --root "$ROOT"; then
  log "ok: MCP automation roots = $ROOT (wrapper-derived, stamp regenerated)."
else
  warn "MCP root stamp/check FAILED — run python3 tools/mcp_roots.py --check"
  FAILURES=$((FAILURES + 1))
fi

# --- 7d. Kit version/session stamp ---------------------------------------------
# Fingerprint this install so a session started before a kit update is
# detected STALE (tools/session_start.py) instead of reporting missing
# tools as UNVERIFIED. Restart the agent session after install/update.
if [ "$DRY_RUN" -eq 1 ]; then
  plan "run: python3 tools/session_start.py --stamp --root $ROOT (kit version/session stamp)"
elif python3 "$ROOT/tools/session_start.py" --stamp --root "$ROOT" >/dev/null; then
  log "ok: kit version/session stamp written (.kit-session.json); restart agent session here."
else
  warn "session stamp FAILED — run python3 tools/session_start.py --stamp"
  FAILURES=$((FAILURES + 1))
fi

# --- 8. Fonts + next steps ------------------------------------------------------
log ""
if [ "$FAILURES" -gt 0 ]; then
  FETCH_FAILURES=$((FAILURES - SMOKE_FAILURES))
  [ "$FETCH_FAILURES" -gt 0 ] && warn "DEGRADED: $FETCH_FAILURES fetch/check step(s) failed — affected skills are UNVERIFIED/degraded until re-run; see warnings above."
  [ "$SMOKE_FAILURES" -gt 0 ] && warn "SMOKE: $SMOKE_FAILURES tool --help failure(s) — kit tool bug(s), not fetch failures; tools must exit 0 on --help."
fi
log "Fonts — one contract: Inter (shipped with FigCraft) + host Arabic default."
log "  IBM Plex Sans/Arabic are OPT-IN only (typography gate pick), never assumed:"
log "    brew install --cask font-ibm-plex-sans font-ibm-plex-sans-arabic  # macOS"
log "    or https://fonts.google.com/specimen/IBM+Plex+Sans (+Arabic) via OS font manager"
log "  This script installs no fonts. See README Fonts / LICENSES.md (OFL)."
if [ "$WITH_DATA" -eq 1 ]; then
  plan "create .venv + pip install $PIP_DUCKDB (data_export Parquet route)"
  if [ "$DRY_RUN" -eq 0 ]; then
    python3 -m venv "$ROOT/.venv" && "$ROOT/.venv/bin/pip" install -q "$PIP_DUCKDB" \
      && log "ok: duckdb in .venv (tools/data_export.py --fixtures)" \
      || { warn "duckdb install failed — data_export fails closed with this command"; FAILURES=$((FAILURES+1)); }
  fi
fi
if [ "$WITH_DEPS" -eq 1 ]; then
  plan "create .venv + pip install $PIP_PROOF_DEPS + playwright install chromium (proof deps)"
  if [ "$DRY_RUN" -eq 0 ]; then
    python3 -m venv "$ROOT/.venv" && "$ROOT/.venv/bin/pip" install -q $PIP_PROOF_DEPS \
      && "$ROOT/.venv/bin/playwright" install chromium \
      && log "ok: proof deps in .venv (tools/render.py check)" \
      || { warn "proof deps install failed — render.py fails closed with this command"; FAILURES=$((FAILURES+1)); }
  fi
elif [ "$PROFILE" = "marketing-site" ]; then
  log "Proof deps OPTED OUT (--no-deps) for marketing-site: proof_sheet.py"
  log "  still writes a pure-stdlib PNG sheet, but render.py/Arabic proof"
  log "  need Pillow+Playwright+Chromium+fontTools and fail closed without."
  log "  Re-run without --no-deps (marketing-site implies --with-deps), or:"
  log "  python3 -m venv .venv && .venv/bin/pip install $PIP_PROOF_DEPS && .venv/bin/playwright install chromium"
elif [ "$PROFILE" = "marketing" ]; then
  log "Arabic/proof deps: re-run with --with-deps (.venv: Pillow+Playwright+Chromium+fontTools),"
  log "  or: python3 -m venv .venv && .venv/bin/pip install $PIP_PROOF_DEPS && .venv/bin/playwright install chromium"
  log "  Then: python3 tools/render.py check. Neither route = UNVERIFIED, fail-closed."
fi

if [ "$OS" = "Darwin" ]; then
  log ""
  log "macOS GUI (optional, manual install — this script does not mount .dmg files):"
  log "  $BASE_URL/$MAC_GUI_ASSET"
  log "  SHA-256: $MAC_GUI_SHA256"
  log "  Verify after download: shasum -a 256 $MAC_GUI_ASSET"
fi

log ""
log "Next steps:"
log "  1. Exa research (optional): cp .env.example .env  then set EXA_API_KEY"
log "     in .env, or export EXA_API_KEY in your shell. Never commit .env."
if [ -n "$CLI_PATH" ]; then
  log "  2. Agents use the stable path ./figcraft/bin/figcraft-cli (configs already point there; FIGCRAFT_CLI overrides)."
else
  log "  2. After a real install, export FIGCRAFT_CLI to the figcraft-cli path"
  log "     this script prints; configs point at ./figcraft/bin/figcraft-cli, which install links."
fi
log "  3. Open this folder in any harness: Grok Build (MCP: .grok/config.toml),"
log "     Claude Code, Cursor (.cursor/mcp.json), Codex, OpenCode (opencode.json),"
log "     Gemini CLI, or Muse — install first, then NEW session in this folder"
log "  4. Have the agent read AGENTS.md first, then the relevant skill in"
log "     skills/ (canonical; .agents=cross-client, .claude/.grok mirrors) before work."
log "  5. ComfyUI is optional and local-only (http://127.0.0.1:8188, no MCP"
log "     assumed). Qwen-Image 2.1 is non-commercial: exploration only."
log "     See LICENSES.md before generating anything that might ship."

if [ "$DRY_RUN" -eq 1 ]; then
  log ""
  log "Dry run complete: nothing was downloaded, created, or extracted."
fi

if [ "$FAILURES" -gt 0 ]; then
  warn "$FAILURES check(s) failed or unverified — see warnings above."
  [ "$QUIET" -eq 1 ] && printf 'install: profile=%s dry-run=%s failures=%s (details: rerun without --quiet)\n' "$PROFILE" "$DRY_RUN" "$FAILURES" || true
  exit 1
fi
log "Done."
[ "$QUIET" -eq 1 ] && printf 'install: ok profile=%s dry-run=%s figcraft=%s next: read AGENTS.md\n' "$PROFILE" "$DRY_RUN" "${CLI_PATH:-./figcraft/bin/figcraft-cli}" || true
