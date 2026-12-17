#!/bin/bash
# SPDX-License-Identifier: GPL-2.0
# The pinned ACK source already contains Venus patch 0012.
set -euo pipefail
test "$#" = 4
src=$(realpath "$1")
obj=$(realpath "$2")
patches=$(realpath "$3")
work=$(realpath -m "$4")
mkdir "$work"
cd "$work"
rel=drivers/media/platform/qcom/venus
mkdir -p "$rel"
cp "$src/$rel/"{*.c,*.h,Makefile} "$rel/"
test "$(git hash-object "$rel/vdec.c")" = 54ee6ae5ba1d64aa630f8e57b352da36d61b5e0f
test "$(git hash-object "$rel/hfi.c")" = 675e6fd1e9fae40177349c0bc68f38c326b9aa25
sha256sum -c <<SUM
4ab9a21a70fbf35e8f88245f5ce5bed6a0f83e83d33c1618481ee682ba588f27  $obj/.config
b1b548724988aa24ba4c623432a3f2ce401a474464ed119d94bb656940aec071  $obj/Module.symvers
SUM
# patches/ack-61865 at 4019707736ea0c38e976afc4776bd7fda6ca2275
while read -r sha file; do
    echo "$sha  $patches/$file" | sha256sum -c -
    patch --batch --forward --fuzz=0 -p1 < "$patches/$file"
done <<'SERIES'
55da726f15d133f76a7523c55cf977c3e528548a1933f5d728cb4f8b08247620  0017-media-venus-decoder-session-csd.patch
f9a3732194c33580b40a8119a305f4a1af935e5a82239b2da20060a3208448d9  0018-media-venus-streaming-lifecycle.patch
1191777fc41c82d911f5a558a6dd64eb05e9ae42332512186d85dd04725d8dc3  0020-media-venus-preserve-decoded-visible-rectangle.patch
3d4199eb8ada11c60bac0f8450b80d876b737d989ff60d893618d6494c79a3b4  0021-media-venus-release-unattached-decoder-sessions.patch
SERIES
# Exact result of the integrated 07-venus.patch, including the initial delta.
test "$(git hash-object "$rel/vdec.c")" = e59e31df14a965856666f67c4f05f0a348f73f7c
test "$(git hash-object "$rel/hfi.c")" = 668738ee04b45ef200baf417c905c9436abec429
clang --version | grep -F r596125
test "$(pahole --version)" = v1.22
make -C "$src" O="$obj" M="$work/$rel" ARCH=arm64 LLVM=1 -j4 \
    KCFLAGS="-Werror -fdebug-prefix-map=$work=/android" modules
for name in venus-core.ko venus-dec.ko; do
    llvm-strip --strip-debug "$rel/$name" -o "$name"
    sha256sum "$name"
done
