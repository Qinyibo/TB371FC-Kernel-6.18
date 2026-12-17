#!/usr/bin/env bash
# 113: fix the invalid free introduced by the 109 takeover helper.
#   dpu_hw_intf_init()/dpu_hw_ctl_init() allocate with drmm_kzalloc(), so the
#   temporary instances must be released with drmm_kfree(); a plain kfree()
#   corrupts the SLUB freelist and later kmalloc()s (e.g. dpu_rm_init ->
#   dpu_hw_ctl_init) fault at 0x101.
set -euo pipefail
ACKSRC=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
ACKOUT=/var/tmp/ack-61865-build/out
LOG=/var/tmp/ack-61865-build/logs/113-drmm-free.log
: > "$LOG"; exec >> "$LOG" 2>&1
K=$ACKSRC/drivers/gpu/drm/msm/disp/dpu1/dpu_kms.c

python3 - "$K" <<'PY'
import sys
p=sys.argv[1]; s=open(p).read()
if 'drmm_kfree(dev, intf)' in s:
    print('already fixed'); sys.exit(0)

s = s.replace("""		if (IS_ERR(intf))
			continue;

		if (intf->ops.enable_timing)
			intf->ops.enable_timing(intf, 0);

		kfree(intf);""",
"""		if (IS_ERR_OR_NULL(intf))
			continue;

		if (intf->ops.enable_timing)
			intf->ops.enable_timing(intf, 0);

		/* allocated with drmm_kzalloc(): must use the managed free */
		drmm_kfree(dev, intf);""", 1)

s = s.replace("""		if (IS_ERR(ctl))
			continue;""",
"""		if (IS_ERR(ctl))
			continue;""", 1)

s = s.replace("""			left++;
		}

		kfree(ctl);""",
"""			left++;
		}

		/* allocated with drmm_kzalloc(): must use the managed free */
		drmm_kfree(dev, ctl);""", 1)

open(p,'w').write(s)
print('patched')
PY

echo
echo "== verify =="
grep -n 'drmm_kfree(dev, intf)\|drmm_kfree(dev, ctl)\|kfree(intf)\|kfree(ctl)' "$K" | head

echo
echo "== rebuild Image =="
export PATH=/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin:$PATH
export ARCH=arm64 LLVM=1 LLVM_IAS=1
cd "$ACKSRC"
make O="$ACKOUT" -j16 Image 2>&1 | grep -E 'error|Error|OBJCOPY' | tail -8
echo "rc=${PIPESTATUS[0]}"
sha256sum "$ACKOUT/arch/arm64/boot/Image"
echo DONE
