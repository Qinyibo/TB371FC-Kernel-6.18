#!/bin/sh
set -eu
echo '=== 1. WSL PROCESS & LOCK CHECK ==='
for p in /proc/[0-9]*/comm; do
    if read -r name < "$p" 2>/dev/null; then
        case "$name" in ninja|make|clang*|ld.lld|soong_build|unshare|chroot|patch|pahole|mkfs.erofs) echo "BUSY: $p $name";; esac
    fi
done
echo 'LOCK_HOLDERS:'
ls -la /var/tmp/role47-01a293b9/.build-lock /var/tmp/role47-01a293b9/graph.lock /root/ack-net.A9YKhA/build/.compile-lock
echo 'STRAY_MOUNTS:'
grep -E 'role47-01a293b9/ubuntu/mnt|role47-01a293b9/ubuntu/input|kstack-37487d7c/graph.*/mnt|hwc02-37487d7c|v03v04|v04\.' /proc/mounts || echo NONE

echo '=== 2. AOSP HWC CLEAN BASE CHECK ==='
cd /var/tmp/role47-01a293b9/ubuntu/work
sha256sum -c - <<'SHA'
220ae86713115e2139f379b717dfae7c7e70ab2532f9745cdfd3993c2f1cb1d8  external/drm_hwcomposer/drm/DrmDisplayPipeline.cpp
7df71696a9dd01dad60fe9ca9f621b32e56b7fb68bc2c7b46e0f31188ddef648  external/drm_hwcomposer/drm/DrmAtomicStateManager.cpp
0a87689cb7024824ad10a9074c29516d8b3e4cd6a48dd55570d2f81c947b344f  external/drm_hwcomposer/compositor/CompositionPlanner.h
691fcb0e3bffc8f251061bf7b920fbd3d99741075382cccc3bb5bff8e258d322  external/drm_hwcomposer/hwc/HwcDisplay.cpp
e3be2a9f2d18a7fa00d9920f288e4d1ed5057c50c4bd6cc3fc8499d0323a133b  external/drm_hwcomposer/hwc/HwcDisplay.h
7d7c2cc1a408ad729dcc2c9c95eab446905ec0c39e4e39469d730fb36222cf57  external/drm_hwcomposer/hwc/HwcLayer.h
adad4c85d4d6707a39e803918baf2516252d73d737e9301ab959addc7ee2a5f6  external/drm_hwcomposer/hwc3/CommandResultWriter.h
8dcf09e39cf24f273c2462c77eff555948b7bd9fa3682e53854ec9229388917e  external/drm_hwcomposer/hwc3/ComposerClientUtils.cpp
2aabbff604b48a6d37cff27ab444d45f7daa617897211017005983a6daff5a1f  external/drm_hwcomposer/compositor/GenericCompositionPlanner.cpp
SHA

echo '=== 3. ACK BASE CLEAN CHECK ==='
cd /root/ack-net.A9YKhA/build
sha256sum -c live.sha256
sha256sum -c pre-attach/current.sha256

echo '=== 4. VERIFY COMPILED K1/K2 DITHER & GC ASM ==='
G=$(cat /var/tmp/kstack-37487d7c/current)
echo "GRAPH=$G"
echo '--- _dpu_encoder_setup_dither (expect mov 8 / aa) ---'
awk '/<_dpu_encoder_setup_dither>:/,/^$/' "$G/ab30_dither/dither.asm" | head -n 40
echo '--- dpu_setup_dspp_gc (expect 0x17c0/0x17c4/0x17cc/0x17d4/0x17dc) ---'
awk '/<dpu_setup_dspp_gc>:/,/^$/' "$G/ab30_dither_gc/gamma.asm" | head -n 55
echo '--- HWC02 ELF 16K & NEEDED vs HWC01 ---'
HWC01=<HOST_HOME>/Documents/Codex/2026-12-21/tb371fc-android-17-qpr2-ack-6-2/work/composer.hdr
HWC02=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/hwc02/composer.hwc02
diff -u <(readelf -d "$HWC01" | grep NEEDED) <(readelf -d "$HWC02" | grep NEEDED) && echo NEEDED_IDENTICAL
readelf -lW "$HWC02" | awk '/^  LOAD/{print $0; if($NF != "0x4000" && $NF != "0x10000") exit 1}'
echo PASS1_WSL_OK
