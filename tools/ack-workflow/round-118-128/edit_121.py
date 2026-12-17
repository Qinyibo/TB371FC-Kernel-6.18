#!/usr/bin/env python3
import pathlib

SRC = pathlib.Path("/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a")

def replace_once(rel, old, new):
    p = SRC / rel
    txt = p.read_text()
    cnt = txt.count(old)
    assert cnt == 1, f"{rel}: expected 1 match, got {cnt} for:\n{old[:160]}"
    p.write_text(txt.replace(old, new, 1))
    print(f"OK {rel}")

# 1. drivers/watchdog/qcom-wdt.c: NMI-safe bark + 8s pretimeout protection
replace_once(
    "drivers/watchdog/qcom-wdt.c",
    "#include <linux/io.h>\n#include <linux/kernel.h>\n#include <linux/module.h>",
    "#include <linux/io.h>\n#include <linux/kernel.h>\n#include <linux/module.h>\n#include <linux/nmi.h>\n#include <linux/panic.h>\n#include <asm/irq_regs.h>"
)

replace_once(
    "drivers/watchdog/qcom-wdt.c",
    """static irqreturn_t qcom_wdt_isr(int irq, void *arg)
{
\tstruct watchdog_device *wdd = arg;

\twatchdog_notify_pretimeout(wdd);

\treturn IRQ_HANDLED;
}

static int qcom_wdt_start(struct watchdog_device *wdd)
{
\tstruct qcom_wdt *wdt = to_qcom_wdt(wdd);
\tunsigned int bark = wdd->timeout - wdd->pretimeout;""",
    """static irqreturn_t qcom_wdt_nmi_isr(int irq, void *arg)
{
\tstruct watchdog_device *wdd = arg;
\tstruct qcom_wdt *wdt = to_qcom_wdt(wdd);
\tstruct pt_regs *regs = get_irq_regs();

\tpr_emerg("TB371FC_WDT_NMI_BARK cpu=%d sts=0x%x timeout=%u pretimeout=%u\\n",
\t\t smp_processor_id(), readl(wdt_addr(wdt, WDT_STS)),
\t\t wdd->timeout, wdd->pretimeout);
\tif (regs)
\t\tshow_regs(regs);
\ttrigger_all_cpu_backtrace();
\tnmi_panic(regs, "qcom_wdt NMI pretimeout bark");

\treturn IRQ_HANDLED;
}

static irqreturn_t qcom_wdt_isr(int irq, void *arg)
{
\tstruct watchdog_device *wdd = arg;
\tstruct qcom_wdt *wdt = to_qcom_wdt(wdd);
\tstruct pt_regs *regs = get_irq_regs();

\tpr_emerg("TB371FC_WDT_IRQ_BARK cpu=%d sts=0x%x timeout=%u pretimeout=%u\\n",
\t\t smp_processor_id(), readl(wdt_addr(wdt, WDT_STS)),
\t\t wdd->timeout, wdd->pretimeout);
\tif (regs)
\t\tshow_regs(regs);
\ttrigger_all_cpu_backtrace();
\twatchdog_notify_pretimeout(wdd);

\treturn IRQ_HANDLED;
}

static int qcom_wdt_start(struct watchdog_device *wdd)
{
\tstruct qcom_wdt *wdt = to_qcom_wdt(wdd);
\tunsigned int pt = wdd->pretimeout;
\tunsigned int bark;

\tif (wdd->timeout >= 15 && pt < 8) {
\t\tpt = 8;
\t\twdd->pretimeout = 8;
\t}
\tbark = wdd->timeout - pt;"""
)

replace_once(
    "drivers/watchdog/qcom-wdt.c",
    """static int qcom_wdt_set_pretimeout(struct watchdog_device *wdd,
\t\t\t\t   unsigned int timeout)
{
\twdd->pretimeout = timeout;
\treturn qcom_wdt_start(wdd);
}""",
    """static int qcom_wdt_set_pretimeout(struct watchdog_device *wdd,
\t\t\t\t   unsigned int timeout)
{
\tif (wdd->timeout >= 15 && timeout < 8)
\t\ttimeout = 8;
\twdd->pretimeout = timeout;
\treturn qcom_wdt_start(wdd);
}"""
)

