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
        Darwin/*) fetch_app vectorcraft 0.26.0 vectorcraft vectorcraft-cli-0.26.0-macos-universal.zip 10a773d0fe76f002b8636823c1a4b1018235e650273530e0c2fe3c782de72b0e vectorcraft-0.26.0-macos-universal.dmg 45f16c11365922be0c412cbf7203aec4b8730dd5a0d0d83664ed3ad3bd7e44fb;;
        Linux/x86_64) fetch_app vectorcraft 0.26.0 vectorcraft vectorcraft-0.26.0-linux-x86_64.AppImage 91aafaa78d57a5bf69d249981e6bb2ab3c0e4796fe278945694ab2cdf649c558;;
        Linux/aarch64|Linux/arm64) fetch_app vectorcraft 0.26.0 vectorcraft vectorcraft-0.26.0-linux-aarch64.AppImage 9829352f1dec617d99e179c55bb21d657f7b0cebead2c5f8c5aaeb0d4c0e711e;;
        *) echo "error: no pinned VectorCraft asset for $OS/$ARCH" >&2; exit 1;;
      esac;;
    photocraft)
      case "$OS/$ARCH" in
        Darwin/*) fetch_app photocraft 0.24.6 photocraft photocraft-cli-0.24.6-macos-universal.zip 5550efeeae6c8998746de67816a5ad5d350a0ac9db20456f6da773810fbf530a photocraft-0.24.6-macos-universal.dmg 27374a348493300059273cac4b8f62ddc2d732b946b90bec42820eb6f80f2117;;
        Linux/x86_64) fetch_app photocraft 0.24.6 photocraft photocraft-0.24.6-linux-x86_64.AppImage 997155e6c0eeec84b90011f5d2e409414d730b9e62dc17b203ffb18edcb899fa;;
        Linux/aarch64|Linux/arm64) fetch_app photocraft 0.24.6 photocraft photocraft-0.24.6-linux-aarch64.AppImage 8a06033d0af3b3415565b05b4faa531b386301dc3454eb9b68e73825f921f840;;
        *) echo "error: no pinned PhotoCraft asset for $OS/$ARCH" >&2; exit 1;;
      esac;;
    "") ;;
    *) echo "error: unknown app: $app (vectorcraft|photocraft)" >&2; exit 2;;
  esac
  IFS=','
done
IFS="$OLDIFS"
