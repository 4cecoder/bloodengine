#!/bin/sh
# Builds the site and pushes the static export to the gh-pages branch of this repo's origin.
# Run it from anywhere, on a clean checkout of the branch you want to publish. It force-pushes gh-pages,
# which holds nothing but the export. Needs bun and git. Nothing here runs by itself.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
repo=$(git -C "$here" rev-parse --show-toplevel)
remote=${REMOTE:-origin}
rev=$(git -C "$repo" rev-parse --short HEAD)

cd "$here"
bun install --frozen-lockfile
bun run build
bun run check

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cp -R out/. "$tmp"/
touch "$tmp/.nojekyll"
cd "$tmp"
git init -q -b gh-pages
git add -A
git -c user.name="$(git -C "$repo" config user.name)" -c user.email="$(git -C "$repo" config user.email)" commit -q -m "Site from $rev"
git push --force "$(git -C "$repo" remote get-url "$remote")" gh-pages:gh-pages
echo "Pushed gh-pages. Turn on Pages for the gh-pages branch in the repository settings if it is not on yet."
