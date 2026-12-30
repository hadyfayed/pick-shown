#!/bin/sh
# publish.sh — release for hadyfayed/pick-shown.
#
# Two modes, nothing publishes by accident:
#   sh tools/publish.sh --prepare   build reproducible archives +
#                                   pinned asset get.sh + SHA256SUMS
#                                   beside the kit folder, print the
#                                   exact publish step. No git writes,
#                                   no network writes. (default)
#   sh tools/publish.sh --publish   HADY'S GO ONLY: pin get.sh in a
#                                   release commit, tag v<VERSION>,
#                                   push commit+tag, create the GitHub
#                                   release with the prepared assets
#                                   and docs/releases/v<VERSION>.md.
#   sh tools/publish.sh --dry-run   print the publish plan, write nothing.
#
# Why the pin commit: the archive contains get.sh, so the repo copy
# cannot carry the archive's own SHA-256. The archive is built from
# the pre-pin tree; --publish then fills DEFAULT_ARCHIVE_SHA256 in
# get.sh, commits only that, and tags it, so the tagged one-liner
#   curl -fsSL https://raw.githubusercontent.com/hadyfayed/pick-shown/v<VERSION>/get.sh | sh -s -- --profile=core
# downloads and verifies the exact uploaded archive. Rebuilding the
# archive from the pre-pin commit (tag^) reproduces it byte-for-byte
# (tools/make_release.py is deterministic; tracked files only).
#
# Refuses: dirty tree, detector floor, existing tag/release,
# unauthenticated gh (--publish), non-main branch (--publish),
# tracked .sh entry scripts not mode 100755 in git (a snapshot push
# strips exec bits — restore modes with a real git push first;
# never mask this by invoking scripts through sh in CI).
# Never force-pushes, never deletes, never merges.
set -eu
cd "$(dirname "$0")/.."
VERSION="$(cat VERSION)"
OWNER="hadyfayed"
REPO="pick-shown"
MODE="prepare"
case "${1:-}" in
  ""|--prepare) MODE="prepare" ;;
  --publish) MODE="publish" ;;
  --dry-run) MODE="dry-run" ;;
  -h|--help) sed -n '2,34p' "$0"; exit 0 ;;
  *) echo "publish: unknown argument: $1 (--prepare|--publish|--dry-run)" >&2; exit 2 ;;
esac
NOTES="docs/releases/v$VERSION.md"
[ -f "$NOTES" ] || { echo "publish: release notes missing: $NOTES" >&2; exit 2; }

# Exec-bit guard: entry scripts must be 100755 in the git index.
for f in get.sh install.sh tools/publish.sh; do
  m="$(git ls-files -s -- "$f" | awk '{print $1}')"
  [ "$m" = "100755" ] || {
    echo "publish: $f is mode ${m:-untracked} in git, want 100755." >&2
    echo "  A snapshot push strips exec bits; restore with a real git" >&2
    echo "  push (chmod +x $f && git add $f) before releasing." >&2
    exit 2; }
done
[ -n "$(git status --porcelain)" ] && {
  echo "publish: dirty tree, commit first" >&2; exit 2; }
if git rev-parse "v$VERSION" >/dev/null 2>&1; then
  echo "publish: tag v$VERSION already exists, refusing" >&2; exit 2
fi

if [ "$MODE" = "dry-run" ]; then
  echo "dry-run: would run detector, build reproducible archives"
  echo "  (tools/make_release.py --version $VERSION), then --publish would:"
  echo "  1. fill DEFAULT_ARCHIVE_SHA256 in get.sh, commit only get.sh"
  echo "  2. git tag v$VERSION; git push origin main v$VERSION"
  echo "  3. gh release create v$VERSION <assets> --notes-file $NOTES"
  echo "dry-run: nothing written."
  exit 0
fi

python3 tools/version_check.py >/dev/null || {
  echo "publish: version drift (references/versioning.md), refusing" >&2; exit 1; }
python3 tools/detector.py . --summary >/dev/null || {
  echo "publish: detector floor, refusing" >&2; exit 1; }
python3 tools/make_release.py --version "$VERSION"
ZIP="../pick-shown-$VERSION.zip"
SHA="$(python3 -c "import hashlib,sys;print(hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" "$ZIP")"
echo "archive: $ZIP"
echo "sha256:  $SHA"
echo "assets beside the kit folder: pick-shown-$VERSION.zip,"
echo "  pick-shown-$VERSION-lite.zip, pick-shown-$VERSION.tar.gz,"
echo "  pick-shown-$VERSION-SHA256SUMS.txt, get.sh (pin filled),"
echo "  kit-upgrade.py. Verify: (cd .. && sha256sum -c SHA256SUMS.txt)"

if [ "$MODE" = "prepare" ]; then
  echo ""
  echo "Prepared only — nothing tagged, pushed, or published."
  echo "Exact release step (hady's go, from a clean main checkout"
  echo "with gh authenticated as $OWNER):"
  echo "  sh tools/publish.sh --publish"
  echo "That pins get.sh, tags v$VERSION, pushes, and creates the"
  echo "GitHub release. Only then does the one-liner go live:"
  echo "  curl -fsSL https://raw.githubusercontent.com/$OWNER/$REPO/v$VERSION/get.sh | sh -s -- --profile=core"
  exit 0
fi

# --- --publish: hady's explicit go -------------------------------------------
command -v gh >/dev/null || { echo "publish: gh CLI required" >&2; exit 2; }
gh auth status >/dev/null 2>&1 || {
  echo "publish: run 'gh auth login' first (sole external step)" >&2; exit 2; }
BRANCH="$(git rev-parse --abbrev-ref HEAD)"
[ "$BRANCH" = "main" ] || {
  echo "publish: --publish runs from main only (on $BRANCH)" >&2; exit 2; }
if gh release view "v$VERSION" --repo "$OWNER/$REPO" >/dev/null 2>&1; then
  echo "publish: release v$VERSION already exists, refusing" >&2; exit 2
fi
python3 - "$SHA" <<'PY'
import pathlib, re, sys
p = pathlib.Path("get.sh"); t = p.read_text()
t, n = re.subn(r'DEFAULT_ARCHIVE_SHA256="[^"]*"',
               f'DEFAULT_ARCHIVE_SHA256="{sys.argv[1]}"', t, count=1)
assert n == 1, "get.sh pin line not found"
p.write_text(t)
PY
git add get.sh
git commit -m "Release v$VERSION: pin get.sh archive SHA-256"
git tag "v$VERSION"
git push origin main "v$VERSION"
ASSETS="$ZIP ../pick-shown-$VERSION-plugins.zip ../pick-shown-$VERSION-lite.zip ../pick-shown-$VERSION.tar.gz ../pick-shown-$VERSION-SHA256SUMS.txt ../pick-shown.zip ../pick-shown.tar.gz ../get.sh ../kit-upgrade.py"
[ -f "../pick-shown-$VERSION.tar.zst" ] && ASSETS="$ASSETS ../pick-shown-$VERSION.tar.zst"
# shellcheck disable=SC2086
gh release create "v$VERSION" $ASSETS --repo "$OWNER/$REPO" \
  --title "Pick Shown v$VERSION" --notes-file "$NOTES"
echo "published: https://github.com/$OWNER/$REPO/releases/tag/v$VERSION"
echo "one-liner: curl -fsSL https://raw.githubusercontent.com/$OWNER/$REPO/v$VERSION/get.sh | sh -s -- --profile=core"
echo "verify it now from a temp dir (inspect-first + --dry-run, then core)."
