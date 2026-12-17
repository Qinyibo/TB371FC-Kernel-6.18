#!/bin/bash
# test-101: minimal isolation. Keep the lenovo,tb371fc-dsi-phy-7nm compatible so
# the PHY driver still binds (and the DRM component chain still completes), but
# map it to the stock dsi_phy_7nm_cfgs instead of the TB371FC cfg, i.e. drop the
# dedicated quirks (PRE_V4_1 | TB371FC_CLK_CFG0) and the board PLL rate window.
set -euo pipefail
ACKSRC=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
ACKOUT=/var/tmp/ack-61865-build/out
LOG=/var/tmp/ack-61865-build/logs/isolate-101.log
: > "$LOG"; exec >> "$LOG" 2>&1

F=$ACKSRC/drivers/gpu/drm/msm/dsi/phy/dsi_phy.c
echo "== before =="
grep -n -A2 '"lenovo,tb371fc-dsi-phy-7nm"' "$F"

python3 - "$F" <<'PY'
import sys
p = sys.argv[1]
s = open(p).read()
old = '''	{ .compatible = "lenovo,tb371fc-dsi-phy-7nm",
	  .data = &dsi_phy_7nm_tb371fc_cfgs },'''
new = '''	{ .compatible = "lenovo,tb371fc-dsi-phy-7nm",
	  .data = &dsi_phy_7nm_cfgs },'''
if new in s:
    print("already isolated")
elif old in s:
    open(p, "w").write(s.replace(old, new, 1))
    print("switched to stock dsi_phy_7nm_cfgs")
else:
    raise SystemExit("anchor not found")
PY

echo "== after =="
grep -n -A2 '"lenovo,tb371fc-dsi-phy-7nm"' "$F"

echo
echo "== rebuild Image =="
export PATH=/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin:$PATH
export ARCH=arm64 LLVM=1 LLVM_IAS=1
cd "$ACKSRC"
make O="$ACKOUT" -j16 Image 2>&1 | tail -6
echo "rc=${PIPESTATUS[0]}"
ls -l "$ACKOUT/arch/arm64/boot/Image"
sha256sum "$ACKOUT/arch/arm64/boot/Image"
echo DONE
