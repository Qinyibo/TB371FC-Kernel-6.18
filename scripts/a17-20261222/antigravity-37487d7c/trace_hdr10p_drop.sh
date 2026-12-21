#!/bin/sh
set -eu
S=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch
W=/var/tmp/role47-01a293b9/ubuntu/work
echo "=== PYTHON VERIFY EXACT HEX ==="
python3 - <<'PY'
import json
m = json.load(open('<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/hdr10p_test_v2/manifest.json'))
for k in ['sceneA_hex', 'sceneB_hex']:
    b = bytes.fromhex(m[k])
    bits = ''.join(f'{x:08b}' for x in b)
    pos = 0
    def rd(n):
        global pos
        v = int(bits[pos:pos+n], 2); pos += n; return v
    cc=rd(8); pc=rd(16); poc=rd(16); ai=rd(8); av=rd(8); nw=rd(2)
    tgt=rd(27); tdmf=rd(1)
    maxscl=[rd(17)/10 for _ in range(3)]; avg=rd(17)/10; nd=rd(4)
    dists=[(rd(7), rd(17)/10) for _ in range(nd)]
    fbp=rd(10)/1000; ldmf=rd(1); tmf=rd(1)
    kx=rd(12)/4095; ky=rd(12)/4095; na=rd(4); anch=[rd(10)/1023 for _ in range(na)]
    sat=rd(1)
    print(f'{k}: len={len(b)} cc=0x{cc:02x} pc=0x{pc:04x} poc=0x{poc:04x} ai={ai} av={av} nw={nw} tgt={tgt} tdmf={tdmf} maxscl={maxscl} avg={avg} nd={nd} fbp={fbp} ldmf={ldmf} tmf={tmf} k=({kx:.3f},{ky:.3f}) na={na} sat={sat} bits_used={pos}/{len(bits)}')
PY
echo "=== CCodecBufferChannel 1795-1845 ==="
sed -n '1795,1845p' "$W/frameworks/av/media/codec2/sfplugin/CCodecBufferChannel.cpp"
echo "=== LayerFE.cpp hdrMetadata ==="
grep -n -C 8 'hdrMetadata\|HDR10PLUS\|maxLuminance' "$W/frameworks/native/services/surfaceflinger/LayerFE.cpp" | head -n 45
echo "=== LayerState / Transaction / HdrMetadata ==="
grep -rn 'hdr10plus\|HDR10PLUS' "$W/frameworks/native/libs/gui/" "$W/frameworks/native/services/surfaceflinger/" | grep -v test | head -n 45
echo "=== SkiaRenderEngine 795-862 ==="
sed -n '795,862p' "$W/frameworks/native/libs/renderengine/skia/SkiaRenderEngine.cpp"
