#!/usr/bin/env bash
# Usage: script source.c original.img new_output_dir gcc [compiler search paths...]
set -euo pipefail
test "$#" -ge 4
here=$(dirname "$(realpath "$0")")
src=$(realpath "$1")
base=$(realpath "$2")
mkdir "$3"
cd "$3"
shift 3
echo "4b6bfc33fe5464373bafad1f7d53c133e7b6f64140216f85774ea2ac50cd934b  $base" | sha256sum -c -
tr -d '\r' < "$src" > base.c
echo '1dbe9ef3e7777bc767a118188719ea1e48be276562ddf5c5ffa0aef8ebc1ae77  base.c' | sha256sum -c -
cc=("$@" -static -O2 -Wall -Wextra -Werror -DTB371FC_RETURN_AT=420)
mkdir ref
cp base.c ref/android-guard.c
"${cc[@]}" ref/android-guard.c -o old
patch --fuzz=0 -o android-guard.c base.c < "$here/0001-a17-qti-gpt-parent.patch"
"${cc[@]}" android-guard.c -o guard
sha256sum old guard
target=bin/tb371fc-android-guard
bash "$here/../repack-member.sh" "$base" "$target" guard pack
cmp old "pack/before/$target"
mv pack/boot.img boot-a17-qti-gpt.img
sha256sum boot-a17-qti-gpt.img
