#!/usr/bin/env bash
set -euo pipefail
if [[ $# != 1 ]]; then
    echo "Usage: $0 AOSP_HEADERS_DIR" >&2
    exit 2
fi
root=$(cd "$(dirname "$0")/../../.." && pwd)
mkdir -p -- "$1"
dest=$(cd -- "$1" && pwd)
while read -r project commit; do
    path="$dest/$project"
    if [[ ! -e "$path" ]]; then
        mkdir -p -- "$path"
        git -C "$path" init -q
        git -C "$path" fetch -q --depth=1 "https://android.googlesource.com/platform/$project" "$commit"
        git -C "$path" checkout -q --detach FETCH_HEAD
    fi
    [[ -e "$path/.git" && $(git -C "$path" rev-parse HEAD) == "$commit" && \
       -z $(git -C "$path" status --porcelain --untracked-files=all) ]] || {
        echo "AOSP header checkout does not match lock: $project $commit" >&2
        exit 1
    }
done < "$root/docs/resources/qs-aosp-pins.tsv"
