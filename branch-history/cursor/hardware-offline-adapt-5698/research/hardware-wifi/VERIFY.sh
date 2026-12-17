#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")" && pwd)
repo=$(cd -- "$root/../.." && pwd)

bash -n "$root/BUILD.sh"
bash -n "$root/scripts/classify-wifi.sh"
shellcheck "$root/BUILD.sh" "$root/scripts/classify-wifi.sh"
TB371FC_HOST_DRY=1 bash "$root/scripts/classify-wifi.sh"

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir -p "$work/arch/arm64/boot/dts/qcom"
fixture=$work/arch/arm64/boot/dts/qcom/sm8250-lenovo-tb371fc-kexec-source.dts
cp "$root/PATCHSET/kexec-before.dts.fixture" "$fixture"
patch --dry-run -p1 --forward -d "$work" \
	< "$root/PATCHSET/0001-arm64-dts-enable-qca6390-on-ack-kexec.patch" \
	>/dev/null
patch -p1 --forward -d "$work" \
	< "$root/PATCHSET/0001-arm64-dts-enable-qca6390-on-ack-kexec.patch" \
	>/dev/null
grep -q 'sm8250-lenovo-tb371fc-qca6390.dtsi' "$fixture"
grep -q 'gpio-reserved-ranges' "$fixture"

bash "$root/BUILD.sh"

# 确认候选没有把 mem= 或触控写进去。
if grep -R -n -E 'mem=4608|novatek|nt36523_ts|max_brightness' "$root/PATCHSET" --include='*.dtsi' --include='*.patch' --include='*.snippet'; then
	printf '候选碰了内存或触控\n' >&2
	exit 5
fi

printf 'WIFI_VERIFY_STATIC_OK repo=%s\n' "$repo"
