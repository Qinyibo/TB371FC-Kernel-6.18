#!/usr/bin/env bash
# 112: trace the DSI DMA trigger -> completion chain.
#   A. dsi_host_irq(): capture the ISR *before* it is cleared (rate limited)
#   B. dsi_cmds2buf_tx(): snapshot before/after the DMA kick + wait
set -euo pipefail
ACKSRC=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
ACKOUT=/var/tmp/ack-61865-build/out
LOG=/var/tmp/ack-61865-build/logs/112-dsi-chain.log
: > "$LOG"; exec >> "$LOG" 2>&1
F=$ACKSRC/drivers/gpu/drm/msm/dsi/dsi_host.c

python3 - "$F" <<'PY'
import sys
p=sys.argv[1]; s=open(p).read()
if 'TB371FC_IRQIN' in s:
    print('already patched'); sys.exit(0)

# A. IRQ entry capture
old_a = """	spin_lock_irqsave(&msm_host->intr_lock, flags);
	isr = dsi_read(msm_host, REG_DSI_INTR_CTRL);
	dsi_write(msm_host, REG_DSI_INTR_CTRL, isr);
	spin_unlock_irqrestore(&msm_host->intr_lock, flags);"""
new_a = """	spin_lock_irqsave(&msm_host->intr_lock, flags);
	isr = dsi_read(msm_host, REG_DSI_INTR_CTRL);
	dsi_write(msm_host, REG_DSI_INTR_CTRL, isr);
	spin_unlock_irqrestore(&msm_host->intr_lock, flags);

	{
		static atomic_t n = ATOMIC_INIT(0);
		if (atomic_inc_return(&n) <= 16)
			pr_err("TB371FC_IRQIN id=%d isr=%#x dma_done=%d video_done=%d err=%d\\n",
			       msm_host->id, isr,
			       !!(isr & DSI_IRQ_CMD_DMA_DONE),
			       !!(isr & DSI_IRQ_VIDEO_DONE),
			       !!(isr & DSI_IRQ_ERROR));
	}"""
if old_a not in s:
    raise SystemExit('irq anchor missing')
s = s.replace(old_a, new_a, 1)

# B. trigger / wait snapshot
old_b = """	ret = dsi_cmd_dma_tx(msm_host, len);
	if (ret < 0) {"""
new_b = """	{
		static atomic_t n = ATOMIC_INIT(0);
		if (atomic_inc_return(&n) <= 10)
			pr_err("TB371FC_DMATX pre len=%d ctrl=%#x st0=%#x intr=%#x clk=%#x\\n",
			       len,
			       dsi_read(msm_host, REG_DSI_CTRL),
			       dsi_read(msm_host, REG_DSI_STATUS0),
			       dsi_read(msm_host, REG_DSI_INTR_CTRL),
			       dsi_read(msm_host, REG_DSI_CLK_CTRL));
	}

	ret = dsi_cmd_dma_tx(msm_host, len);

	{
		static atomic_t n = ATOMIC_INIT(0);
		if (atomic_inc_return(&n) <= 10)
			pr_err("TB371FC_DMATX post ret=%d ctrl=%#x st0=%#x intr=%#x\\n",
			       ret,
			       dsi_read(msm_host, REG_DSI_CTRL),
			       dsi_read(msm_host, REG_DSI_STATUS0),
			       dsi_read(msm_host, REG_DSI_INTR_CTRL));
	}

	if (ret < 0) {"""
if old_b not in s:
    raise SystemExit('tx anchor missing')
s = s.replace(old_b, new_b, 1)

open(p,'w').write(s)
print('patched')
PY

echo
echo "== verify =="
grep -n 'TB371FC_IRQIN\|TB371FC_DMATX' "$F" | head

echo
echo "== rebuild Image =="
export PATH=/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin:$PATH
export ARCH=arm64 LLVM=1 LLVM_IAS=1
cd "$ACKSRC"
make O="$ACKOUT" -j16 Image 2>&1 | grep -E 'error|Error|OBJCOPY' | tail -8
echo "rc=${PIPESTATUS[0]}"
sha256sum "$ACKOUT/arch/arm64/boot/Image"
echo DONE
