#!/usr/bin/env bash
# 108: instrumentation for the display SMMU fault (no behaviour change).
#   A. msm_framebuffer_prepare  - log fb id, plane, pinned IOVA, return value
#   B. dsi_host                 - log the DSI TX GEM IOVA and size
#   C. dpu_plane                - log the SSPP source addresses programmed
set -euo pipefail
ACKSRC=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
ACKOUT=/var/tmp/ack-61865-build/out
LOG=/var/tmp/ack-61865-build/logs/108-smmu-instr.log
: > "$LOG"; exec >> "$LOG" 2>&1
G=$ACKSRC/drivers/gpu/drm/msm

echo "== A. msm_fb.c =="
python3 - "$G/msm_fb.c" <<'PY'
import sys
p = sys.argv[1]; s = open(p).read()
old = """		ret = msm_gem_get_and_pin_iova(fb->obj[i], vm, &msm_fb->iova[i]);
		drm_dbg_state(fb->dev, "FB[%u]: iova[%d]: %08llx (%d)\\n",
			      fb->base.id, i, msm_fb->iova[i], ret);
		if (ret)
			return ret;"""
new = """		ret = msm_gem_get_and_pin_iova(fb->obj[i], vm, &msm_fb->iova[i]);
		drm_dbg_state(fb->dev, "FB[%u]: iova[%d]: %08llx (%d)\\n",
			      fb->base.id, i, msm_fb->iova[i], ret);
		pr_err("TB371FC_FB fb=%u plane=%d iova=%#llx size=%zu vm=%ps ret=%d\\n",
		       fb->base.id, i, (unsigned long long)msm_fb->iova[i],
		       fb->obj[i]->size, vm, ret);
		if (ret)
			return ret;"""
if 'TB371FC_FB' in s:
    print('already patched')
elif old in s:
    open(p,'w').write(s.replace(old,new,1)); print('patched')
else:
    print('ANCHOR MISSING')
PY

echo
echo "== B. dsi_host.c tx iova =="
python3 - "$G/dsi/dsi_host.c" <<'PY'
import sys, re
p = sys.argv[1]; s = open(p).read()
if 'TB371FC_DSITX' in s:
    print('already patched'); sys.exit(0)
m = re.search(r'int dsi_host_get_tx_iova[^\n]*\n\{\n', s)
if not m:
    # fall back: the function returning get_and_pin_iova
    m = re.search(r'([^\n]*)\n\{\n([^\n]*msm_gem_get_and_pin_iova\(msm_host->tx_gem_obj)', s)
if not m:
    print('ANCHOR MISSING'); sys.exit(0)
print('anchor found at', m.start())
PY

echo
echo "== C. dpu_plane.c source address programming =="
grep -n 'setup_sourceaddress\|src_addr\|iova' "$G/disp/dpu1/dpu_plane.c" | head -12
