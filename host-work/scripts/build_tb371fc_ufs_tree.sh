#!/usr/bin/env bash
set -euo pipefail

stable=/var/tmp/tb371fc-evolution-6.18.64
work=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-20/new-chat-6/work
repo="$work/TB371FC-Kernel-Evolution"
board_parent="$stable/ufs-board"
board="$board_parent/source"
out="${TB371FC_UFS_OUT_DIR:-$board_parent/out}"
artifact="$work/tb371fc-ufs-dtb-build"
input="$work/staged-tb371fc-ufs.dts"
rel=arch/arm64/boot/dts/qcom/sm8250-lenovo-tb371fc.dts

test -s "$input"
mkdir -p "$board_parent" "$artifact"
if [[ ! -e "$board/.git" ]]; then
  git -C "$stable/source" worktree add --quiet --detach "$board" fd7cfd39c88596fec816639ad83cbf3e9d316372
  git -C "$board" apply "$repo"/patches/platform/000[12]-*.patch
  git -C "$board" add -- Documentation/devicetree/bindings/arm/qcom.yaml arch/arm64/boot/dts/qcom
fi
cp -- "$input" "$board/$rel"
git -C "$board" diff --check
git -C "$board" diff -- "$rel" > "$artifact/ufs-source.diff"
test -s "$artifact/ufs-source.diff"
make --no-print-directory -C "$board" "O=$out" ARCH=arm64 LLVM=-21 defconfig
make --no-print-directory -C "$board" "O=$out" ARCH=arm64 LLVM=-21 -j4 qcom/sm8250-lenovo-tb371fc.dtb

compiled="$out/arch/arm64/boot/dts/qcom/sm8250-lenovo-tb371fc.dtb"
"$out/scripts/dtc/dtc" -q -q -q -I dtb -O dts "$compiled" > "$board_parent/ufs-board.dts"
python3 "$work/verify_tb371fc_ufs_dtb.py" "$compiled"
cp -- "$compiled" "$artifact/"
cp -- "$out/.config" "$artifact/config"
(cd "$artifact" && sha256sum config sm8250-lenovo-tb371fc.dtb | tee SHA256SUMS)
