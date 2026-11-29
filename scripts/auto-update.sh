#!/usr/bin/env sh
set -eu
repo_root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$repo_root"
git add .
if git diff --cached --quiet; then
    exit 0
fi
git commit -m auto update
git push origin main
