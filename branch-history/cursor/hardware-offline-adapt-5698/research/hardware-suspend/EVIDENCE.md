# 休眠证据

## 已知会挡住空闲的参数

`configs/tb371fc-ack61865-test123-cmdline.txt` 含：

- `cpuidle.off=1`
- `cpufreq.off=1`
- `nohz=off`
- `csdlock_debug=1`
- `trace_event=ipi:...`
- `clk_ignore_unused`
- `irqchip.gicv3_pseudo_nmi=1`
- `qcom_wdt.arm_at_probe=1`
- `tb371fc_dsi_delay_ms=180000`
- `console=ttyGS0`

其中没有 `mem=4608M`。`mem=4608M` 从 test-148 起才成为能进桌面的条件（`ACK-KNOWLEDGE.md`）。test-132 去掉过 `nohz=off`、`csdlock_debug` 和 `trace_event`，那是冻结对照，不是休眠成功记录。

仓库里没有 test-156 的 cmdline 文件。不能假定上面每一项都还在，也不能假定都已经删了。

## 四种“睡”

| 现象 | 内核里看什么 |
|---|---|
| Android 息屏亮屏 | `dumpsys power` 的 Display Power，以及背光 `bl_power`。test-155 的背光已经能随设置变化 |
| 显示 runtime PM | `/sys/class/drm/card*-*/dpms`、`enabled`。面板 unprepare 会清触控固件；test-156 的 follower 会在 prepare 后重载。本线不改那个驱动 |
| s2idle | `/sys/power/state` 里的 `freeze`，`/sys/power/mem_sleep` |
| 更深的休眠 | 本机没有成功进入 deep 的记录。第一步不要写 `mem_sleep` |

kexec 从 4.19 进来。4.19 的调节器和 PCIe 可能还保持原厂离开时的状态。6.18.64 的 Wi-Fi 试验是另一份镜像。桌面镜像若没启用 PCIe，这项只作为采集项，不作为已经证实的唤醒源。

看门狗是 `qcom_wdt`，硬件 bite 会拉 PS_HOLD 回到 Fastboot。休眠试验不延长 timeout，不写 `timeout=0`。

## 背光和触控（只引用）

KTZ8866 的亮度映射已在 test-155 修好。休眠试验不要重刷 `tb371fc-ktz8866.c`。若息屏后背光不灭，先看是 Android 策略还是 `bl_power`，不要改映射曲线。

触控在面板复位后依赖 `drm_panel_follower`。s2idle 或 DPMS off 若让面板 unprepare，固件要靠现有 follower 恢复。失败时把 dmesg 里 `panel_prepared` / `nvt_check_fw_reset_state` 交给触控线，本线不提交触控补丁。
