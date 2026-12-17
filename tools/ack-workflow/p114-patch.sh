#!/usr/bin/env bash
# 114: test the in-frame DMA blocking hypothesis.
#   * dsi_cmd_dma_tx(): temporarily clear BLOCK_DMA_WITHIN_FRAME, restore on
#     every exit path (including timeouts)
#   * capture TRIG_CTRL / DMA_LEN / CTRL / STATUS0 around the transfer
set -euo pipefail
ACKSRC=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
ACKOUT=/var/tmp/ack-61865-build/out
LOG=/var/tmp/ack-61865-build/logs/114-trig.log
: > "$LOG"; exec >> "$LOG" 2>&1
F=$ACKSRC/drivers/gpu/drm/msm/dsi/dsi_host.c

python3 - "$F" <<'PY'
import sys
p=sys.argv[1]; s=open(p).read()
if 'TB371FC_TRIG' in s:
    print('already patched'); sys.exit(0)

old_head = """	const struct msm_dsi_cfg_handler *cfg_hnd = msm_host->cfg_hnd;
	int ret;
	uint64_t dma_base;
	bool triggered;

	ret = cfg_hnd->ops->dma_base_get(msm_host, &dma_base);"""
new_head = """	const struct msm_dsi_cfg_handler *cfg_hnd = msm_host->cfg_hnd;
	int ret;
	uint64_t dma_base;
	bool triggered;
	u32 trig_saved = 0;
	bool trig_cleared = false;

	ret = cfg_hnd->ops->dma_base_get(msm_host, &dma_base);"""
if old_head not in s:
    raise SystemExit('head anchor missing')
s = s.replace(old_head, new_head, 1)

old_reinit = """	reinit_completion(&msm_host->dma_comp);

	dsi_wait4video_eng_busy(msm_host);"""
new_reinit = """	reinit_completion(&msm_host->dma_comp);

	/*
	 * TB371FC 114: BLOCK_DMA_WITHIN_FRAME makes the command DMA wait for a
	 * frame boundary.  During panel init the video engine is not streaming,
	 * so that boundary never arrives.  Drop the bit for this transfer only
	 * and restore it before returning on every path.
	 */
	trig_saved = dsi_read(msm_host, REG_DSI_TRIG_CTRL);
	if (trig_saved & DSI_TRIG_CTRL_BLOCK_DMA_WITHIN_FRAME) {
		trig_cleared = true;
		dsi_write(msm_host, REG_DSI_TRIG_CTRL,
			  trig_saved & ~DSI_TRIG_CTRL_BLOCK_DMA_WITHIN_FRAME);
	}

	{
		static int n;
		if (n++ < 8)
			pr_err("TB371FC_TRIG pre trig=%#x saved=%#x dmalen=%#x cleared=%d\\n",
			       dsi_read(msm_host, REG_DSI_TRIG_CTRL), trig_saved,
			       dsi_read(msm_host, REG_DSI_DMA_LEN), trig_cleared);
	}

	dsi_wait4video_eng_busy(msm_host);"""
if old_reinit not in s:
    raise SystemExit('reinit anchor missing')
s = s.replace(old_reinit, new_reinit, 1)

old_tail = """	} else {
		ret = len;
	}

	return ret;
}"""
new_tail = """	} else {
		ret = len;
	}

	{
		static int n;
		if (n++ < 8)
			pr_err("TB371FC_TRIG post ret=%d trig=%#x dmalen=%#x st0=%#x\\n",
			       ret, dsi_read(msm_host, REG_DSI_TRIG_CTRL),
			       dsi_read(msm_host, REG_DSI_DMA_LEN),
			       dsi_read(msm_host, REG_DSI_STATUS0));
	}

	if (trig_cleared)
		dsi_write(msm_host, REG_DSI_TRIG_CTRL, trig_saved);

	return ret;
}"""
if old_tail not in s:
    raise SystemExit('tail anchor missing')
s = s.replace(old_tail, new_tail, 1)

open(p,'w').write(s)
print('patched')
PY

echo
echo "== verify =="
grep -n 'TB371FC_TRIG\|trig_cleared = true\|dsi_write(msm_host, REG_DSI_TRIG_CTRL, trig_saved)' "$F" | head

echo
echo "== rebuild Image =="
export PATH=/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin:$PATH
export ARCH=arm64 LLVM=1 LLVM_IAS=1
cd "$ACKSRC"
make O="$ACKOUT" -j16 Image 2>&1 | grep -E 'error|Error|OBJCOPY' | tail -8
echo "rc=${PIPESTATUS[0]}"
sha256sum "$ACKOUT/arch/arm64/boot/Image"
echo DONE
