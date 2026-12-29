#!/bin/bash
# Builds the site from the committed HEAD in a temporary worktree, and force-pushes the export to the
# gh-pages branch of the remote. It touches no other branch: the only ref it pushes is refs/heads/gh-pages,
# which holds nothing but the export. Stops on the first error. Nothing here runs by itself.
#
#   site/deploy.sh            # pushes to origin
#   REMOTE=other site/deploy.sh
set -euo pipefail

repo=$(git -C "$(dirname "$0")" rev-parse --show-toplevel)
remote=${REMOTE:-origin}
rev=$(git -C "$repo" rev-parse --short HEAD)
url=$(git -C "$repo" remote get-url "$remote")
name=$(git -C "$repo" config user.name)
email=$(git -C "$repo" config user.email)

if [ -n "$(git -C "$repo" status --porcelain)" ]; then
  echo "Note: uncommitted changes are not published; only the commit $rev is." >&2
fi

tmp=$(mktemp -d)
cleanup() {
  git -C "$repo" worktree remove --force "$tmp/src" 2>/dev/null || true
  rm -rf "$tmp"
}
trap cleanup EXIT

git -C "$repo" worktree add --detach "$tmp/src" HEAD
(
  cd "$tmp/src/site"
  bun install --frozen-lockfile
  bun run build
  bun run check
)

mkdir "$tmp/pages"
cp -R "$tmp/src/site/out/." "$tmp/pages/"
touch "$tmp/pages/.nojekyll"
cd "$tmp/pages"
git init -q -b gh-pages
git add -A
git -c user.name="$name" -c user.email="$email" commit -q -m "Site from $rev"
git push --force "$url" refs/heads/gh-pages:refs/heads/gh-pages
echo "Pushed gh-pages from $rev. Turn on Pages for the gh-pages branch in the repository settings if it is not on yet."
