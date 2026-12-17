#!/system/bin/sh
# apply-all-080.sh — test-080 一次性应用全部运行时配置（在 ADB 一上线就跑）
# 用法：sh apply-all-080.sh <gfxdir>
set -u
G=${1:-/data/local/tmp/gfx}
say() { echo "[apply] $*"; }

# ---------- 0. 前置：memfd ----------
setprop sys.use_memfd true
say "memfd=$(getprop sys.use_memfd)"

# ---------- 1. 图形：allocator / mapper ----------
A=/vendor/bin/hw/android.hardware.graphics.allocator-service.minigbm
M=/vendor/lib64/hw/mapper.minigbm.so
if [ -f "$G/allocator" ]; then
    mount --bind "$G/allocator" "$A" 2>/dev/null && say "allocator bound $(sha256sum "$A" | cut -c1-10)"
fi
if [ -f "$G/mapper.minigbm.so" ]; then
    mount --bind "$G/mapper.minigbm.so" "$M" 2>/dev/null && say "mapper bound $(sha256sum "$M" | cut -c1-10)"
fi

# ---------- 2. 图形：Mesa EGL overlay ----------
if [ -f "$G/libEGL_mesa.so" ]; then
    O=/data/local/tmp/egl-overlay
    mkdir -p "$O"
    cp -a /vendor/lib64/egl/. "$O"/ 2>/dev/null
    cp -f "$G/libEGL_mesa.so" "$G/libGLESv2_mesa.so" "$G/libgallium_dri.so" "$O"/ 2>/dev/null
    mount --bind "$O" /vendor/lib64/egl 2>/dev/null && say "egl overlay bound $(sha256sum /vendor/lib64/egl/libEGL_mesa.so | cut -c1-10)"
fi
setprop persist.graphics.egl mesa
setprop vendor.minigbm.debug nocompression
say "egl prop=$(getprop persist.graphics.egl) minigbm=$(getprop vendor.minigbm.debug)"

# ---------- 3. PDB + lights fixtures ----------
if [ -x /data/local/tmp/fixtures.sh ]; then
    sh /data/local/tmp/fixtures.sh 2>&1 | while read -r l; do say "fixtures| $l"; done
fi

# ---------- 4. Audio stub ----------
if [ -x /data/local/tmp/audio.sh ]; then
    sh /data/local/tmp/audio.sh apply 2>&1 | while read -r l; do say "audio| $l"; done
fi

# ---------- 5. 控制台级别 ----------
dmesg -n 4 2>/dev/null
say "printk=$(cat /proc/sys/kernel/printk)"

say "uptime=$(cat /proc/uptime)"
say "done"
