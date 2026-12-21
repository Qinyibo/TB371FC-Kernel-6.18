#!/bin/sh
W=/var/tmp/role47-01a293b9/ubuntu/work
echo "=== C2Component queueToOutputSurface / GraphicBufferQueue ==="
grep -rn 'queueToOutputSurface' "$W/frameworks/av/media/codec2/" "$W/frameworks/native/" | head -n 20
echo "=== HdrMetadata.cpp FULL ==="
sed -n '1,135p' "$W/frameworks/native/libs/gui/HdrMetadata.cpp"
echo "=== LayerState.cpp 830-850 ==="
sed -n '830,850p' "$W/frameworks/native/libs/gui/LayerState.cpp"
echo "=== LayerSnapshot.cpp 525-545 ==="
sed -n '525,545p' "$W/frameworks/native/services/surfaceflinger/FrontEnd/LayerSnapshot.cpp"
echo "=== TONEMAP.CPP 470-650 (ToneMapper13!) ==="
sed -n '470,650p' "$W/frameworks/native/libs/tonemap/tonemap.cpp"
