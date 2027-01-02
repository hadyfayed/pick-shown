#!/usr/bin/env bash
# fetch-third-party-skills.sh — fetch ALL third-party skill material at
# install time, at pinned commits. Kit rule (hady, 2026-12-20): no
# third-party skill is committed to this repo; install fetches it.
#
# Composite kit skills (design-review, copywriting-voice,
# brand-identity, motion-design, css-frameworks) are kit-original
# wrappers; their upstream rules land in each skill's vendor/ subtree
# (gitignored) in every generated mirror (.agents, .claude, .grok);
# canonical skills/ stays third-party-free. logo-design has its
# own fetch script (trademark library); install.sh runs both.
#
# Framework skills (css-frameworks): Tier 1 chosen stack (shadcn
# official + Tailwind via Lombiq) fetched by default. Tier 2
# alternatives (unocss, daisyui, bootstrap) are opt-in only, to avoid
# trigger collisions: --frameworks=unocss,daisyui,bootstrap or
# KIT_FRAMEWORK_SKILLS=unocss,daisyui,bootstrap. Emil Kowalski motion
# skills fetch into motion-design/vendor/emilkowalski/.
#
# Rules-only: only *.md / *.yaml / *.yml are copied out of upstream
# skill folders (no scripts, no evals). Upstream code is never
# executed. Licences travel with the fetched material; see LICENSES.md.
# Nested vendor SKILL.md files are installed as RULES.md: harness
# skill discovery recurses into .grok/skills/*/vendor/** (Grok host
# 2026-12-20: 8 better-* registered as project skills, 45 vs 37),
# and vendor rules must only load through their kit wrapper.
#
# Profiles (profiles.json): --profile=core|design|marketing|motion|all
# (default all) selects which sources fetch. Census first (KIT-081
# A5/A6): tools/skill_census.py --profile emits the delta; a vendor
# entry whose upstream skill the agent already has (global/project
# root) is skipped with reason — wrapper LOCAL-OVERRIDES applies —
# instead of fetching a second copy. --frozen disables the skip
# (frozen verifies installed trees). --frozen verifies installed
# trees against skills-lock.json computedHash after fetching (fails
# closed while a hash is unrecorded; see references/pin-bump-review.md).
#
# Usage: tools/fetch-third-party-skills.sh [--dry-run] [--profile=NAME] [--frozen]
set -euo pipefail

DRY_RUN=0
FROZEN=0
PROFILE="${KIT_PROFILE:-all}"
FRAMEWORKS="${KIT_FRAMEWORK_SKILLS:-}"
EXTRAS="${KIT_EXTRAS:-}"
STACKS="${KIT_STACKS:-}"
for arg in "$@"; do
  case "$arg" in
    --dry-run) DRY_RUN=1 ;;
    --quiet) KIT_QUIET=1 ;;
    --frozen) FROZEN=1 ;;
    --profile=*) PROFILE="${arg#--profile=}" ;;
    --frameworks=*) FRAMEWORKS="${arg#--frameworks=}" ;;
    --extras=*) EXTRAS="${arg#--extras=}" ;;
    --stacks=*) STACKS="${arg#--stacks=}" ;;
    -h|--help)
      echo "Usage: tools/fetch-third-party-skills.sh [--dry-run] [--profile=core|design|marketing|motion|all] [--frozen] [--frameworks=unocss,daisyui,bootstrap] [--stacks=panda-ark,angular,sveltekit,react-router,nuxt,next,astro] [--extras=iconflow,deck,seamproof,uxui,snapshot,animotion,superpowers,icm]"
      echo "Fetches pinned third-party skill rules into vendor/ subtrees"
      echo "of design-review, copywriting-voice, brand-identity,"
      echo "motion-design (Emil Kowalski), css-frameworks (shadcn +"
      echo "Tailwind by default; UnoCSS/DaisyUI/Bootstrap opt-in via"
      echo "--frameworks= or KIT_FRAMEWORK_SKILLS). All mirrors"
      echo "(.agents/.claude/.grok). Rules-only, no code run."
      exit 0
      ;;
    *) echo "error: unknown argument: $arg" >&2; exit 2 ;;
  esac
done
want_framework() { case ",$FRAMEWORKS," in *",$1,"*) return 0 ;; *) return 1 ;; esac; }
want_extra() { case ",$EXTRAS," in *",$1,"*) return 0 ;; *) return 1 ;; esac; }
want_stack() { case ",$STACKS," in *",$1,"*) return 0 ;; *) return 1 ;; esac; }
# in_profile <lock-entry-id> — profiles.json via skills_lock.py
in_profile() {
  python3 "$ROOT/tools/skills_lock.py" profile-includes "$PROFILE" "$1"
}

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
QUIET="${KIT_QUIET:-0}"
log()  { [ "$QUIET" = 1 ] || printf '%s\n' "$*"; }
die()  { printf 'error: %s\n' "$*" >&2; exit 1; }
plan() {
  [ "$QUIET" = 1 ] && return 0
  if [ "$DRY_RUN" -eq 1 ]; then printf '[dry-run] would %s\n' "$*";
  else printf '%s\n' "$*"; fi
}
command -v git >/dev/null 2>&1 || die "git not found — install it first."

# entry <lock-id> — sets SKIP for the following fetch/install pair when
# the source is outside the selected install profile.
SKIP=0
CENSUS_SKIP=""
entry() {
  if ! in_profile "$1"; then
    SKIP=1; log "$1: not in profile '$PROFILE', skipped."
  elif [ "$FROZEN" -eq 0 ]; then
    case ",$CENSUS_SKIP," in
      *",$1,"*) SKIP=1
        log "$1: census use-existing (upstream already available) — fetch skipped, wrapper LOCAL-OVERRIDES applies." ;;
      *) SKIP=0 ;;
    esac
  else SKIP=0; fi
}
# Census delta for this profile (offline, read-only): vendor ids
# whose upstream skill already exists outside the kit mirrors.
if [ "$FROZEN" -eq 0 ] && [ -f "$ROOT/tools/skill_census.py" ]; then
  CENSUS_SKIP="$(python3 "$ROOT/tools/skill_census.py" "$ROOT" \
      --profile="$PROFILE" --json 2>/dev/null | python3 -c '
import json,sys
try: d=json.load(sys.stdin)
except Exception: d={}
print(",".join(v["id"] for v in d.get("vendor",[])
      if v.get("decision")=="use-existing"
      and str(v.get("reason","")).startswith("upstream")))' \
    || true)"
  [ -n "$CENSUS_SKIP" ] && log "census: skipping already-have vendor: $CENSUS_SKIP"