replace_once(
    "drivers/watchdog/qcom-wdt.c",
    """\tirq = platform_get_irq_optional(pdev, 0);
\tif (data->pretimeout && irq > 0) {
\t\tret = devm_request_irq(dev, irq, qcom_wdt_isr, 0,
\t\t\t\t       "wdt_bark", &wdt->wdd);
\t\tif (ret)
\t\t\treturn ret;

\t\twdt->wdd.info = &qcom_wdt_pt_info;
\t\twdt->wdd.pretimeout = 1;
\t}""",
    """\tirq = platform_get_irq_optional(pdev, 0);
\tif (data->pretimeout && irq > 0) {
\t\tret = request_nmi(irq, qcom_wdt_nmi_isr,
\t\t\t\t  IRQF_PERCPU | IRQF_NO_AUTOEN,
\t\t\t\t  "wdt_bark", &wdt->wdd);
\t\tif (!ret) {
\t\t\tenable_nmi(irq);
\t\t\tdev_info(dev, "TB371FC_WDT_PROBE irq=%d mode=NMI pretimeout=8\\n", irq);
\t\t} else {
\t\t\tdev_info(dev, "TB371FC_WDT_PROBE irq=%d request_nmi_rc=%d fallback=IRQ pretimeout=8\\n", irq, ret);
\t\t\tret = devm_request_irq(dev, irq, qcom_wdt_isr, 0,
\t\t\t\t\t       "wdt_bark", &wdt->wdd);
\t\t\tif (ret)
\t\t\t\treturn ret;
\t\t}

\t\twdt->wdd.info = &qcom_wdt_pt_info;
\t\twdt->wdd.pretimeout = 8;
\t}"""
)

# 2. kernel/watchdog.c: watchdog_thresh = 3
replace_once(
    "kernel/watchdog.c",
    "int __read_mostly watchdog_thresh = 10;",
    "int __read_mostly watchdog_thresh = 3;"
)

# 3. drivers/gpu/drm/msm/disp/msm_disp_snapshot_util.c: 1-shot step markers
replace_once(
    "drivers/gpu/drm/msm/disp/msm_disp_snapshot_util.c",
    """\tfor (i = 0; i < ARRAY_SIZE(kms->dp); i++) {
\t\tif (!kms->dp[i])
\t\t\tcontinue;

\t\tmsm_dp_snapshot(disp_state, kms->dp[i]);
\t}

\tfor (i = 0; i < ARRAY_SIZE(kms->dsi); i++) {
\t\tif (!kms->dsi[i])
\t\t\tcontinue;

\t\tmsm_dsi_snapshot(disp_state, kms->dsi[i]);
\t}

\tif (kms->funcs->snapshot)
\t\tkms->funcs->snapshot(disp_state, kms);

\tmsm_disp_capture_atomic_state(disp_state);""",
    """\tfor (i = 0; i < ARRAY_SIZE(kms->dp); i++) {
\t\tif (!kms->dp[i])
\t\t\tcontinue;

\t\tpr_err("TB371FC_SNAP step=dp idx=%d\\n", i);
\t\tmsm_dp_snapshot(disp_state, kms->dp[i]);
\t}

\tfor (i = 0; i < ARRAY_SIZE(kms->dsi); i++) {
\t\tif (!kms->dsi[i])
\t\t\tcontinue;

\t\tpr_err("TB371FC_SNAP step=dsi idx=%d\\n", i);
\t\tmsm_dsi_snapshot(disp_state, kms->dsi[i]);
\t}

\tif (kms->funcs->snapshot) {
\t\tpr_err("TB371FC_SNAP step=kms\\n");
\t\tkms->funcs->snapshot(disp_state, kms);
\t}

\tpr_err("TB371FC_SNAP step=atomic\\n");
\tmsm_disp_capture_atomic_state(disp_state);
\tpr_err("TB371FC_SNAP step=done\\n");"""
)

# 4. Atomic display/GPU counters + 2s heartbeat in dpu_kms.c + dpu_encoder.c + dpu_encoder_phys_vid.c + a6xx_gmu.c
replace_once(
    "drivers/gpu/drm/msm/disp/dpu1/dpu_kms.c",
    "#include <linux/debugfs.h>",
    """#include <linux/debugfs.h>
#include <linux/timer.h>

atomic_t tb371fc_cnt_commit = ATOMIC_INIT(0);
atomic_t tb371fc_cnt_fdone = ATOMIC_INIT(0);
atomic_t tb371fc_cnt_fdt = ATOMIC_INIT(0);
atomic_t tb371fc_cnt_gmu = ATOMIC_INIT(0);
static struct timer_list tb371fc_hb_timer;

static void tb371fc_hb_cb(struct timer_list *t)
{
\tpr_info("TB371FC_HB cpu=%d jif=%lu commit=%d fdone=%d fdt=%d gmu=%d\\n",
\t\tsmp_processor_id(), jiffies,
\t\tatomic_read(&tb371fc_cnt_commit),
\t\tatomic_read(&tb371fc_cnt_fdone),
\t\tatomic_read(&tb371fc_cnt_fdt),
\t\tatomic_read(&tb371fc_cnt_gmu));
\tmod_timer(&tb371fc_hb_timer, jiffies + msecs_to_jiffies(2000));
}"""
)

