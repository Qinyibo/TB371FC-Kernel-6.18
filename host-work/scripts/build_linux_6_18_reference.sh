#!/usr/bin/env bash
set -euo pipefail

session_dir=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-20/new-chat-6/work
reference_repo="$session_dir/references/linux-6.18"
build_parent=/var/tmp/tb371fc-evolution-6.18.64
kernel_commit=fd7cfd39c88596fec816639ad83cbf3e9d316372
result_dir="$session_dir/linux-6.18.64-reference-build"
src_dir="$build_parent/source"
out_dir="$build_parent/out"
local_reference="$build_parent/reference.git"

mkdir -p "$build_parent" "$result_dir"
if [[ ! -d "$src_dir/.git" ]]; then
  if [[ ! -d "$local_reference" ]]; then
    staged_reference=$(mktemp -d "$build_parent/reference.XXXXXX")
    cp -R -- "$reference_repo/." "$staged_reference/"
    test "$(git -C "$staged_reference" rev-parse 'refs/tags/v6.18.64^{}')" = "$kernel_commit"
    mv -- "$staged_reference" "$local_reference"
  fi
  git clone --quiet --no-checkout --no-hardlinks -- "$local_reference" "$src_dir"
fi
git -C "$src_dir" -c advice.detachedHead=false checkout --quiet --detach "$kernel_commit"
git -C "$src_dir" diff --exit-code HEAD
test "$(git -C "$src_dir" rev-parse HEAD)" = "$kernel_commit"
mkdir -p "$out_dir"

make_cmd=(make --no-print-directory -C "$src_dir" "O=$out_dir" ARCH=arm64 LLVM=-21)
printf 'Kernel commit %s\n' "$kernel_commit"
clang-21 --version | head -n 1
ld.lld-21 --version
make --version | head -n 1

"${make_cmd[@]}" defconfig
"${make_cmd[@]}" -j12 qcom/sm8250-xiaomi-elish-boe.dtb qcom/sm8250-mtp.dtb Image.gz

cp -- "$out_dir/.config" "$result_dir/config"
cp -- "$out_dir/arch/arm64/boot/Image.gz" "$result_dir/Image.gz"
cp -- "$out_dir/arch/arm64/boot/dts/qcom/sm8250-xiaomi-elish-boe.dtb" "$result_dir/"
cp -- "$out_dir/arch/arm64/boot/dts/qcom/sm8250-mtp.dtb" "$result_dir/"
(cd "$result_dir" && sha256sum config Image.gz sm8250-xiaomi-elish-boe.dtb sm8250-mtp.dtb | tee SHA256SUMS)
printf 'Reference build complete %s\n' "$kernel_commit"