fi

# gate_vendor <vendor-name> [skill-folder...] — pre-install security
# gate (tools/skill_budget.py --gate --rules-only). CRITICAL blocks
# (exit 2); HIGH prints file:line, never blocks. Prefer gating the
# skill folders about to be copied — not the whole upstream tree
# (sibling skills with CRITICAL docs/scripts must not block a clean
# rules-only install). --rules-only matches install_rules (md/yaml only).
gate_vendor() {
  [ "$SKIP" -eq 1 ] && return 0
  local name="$1"; shift
  local targets=() rel out rc
  if [ "$#" -gt 0 ]; then
    for rel in "$@"; do
      if [ -d "$ROOT/vendor/$name/$rel" ]; then
        targets+=("$ROOT/vendor/$name/$rel")
      elif [ -d "$ROOT/vendor/$name/skills/$rel" ]; then
        targets+=("$ROOT/vendor/$name/skills/$rel")
      else
        # fall back to find_skill_dir once vendor is present
        targets+=("$ROOT/vendor/$name")
        break
      fi
    done
  else
    targets+=("$ROOT/vendor/$name")
  fi
  [ "$DRY_RUN" -eq 1 ] && { plan "skill_budget.py --gate --rules-only ${targets[*]} (CRITICAL blocks)"; return 0; }
  for rel in "${targets[@]}"; do
    out="$(python3 "$ROOT/tools/skill_budget.py" --rules-only --gate="$rel" 2>&1)" && rc=0 || rc=$?
    log "$out"
    [ "$rc" -eq 2 ] && die "skill_budget CRITICAL in $rel — install blocked; review file:line above, pin bump is human diff review (references/pin-bump-review.md)."
    [ "$rc" -eq 0 ] || die "skill_budget gate failed rc=$rc for $rel"
  done
}

# fetch_repo <vendor-name> <repo-url> <pinned-commit>
fetch_repo() {
  [ "$SKIP" -eq 1 ] && return 0
  local name="$1" url="$2" pin="$3" dest="$ROOT/vendor/$1"
  log "$name — pinned $pin"
  log "  repo: $url"
  if [ -d "$dest/.git" ]; then
    local current
    current="$(git -C "$dest" rev-parse HEAD)"
    if [ "$current" = "$pin" ]; then
      log "  ok: already fetched at pinned commit."
      return 0
    fi
    die "vendor/$name is at $current, expected $pin. Move it aside yourself, then re-run."
  fi
  plan "git clone $url vendor/$name && checkout --detach $pin && verify HEAD"
  if [ "$DRY_RUN" -eq 0 ]; then
    mkdir -p "$ROOT/vendor"
    git clone --quiet "$url" "$dest"
    git -C "$dest" checkout --quiet --detach "$pin"
    [ "$(git -C "$dest" rev-parse HEAD)" = "$pin" ] || die "commit mismatch for $name"
    log "  ok: fetched and verified."
  fi
}

# fetch_repo_sparse <vendor-name> <repo-url> <pinned-commit> <path...>
# For large framework repos: blobless clone + sparse checkout of the
# skill subtree only. Same pin verification as fetch_repo.
fetch_repo_sparse() {
  [ "$SKIP" -eq 1 ] && return 0
  local name="$1" url="$2" pin="$3" dest="$ROOT/vendor/$1"; shift 3
  log "$name — pinned $pin (sparse: $*)"
  log "  repo: $url"
  if [ -d "$dest/.git" ]; then
    local current
    current="$(git -C "$dest" rev-parse HEAD)"
    if [ "$current" = "$pin" ]; then
      log "  ok: already fetched at pinned commit."
      return 0
    fi
    die "vendor/$name is at $current, expected $pin. Move it aside yourself, then re-run."
  fi
  plan "git clone --filter=blob:none --no-checkout $url vendor/$name && sparse-checkout $* && checkout --detach $pin && verify HEAD"
  if [ "$DRY_RUN" -eq 0 ]; then
    mkdir -p "$ROOT/vendor"
    git clone --quiet --filter=blob:none --no-checkout "$url" "$dest"
    git -C "$dest" sparse-checkout init --cone
    git -C "$dest" sparse-checkout set "$@"
    git -C "$dest" checkout --quiet --detach "$pin"
    [ "$(git -C "$dest" rev-parse HEAD)" = "$pin" ] || die "commit mismatch for $name"
    log "  ok: fetched (sparse) and verified."
  fi
}

# find_skill_dir <vendor-name> <skill-folder-name> — shortest path with SKILL.md
find_skill_dir() {
  local base="$ROOT/vendor/$1" want="$2" best="" d
  while IFS= read -r d; do
    [ -f "$d/SKILL.md" ] || continue
    if [ -z "$best" ] || [ "${#d}" -lt "${#best}" ]; then best="$d"; fi
  done <<EOF
$(find "$base" -type d -name "$want" 2>/dev/null)
EOF
  [ -n "$best" ] || die "skill folder '$want' not found in vendor/$1 — upstream layout changed; re-check pin."
  printf '%s\n' "$best"
}

# copy_rules <src-dir> <dest-dir> — markdown/yaml only, no evals/scripts.
# SKILL.md -> RULES.md so recursive harness discovery cannot register
# vendor rules as standalone project skills (wrapper loads them).
copy_rules() {
  local src="$1" dest="$2" f rel
  mkdir -p "$dest"
  while IFS= read -r f; do
    rel="${f#"$src"/}"
    case "$(basename "$rel")" in
      SKILL.md) rel="$(dirname "$rel")/RULES.md" ;;
    esac
    mkdir -p "$dest/$(dirname "$rel")"
    cp "$f" "$dest/$rel"
  done <<EOF
$(find "$src" -type f \( -name '*.md' -o -name '*.yaml' -o -name '*.yml' \) \
    ! -path '*/evals/*' ! -path '*/scripts/*' 2>/dev/null)
EOF
}