replace_once(
    "drivers/gpu/drm/msm/disp/dpu1/dpu_kms.c",
    """\tlist_for_each_entry(encoder, &dev->mode_config.encoder_list, head) {
\t\tif (encoder->crtc != crtc)
\t\t\tcontinue;
\t\t/*
\t\t * Wait for post-flush if necessary to delay before""",
    """\tatomic_inc(&tb371fc_cnt_commit);
\tlist_for_each_entry(encoder, &dev->mode_config.encoder_list, head) {
\t\tif (encoder->crtc != crtc)
\t\t\tcontinue;
\t\t/*
\t\t * Wait for post-flush if necessary to delay before"""
)

replace_once(
    "drivers/gpu/drm/msm/disp/dpu1/dpu_kms.c",
    """\tdpu_vbif_init_memtypes(dpu_kms);

\tpm_runtime_put_sync(&dpu_kms->pdev->dev);""",
    """\tdpu_vbif_init_memtypes(dpu_kms);

\ttimer_setup(&tb371fc_hb_timer, tb371fc_hb_cb, 0);
\tmod_timer(&tb371fc_hb_timer, jiffies + msecs_to_jiffies(2000));

\tpm_runtime_put_sync(&dpu_kms->pdev->dev);"""
)

replace_once(
    "drivers/gpu/drm/msm/disp/dpu1/dpu_encoder.c",
    """\tDPU_ERROR_ENC_RATELIMITED(dpu_enc, "frame done timeout\\n");

\tif (atomic_inc_return(&dpu_enc->frame_done_timeout_cnt) == 1)
\t\tmsm_disp_snapshot_state(drm_enc->dev);""",
    """\t{
\t\textern atomic_t tb371fc_cnt_fdt;
\t\tatomic_inc(&tb371fc_cnt_fdt);
\t\tpr_err("TB371FC_FDT cpu=%d enc=%u busy=0x%lx cnt=%d\\n",
\t\t       smp_processor_id(), DRMID(drm_enc),
\t\t       dpu_enc->frame_busy_mask[0],
\t\t       atomic_read(&dpu_enc->frame_done_timeout_cnt));
\t}
\tDPU_ERROR_ENC_RATELIMITED(dpu_enc, "frame done timeout\\n");

\tif (atomic_inc_return(&dpu_enc->frame_done_timeout_cnt) == 1)
\t\tmsm_disp_snapshot_state(drm_enc->dev);"""
)

replace_once(
    "drivers/gpu/drm/msm/disp/dpu1/dpu_encoder_phys_vid.c",
    """\t/* Signal any waiting atomic commit thread */
\twake_up_all(&phys_enc->pending_kickoff_wq);

\tdpu_encoder_frame_done_callback(phys_enc->parent, phys_enc,
\t\t\tDPU_ENCODER_FRAME_EVENT_DONE);""",
    """\t{
\t\textern atomic_t tb371fc_cnt_fdone;
\t\tatomic_inc(&tb371fc_cnt_fdone);
\t}
\t/* Signal any waiting atomic commit thread */
\twake_up_all(&phys_enc->pending_kickoff_wq);

\tdpu_encoder_frame_done_callback(phys_enc->parent, phys_enc,
\t\t\tDPU_ENCODER_FRAME_EVENT_DONE);"""
)

replace_once(
    "drivers/gpu/drm/msm/adreno/a6xx_gmu.c",
    """int a6xx_gmu_resume(struct a6xx_gpu *a6xx_gpu)
{
\tpr_err("TB371FC_MK:a6xx_gmu_resume enter\\n");""",
    """int a6xx_gmu_resume(struct a6xx_gpu *a6xx_gpu)
{
\textern atomic_t tb371fc_cnt_gmu;
\tatomic_inc(&tb371fc_cnt_gmu);"""
)

# 5. Limit repetitive/per-xfer DSI printks in dsi_host.c (keep 1-shot milestones in phy/clk/takeover)
replace_once(
    "drivers/gpu/drm/msm/dsi/dsi_host.c",
    """static void tb371fc_dsi_dump(struct msm_dsi_host *h, const char *tag)
{
\tstatic int n;
\tif (n++ > 6)
\t\treturn;""",
    """static void tb371fc_dsi_dump(struct msm_dsi_host *h, const char *tag)
{
\treturn;"""
)

