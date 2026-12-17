#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Materialize only the pinned C and header files, never historical Kbuild output.
set -euo pipefail
test "$#" -eq 2
here=$(dirname "$(realpath "$0")")
archive=$(realpath "$1")
dst=$(realpath -m "$2")
test ! -e "$dst"
(cd "$archive" && sha256sum --strict -c "$here/sources.sha256")
mkdir "$dst"
cp -R "$here/oot/." "$dst/"
while read -r digest path; do
    install -m 0644 "$archive/$path" "$dst/$path"
done < "$here/sources.sha256"
patch --batch --forward --fuzz=0 -d "$dst" -p1 < "$here/0002-oot-strict.patch"
patch --batch --forward --fuzz=0 -d "$dst" -p1 < "$here/0004-card-deferred-probe.patch"
patch --batch --forward --fuzz=0 -d "$dst" -p1 < "$here/0010-nt36523-panel-pm.patch"
