#!/usr/bin/env bash
# 115a: revert the test-114 BLOCK_DMA_WITHIN_FRAME experiment.
set -euo pipefail
ACKSRC=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
ACKOUT=/var/tmp/ack-61865-build/out
LOG=/var/tmp/ack-61865-build/logs/115a-revert.log
: > "$LOG"; exec >> "$LOG" 2>&1
F=$ACKSRC/drivers/gpu/drm/msm/dsi/dsi_host.c

python3 - "$F" <<'PY'
import sys
p=sys.argv[1]; s=open(p).read()
if 'TB371FC_TRIG' not in s:
    print('nothing to revert'); sys.exit(0)

s = s.replace("""	bool triggered;
	u32 trig_saved = 0;
	bool trig_cleared = false;
""", """	bool triggered;
""", 1)

start = s.find("""	/*
	 * TB371FC 114: BLOCK_DMA_WITHIN_FRAME makes the command DMA wait for a""")
end = s.find("""	dsi_wait4video_eng_busy(msm_host);""", start)
if start < 0 or end < 0:
    raise SystemExit('clear block not found')
s = s[:start] + s[end:]

start = s.find("""	{
		static int n;
		if (n++ < 8)
			pr_err("TB371FC_TRIG post""")
end = s.find("""	if (trig_cleared)
		dsi_write(msm_host, REG_DSI_TRIG_CTRL, trig_saved);
""", start)
if start < 0 or end < 0:
    raise SystemExit('post block not found')
s = s[:start] + s[end + len("""	if (trig_cleared)
		dsi_write(msm_host, REG_DSI_TRIG_CTRL, trig_saved);
"""):]

open(p,'w').write(s)
print('reverted')
PY

echo
echo "== verify clean =="
grep -n 'TB371FC_TRIG\|trig_saved\|trig_cleared' "$F" || echo "(clean)"
echo
echo "-- dsi_cmd_dma_tx now --"
sed -n '/static int dsi_cmd_dma_tx(/,/^}/p' "$F"

echo
echo "== rebuild =="
export PATH=/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin:$PATH
export ARCH=arm64 LLVM=1 LLVM_IAS=1
cd "$ACKSRC"
make O="$ACKOUT" -j16 Image 2>&1 | grep -E 'error|Error|OBJCOPY' | tail -6
echo "rc=${PIPESTATUS[0]}"
sha256sum "$ACKOUT/arch/arm64/boot/Image"
echo DONE
