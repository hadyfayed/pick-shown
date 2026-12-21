#!/bin/sh
# publish.sh — one-command release. Every decision is already made:
#   name esegments-design-kit, licence MIT (+NOTICE trademarks),
#   version from ./VERSION, public repo, tag v<VERSION>.
# The ONLY external prerequisite is an authenticated GitHub account:
#   gh auth login        # once, credentials stay in gh's store
#   sh tools/publish.sh  # everything else happens here
# Owner is taken from the authenticated account — never guessed.
# Refuses: dirty tree, failing detector, existing tag/release,
# unauthenticated gh. Never force-pushes, never deletes.
set -eu
cd "$(dirname "$0")/.."
VERSION="$(cat VERSION)"
REPO_NAME="${KIT_REPO_NAME:-esegments-design-kit}"
command -v gh >/dev/null || { echo "publish: gh CLI required" >&2; exit 2; }
gh auth status >/dev/null 2>&1 || { echo "publish: run 'gh auth login' first (sole external step)" >&2; exit 2; }
OWNER="$(gh api user --jq .login)"
[ -n "$(git status --porcelain)" ] && { echo "publish: dirty tree, commit first" >&2; exit 2; }
python3 tools/detector.py . --summary >/dev/null || { echo "publish: detector floor, refusing" >&2; exit 1; }
python3 tools/make_release.py --version "$VERSION"
ZIP="../esegments-design-kit.zip"
SHA="$(python3 -c "import hashlib,sys;print(hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" "$ZIP")"
# Fill get.sh defaults with the real owner + archive hash, commit, tag.
python3 - "$OWNER" "$REPO_NAME" "$SHA" <<'PY'
import pathlib, sys
owner, repo, sha = sys.argv[1:4]
p = pathlib.Path("get.sh"); t = p.read_text()
t = t.replace("<OWNER>/<REPO>", f"{owner}/{repo}")
t = t.replace('DEFAULT_ARCHIVE_SHA256=""', f'DEFAULT_ARCHIVE_SHA256="{sha}"')
t = t.replace("STATUS: NOT PUBLISHED YET. The default download URL below is a\n# placeholder (<OWNER>/<REPO>) and this script refuses to run against\n# it. When the kit is pushed, the release process fills in the real\n# pinned URL + archive SHA-256 here, and the front-door command is:",
              "Published by tools/publish.sh; pinned URL + archive SHA-256 below.\n# Front-door command:")
p.write_text(t)
PY
if [ -n "$(git status --porcelain)" ]; then
  git add get.sh && git commit -m "Publish v$VERSION: fill get.sh owner + archive SHA"
fi
git tag "v$VERSION" 2>/dev/null || { echo "publish: tag v$VERSION exists, refusing" >&2; exit 2; }
if git remote get-url origin >/dev/null 2>&1; then
  git push origin HEAD "v$VERSION"
else
  gh repo create "$OWNER/$REPO_NAME" --public --source=. --remote=origin --push
  git push origin "v$VERSION"
fi
gh release create "v$VERSION" "$ZIP" ../esegments-design-kit.tar.gz \
  ../esegments-design-kit-0.1.0-lite.zip ../SHA256SUMS.txt \
  --title "E-Segments Kit v$VERSION" \
  --notes "Idea to product, design included, human decides. Verify: sha256 $SHA"
echo "published: https://github.com/$OWNER/$REPO_NAME/releases/tag/v$VERSION"
echo "one-liner: curl -fsSL https://raw.githubusercontent.com/$OWNER/$REPO_NAME/v$VERSION/get.sh | sh -s -- --profile=core"
