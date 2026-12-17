#!/system/bin/sh
# apply-graphics-080.sh — test-080 图形栈 RAM 重放（可逆）
# 用法（在设备上，root）：
#   sh apply-graphics-080.sh <workdir>
# 前置：/data/local/tmp/gfx/ 下已放好
#   allocator            （sha 87ff17f3...）
#   mapper.minigbm.so    （sha 7087d95f...）
#   libEGL_mesa.so       （sha c5463cf7...）
#   libGLESv2_mesa.so    （sha 789db2ee...）
#   libgallium_dri.so    （sha b820d0bd...）
set -eu

W=${1:-/data/local/tmp/gfx}
say() { echo "[gfx] $*"; }
die() { echo "[gfx][FAIL] $*"; exit 1; }

[ "$(id -u)" = 0 ] || die "need root"
[ -d "$W" ] || die "missing $W"

hash_of() { sha256sum "$1" | cut -d' ' -f1; }

need() { # need <file> <expect>
    [ -f "$1" ] || die "missing file $1"
    h=$(hash_of "$1")
    [ "$h" = "$2" ] || die "hash mismatch $1: $h != $2"
    say "ok  $(basename "$1")  ${h%%??????????}"
}

need "$W/allocator"         87ff17f358920db2a8389067b05a642dfff4783a1d86d48928b8ef105b3ff50e
need "$W/mapper.minigbm.so" 7087d95fff0059afdaa1123b01832d7e3dc6451a54b9e84af1482bd065267cb0
need "$W/libEGL_mesa.so"    c5463cf7dd5b3177a84ff1747ef360532e7969017346152f5e52b8973835eefd
need "$W/libGLESv2_mesa.so" 789db2eee83306dcd78d376747dc791d5cdd4245d35dabbecfaeaf0524f5d348
need "$W/libgallium_dri.so" b820d0bdf4f8603a0950699c163cb01a76fbfcf2dcfc72eb286647d0ed257404

# 1. Allocator 二进制
A=/vendor/bin/hw/android.hardware.graphics.allocator-service.minigbm
[ -f "$A" ] || die "allocator target missing: $A"
cp -f "$A" "$W/orig-allocator" 2>/dev/null || true
mount --bind "$W/allocator" "$A" || die "bind allocator failed"
say "bound allocator -> $A  ($(hash_of "$A" | cut -c1-10))"
chmod 0755 "$A" 2>/dev/null || true

# 2. Mapper
M=/vendor/lib64/hw/mapper.minigbm.so
[ -f "$M" ] || die "mapper target missing: $M"
cp -f "$M" "$W/orig-mapper" 2>/dev/null || true
mount --bind "$W/mapper.minigbm.so" "$M" || die "bind mapper failed"
say "bound mapper -> $M  ($(hash_of "$M" | cut -c1-10))"

# 3. Mesa 三件
E=/vendor/lib64/egl
for f in libEGL_mesa.so libGLESv2_mesa.so libgallium_dri.so; do
    [ -f "$E/$f" ] || die "mesa target missing: $E/$f"
    cp -f "$E/$f" "$W/orig-$f" 2>/dev/null || true
    mount --bind "$W/$f" "$E/$f" || die "bind $f failed"
    say "bound $f -> $E/$f  ($(hash_of "$E/$f" | cut -c1-10))"
done

# 4. 属性
setprop persist.graphics.egl mesa || say "WARN: setprop persist.graphics.egl failed"
setprop vendor.minigbm.debug nocompression || say "WARN: setprop vendor.minigbm.debug failed"
say "persist.graphics.egl=$(getprop persist.graphics.egl)"
say "vendor.minigbm.debug=$(getprop vendor.minigbm.debug)"

# 5. 记录
say "uptime=$(cat /proc/uptime)"
say "done. next: restart graphics services (ordered) then verify"
