#!/usr/bin/env bash
set -euo pipefail

if [[ $# != 5 ]]; then
    echo "Usage: $0 WORKSPACE PROJECT_PATH GITHUB_REPO REVISION DOWNLOAD_DIR" >&2
    exit 2
fi

workspace=$(cd "$1" && pwd -P)
project=$2
repository=$3
revision=$4
downloads=$5

if [[ ! "$project" =~ ^[[:alnum:]_.-]+(/[[:alnum:]_.-]+)*$ ||
      "/$project/" == */../* || "/$project/" == */./* ||
      ! "$repository" =~ ^[[:alnum:]_.-]+/[[:alnum:]_.-]+$ ||
      ! "$revision" =~ ^([0-9a-f]{40}|refs/tags/[[:alnum:]_.-]+)$ ]]; then
    echo "Expected a relative project path, GitHub owner/repo, and commit SHA or tag ref" >&2
    exit 2
fi

destination="$workspace/$project"
if [[ -e "$destination" || -L "$destination" ]]; then
    echo "Project path already exists: $destination" >&2
    exit 1
fi

mkdir -p "$downloads" "$(dirname "$destination")"
archive="$downloads/${project//\//.}-${revision##*/}.tar.gz"
# Keep partially extracted Android.bp files out of Soong's source scan.
stage=$(mktemp -d "$(dirname "$workspace")/.venus-source.XXXXXX")
trap 'rm -rf -- "$stage"' EXIT

if [[ ! -f "$archive" ]]; then
    curl --fail --location --silent --show-error --retry 3 --connect-timeout 20 \
        --speed-limit 1024 --speed-time 90 \
        "https://codeload.github.com/$repository/tar.gz/$revision" -o "$archive.part"
    mv -- "$archive.part" "$archive"
fi

commit=$(set +o pipefail; gzip -dc -- "$archive" | git get-tar-commit-id)
[[ "$commit" =~ ^[0-9a-f]{40}$ ]]
if [[ "$revision" =~ ^[0-9a-f]{40}$ && "$revision" != "$commit" ]]; then
    printf 'Archive commit mismatch: expected %s, got %s\n' "$revision" "$commit" >&2
    exit 1
fi
tar -xzf "$archive" --strip-components=1 -C "$stage"
mv -T -- "$stage" "$destination"

printf '%s %s\n' "$commit" "$project"
sha256sum -- "$archive"