# install_rules <vendor-name> <pin> <kit-skill> <vendor-subpath> <skill...>
# Copies each named upstream skill folder rules-only into
# <mirror>/skills/<kit-skill>/vendor/<vendor-subpath>/<skill> (all mirrors),
# plus upstream LICENSE (and THIRD_PARTY_NOTICES.md if present).
# hide_vendor_skills <dest> — migrate pre-fix installs: rename any
# nested vendor SKILL.md to RULES.md in place (idempotent).
hide_vendor_skills() {
  [ "$DRY_RUN" -eq 1 ] && return 0
  local f
  find "$1" -name SKILL.md -type f 2>/dev/null | while IFS= read -r f; do
    mv -f "$f" "$(dirname "$f")/RULES.md"
  done
}

install_rules() {
  [ "$SKIP" -eq 1 ] && return 0
  local vname="$1" pin="$2" kit="$3" sub="$4"; shift 4
  local mirror dest skill src
  # Dry-run: plan only — vendor trees are not fetched, so find_skill_dir
  # / skill_budget must not run (CI has no vendor/).
  if [ "$DRY_RUN" -eq 1 ]; then
    plan "skill_budget.py --rules-only --gate vendor/$vname (per skill: $*)"
    plan "install rules-only $* -> .agents|.claude|.grok/skills/$kit/vendor/$sub/"
    return 0
  fi
  # Gate each skill about to be copied (rules-only), not the whole
  # upstream vendor tree — sibling CRITICAL docs must not block.
  local out rc g
  for skill in "$@"; do
    src="$(find_skill_dir "$vname" "$skill")"
    out="$(python3 "$ROOT/tools/skill_budget.py" --rules-only --gate="$src" 2>&1)" && rc=0 || rc=$?
    log "$out"
    [ "$rc" -eq 2 ] && die "skill_budget CRITICAL in $src — install blocked; review file:line above, pin bump is human diff review (references/pin-bump-review.md)."
    [ "$rc" -eq 0 ] || die "skill_budget gate failed rc=$rc for $src"
  done
  for mirror in .agents .claude .grok; do
    dest="$ROOT/$mirror/skills/$kit/vendor/$sub"
    if [ -f "$dest/.pinned-commit" ] && grep -qx "$pin" "$dest/.pinned-commit"; then
      hide_vendor_skills "$dest"
      log "  ok: $mirror/skills/$kit/vendor/$sub already installed at pin."
      continue
    fi
    plan "install rules-only $* -> $mirror/skills/$kit/vendor/$sub/ (+ LICENSE, LOCAL-OVERRIDES.md)"
    if [ "$DRY_RUN" -eq 0 ]; then
      case "$dest" in */skills/*/vendor/*) rm -rf "$dest" ;; *) die "refusing clean of unexpected dest $dest" ;; esac
      mkdir -p "$dest"
      for skill in "$@"; do
        src="$(find_skill_dir "$vname" "$skill")"
        copy_rules "$src" "$dest/$skill"
        # skill-level licence travels too (e.g. iconflow CC-BY-SA
        # differs from repo-root Apache tool licence)
        slic="$(find "$src" -maxdepth 1 -iname 'license*' -type f 2>/dev/null | LC_ALL=C sort | head -n 1)"
        [ -n "$slic" ] && cp "$slic" "$dest/$skill/LICENSE"
      done
      local lic
      lic="$(find "$ROOT/vendor/$vname" -maxdepth 1 -iname 'license*' -type f 2>/dev/null | LC_ALL=C sort | head -n 1)"
      [ -n "$lic" ] && cp "$lic" "$dest/LICENSE"
      local notices
      notices="$(find "$ROOT/vendor/$vname" -maxdepth 3 -name 'THIRD_PARTY_NOTICES.md' 2>/dev/null | head -n 1)"
      [ -n "$notices" ] && cp "$notices" "$dest/THIRD_PARTY_NOTICES.md"
      hide_vendor_skills "$dest"
      printf '%s\n' "$pin" > "$dest/.pinned-commit"
      cat > "$dest/LOCAL-OVERRIDES.md" <<EOF
# Fetched third-party rules — read the kit wrapper first

Fetched at install time from vendor/$vname at pinned commit $pin
(see LICENSE alongside; kit rule: third-party skills are fetched,
never committed). Rules-only: no upstream scripts were copied or run.
Vendor SKILL.md files install as RULES.md so harness discovery
cannot register them as standalone skills; read them through
this wrapper. Do not edit these files in place. Local rules and overrides live in
the kit-original wrapper: ../../SKILL.md — where they conflict, the
wrapper and AGENTS.md win (selection rule, voice preservation,
licence rules). Updating = bump the pin in
tools/fetch-third-party-skills.sh and LICENSES.md together.
EOF
      log "  ok: installed $mirror/skills/$kit/vendor/$sub"
    fi
  done
}

# install_root_rules <vendor-name> <pin> <kit-skill> <vendor-subpath>
# For repos whose root IS the skill (SKILL.md at repo root):
# copy_rules the root (md/yaml only, scripts/ excluded by
# copy_rules) into <mirror>/skills/<kit-skill>/vendor/<subpath>/.
install_root_rules() {
  [ "$SKIP" -eq 1 ] && return 0
  local vname="$1" pin="$2" kit="$3" sub="$4" mirror dest
  for mirror in .agents .claude .grok; do
    dest="$ROOT/$mirror/skills/$kit/vendor/$sub"
    if [ -f "$dest/.pinned-commit" ] && grep -qx "$pin" "$dest/.pinned-commit"; then
      hide_vendor_skills "$dest"
      log "  ok: $mirror/skills/$kit/vendor/$sub already installed at pin."
      continue
    fi
    plan "install rules-only root skill -> $mirror/skills/$kit/vendor/$sub/ (+ LICENSE, LOCAL-OVERRIDES.md; scripts never copied)"
    if [ "$DRY_RUN" -eq 0 ]; then
      case "$dest" in */skills/*/vendor/*) rm -rf "$dest" ;; *) die "refusing clean of unexpected dest $dest" ;; esac
      mkdir -p "$dest"
      copy_rules "$ROOT/vendor/$vname" "$dest"
      local lic
      lic="$(find "$ROOT/vendor/$vname" -maxdepth 1 -iname 'license*' -type f 2>/dev/null | LC_ALL=C sort | head -n 1)"
      [ -n "$lic" ] && cp "$lic" "$dest/LICENSE"
      hide_vendor_skills "$dest"
      printf '%s\n' "$pin" > "$dest/.pinned-commit"
      cat > "$dest/LOCAL-OVERRIDES.md" <<EOF
# Fetched third-party rules — read the kit wrapper first

Fetched at install time from vendor/$vname at pinned commit $pin
(see LICENSE alongside; kit rule: third-party skills are fetched,
never committed). Rules-only: no upstream scripts were copied or
run. Vendor SKILL.md installs as RULES.md so harness discovery
cannot register it as a standalone skill; read it through this
wrapper. Do not edit these files in place. Local rules and
overrides live in the kit-original wrapper: ../../SKILL.md and
references/workspace-architecture.md — where they conflict, the
wrapper and AGENTS.md win (human form/migration picks, doctor
hard gate, EN/AR, licence fences). Updating = bump the pin in
tools/fetch-third-party-skills.sh and LICENSES.md together.
EOF
      log "  ok: installed $mirror/skills/$kit/vendor/$sub"
    fi
  done
}

log "Third-party skills: fetch-on-install, pinned, rules-only. Profile: $PROFILE"
probe_rc=0
python3 "$ROOT/tools/skills_lock.py" profile-includes "$PROFILE" __probe__ >/dev/null 2>&1 || probe_rc=$?
[ "$probe_rc" -le 1 ] || die "unknown profile: $PROFILE (core|design|marketing|motion|all)"

entry jakubkrehel-better
fetch_repo jakubkrehel-skills https://github.com/jakubkrehel/skills.git \
  f8457b0f6c786ae1342d20ecd85ef8e332d652a2
install_rules jakubkrehel-skills f8457b0f6c786ae1342d20ecd85ef8e332d652a2 \
  design-review jakubkrehel \
  better-interface better-accessibility better-layout better-writing \
  better-typography better-colors better-ui better-motion

# --- Owl-Listener designer-skills -> design-review wrapper ----------------
# MIT, 111 skills; only 24 gap skills fetched (research/IA/heuristic/
# state/forms/search/handoff/critique). Whole bundle + commands +
# Gestalt/laws micro-skills rejected: discovery tax, kit gates win.
# Register: references/designer-skills-adoption.md.
entry owl-designer-skills
fetch_repo owl-designer-skills https://github.com/Owl-Listener/designer-skills.git \
  42241ae6e1f74a536a731923b4ea3ec24a3a6a43
install_rules owl-designer-skills 42241ae6e1f74a536a731923b4ea3ec24a3a6a43 \
  design-review designer-skills \
  jobs-to-be-done journey-map interview-script survey-design \
  usability-test-plan qual-quant-triangulation \
  information-architecture service-blueprint competitive-analysis \
  data-visualization heuristic-evaluation state-machine form-design \
  search-ux error-handling-ux navigation-patterns conversational-ux \
  handoff-spec design-qa-checklist critique-visual-hierarchy \
  critique-information-density critique-affordance \
  localization-design accessibility-audit

# --- pbakaus/impeccable -> design-review wrapper (KIT-085) ----------------
# Apache-2.0 v4.13.20. Sparse fetch of skill/reference playbooks ONLY,
# rules-only. Never fetched/run: skill/scripts launcher binary,
# live-browser injection, hooks, npx impeccable, SKILL.src.md entry
# (would register a second design trigger + instruct binary exec).
# Census dedupe (KIT-081 concept): a standalone impeccable skill the
# user already has = use-existing; skip the vendor duplicate.
# Register: references/impeccable-adoption.md.
entry pbakaus-impeccable
IMPECCABLE_PIN=bf2be0d5187b1779a2596b2237682f244050baff
impeccable_existing=""
if [ "${KIT_IMPECCABLE_FORCE:-0}" != 1 ]; then
  for cand in "$ROOT/.agents/skills/impeccable" \
      "$ROOT/.claude/skills/impeccable" "$ROOT/.grok/skills/impeccable" \
      "$HOME/.claude/skills/impeccable" "$HOME/.agents/skills/impeccable" \
      "$HOME/.codex/skills/impeccable" "$HOME/.grok/skills/impeccable"; do
    if [ -f "$cand/SKILL.md" ]; then impeccable_existing="$cand"; break; fi
  done
fi
if [ "$SKIP" -eq 0 ] && [ -n "$impeccable_existing" ]; then
  log "pbakaus-impeccable: use-existing standalone skill at $impeccable_existing — vendor fetch skipped (census dedupe; KIT_IMPECCABLE_FORCE=1 to fetch anyway). Wrapper overrides still govern."
  SKIP=1
fi
fetch_repo_sparse pbakaus-impeccable https://github.com/pbakaus/impeccable.git \
  "$IMPECCABLE_PIN" skill/reference LICENSE NOTICE.md
if [ "$SKIP" -eq 0 ]; then
  if [ "$DRY_RUN" -eq 1 ]; then
    plan "skill_budget.py --rules-only --gate vendor/pbakaus-impeccable/skill/reference (CRITICAL blocks)"
    plan "install rules-only reference/*.md + LICENSE + NOTICE.md -> .agents|.claude|.grok/skills/design-review/vendor/impeccable/ (scripts/hooks/live never fetched)"
  else
    gate_out="$(python3 "$ROOT/tools/skill_budget.py" --rules-only \
      --gate="$ROOT/vendor/pbakaus-impeccable/skill/reference" 2>&1)" \
      && gate_rc=0 || gate_rc=$?
    log "$gate_out"
    [ "$gate_rc" -eq 2 ] && die "skill_budget CRITICAL in impeccable reference — install blocked; review file:line above, pin bump is human diff review (references/pin-bump-review.md)."
    [ "$gate_rc" -eq 0 ] || die "skill_budget gate failed rc=$gate_rc for impeccable reference"
    for mirror in .agents .claude .grok; do
      dest="$ROOT/$mirror/skills/design-review/vendor/impeccable"
      if [ -f "$dest/.pinned-commit" ] && grep -qx "$IMPECCABLE_PIN" "$dest/.pinned-commit"; then
        log "  ok: $mirror/skills/design-review/vendor/impeccable already installed at pin."
        continue
      fi
      case "$dest" in */skills/*/vendor/*) rm -rf "$dest" ;; *) die "refusing clean of unexpected dest $dest" ;; esac
      mkdir -p "$dest"
      copy_rules "$ROOT/vendor/pbakaus-impeccable/skill/reference" "$dest/reference"
      cp "$ROOT/vendor/pbakaus-impeccable/LICENSE" "$dest/LICENSE"
      cp "$ROOT/vendor/pbakaus-impeccable/NOTICE.md" "$dest/NOTICE.md"
      hide_vendor_skills "$dest"
      printf '%s\n' "$IMPECCABLE_PIN" > "$dest/.pinned-commit"
      cat > "$dest/LOCAL-OVERRIDES.md" <<EOF
# Fetched third-party rules — read the kit wrapper first

Fetched at install time from vendor/pbakaus-impeccable at pinned
commit $IMPECCABLE_PIN (Apache-2.0; see LICENSE + NOTICE.md
alongside; kit rule: third-party skills are fetched, never
committed). Playbooks only: upstream scripts, launcher binary,
hooks, and live runtime were never copied or run, and must not be
run from these files. Read one playbook per verb through the kit
wrapper: ../../SKILL.md — where they conflict, the wrapper and
AGENTS.md win (selection rule, EN/AR RTL, licence fences).
Register: references/impeccable-adoption.md. Updating = bump the
pin in tools/fetch-third-party-skills.sh and LICENSES.md together.
EOF
      log "  ok: installed $mirror/skills/design-review/vendor/impeccable"
    done
  fi
fi

entry marketingskills
fetch_repo marketingskills https://github.com/coreyhaines31/marketingskills.git \
  90606af73c0848bc7d86e011a2e305c83961e0b3
gate_vendor marketingskills \
  skills/copywriting skills/copy-editing skills/product-marketing
install_rules marketingskills 90606af73c0848bc7d86e011a2e305c83961e0b3 \
  copywriting-voice marketingskills \
  copywriting copy-editing product-marketing

entry samber-tone-of-voice
fetch_repo samber-cc-skills https://github.com/samber/cc-skills.git \
  e5d716ee487337a59875121469094e8fa0e84fbe
gate_vendor samber-cc-skills \
  skills/copywriting-tone-of-voice-creator
install_rules samber-cc-skills e5d716ee487337a59875121469094e8fa0e84fbe \
  copywriting-voice samber \
  copywriting-tone-of-voice-creator

entry fatihaydost-brand-identity
fetch_repo fatihaydost-brand-identity https://github.com/fatihaydost/brand-identity-skill.git \
  4639362602153ddeed49b593dd7f286bfa9627c2
gate_vendor fatihaydost-brand-identity skills/brand-identity
install_rules fatihaydost-brand-identity 4639362602153ddeed49b593dd7f286bfa9627c2 \
  brand-identity fatihaydost \
  brand-identity
# --- Emil Kowalski motion skills -> motion-design wrapper -----------------
entry emilkowalski-motion
fetch_repo emilkowalski-skills https://github.com/emilkowalski/skills.git \
  82d613b20ae1ef6e8c1951232d8f8edabf784f95
install_rules emilkowalski-skills 82d613b20ae1ef6e8c1951232d8f8edabf784f95 \
  motion-design emilkowalski \
  emil-design-eng animate choreograph gestures animation-performance \
  animation-vocabulary review-animations improve-animations \
  find-animation-opportunities remove-animations interrupt-ui \
  mobile-native break-ui fix-layout-shift apple-design

# --- LottieFiles motion-design -> motion-design wrapper -------------------
# MIT, philosophy-first: personality archetypes, emotion mapping, Disney
# principles, brand motion identity. Overlaps Emil on timing/easing (Emil
# wins implementation); Lottie wins direction/personality. Creator MCP
# upsell in upstream export-and-render.md is overridden: hosted, opt-in
# only, never suggested unasked (see wrapper).
entry lottiefiles-motion
fetch_repo lottiefiles-motion-design https://github.com/LottieFiles/motion-design-skill.git \
  d77a9fc8cb371cab1ba5420df5bfd232cd14c9bb
install_rules lottiefiles-motion-design d77a9fc8cb371cab1ba5420df5bfd232cd14c9bb \
  motion-design lottiefiles \
  motion-design

# --- Framework skills -> css-frameworks wrapper (Tier 1 default) ----------
# shadcn official. NOTE: upstream SKILL.md has a dynamic npx directive;
# rules-only vendor copy + wrapper override: never execute on load.
entry shadcn
fetch_repo_sparse shadcn-ui https://github.com/shadcn-ui/ui.git \
  b37b8de86abf8da35698ac8a0249118959330ed6 skills
install_rules shadcn-ui b37b8de86abf8da35698ac8a0249118959330ed6 \
  css-frameworks shadcn \
  shadcn migrate-radix-to-base

# Tailwind: no official skill exists. Lombiq (BSD-3); its docs-sync
# script is NOT fetched/run and Tailwind docs licence is never
# auto-accepted (see css-frameworks wrapper).
entry lombiq-tailwind
fetch_repo lombiq-tailwind-skills https://github.com/Lombiq/Tailwind-Agent-Skills.git \
  634ec184c36e495fae1d8cf7975df7e6969e3a89
install_rules lombiq-tailwind-skills 634ec184c36e495fae1d8cf7975df7e6969e3a89 \
  css-frameworks tailwind \
  tailwind-4-docs

# --- Framework skills Tier 2 (opt-in alternatives) -------------------------
if want_framework unocss; then
  entry antfu-unocss
  fetch_repo_sparse antfu-skills https://github.com/antfu/skills.git \
    33347c73b1227a4e15ee653fc4d617ac2e820b86 skills/unocss
  install_rules antfu-skills 33347c73b1227a4e15ee653fc4d617ac2e820b86 \
    css-frameworks unocss \
    unocss
else
  log "unocss skill: opt-in, skipped (KIT_FRAMEWORK_SKILLS=unocss to fetch)."
fi

if want_framework daisyui; then
  # Official, but hostile trigger overridden in wrapper: explicit
  # DaisyUI projects only.
  entry daisyui
  fetch_repo_sparse daisyui https://github.com/saadeghi/daisyui.git \
    6b542047b900ec4c5a864c8397afc7486883b8be skills
  install_rules daisyui 6b542047b900ec4c5a864c8397afc7486883b8be \
    css-frameworks daisyui \
    daisyui
else
  log "daisyui skill: opt-in, skipped (KIT_FRAMEWORK_SKILLS=daisyui to fetch)."
fi

if want_framework bootstrap; then
  # Official but Bootstrap 6 alpha only — labelled in wrapper.
  entry bootstrap-v6
  fetch_repo_sparse bootstrap https://github.com/twbs/bootstrap.git \
    bcdd6f214aa8081ab89d57d6c721519ff6bc81c0 skills
  install_rules bootstrap bcdd6f214aa8081ab89d57d6c721519ff6bc81c0 \
    css-frameworks bootstrap \
    bootstrap-v6-install bootstrap-npm bootstrap-webpack \
    bootstrap-parcel bootstrap-vite bootstrap-component \
    bootstrap-component-js bootstrap-color-system \
    bootstrap-utility-api bootstrap-v5-v6-migration \
    bootstrap-v4-v6-migration
else
  log "bootstrap skills: opt-in, skipped (KIT_FRAMEWORK_SKILLS=bootstrap to fetch; v6 alpha only)."
fi

# --- ArtCraft community skills -> artcraft-production wrapper ------------
# gokalpgecekusu/artcraft-skills (MIT), written against VC 0.26.0 /
# PC 0.24.6 (kit pins now VC 0.27.0 / PC 0.25.0). Rules-only; upstream
# install.sh/install.ps1 never copied or run.
entry gokalpgecekusu-artcraft
fetch_repo gokalpgecekusu-artcraft-skills https://github.com/gokalpgecekusu/artcraft-skills.git \
  5ffc79166e39a74e598c71b318a8055d34b4d5d6
install_rules gokalpgecekusu-artcraft-skills 5ffc79166e39a74e598c71b318a8055d34b4d5d6 \
  artcraft-production gokalpgecekusu \
  vectorcraft photocraft materialcraft texturecraft designcraft deckcraft


# --- Official stack agent skills (opt-in per picked stack) --------------
# profiles.json stackProfiles is the registry; pins in skills-lock.json.
# Only the picked stack's skills fetch (trigger collisions otherwise).
if want_stack panda-ark; then
  SKIP=0
  fetch_repo_sparse chakra-panda https://github.com/chakra-ui/panda.git \
    3738876c97e09fea4961316b5aacf13508510aa1 skills
  install_rules chakra-panda 3738876c97e09fea4961316b5aacf13508510aa1 \
    css-frameworks panda \
    panda-css panda-css-theming panda-css-migrate
  log "ark/park: no official skills (verified 2026-12-20) — wire @ark-ui/mcp + ark-ui.com/llms.txt (scaffolds/adapters/agent-tooling/)."
else log "panda skills: opt-in, skipped (--stacks=panda-ark)."; fi

if want_stack angular; then
  # Licence fence: angular/skills ships NO licence file; angular.dev
  # states MIT-style code. Opt-in + human review at fetch.
  SKIP=0
  fetch_repo angular-skills https://github.com/angular/skills.git \
    f78f1bb33185bb5a76035ce1b45be626d90188fb
  install_rules angular-skills f78f1bb33185bb5a76035ce1b45be626d90188fb \
    stack-router angular \
    angular-developer angular-new-app
else log "angular skills: opt-in, skipped (--stacks=angular)."; fi

if want_stack sveltekit; then
  # svelte-mcp-feedback deliberately NOT fetched (files upstream issues).
  SKIP=0
  fetch_repo_sparse svelte-ai-tools https://github.com/sveltejs/ai-tools.git \
    32e081d9b0e5f444bbdfda1cdad6a67a57275692 tools/skills
  install_rules svelte-ai-tools 32e081d9b0e5f444bbdfda1cdad6a67a57275692 \
    stack-router svelte \
    svelte-code-writer svelte-core-bestpractices
else log "svelte skills: opt-in, skipped (--stacks=sveltekit)."; fi

if want_stack react-router; then
  SKIP=0
  fetch_repo_sparse react-router https://github.com/remix-run/react-router.git \
    0cdfce8f8ce17b8cacf7fdc5ce1cdb09d16237ea .agents/skills
  install_rules react-router 0cdfce8f8ce17b8cacf7fdc5ce1cdb09d16237ea \
    stack-router react-router \
    react-router
else log "react-router skill: opt-in, skipped (--stacks=react-router)."; fi

if want_stack nuxt; then
  SKIP=0
  fetch_repo_sparse nuxt-ui https://github.com/nuxt/ui.git \
    a1c8e477e42228419691203932182b3d0055ccef skills
  install_rules nuxt-ui a1c8e477e42228419691203932182b3d0055ccef \
    stack-router nuxt-ui \
    nuxt-ui
else log "nuxt-ui skill: opt-in, skipped (--stacks=nuxt)."; fi

# Stacks with MCP/llms/bundled-docs only (no skill fetch exists):
if want_stack next; then
  log "next: no skill fetch — version-matched docs in node_modules/next/dist/docs + MCP /_next/mcp (scaffolds/adapters/agent-tooling/)."
fi
if want_stack astro; then
  log "astro: no official skills folder — Docs MCP https://mcp.docs.astro.build/mcp + llms.txt (scaffolds/adapters/agent-tooling/)."
fi

# --- Opt-in extras (trial, decided by test 2026-12-20; no default profile)
# iconflow: CC-BY-SA skill text stays unfolder in vendor; corpus
# (CC-BY-NC-ND/trademark) never fetched (sparse); tool install separate.
if want_extra iconflow; then
  SKIP=0
  fetch_repo_sparse snowyukitty-ai-iconflow https://github.com/snowyukitty/ai-iconflow.git \
    345d3a304ee0e4b045cd1e83d12aca73209e5462 skills/iconflow
  install_rules snowyukitty-ai-iconflow 345d3a304ee0e4b045cd1e83d12aca73209e5462 \
    brand-assets snowyukitty iconflow
else log "iconflow: opt-in, skipped (--extras=iconflow)."; fi

# deck: MIT trial. Scripts exception (skill useless rules-only):
# scripts/+assets/ copied, examples/fonts excluded, never run by install.
if want_extra deck; then
  SKIP=0
  fetch_repo_sparse mbgrao-deck-skill https://github.com/MBGrao/deck-skill.git \
    a83dc9f639b18c7ac2a831f4af43c0400ea675a9 skills/deck
  install_rules mbgrao-deck-skill a83dc9f639b18c7ac2a831f4af43c0400ea675a9 \
    deck-production mbgrao deck
  if [ "$DRY_RUN" -eq 0 ]; then
    src="$(find_skill_dir mbgrao-deck-skill deck)"
    for mirror in .agents .claude .grok; do
      dest="$ROOT/$mirror/skills/deck-production/vendor/mbgrao/deck"
      for sub in scripts assets; do
        [ -d "$src/$sub" ] && mkdir -p "$dest/$sub" && cp -R "$src/$sub/." "$dest/$sub/"
      done
    done
    log "  ok: deck scripts/assets copied (never executed by install; npm ci is a separate user step)."
  else plan "copy deck scripts/+assets/ (exception; never executed)"; fi
else log "deck: opt-in trial, skipped (--extras=deck)."; fi

# seamproof: MIT optional tool, sparse to apps/seamproof (gitignored).
# Never pip install git+...@main; pinned venv install is a user step.
if want_extra seamproof; then
  SKIP=0
  fetch_repo_sparse seamproof https://github.com/RakTikoo/seamproof.git \
    35ad8504b1b48846530487ca4b64e6db38241718 seamproof
  plan "install seamproof package files -> apps/seamproof/ (+ LICENSE)"
  if [ "$DRY_RUN" -eq 0 ]; then
    mkdir -p "$ROOT/apps/seamproof"
    cp -R "$ROOT/vendor/seamproof/seamproof" "$ROOT/apps/seamproof/" 2>/dev/null || true
    cp "$ROOT/vendor/seamproof/LICENSE" "$ROOT/apps/seamproof/LICENSE" 2>/dev/null || true
    printf '%s\n' 35ad8504b1b48846530487ca4b64e6db38241718 > "$ROOT/apps/seamproof/.pinned-commit"
    log "  ok: apps/seamproof (UNVERIFIED until venv score+fix host check)."
  fi
else log "seamproof: opt-in, skipped (--extras=seamproof)."; fi


# uxui: plugin87/ux-ui-agent-skills (MIT v3.1.1) direct-use subset only.
# Whole bundle rejected (26 skills overlap design-review/figcraft/
# frontend/css/brand/copy/motion/quality; discovery tax) and the
# 2,144-system corpus (~32MB measured live sites) is never fetched by
# default — sparse to 4 skills + taste/, rules-only, upstream gate
# scripts never copied/run (own tools/design_qa_check.py folds the
# deterministic class). Upstream design-review skill NOT fetched:
# name collides with this wrapper. See references/uxui-adoption.md.
if want_extra uxui; then
  SKIP=0
  fetch_repo_sparse plugin87-uxui https://github.com/plugin87/ux-ui-agent-skills.git \
    d0ee2fa38edea5eba0b3d3a4a43f6b7e9ab923a6 \
    .claude/skills/critique .claude/skills/design-qa \
    .claude/skills/a11y-audit .claude/skills/design-doctrine taste
  install_rules plugin87-uxui d0ee2fa38edea5eba0b3d3a4a43f6b7e9ab923a6 \
    design-review plugin87 \
    critique design-qa a11y-audit design-doctrine
  if [ "$DRY_RUN" -eq 0 ]; then
    for mirror in .agents .claude .grok; do
      copy_rules "$ROOT/vendor/plugin87-uxui/taste" \
        "$ROOT/$mirror/skills/design-review/vendor/plugin87/taste"
      hide_vendor_skills "$ROOT/$mirror/skills/design-review/vendor/plugin87"
    done
    log "  ok: plugin87 taste/ rules copied (study/reference; wrapper overrides win)."
  else plan "copy plugin87 taste/ rules -> design-review/vendor/plugin87/taste (all mirrors)"; fi
else log "uxui: opt-in, skipped (--extras=uxui)."; fi

# snapshot: joaosantos99/figcraft-snapshot (MIT v0.8.1, tag commit
# 4936ac6a69b693f3924ba986248833c4f05cf68a) direct-use opt-in, not
# fold (big TS/WXT extension). Pinned chrome+firefox release assets,
# SHA-256 computed at adoption + pinned in skills-lock.json apps[]/
# LICENSES.md, verified before extraction into apps/figcraft-
# snapshot/ (gitignored). Upstream code NEVER executed here: loading
# the extension (load-unpacked/store) and the MCP agent install
# (bun clone + agent:install + options enable + MCP add) are human
# host steps — references/figcraft-snapshot-adoption.md.
if want_extra snapshot; then
  SNAP_DEST="$ROOT/apps/figcraft-snapshot"
  SNAP_DL="$SNAP_DEST/downloads"
  for spec in \
    "chrome 4de1a18ed8b40ffeef58771d6d85c04fef57fe030055a6f9363b0fcf9b843fc0" \
    "firefox caac1a5be462cca9b0c7a1a6dc4c97a7e34f51bebe7d4f39061b94a1632eb1f3"; do
    set -- $spec; snap_browser="$1"; snap_want="$2"
    snap_asset="figcraft-snapshot-0.8.1-${snap_browser}.zip"
    snap_url="https://github.com/joaosantos99/figcraft-snapshot/releases/download/v0.8.1/$snap_asset"
    plan "download $snap_url -> apps/figcraft-snapshot/downloads/$snap_asset, verify SHA-256 $snap_want, extract -> apps/figcraft-snapshot/$snap_browser/ (never executed)"
    if [ "$DRY_RUN" -eq 0 ]; then
      command -v unzip >/dev/null 2>&1 || die "unzip not found — needed to extract figcraft-snapshot."
      mkdir -p "$SNAP_DL" "$SNAP_DEST/$snap_browser"
      snap_sha() { if command -v shasum >/dev/null 2>&1; then shasum -a 256 "$1" | awk '{print tolower($1)}'; else sha256sum "$1" | awk '{print tolower($1)}'; fi; }
      if [ -f "$SNAP_DL/$snap_asset" ] && [ "$(snap_sha "$SNAP_DL/$snap_asset")" = "$snap_want" ]; then
        log "  ok: snapshot $snap_browser asset already present and verified; skipping download."
      else
        if command -v curl >/dev/null 2>&1; then curl -fL --retry 3 -o "$SNAP_DL/$snap_asset.part" "$snap_url";
        elif command -v wget >/dev/null 2>&1; then wget -O "$SNAP_DL/$snap_asset.part" "$snap_url";
        else die "neither curl nor wget found — cannot fetch figcraft-snapshot."; fi
        snap_got="$(snap_sha "$SNAP_DL/$snap_asset.part")"
        [ "$snap_got" = "$snap_want" ] || die "figcraft-snapshot $snap_browser SHA-256 mismatch: got $snap_got want $snap_want — refusing to extract."
        mv "$SNAP_DL/$snap_asset.part" "$SNAP_DL/$snap_asset"
        log "  ok: snapshot $snap_browser SHA-256 verified."
      fi
      unzip -oq "$SNAP_DL/$snap_asset" -d "$SNAP_DEST/$snap_browser"
      grep -Eq '"version": ?"0.8.1"' "$SNAP_DEST/$snap_browser/manifest.json" \
        || die "figcraft-snapshot $snap_browser manifest version != 0.8.1 — upstream layout changed; re-check pin."
    fi
  done
  if [ "$DRY_RUN" -eq 0 ]; then
    printf '%s\n' 4936ac6a69b693f3924ba986248833c4f05cf68a > "$SNAP_DEST/.pinned-commit"
    printf '%s\n' 0.8.1 > "$SNAP_DEST/.pinned-version"
  fi
  plan "stamp apps/figcraft-snapshot/.pinned-{commit,version}; figcraft-snapshot 0.8.1 (chrome/ + firefox/)"
  log "  HOST STEPS (human; install does none): load unpacked apps/figcraft-snapshot/chrome/"
  log "  (chrome://extensions, Developer mode) or Firefox Load Temporary Add-on from"
  log "  downloads/figcraft-snapshot-0.8.1-firefox.zip; store install is the unpinned"
  log "  convenience route. MCP agent: bun clone at pin + agent:install + options"
  log "  enable + MCP add — references/figcraft-snapshot-adoption.md (signed-in"
  log "  capture privacy warning there; third-party captures study-only, never ship)."
else log "snapshot: opt-in, skipped (--extras=snapshot)."; fi

# animotion: AniCraft + EffectCraft skills from the SAME gokalp pin
# (mroxso/artcraft-skills survey 2026-12-21: its 17 apps are a strict
# subset of gokalp's 21, older — second vendor rejected, cross-check
# only; references/artcraft-repos-adoption.md). Apps untested in kit.
if want_extra animotion; then
  SKIP=0
  entry gokalp-animotion
  fetch_repo gokalpgecekusu-artcraft-skills https://github.com/gokalpgecekusu/artcraft-skills.git \
    5ffc79166e39a74e598c71b318a8055d34b4d5d6
  install_rules gokalpgecekusu-artcraft-skills 5ffc79166e39a74e598c71b318a8055d34b4d5d6 \
    artcraft-production gokalp-animotion \
    anicraft effectcraft
else log "animotion: opt-in, skipped (--extras=animotion)."; fi

# superpowers: obra/superpowers (MIT v7.1.0) code-stage subset only.
# Sparse to the 8 skills below, rules-only (SKILL.md -> RULES.md via
# install_rules), into quality-gates/vendor/superpowers. Rejected,
# never fetched: using-superpowers bootstrap/hook, mandatory
# brainstorming, TDD as default, visual companion (telemetry),
# auto-update. Kit doctor/stage gates/human picks win; telemetry
# off; code stage only. See references/superpowers-adoption.md.
if want_extra superpowers; then
  SKIP=0
  fetch_repo_sparse obra-superpowers https://github.com/obra/superpowers.git \
    522986dabe61efd8bee711a6ffe30df679cf6195 \
    skills/systematic-debugging skills/verification-before-completion \
    skills/writing-plans skills/requesting-code-review \
    skills/receiving-code-review skills/using-git-worktrees \
    skills/finishing-a-development-branch \
    skills/dispatching-parallel-agents
  install_rules obra-superpowers 522986dabe61efd8bee711a6ffe30df679cf6195 \
    quality-gates superpowers \
    systematic-debugging verification-before-completion writing-plans \
    requesting-code-review receiving-code-review using-git-worktrees \
    finishing-a-development-branch dispatching-parallel-agents
else log "superpowers: opt-in, skipped (--extras=superpowers)."; fi

# icm: RinDig/icm-architect (MIT) folder-architecture skill,
# direct-use opt-in. Repo root is the skill; rules-only into
# stack-router/vendor/icm-architect. Upstream scripts/ rejected
# (never copied/run; viz.py loads CDN code at view time) — own
# tools/workspace_walk.py is the checker. Method folded own-words
# in references/workspace-architecture.md; register
# references/icm-architect-adoption.md (KIT-050).
if want_extra icm; then
  SKIP=0
  fetch_repo rindig-icm-architect https://github.com/RinDig/icm-architect.git \
    8bc2f5610d3843b3ffa31a142effe6b6337fef3c
  install_root_rules rindig-icm-architect \
    8bc2f5610d3843b3ffa31a142effe6b6337fef3c \
    stack-router icm-architect
else log "icm: opt-in, skipped (--extras=icm)."; fi

# Script-execution approval gate (present != install): fetched rules
# must carry no script/executable files unless the lock entry records
# a reviewed scriptsAllowed exception (deck only; never run here).
if [ "$DRY_RUN" -eq 1 ]; then
  plan "skills_lock.py script-gate (unapproved script files in fetched trees die the install)"
else
  # logo-design is gated by its own fetcher, which runs next and first
  # clears the scripts/ that kits up to v0.18.0 installed.
  python3 "$ROOT/tools/skills_lock.py" script-gate --exclude kaankiziltug-logo-design \
    || die "script gate failed — fetched tree carries unapproved code; do not run it (references/skill-budget.md)"
fi

if [ "$FROZEN" -eq 1 ]; then
  if [ "$DRY_RUN" -eq 1 ]; then
    plan "verify installed trees against skills-lock.json (skills_lock.py verify --frozen --profile=$PROFILE)"
    # Dry-run must report would-fail, not exit 0 planning (review 2026-12-20):
    # null computedHash = never fetched+reviewed; frozen fails closed until
    # first fetch + human review + `tools/skills_lock.py record`.
    if ! python3 "$ROOT/tools/skills_lock.py" verify --frozen --profile "$PROFILE" --exclude kaankiziltug-logo-design; then
      die "frozen WOULD FAIL (dry-run): hashes unrecorded or trees missing — run a normal (non-frozen) install, review fetched trees, then tools/skills_lock.py record; see references/pin-bump-review.md"
    fi
  else
    python3 "$ROOT/tools/skills_lock.py" verify --frozen --profile "$PROFILE" --exclude kaankiziltug-logo-design \
      || die "frozen verify failed — see above (unrecorded hash = fetch, review, record; references/pin-bump-review.md)"
  fi
fi

log ""
log "Done. logo-design is fetched separately by tools/fetch-logo-design-skill.sh."
[ "$DRY_RUN" -eq 1 ] && log "Dry run complete: nothing was fetched or copied."
[ "$QUIET" = 1 ] && printf 'fetch-third-party: ok profile=%s dry-run=%s\n' "$PROFILE" "$DRY_RUN" || true
