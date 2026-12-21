#!/bin/sh
W=/var/tmp/role47-01a293b9/ubuntu/work
echo "=== getToneMapper() in tonemap.cpp ==="
grep -n -C 20 'getToneMapper(' "$W/frameworks/native/libs/tonemap/tonemap.cpp"
echo "=== output.cpp 580-680 (does it forward input.hdrMetadata?) ==="
sed -n '580,680p' "$W/frameworks/av/media/codec2/hal/client/output.cpp"
echo "=== LayerState.cpp hdrMetadata ALL occurrences ==="
grep -n -C 4 'hdrMetadata' "$W/frameworks/native/libs/gui/LayerState.cpp"
echo "=== AidlGraphicBufferAllocator displayBuffer ==="
grep -rn -C 15 'displayBuffer(' "$W/frameworks/av/media/codec2/" | head -n 55
echo "=== Check patch_sys_hdr10p.py vs tonemap.cpp ToneMapper13 lines 460-560 ==="
sed -n '420,485p' "$W/frameworks/native/libs/tonemap/tonemap.cpp"