replace_once(
    "drivers/gpu/drm/msm/dsi/dsi_host.c",
    """\t\t{
\t\t\tstatic int win_n;
\t\t\tint i, k;
\t\t\tif (win_n++ < 4)
\t\t\tfor (k = 0; k < 3; k++) {
\t\t\t\tfor (i = 0; i < DSI_MAX; i++) {
\t\t\t\t\tstruct msm_dsi_host *h = tb371fc_hosts[i];
\t\t\t\t\tif (!h)
\t\t\t\t\t\tcontinue;
\t\t\t\t\tpr_err("TB371FC_C116 win k=%d bank=%d id=%d st0=%#x intr=%#x trig_dma=%#x cdma=%#x dmalen=%#x\\n",
\t\t\t\t\t       k, i, h->id,
\t\t\t\t\t       dsi_read(h, REG_DSI_STATUS0), dsi_read(h, REG_DSI_INTR_CTRL),
\t\t\t\t\t       dsi_read(h, REG_DSI_TRIG_DMA), dsi_read(h, REG_DSI_CMD_DMA_CTRL),
\t\t\t\t\t       dsi_read(h, REG_DSI_DMA_LEN));
\t\t\t\t}
\t\t\t\tudelay(30);
\t\t\t}
\t\t}""",
    """\t\t/* TB371FC 121: removed per-xfer C116 win poll/printk */"""
)

replace_once(
    "drivers/gpu/drm/msm/dsi/dsi_host.c",
    """\t{
\t\tstatic atomic_t n = ATOMIC_INIT(0);
\t\tif (atomic_inc_return(&n) <= 10)
\t\t\tpr_err("TB371FC_DMATX pre len=%d ctrl=%#x st0=%#x intr=%#x clk=%#x\\n",
\t\t\t       len,
\t\t\t       dsi_read(msm_host, REG_DSI_CTRL),
\t\t\t       dsi_read(msm_host, REG_DSI_STATUS0),
\t\t\t       dsi_read(msm_host, REG_DSI_INTR_CTRL),
\t\t\t       dsi_read(msm_host, REG_DSI_CLK_CTRL));
\t}""",
    """\t/* TB371FC 121: silenced DMATX pre */"""
)

replace_once(
    "drivers/gpu/drm/msm/dsi/dsi_host.c",
    """\t{
\t\tstatic atomic_t n = ATOMIC_INIT(0);
\t\tif (atomic_inc_return(&n) <= 10)
\t\t\tpr_err("TB371FC_DMATX post ret=%d ctrl=%#x st0=%#x intr=%#x\\n",
\t\t\t       ret,
\t\t\t       dsi_read(msm_host, REG_DSI_CTRL),
\t\t\t       dsi_read(msm_host, REG_DSI_STATUS0),
\t\t\t       dsi_read(msm_host, REG_DSI_INTR_CTRL));
\t}""",
    """\t/* TB371FC 121: silenced DMATX post */"""
)

replace_once(
    "drivers/gpu/drm/msm/dsi/dsi_host.c",
    """\t{
\t\tstatic atomic_t n = ATOMIC_INIT(0);
\t\tif (atomic_inc_return(&n) <= 16)
\t\t\tpr_err("TB371FC_IRQIN id=%d isr=%#x dma_done=%d video_done=%d err=%d\\n",
\t\t\t       msm_host->id, isr,
\t\t\t       !!(isr & DSI_IRQ_CMD_DMA_DONE),
\t\t\t       !!(isr & DSI_IRQ_VIDEO_DONE),
\t\t\t       !!(isr & DSI_IRQ_ERROR));
\t}""",
    """\t/* TB371FC 121: silenced IRQIN */"""
)

replace_once(
    "drivers/gpu/drm/msm/dsi/dsi_host.c",
    """\tif (n++ < 24)
\t\tpr_err("TB371FC_DSIXFER tx type=%#x len=%zu ctrl=%#x st0=%#x clk=%#x ret=%d\\n",
\t\t       msg->type, msg->tx_len, ctrl0, st0, cc, ret);""",
    """\t/* TB371FC 121: silenced DSIXFER per-tx */ (void)ctrl0; (void)st0; (void)cc; (void)n;"""
)

replace_once(
    "drivers/gpu/drm/msm/dsi/dsi_host.c",
    """\t{
\t\tint i;
\t\tfor (i = 0; i < DSI_MAX; i++) {
\t\t\tstruct msm_dsi_host *h = tb371fc_hosts[i];
\t\t\tif (!h)
\t\t\t\tcontinue;
\t\t\tpr_err("TB371FC_C116 commit caller=%d bank=%d id=%d base=%#x len=%u trig_dma=%#x st0=%#x clk_st=%#x cdma=%#x\\n",
\t\t\t       msm_host->id, i, h->id, dma_base, len,
\t\t\t       dsi_read(h, REG_DSI_TRIG_DMA), dsi_read(h, REG_DSI_STATUS0),
\t\t\t       dsi_read(h, REG_DSI_CLK_STATUS), dsi_read(h, REG_DSI_CMD_DMA_CTRL));
\t\t}
\t}""",
    """\t/* TB371FC 121: removed unthrottled per-commit C116 printk */"""
)

print("ALL_EDITS_APPLIED")
