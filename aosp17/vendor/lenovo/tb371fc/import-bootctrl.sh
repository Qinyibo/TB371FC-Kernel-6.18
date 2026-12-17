#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Usage: import-bootctrl.sh /path/to/android_hardware_qcom_bootctrl
set -euo pipefail
test "$#" -eq 1
source_repo=$(realpath "$1")
here=$(dirname "$(realpath "$0")")
rev=846dfb0652cc142e1783cbe085783527bbe4a190
test "$(git -C "$source_repo" rev-parse --verify "$rev^{commit}")" = "$rev"
test ! -e "$here/caf"
test ! -L "$here/caf"
stage=$(mktemp -d "$here/.import.XXXXXXXX")
trap 'rm -r -- "$stage"' EXIT
git -C "$source_repo" archive --format=tar "$rev" NOTICE \
    1.1/libboot_control_qti/libboot_control_qti.{h,cpp} \
    gpt-utils/{gpt-utils,recovery-ufs-bsg}.{h,cpp} | tar -xf - -C "$stage"
cd "$stage"
# Run outside the enclosing Git worktree. The external source is immutable.
GIT_CEILING_DIRECTORIES="$here" git apply --unidiff-zero --check --whitespace=error "$here/tb371fc-caf.patch"
GIT_CEILING_DIRECTORIES="$here" git apply --unidiff-zero --whitespace=error "$here/tb371fc-caf.patch"
sha256sum -c "$here/caf.sha256"
cd "$here"
mv -T "$stage" caf
trap - EXIT
