#!/usr/bin/env bash
set -euo pipefail

work=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-20/new-chat-6/work
launcher="$work/ack-build-prep/git-repo-check/repo"
manifest="$work/TB371FC-Kernel-Evolution/manifests/android16-6.12.lock.xml"
expected=73f5025e41ebf873f7a296ab2388406cfbd66f28778f77c52021a12038e992ca
dest=/var/tmp/tb371fc-ack16-6.12.96
prefix=/var/tmp/tb371fc-ack16-6.12.96-lock

printf '%s  %s\n' "$expected" "$manifest" | sha256sum -c -
mkdir -p "$dest" "$prefix"
cp -- "$manifest" "$prefix/default.xml"
cd "$dest"

repo_cmd=(python3 -B "$launcher")
if [[ ! -s .repo/manifest.xml ]]; then
  "${repo_cmd[@]}" init --standalone-manifest -u "file://$prefix/default.xml" \
    --depth=1 --partial-clone --clone-filter=blob:none --no-clone-bundle \
    --no-use-superproject --repo-url=https://gerrit.googlesource.com/git-repo \
    --repo-rev=stable </dev/null
fi
test "$(sha256sum .repo/manifests/default.xml | awk '{print $1}')" = "$expected"

"${repo_cmd[@]}" sync -c --optimized-fetch --no-clone-bundle --no-tags \
  --no-use-superproject --fail-fast -j4 "$@" </dev/null

test "$(git -C common rev-parse HEAD)" = 14d40582269013a9bc6df12b2479da18f27e3d33
test "$(git -C build/kernel rev-parse HEAD)" = 8eaf234d68766e91ec331a09ef35eece009a3657
test -f tools/bazel
printf 'ACK and Kleaf source revisions verified\n'
