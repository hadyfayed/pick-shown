#!/usr/bin/env bash
# fetch-logo-design-skill.sh — vendor kaankiziltug/logo-design-skill
# (MIT) into this kit at a pinned commit.
#
# Why fetch-on-install instead of committing the files: the upstream
# skill is ~24MB, mostly a 1,432-logo reference library whose logos are
# trademarks of their owners and explicitly NOT under the repo's MIT
# licence (see upstream TRADEMARKS.md). The kit therefore does not
# redistribute them; this script fetches the pinned revision from the
# official repo onto your machine, verifies the commit, and installs
# the skill folder into every generated mirror (.agents/.claude/.grok).
# Fetched trees are gitignored. Nested vendor SKILL.md installs as
# RULES.md so harness discovery cannot register it as a project skill.
#
# Library logos are STUDY-ONLY reference: never copy, trace, imitate,
# or ship them. See LICENSES.md.
#
# This script never runs upstream code. Inspect upstream scripts
# yourself before running any of them.
#
# Usage: tools/fetch-logo-design-skill.sh [--dry-run] [--profile=NAME] [--frozen]
set -euo pipefail

REPO_URL="https://github.com/kaankiziltug/logo-design-skill.git"
PINNED_COMMIT="9e92d677c1c4b971c13f492d62d81a3de7d27442"

DRY_RUN=0
FROZEN=0
PROFILE="${KIT_PROFILE:-all}"
for arg in "$@"; do
  case "$arg" in
    --dry-run) DRY_RUN=1 ;;
    --quiet) KIT_QUIET=1 ;;
    --frozen) FROZEN=1 ;;
    --profile=*) PROFILE="${arg#--profile=}" ;;
    -h|--help)
      echo "Usage: tools/fetch-logo-design-skill.sh [--dry-run] [--profile=NAME] [--frozen]"
      echo "Fetches kaankiziltug/logo-design-skill @ ${PINNED_COMMIT}"
      echo "into vendor/ and installs fetched skill under canonical wrapper vendor/ in every mirror"
      echo "(.agents/.claude/.grok skills/logo-design/vendor/kaankiziltug/logo-design). --frozen verifies"
      exit 0
      ;;
    *) echo "error: unknown argument: $arg" >&2; exit 2 ;;
  esac
done

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
VENDOR="$ROOT/vendor/logo-design-skill"
SRC="$VENDOR/skills/logo-design"

QUIET="${KIT_QUIET:-0}"
log()  { [ "$QUIET" = 1 ] || printf '%s\n' "$*"; }
die()  { printf 'error: %s\n' "$*" >&2; exit 1; }
plan() {
  [ "$QUIET" = 1 ] && return 0
  if [ "$DRY_RUN" -eq 1 ]; then printf '[dry-run] would %s\n' "$*";
  else printf '%s\n' "$*"; fi
}

command -v git >/dev/null 2>&1 || die "git not found — install it first."
if ! python3 "$ROOT/tools/skills_lock.py" profile-includes "$PROFILE" kaankiziltug-logo-design; then
  log "kaankiziltug-logo-design: not in profile '$PROFILE', skipped."
  exit 0
fi

log "logo-design-skill (kaankiziltug, MIT) — pinned ${PINNED_COMMIT}"
log "Repo:   $REPO_URL"
log "Vendor: $VENDOR (gitignored; library logos are trademark study-only)"

# --- Fetch pinned revision ---------------------------------------------------
if [ -d "$VENDOR/.git" ]; then
  CURRENT="$(git -C "$VENDOR" rev-parse HEAD)"
  if [ "$CURRENT" = "$PINNED_COMMIT" ]; then
    log "ok: already fetched at pinned commit — skipping clone."
  else
    die "vendor copy is at $CURRENT, expected $PINNED_COMMIT.
Refusing to delete or overwrite it. Move $VENDOR aside yourself, then re-run."
  fi
else
  plan "git clone $REPO_URL $VENDOR"
  plan "git -C $VENDOR checkout --detach $PINNED_COMMIT"
  plan "verify HEAD == $PINNED_COMMIT"
  if [ "$DRY_RUN" -eq 0 ]; then
    mkdir -p "$ROOT/vendor"
    git clone "$REPO_URL" "$VENDOR"
    git -C "$VENDOR" checkout --detach "$PINNED_COMMIT"
    CURRENT="$(git -C "$VENDOR" rev-parse HEAD)"
    [ "$CURRENT" = "$PINNED_COMMIT" ] || die "commit mismatch: got $CURRENT"
    log "ok: fetched and verified pinned commit."
  fi
fi

hide_vendor_skill() {
  # SKILL.md -> RULES.md (idempotent). Discovery pollution: a nested
  # vendor SKILL.md registers as a standalone project skill.
  [ "$DRY_RUN" -eq 1 ] && return 0
  local dest="$1"
  if [ -f "$dest/SKILL.md" ]; then
    mv -f "$dest/SKILL.md" "$dest/RULES.md"
  fi
}

