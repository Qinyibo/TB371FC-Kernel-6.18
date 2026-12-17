#!/usr/bin/env bash
# 110: propagate pm_runtime / link clock failures in msm_dsi_host_xfer_prepare()
# and add a compact DSI register snapshot around command transmission.
set -euo pipefail
ACKSRC=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
ACKOUT=/var/tmp/ack-61865-build/out
LOG=/var/tmp/ack-61865-build/logs/110-dsi-xfer.log
: > "$LOG"; exec >> "$LOG" 2>&1
F=$ACKSRC/drivers/gpu/drm/msm/dsi/dsi_host.c

python3 - "$F" <<'PY'
import sys
p=sys.argv[1]; s=open(p).read()
if 'TB371FC_DSIXFER' in s:
    print('already patched'); sys.exit(0)

old = """	struct msm_dsi_host *msm_host = to_msm_dsi_host(host);
	const struct msm_dsi_cfg_handler *cfg_hnd = msm_host->cfg_hnd;

	/* TODO: make sure dsi_cmd_mdp is idle.
	 * Since DSI6G v1.2.0, we can set DSI_TRIG_CTRL.BLOCK_DMA_WITHIN_FRAME
	 * to ask H/W to wait until cmd mdp is idle. S/W wait is not needed.
	 * How to handle the old versions? Wait for mdp cmd done?
	 */

	/*
	 * mdss interrupt is generated in mdp core clock domain
	 * mdp clock need to be enabled to receive dsi interrupt
	 */
	pm_runtime_get_sync(&msm_host->pdev->dev);
	cfg_hnd->ops->link_clk_set_rate(msm_host);
	cfg_hnd->ops->link_clk_enable(msm_host);
"""

new = """	struct msm_dsi_host *msm_host = to_msm_dsi_host(host);
	const struct msm_dsi_cfg_handler *cfg_hnd = msm_host->cfg_hnd;
	int ret;

	/* TODO: make sure dsi_cmd_mdp is idle.
	 * Since DSI6G v1.2.0, we can set DSI_TRIG_CTRL.BLOCK_DMA_WITHIN_FRAME
	 * to ask H/W to wait until cmd mdp is idle. S/W wait is not needed.
	 * How to handle the old versions? Wait for mdp cmd done?
	 */

	/*
	 * mdss interrupt is generated in mdp core clock domain
	 * mdp clock need to be enabled to receive dsi interrupt
	 */
	ret = pm_runtime_get_sync(&msm_host->pdev->dev);
	if (ret < 0) {
		pm_runtime_put_noidle(&msm_host->pdev->dev);
		pr_err("TB371FC_DSIXFER pm_runtime_get_sync failed: %d\\n", ret);
		return ret;
	}

	ret = cfg_hnd->ops->link_clk_set_rate(msm_host);
	if (ret) {
		pr_err("TB371FC_DSIXFER link_clk_set_rate failed: %d\\n", ret);
		goto err_pm_put;
	}

	ret = cfg_hnd->ops->link_clk_enable(msm_host);
	if (ret) {
		pr_err("TB371FC_DSIXFER link_clk_enable failed: %d\\n", ret);
		goto err_pm_put;
	}
"""

if old not in s:
    raise SystemExit('xfer_prepare anchor missing')
s = s.replace(old, new, 1)

# return path after the CTRL programming
tail = """	dsi_intr_ctrl(msm_host, DSI_IRQ_MASK_CMD_DMA_DONE, 1);

	return 0;
}"""
tail_new = """	dsi_intr_ctrl(msm_host, DSI_IRQ_MASK_CMD_DMA_DONE, 1);

	return 0;

err_pm_put:
	pm_runtime_put(&msm_host->pdev->dev);
	return ret;
}"""
if tail not in s:
    raise SystemExit('xfer_prepare tail anchor missing')
s = s.replace(tail, tail_new, 1)

# compact register snapshot around the command transfer
tx_old = """int msm_dsi_host_cmd_tx(struct mipi_dsi_host *host,
				const struct mipi_dsi_msg *msg)
{
	struct msm_dsi_host *msm_host = to_msm_dsi_host(host);

	return dsi_cmds2buf_tx(msm_host, msg);
}"""
tx_new = """int msm_dsi_host_cmd_tx(struct mipi_dsi_host *host,
				const struct mipi_dsi_msg *msg)
{
	struct msm_dsi_host *msm_host = to_msm_dsi_host(host);
	static int n;
	u32 ctrl0 = dsi_read(msm_host, REG_DSI_CTRL);
	u32 st0 = dsi_read(msm_host, REG_DSI_STATUS0);
	u32 cc = dsi_read(msm_host, REG_DSI_CLK_CTRL);
	int ret;

	ret = dsi_cmds2buf_tx(msm_host, msg);

	if (n++ < 24)
		pr_err("TB371FC_DSIXFER tx type=%#x len=%zu ctrl=%#x st0=%#x clk=%#x ret=%d\\n",
		       msg->type, msg->tx_len, ctrl0, st0, cc, ret);

	return ret;
}"""
if tx_old in s:
    s = s.replace(tx_old, tx_new, 1)
    print('cmd_tx snapshot patched')
else:
    print('cmd_tx anchor missing (snapshot skipped)')

open(p,'w').write(s)
print('xfer_prepare patched')
PY

echo
echo "== verify =="
grep -n 'TB371FC_DSIXFER\|err_pm_put:' "$F" | head

echo
echo "== rebuild Image =="
export PATH=/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin:$PATH
export ARCH=arm64 LLVM=1 LLVM_IAS=1
cd "$ACKSRC"
make O="$ACKOUT" -j16 Image 2>&1 | grep -E 'error|Error|OBJCOPY' | tail -10
echo "rc=${PIPESTATUS[0]}"
sha256sum "$ACKOUT/arch/arm64/boot/Image"
echo DONE
