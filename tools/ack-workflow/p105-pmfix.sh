#!/usr/bin/env bash
# 105: (a) make dsi_get_config() honour the runtime-PM resume result before any
#          MMIO access; (b) add a gated delayed-probe so the DSI link can be
#          brought up after ADB/CDC are alive and the fault becomes observable.
set -euo pipefail
ACKSRC=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
ACKOUT=/var/tmp/ack-61865-build/out
LOG=/var/tmp/ack-61865-build/logs/105-pmfix.log
: > "$LOG"; exec >> "$LOG" 2>&1

H=$ACKSRC/drivers/gpu/drm/msm/dsi/dsi_host.c
D=$ACKSRC/drivers/gpu/drm/msm/dsi/dsi.c

echo "== (a) dsi_get_config: check pm_runtime_get_sync =="
python3 - "$H" <<'PY'
import sys
p = sys.argv[1]
s = open(p).read()
old = """	pm_runtime_get_sync(dev);

	ret = clk_prepare_enable(ahb_clk);"""
new = """	ret = pm_runtime_get_sync(dev);
	if (ret < 0) {
		pm_runtime_put_noidle(dev);
		dev_err_probe(dev, ret,
			      "%s: DSI controller did not resume\\n", __func__);
		goto exit;
	}

	ret = clk_prepare_enable(ahb_clk);"""
if new in s:
    print("already patched")
elif old in s:
    open(p, "w").write(s.replace(old, new, 1))
    print("patched dsi_get_config")
else:
    raise SystemExit("anchor not found")
PY
echo
echo "-- new body --"
sed -n '/^dsi_get_config/,/^}/p' "$H" | head -45

echo
echo "== (b) gated delayed probe =="
python3 - "$D" <<'PY'
import sys
p = sys.argv[1]
s = open(p).read()
if 'tb371fc_dsi_delay_ms' in s:
    print("already patched")
    sys.exit(0)

anchor = "static const struct of_device_id dt_match[] = {"
if anchor not in s:
    raise SystemExit("dt_match anchor not found")

prelude = """/*
 * TB371FC diagnostic: hold the DSI controller probe back for a while so the
 * link comes up only after the CDC console and ADB are alive.  Default 0 keeps
 * the stock behaviour.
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

probe_anchor = "static int msm_dsi_dev_probe(struct platform_device *pdev)\n{\n"
if probe_anchor not in s:
    raise SystemExit("probe anchor not found")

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
close = "	struct msm_dsi *msm_dsi;\n"
if close not in s.split(probe_anchor, 1)[1][:400]:
    # fall back: insert right after the opening brace
    s = s.replace(probe_anchor, probe_anchor + delay, 1)
else:
    s = s.replace(probe_anchor, probe_anchor + delay, 1)
open(p, "w").write(s)
print("patched delayed probe")
PY
echo
echo "-- delayed probe present --"
grep -n 'tb371fc_dsi_delay_ms\|tb371fc_dsi_reprobe' "$D" | head -10

echo
echo "== rebuild Image =="
export PATH=/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin:$PATH
export ARCH=arm64 LLVM=1 LLVM_IAS=1
cd "$ACKSRC"
make O="$ACKOUT" -j16 Image 2>&1 | grep -E 'error|Error|dsi_host|dsi\.o|OBJCOPY vmlinux|OBJCOPY arch' | tail -10
echo "rc=${PIPESTATUS[0]}"
ls -l "$ACKOUT/arch/arm64/boot/Image"
sha256sum "$ACKOUT/arch/arm64/boot/Image"
echo DONE
