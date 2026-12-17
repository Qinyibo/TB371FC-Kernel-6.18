#!/usr/bin/env bash
set -euo pipefail

if (( $# != 4 )); then
    printf 'Usage: %s linux-reference same-model-reference QS-container new-ext4-run-dir\n' "$0" >&2
    exit 2
fi
project=$(cd -- "$(dirname -- "$0")/.." && pwd)
reference=$(realpath -e -- "$1")
board_ref=$(realpath -e -- "$2")
container=$(realpath -e -- "$3")
run=$(realpath -m -- "$4")
pin=fd7cfd39c88596fec816639ad83cbf3e9d316372
board_pin=d157b92721fbeeab823f56a677b3593babf3afe6
source=$run/source
out=$run/out
grep -qi 'microsoft.*wsl2' /proc/sys/kernel/osrelease
test "$(findmnt -n -o FSTYPE -T "$(dirname -- "$run")")" = ext4
test "$(findmnt -n -o FSTYPE -T "$reference")" = ext4
export ARCH=arm64 LLVM=/usr/lib/llvm-21/bin/ LOCALVERSION=
export PATH=/usr/lib/llvm-21/bin:$PATH
clang --version | sed -n '1p' | grep -E 'clang version 21\.1\.8([[:space:]]|$)'
ld.lld --version | grep -E 'LLD 21\.1\.8([[:space:]]|$)'
export KBUILD_BUILD_USER=tb371fc KBUILD_BUILD_HOST=linux618 KBUILD_BUILD_VERSION=1
KBUILD_BUILD_TIMESTAMP=$(git -C "$reference" show -s --format=%cD "$pin")
export KBUILD_BUILD_TIMESTAMP

printf '%s  %s\n' a3f641609cbb617ea2c3169e5a9edc6c04f89a342e99fd96dacc44f216cdfa81 "$container" |
    sha256sum -c -
mkdir -- "$run"
codec_patch=$run/tfa98xx.patch
guard=$run/tfa98xx-mtp-guard.py
git -C "$board_ref" show "$board_pin:mainline-port/patches/0003-wip-ASoC-codecs-add-support-for-TFA98xx-based-on-dow.patch" |
    sed 's/\r$//' > "$codec_patch"
git -C "$board_ref" show "$board_pin:scripts/r160-sound/tfa98xx-mtp-guard.py" |
    sed 's/\r$//' > "$guard"
printf '%s  %s\n' \
    9d5ca9bf17c37601f17f0ea5271fe81b3f68fb2187a438a4244a76aba74745b7 "$codec_patch" \
    57b07505a43b1f28d74b76737faa9846bb4f2463b8b97a398f003992f105484c "$guard" |
    sha256sum -c -

git -C "$reference" -c core.autocrlf=false worktree add --detach "$source" "$pin"
mkdir -- "$out"
git -C "$source" apply --index --whitespace=fix "$codec_patch"
driver=$source/sound/soc/codecs/tfa98xx-downstream
python3 "$guard" "$driver"
git -C "$source" add -- sound/soc/codecs
git -C "$source" diff --cached --check
for check in 'KEY2 unlock blocked' 'set_mtp(0x%x, 0x%x) blocked' 'mtp_set(%d, %d) blocked'; do
    grep -F "$check" "$driver/tfa_dsp.c"
done

make -C "$source" O="$out" defconfig
(cd "$out"; "$source/scripts/kconfig/merge_config.sh" -m -O "$out" "$out/.config" \
    "$project/configs/tb371fc-linux618-audio.config")
make -C "$source" O="$out" olddefconfig
for symbol in SND_SOC SND_SOC_SM8250 SND_SOC_TFA98XX; do
    grep -Fx "CONFIG_$symbol=m" "$out/.config"
done
make -C "$source" O="$out" -j"${JOBS:-$(nproc)}" Image modules
codec=$out/sound/soc/codecs/snd-soc-tfa98xx.ko
machine=$out/sound/soc/qcom/snd-soc-sm8250.ko
for module in "$codec" "$machine"; do
    llvm-readelf --file-header "$module" | grep -Eq 'Machine:[[:space:]]+AArch64'
    modinfo -F vermagic "$module" | grep -F "$(cat "$out/include/config/kernel.release")"
done
modinfo -F alias "$codec" | grep -F 'nxp,tfa9894'
sha256sum -- "$container" "$codec_patch" "$guard" "$out/.config" "$codec" "$machine" > "$run/build.sha256"
printf 'BUILD_ONLY: TFA9894 and SM8250/QDSP6 modules in %s\n' "$run"
