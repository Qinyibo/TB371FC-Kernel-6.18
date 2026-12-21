#!/bin/sh
set -eu
L=/var/tmp/role47-01a293b9/ubuntu
W=$L/work
ROOT=/mnt/e/TB371FC-Repair-1219
cp "$ROOT/live-1221-01a2965a-r6/sys-hdr10p/st2094-40-system.patch" "$L/tmp/st.patch"
cp "$ROOT/live-1221-01a2965a-r6/sf.patch" "$L/tmp/sf.patch"
cp "$ROOT/live-1221-fc-r5/perf/hwui-01-reset-reused-frame-info.patch" "$L/tmp/hw.patch"
chmod 644 "$L/tmp/st.patch" "$L/tmp/sf.patch" "$L/tmp/hw.patch"

chroot --userspec=1000:1000 "$L" /bin/bash -c '
set -eu
echo "=== REVERSE SF.PATCH ==="
patch -R -f -p1 -d /work/frameworks/native < /tmp/sf.patch || true
echo "=== REVERSE ST2094-40 (note st2094_40.h already removed) ==="
patch -R -N -p5 -d /work < /tmp/st.patch 2>&1 || true
rm -f /work/frameworks/native/libs/tonemap/include/tonemap/st2094_40.h
echo "=== REVERSE HWUI.PATCH ==="
patch -R -f -p1 -d /work/frameworks/base < /tmp/hw.patch || true
echo "=== VERIFY CLEAN ==="
! grep -q "GpuVirtualDisplayId" /work/frameworks/native/services/surfaceflinger/CompositionEngine/src/RenderSurface.cpp && echo "RS_CLEAN"
! grep -q "st2094_40" /work/frameworks/native/libs/tonemap/tonemap.cpp && echo "TONEMAP_CLEAN"
! grep -q "std::fill(mFrameInfo.begin()" /work/frameworks/base/libs/hwui/FrameInfo.cpp && echo "HWUI_CLEAN"
test ! -e /work/frameworks/native/libs/tonemap/include/tonemap/st2094_40.h && echo "NO_ST_HEADER"
'
rm -f "$L/tmp/st.patch" "$L/tmp/sf.patch" "$L/tmp/hw.patch"
