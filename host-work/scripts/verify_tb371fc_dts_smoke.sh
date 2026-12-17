#!/usr/bin/env bash
set -euo pipefail

workspace=/var/tmp/tb371fc-evolution-6.18.64/board
repeat_out=$(mktemp -d "$workspace/repeat.XXXXXX")
first_out="$workspace/out"
rel=arch/arm64/boot/dts/qcom/sm8250-lenovo-tb371fc.dtb
make --no-print-directory -C "$workspace/source" "O=$repeat_out" ARCH=arm64 LLVM=-21 defconfig
make --no-print-directory -C "$workspace/source" "O=$repeat_out" ARCH=arm64 LLVM=-21 -j4 qcom/sm8250-lenovo-tb371fc.dtb
cmp "$first_out/.config" "$repeat_out/.config"
cmp "$first_out/$rel" "$repeat_out/$rel"
sha256sum "$repeat_out/$rel"
printf 'Fresh output verifies byte-identical config and DTB\n'
