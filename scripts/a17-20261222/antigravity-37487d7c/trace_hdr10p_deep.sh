#!/bin/sh
W=/var/tmp/role47-01a293b9/ubuntu/work
echo "=== C++ st2094_40.h TEST ON EXACT MANIFEST HEX ==="
python3 - <<'PY'
import json
from pathlib import Path
m = json.load(open('<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/hdr10p_test_v2/manifest.json'))
a = ','.join(f'0x{x:02x}' for x in bytes.fromhex(m['sceneA_hex']))
b = ','.join(f'0x{x:02x}' for x in bytes.fromhex(m['sceneB_hex']))
Path('/tmp/t_hex.cpp').write_text(f'''
#include <cstdio>
#include "st2094_40.h"
int main() {{
    const uint8_t A[] = {{{a}}};
    const uint8_t B[] = {{{b}}};
    auto pa = android::tonemap::st2094_40::parseItuT35(A, sizeof(A));
    auto pb = android::tonemap::st2094_40::parseItuT35(B, sizeof(B));
    auto la = android::tonemap::st2094_40::buildLutCurve(pa, 420.0);
    auto lb = android::tonemap::st2094_40::buildLutCurve(pb, 420.0);
    printf("A valid=%d tm=%d peak=%.1f tgt=%.1f lut.valid=%d lut[16]=%.2f lut[32]=%.2f\\n",
           pa.valid, pa.toneMappingFlag, pa.sceneMaxNits(), pa.targetedSystemDisplayMaxNits, la.valid, la.nits[16], la.nits[32]);
    printf("B valid=%d tm=%d peak=%.1f tgt=%.1f lut.valid=%d lut[16]=%.2f lut[32]=%.2f\\n",
           pb.valid, pb.toneMappingFlag, pb.sceneMaxNits(), pb.targetedSystemDisplayMaxNits, lb.valid, lb.nits[16], lb.nits[32]);
    return 0;
}}
''')
PY
g++ -std=c++20 -O2 -I<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/st2094_40_dev /tmp/t_hex.cpp -o /tmp/t_hex && /tmp/t_hex; rm -f /tmp/t_hex /tmp/t_hex.cpp
echo "=== Surface.cpp 1535-1575 ==="
sed -n '1535,1575p' "$W/frameworks/native/libs/gui/Surface.cpp"
echo "=== SurfaceFlinger hdrMetadata ALL hits ==="
grep -rn 'hdrMetadata' "$W/frameworks/native/services/surfaceflinger/" | grep -v test | head -n 50
echo "=== Output.cpp display maxLuminance / tonemapStrategy ==="
grep -rn 'maxLuminance\|tonemapStrategy' "$W/frameworks/native/services/surfaceflinger/CompositionEngine/" | grep -v test | head -n 40
echo "=== LayerFE.cpp prepareClientCompositionLayerSettings callers & body ==="
sed -n '265,305p' "$W/frameworks/native/services/surfaceflinger/LayerFE.cpp"
echo "=== LayerState / LayerFECompositionState ==="
grep -rn 'setHdrMetadata\|eHdrMetadataChanged\|hdrMetadata' "$W/frameworks/native/services/surfaceflinger/FrontEnd/" | grep -v test | head -n 40
