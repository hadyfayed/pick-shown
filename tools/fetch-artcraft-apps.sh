#!/usr/bin/env bash
# fetch-artcraft-apps.sh — OPTIONAL ArtCraft apps, pinned fetch-at-install.
# Adopted by hady 2026-12-20 after headless bake-offs (see LICENSES.md).
# NOT part of any default profile: opt in explicitly.
#   ./tools/fetch-artcraft-apps.sh --apps=vectorcraft,photocraft [--dry-run]
#   ./install.sh --artcraft=vectorcraft,photocraft
# Downloads the pinned release asset for this platform, verifies its
# SHA-256 against the pinned hash below (taken from the release
# SHA256SUMS.txt and verified in testing), extracts into ./apps/<app>/
# (gitignored). Never sudo, never deletes, never mounts a .dmg.
# macOS: CLI zip (headless/agent use); GUI .dmg URL+hash printed only.
# Linux: AppImage; extracted with --appimage-extract when possible so
# no FUSE is needed. Alpha software: pin + checksum, keep fallbacks.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DRY_RUN=0; APPS="${KIT_ARTCRAFT_APPS:-}"
for arg in "$@"; do case "$arg" in
  --dry-run) DRY_RUN=1;;
  --apps=*) APPS="${arg#--apps=}";;
  -h|--help) echo "Usage: $0 --apps=vectorcraft,photocraft [--dry-run]"; exit 0;;
  *) echo "error: unknown argument: $arg" >&2; exit 2;;
esac; done
[ -n "$APPS" ] || { echo "No apps requested (optional, agent-decided): --apps=vectorcraft,photocraft"; exit 0; }
OS="$(uname -s)"; ARCH="$(uname -m)"
sha() { if command -v shasum >/dev/null; then shasum -a 256 "$1" | awk '{print $1}';
        else sha256sum "$1" | awk '{print $1}'; fi; }
fetch_app() { # name version repo asset sha256 gui_asset gui_sha
  local name="$1" ver="$2" repo="$3" asset="$4" want="$5" gui="${6:-}" guisha="${7:-}"
  local dest="$ROOT/apps/$name" dl="$ROOT/apps/$name/downloads"
  local url="https://github.com/storytold/$repo/releases/download/v$ver/$asset"
  if [ "$DRY_RUN" -eq 1 ]; then
    echo "[dry-run] would download $url"
    echo "[dry-run] would verify SHA-256 $want and extract into $dest/"
    [ -n "$gui" ] && echo "[dry-run] GUI (manual, not mounted): https://github.com/storytold/$repo/releases/download/v$ver/$gui SHA-256 $guisha"
    return 0; fi
  mkdir -p "$dl"
  if [ -f "$dl/$asset" ] && [ "$(sha "$dl/$asset")" = "$want" ]; then
    echo "ok: $name $ver asset already present and verified; skipping download."
  else
    echo "Downloading $name $ver: $url"
    if command -v curl >/dev/null; then curl -fL -o "$dl/$asset.part" "$url";
    else wget -O "$dl/$asset.part" "$url"; fi
    local got; got="$(sha "$dl/$asset.part")"
    [ "$got" = "$want" ] || { echo "error: $name SHA-256 mismatch: got $got want $want" >&2; return 1; }
    mv "$dl/$asset.part" "$dl/$asset"; echo "ok: $name SHA-256 verified."
  fi
  case "$asset" in
    *.zip) unzip -oq "$dl/$asset" -d "$dest";;
    *.AppImage) chmod +x "$dl/$asset"
      if [ ! -d "$dest/squashfs-root" ]; then
        (cd "$dest" && "$dl/$asset" --appimage-extract >/dev/null 2>&1) \
          || echo "warning: AppImage extract failed; run $dl/$asset directly (FUSE) — UNVERIFIED headless."
      fi;;
  esac
  echo "ok: $name $ver in $dest/ (find ${name}-cli inside; export ${name^^}_CLI)"
  [ -n "$gui" ] && echo "GUI (optional, manual): https://github.com/storytold/$repo/releases/download/v$ver/$gui SHA-256 $guisha"
}
OLDIFS="$IFS"; IFS=','
for app in $APPS; do IFS="$OLDIFS"
  case "$app" in
    vectorcraft)
      case "$OS/$ARCH" in
        Darwin/*) fetch_app vectorcraft 0.27.0 vectorcraft vectorcraft-cli-0.27.0-macos-universal.zip b9ec8f70eeb06ce7f3cab01f6018d52cab72d0b0c2f3839ab284138ab82b3329 vectorcraft-0.27.0-macos-universal.dmg 7a6e45b3fe405626eedc7410525520034ab9d38d00c7cbfc7d8f9a8445737f52;;
        Linux/x86_64) fetch_app vectorcraft 0.27.0 vectorcraft vectorcraft-0.27.0-linux-x86_64.AppImage 1f99cde635864649b166400591ef5a98af1617a879666b5a85f359b090fc5f25;;
        Linux/aarch64|Linux/arm64) fetch_app vectorcraft 0.27.0 vectorcraft vectorcraft-0.27.0-linux-aarch64.AppImage 2c0b291e2a383297cfddca3b6db10f19ba1466b3106a49f825319fd6232eeec9;;
        *) echo "error: no pinned VectorCraft asset for $OS/$ARCH" >&2; exit 1;;
      esac;;
    photocraft)
      case "$OS/$ARCH" in
        Darwin/*) fetch_app photocraft 0.25.0 photocraft photocraft-cli-0.25.0-macos-universal.zip 31c7461aa5e13f9af83cf74a3ed27e56e3428022d7e29f8ea6493c740ad89972 photocraft-0.25.0-macos-universal.dmg d12736c12a3a2b8b6631437cef6f0317d7451f70b9eac14d2d82d95f8fe93c37;;
        Linux/x86_64) fetch_app photocraft 0.25.0 photocraft photocraft-0.25.0-linux-x86_64.AppImage 0df75b78da252b2f184d140d2aef1b9c392330105d2296c39889fabb0663d3db;;
        Linux/aarch64|Linux/arm64) fetch_app photocraft 0.25.0 photocraft photocraft-0.25.0-linux-aarch64.AppImage 084f72297f5b5dea5f55642f0640642eeca042f76a7e3341c200db9b86b5e6dc;;
        *) echo "error: no pinned PhotoCraft asset for $OS/$ARCH" >&2; exit 1;;
      esac;;
    "") ;;
    *) echo "error: unknown app: $app (vectorcraft|photocraft)" >&2; exit 2;;
  esac
  IFS=','
done
IFS="$OLDIFS"
