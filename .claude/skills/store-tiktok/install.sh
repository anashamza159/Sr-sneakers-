#!/usr/bin/env bash
# Install these skills into any project from the GitHub repo that holds them.
# usage:  bash install.sh <github repo url> [branch] [target project dir, default .]
# e.g.    bash install.sh https://github.com/anashamza159/Sr-sneakers- ccr-82a3cda6-6d1496
# Copies .claude/skills/{store-tiktok,kicksor-tiktok-post,sr-tiktok-post} into <target>/.claude/skills and runs setup.sh.
set -e
REPO="$1"; BRANCH="${2:-}"; DEST="${3:-.}"
[ -z "$REPO" ] && { sed -n 2,6p "$0"; exit 1; }
TMP="$(mktemp -d)"
git clone -q --depth 1 ${BRANCH:+-b "$BRANCH"} "$REPO" "$TMP/repo"
mkdir -p "$DEST/.claude/skills"
for s in store-tiktok kicksor-tiktok-post sr-tiktok-post; do
  [ -d "$TMP/repo/.claude/skills/$s" ] && { rm -rf "$DEST/.claude/skills/$s"; cp -r "$TMP/repo/.claude/skills/$s" "$DEST/.claude/skills/"; echo "installed $s"; }
done
rm -rf "$TMP"
bash "$DEST/.claude/skills/store-tiktok/setup.sh"
echo "Done. Skills: /kicksor-tiktok-post, /sr-tiktok-post (engine: store-tiktok). Library: .claude/skills/store-tiktok/library"
