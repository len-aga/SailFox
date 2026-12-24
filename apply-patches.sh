#!/usr/bin/env bash
set -euo pipefail

root=$(cd -- "$(dirname -- "$0")" && pwd)
source_tree=${1:?Usage: ./apply-patches.sh /path/to/firefox-source}
patches=()
while IFS= read -r patch; do
    patches+=("$root/patches/$patch")
done < "$root/patches/series"

git -C "$source_tree" apply --check "${patches[@]}"
git -C "$source_tree" apply "${patches[@]}"