# --- Install skill folder into every mirror -----------------------------------
for dest in "$ROOT/.agents/skills/logo-design/vendor/kaankiziltug/logo-design" "$ROOT/.claude/skills/logo-design/vendor/kaankiziltug/logo-design" "$ROOT/.grok/skills/logo-design/vendor/kaankiziltug/logo-design"; do
  if [ -d "$dest/scripts" ]; then
    # Kits up to v0.18.0 copied upstream scripts/ here. Move them out of
    # the agent-loaded tree (never delete: may hold local edits), then
    # reinstall so LOCAL-OVERRIDES.md names the kit tools instead.
    old="$ROOT/vendor/logo-design-old-scripts/$(date +%Y%m%d%H%M%S)-$(basename "${dest%%/skills/*}")"
    plan "move $dest/scripts -> $old, then reinstall"
    if [ "$DRY_RUN" -eq 0 ]; then
      mkdir -p "$(dirname "$old")"
      mv "$dest/scripts" "$old"
      rm -f "$dest/.pinned-commit"
    fi
  fi
  if { [ -f "$dest/RULES.md" ] || [ -f "$dest/SKILL.md" ]; } \
     && [ -f "$dest/.pinned-commit" ] \
     && grep -qx "$PINNED_COMMIT" "$dest/.pinned-commit"; then
    hide_vendor_skill "$dest"
    log "ok: $dest already installed at pinned commit."
    continue
  fi
  plan "copy $SRC -> $dest as RULES.md without upstream scripts/ (plus LICENSE, TRADEMARKS.md, LOCAL-OVERRIDES.md)"
  if [ "$DRY_RUN" -eq 0 ]; then
    [ -d "$SRC" ] || die "upstream skill folder missing: $SRC"
    mkdir -p "$dest"
    # Rules and reference library only: upstream scripts/ stay out of
    # every folder an agent loads (AGENTS.md supply-chain fence).
    (cd "$SRC" && find . -mindepth 1 -maxdepth 1 ! -name scripts \
      -exec cp -R {} "$dest/" \;)
    hide_vendor_skill "$dest"
    cp "$VENDOR/LICENSE" "$dest/LICENSE"
    cp "$VENDOR/TRADEMARKS.md" "$dest/TRADEMARKS.md"
    printf '%s\n' "$PINNED_COMMIT" > "$dest/.pinned-commit"
    cat > "$dest/LOCAL-OVERRIDES.md" <<'EOF'
# Local overrides — read before using this vendored skill

Vendored from kaankiziltug/logo-design-skill (MIT, pinned commit in
`.pinned-commit`). Upstream LICENSE and TRADEMARKS.md are alongside.

1. **Selection rule supersedes upstream pre-selection.** Upstream builds
   3 concepts and recommends one at a checkpoint. In this kit: generate
   volume, fair-test ALL strong variants (equal treatment, neutral
   order, numbered options), state any recommendation labelled as
   recommendation only, and refine/commit only after the user picks.
   Agent kills only technical failures (illegible, licence-blocked,
   broken geometry), never taste. The upstream checkpoint idea (stop,
   user picks, kit only after pick) is kept and strengthened.
2. **Library logos are trademark study-only.** The 1,432-logo library is
   NOT under MIT. Study construction/category conventions; never copy,
   trace, imitate, or ship them.
3. **Our pipeline complements upstream.** Generation exploration +
   tracing our OWN exploration (ownable), redraw/VTracer with IoU
   measurement, and the segment family system (see `svg-icon-logo`
   skill) sit alongside upstream's library/audit/test-sheet process.
   Success is great SVGs from prompts, using whatever tools help.
4. **Upstream `scripts/` are not installed** (rules-only fence).
   Where RULES.md calls one, use the kit's own tool: `svg-lint.py`
   and `logo-audit.py` (`svg-icon-logo/bin/`) for the audit,
   `tools/mark_sheet.py` for test sheets, `tools/render.py shot` for
   PNGs. Library search = browse the reference folders directly.
EOF
    log "ok: installed $dest"
  fi
done

# Same gate as fetch-third-party-skills.sh, which runs before this
# script and so never saw this tree: doctor failed every fresh install.
if [ "$DRY_RUN" -eq 1 ]; then
  plan "skills_lock.py script-gate --only kaankiziltug-logo-design (unapproved script files die the install)"
else
  python3 "$ROOT/tools/skills_lock.py" script-gate --only kaankiziltug-logo-design \
    || die "script gate failed — the installed logo-design tree carries unapproved code; do not run it (references/skill-budget.md)"
fi

log ""
if [ "$FROZEN" -eq 1 ]; then
  if [ "$DRY_RUN" -eq 1 ]; then
    plan "verify logo-design tree against skills-lock.json (skills_lock.py verify --frozen --profile=$PROFILE)"
    if ! python3 "$ROOT/tools/skills_lock.py" verify --frozen --only kaankiziltug-logo-design; then
      die "frozen WOULD FAIL (dry-run): hash unrecorded or tree missing — normal install, review, then tools/skills_lock.py record"
    fi
  else
    python3 "$ROOT/tools/skills_lock.py" verify --frozen --only kaankiziltug-logo-design \
      || die "frozen verify failed — see references/pin-bump-review.md"
  fi
fi
log "Done. Canonical wrapper skills/logo-design; fetched vendor under skills/logo-design/vendor/kaankiziltug/logo-design in every mirror."
log "Read LOCAL-OVERRIDES.md in the skill folder before first use."
[ "$DRY_RUN" -eq 1 ] && log "Dry run complete: nothing was fetched or copied."
[ "$QUIET" = 1 ] && printf 'fetch-logo-design: ok profile=%s dry-run=%s (read LOCAL-OVERRIDES.md before use)\n' "$PROFILE" "$DRY_RUN" || true
