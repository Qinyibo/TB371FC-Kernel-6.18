#!/bin/sh
set -eu
W=/var/tmp/role47-01a293b9/ubuntu/work
echo "=== 1. VERIFY ST2094_40.H REMOVED ==="
test ! -e "$W/frameworks/native/libs/tonemap/include/tonemap/st2094_40.h" && echo "ST2094_40_H_ABSENT_OK" || echo "LEFTOVER_ST2094_40_H"
echo "=== 2. VERIFY NO HDR10P/WB LEFTOVERS IN WORK TREE ==="
grep -rn 'in_libtonemap_hdr10pLut\|setPictureProfileHandle(\*maybeSurfaceInput' \
    "$W/frameworks/native/libs/tonemap" \
    "$W/frameworks/native/libs/gui/Surface.cpp" \
    "$W/frameworks/native/libs/shaders" \
    "$W/frameworks/native/libs/renderengine" \
    "$W/frameworks/native/services/surfaceflinger/LayerFE.cpp" \
    "$W/frameworks/native/services/surfaceflinger/CompositionEngine/src/ClientCompositionRequestCache.cpp" 2>/dev/null \
    && echo "LEFTOVER_FOUND" || echo "WORK_TREE_CLEAN_OK"
echo "=== 3. VERIFY NO LEFTOVER TMP BACKUPS IN CHROOT /tmp ==="
ls -la /var/tmp/role47-01a293b9/ubuntu/tmp/ | grep -E 'hdr10p|Surface|wrap|patch_sys' || echo "CHROOT_TMP_CLEAN_OK"
echo "=== 4. CHECK SURFACE.CPP 1470-1500 EXACTLY ==="
sed -n '1470,1500p' "$W/frameworks/native/libs/gui/Surface.cpp"
echo "=== 5. CHECK STRAY SURFACEFLINGER/LIBGUI BACKUPS ==="
ls -la /mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/system-media32-hdr10p/SHA256SUMS \
       /mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/system-media32-hdr10p2/SHA256SUMS \
       /mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/sys-hdr10p/SHA256SUMS
cat /mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/system-media32-hdr10p/SHA256SUMS
cat /mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/system-media32-hdr10p2/SHA256SUMS
cat /mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/sys-hdr10p/SHA256SUMS
echo "=== 6. CHECK libjamesdspaidl.so NOT LEFT IN WORK TREE ==="
test ! -e "$W/hardware/interfaces/audio/aidl/default/jamesdsp" && echo "JDSP_WORK_CLEAN_OK" || echo "LEFTOVER_JDSP_IN_WORK"
echo "=== 7. CHECK v4l2_codec2 RESTORED ==="
grep -rn 'HDR_DYNAMIC_METADATA_TYPE_SMPTE_2094_40\|hdr10Plus' "$W/external/v4l2_codec2" 2>/dev/null | head -n 5 || echo "V4L2_CODEC2_CLEAN_OK"
