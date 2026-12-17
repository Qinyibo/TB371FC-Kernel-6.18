#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")" && pwd)
bash -n "$root/BUILD.sh" "$root/scripts/measure-refresh.sh"
shellcheck "$root/BUILD.sh" "$root/scripts/measure-refresh.sh"
python3 -m py_compile "$root/scripts/refresh_math.py"
TB371FC_HOST_DRY=1 bash "$root/scripts/measure-refresh.sh"
bash "$root/BUILD.sh"

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir -p "$work/a/drivers/gpu/drm/panel" "$work/b/drivers/gpu/drm/panel"
src_a=$work/a/drivers/gpu/drm/panel/panel-novatek-nt36523.c
src_b=$work/b/drivers/gpu/drm/panel/panel-novatek-nt36523.c
cp "$root/PATCHSET/panel-mode-60hz.fixture.c" "$src_a"
cp "$root/PATCHSET/panel-mode-60hz.fixture.c" "$src_b"
patch -p1 --forward -d "$work/a" < "$root/PATCHSET/A-fixed-120hz-test122-timings.patch" >/dev/null
patch -p1 --forward -d "$work/b" < "$root/PATCHSET/B-dual-60-120.patch" >/dev/null
grep -q 'vtotal = 2050' "$src_a"
if grep -q 'vtotal = 4100' "$src_a"; then
	printf '固定 120Hz 补丁仍留下 60Hz vtotal\n' >&2
	exit 5
fi
grep -q 'vtotal = 4100' "$src_b"
grep -q 'vtotal = 2050' "$src_b"
grep -q 'DRM_MODE_TYPE_PREFERRED' "$src_b"
# 60Hz 必须仍是第一项。
first=$(grep -n 'vtotal = ' "$src_b" | head -n 1)
printf '%s\n' "$first" | grep -q '4100'
printf 'HZ_VERIFY_STATIC_OK\n'
