#!/usr/bin/env bash
set -euo pipefail
ACKSRC=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
ACKOUT=/var/tmp/ack-61865-build/out
LOG=/var/tmp/ack-61865-build/logs/105c-delay.log
: > "$LOG"; exec >> "$LOG" 2>&1
D=$ACKSRC/drivers/gpu/drm/msm/dsi/dsi.c

python3 - "$D" <<'PY'
import sys, re
p = sys.argv[1]
s = open(p).read()

# 1. drop the misplaced delay block at the function head
delay = """	if (tb371fc_dsi_delay_ms && !tb371fc_dsi_released) {
		tb371fc_dsi_pdev = pdev;
		if (!delayed_work_pending(&tb371fc_dsi_reprobe_work))
			schedule_delayed_work(&tb371fc_dsi_reprobe_work,
					      msecs_to_jiffies(tb371fc_dsi_delay_ms));
		pr_info("TB371FC: delaying DSI probe by %u ms\\n",
			tb371fc_dsi_delay_ms);
		return -EPROBE_DEFER;
	}

"""
s = s.replace(delay, "", 1)

# 2. drop the misplaced prelude
prelude_start = "/*\n * TB371FC diagnostic: hold the DSI controller probe back"
i = s.find(prelude_start)
if i >= 0:
    j = s.find("static DECLARE_DELAYED_WORK(tb371fc_dsi_reprobe_work, tb371fc_dsi_reprobe);\n", i)
    if j > 0:
        s = s[:i] + s[j + len("static DECLARE_DELAYED_WORK(tb371fc_dsi_reprobe_work, tb371fc_dsi_reprobe);\n"):]

prelude = """/*
 * TB371FC diagnostic: hold the DSI controller probe back so the link comes up
 * only after the CDC console and ADB are alive.  Default 0 = stock behaviour.
 */
static unsigned int tb371fc_dsi_delay_ms;
core_param(tb371fc_dsi_delay_ms, tb371fc_dsi_delay_ms, uint, 0644);

static struct platform_device *tb371fc_dsi_pdev;
static bool tb371fc_dsi_released;

static void tb371fc_dsi_reprobe(struct work_struct *work)
{
	tb371fc_dsi_released = true;
	pr_info("TB371FC: releasing delayed DSI probe\\n");
	if (tb371fc_dsi_pdev)
		device_attach(&tb371fc_dsi_pdev->dev);
}

static DECLARE_DELAYED_WORK(tb371fc_dsi_reprobe_work, tb371fc_dsi_reprobe);

"""

probe = "static int dsi_dev_probe(struct platform_device *pdev)\n{\n"
if probe not in s:
    raise SystemExit("probe anchor missing")
s = s.replace(probe, prelude + probe, 1)

# 3. insert the delay block right after the local declarations
decl = "\tstruct msm_dsi *msm_dsi;\n"
idx = s.find(decl, s.find(probe))
if idx < 0:
    raise SystemExit("decl anchor missing")
block = """	if (tb371fc_dsi_delay_ms && !tb371fc_dsi_released) {
		tb371fc_dsi_pdev = pdev;
		if (!delayed_work_pending(&tb371fc_dsi_reprobe_work))
			schedule_delayed_work(&tb371fc_dsi_reprobe_work,
					      msecs_to_jiffies(tb371fc_dsi_delay_ms));
		pr_info("TB371FC: delaying DSI probe by %u ms\\n",
			tb371fc_dsi_delay_ms);
		return -EPROBE_DEFER;
	}

"""
pos = idx + len(decl)
s = s[:pos] + block + s[pos:]
open(p, "w").write(s)
print("relocated")
PY

echo "== function head now =="
sed -n '/TB371FC diagnostic/,/DBG("");/p' "$D" | head -40

echo
echo "== rebuild =="
export PATH=/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin:$PATH
export ARCH=arm64 LLVM=1 LLVM_IAS=1
cd "$ACKSRC"
make O="$ACKOUT" -j16 Image 2>&1 | grep -E 'error|Error|OBJCOPY' | tail -10
echo "rc=${PIPESTATUS[0]}"
ls -l "$ACKOUT/arch/arm64/boot/Image"
sha256sum "$ACKOUT/arch/arm64/boot/Image"
echo DONE
