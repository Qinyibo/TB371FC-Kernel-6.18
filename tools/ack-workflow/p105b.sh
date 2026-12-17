#!/usr/bin/env bash
# 105b: add the gated delayed probe to dsi_dev_probe() (correct anchor).
set -euo pipefail
ACKSRC=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
ACKOUT=/var/tmp/ack-61865-build/out
LOG=/var/tmp/ack-61865-build/logs/105b-delay.log
: > "$LOG"; exec >> "$LOG" 2>&1

D=$ACKSRC/drivers/gpu/drm/msm/dsi/dsi.c
echo "== current probe head =="
sed -n '160,200p' "$D"

python3 - "$D" <<'PY'
import sys
p = sys.argv[1]
s = open(p).read()
if 'tb371fc_dsi_delay_ms' in s:
    print("already patched"); sys.exit(0)

anchor = "static const struct of_device_id dt_match[] = {"
if anchor in s:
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
    s = s.replace(anchor, prelude + anchor, 1)

probe = "static int dsi_dev_probe(struct platform_device *pdev)\n{\n"
if probe not in s:
    raise SystemExit("dsi_dev_probe anchor not found")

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
s = s.replace(probe, probe + delay, 1)
open(p, "w").write(s)
print("patched dsi_dev_probe")
PY

echo
echo "-- verify --"
grep -n 'tb371fc_dsi_delay_ms\|tb371fc_dsi_reprobe\|delaying DSI probe' "$D" | head -8
echo
sed -n '/static int dsi_dev_probe/,/^}/p' "$D" | head -22

echo
echo "== rebuild Image =="
export PATH=/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin:$PATH
export ARCH=arm64 LLVM=1 LLVM_IAS=1
cd "$ACKSRC"
make O="$ACKOUT" -j16 Image 2>&1 | grep -E 'error|Error|dsi\.o|dsi_host|OBJCOPY' | tail -10
echo "rc=${PIPESTATUS[0]}"
ls -l "$ACKOUT/arch/arm64/boot/Image"
sha256sum "$ACKOUT/arch/arm64/boot/Image"
echo DONE
