# 研究线 D · 休眠与唤醒

先分清四件事：Android 息屏、显示 runtime PM、Linux s2idle（`freeze`）、更深的系统休眠。当前成功镜像上的诊断 cmdline **没有**在仓库里存成一份 test-156 原文。test-123 的 cmdline 含 `cpuidle.off=1 cpufreq.off=1 nohz=off clk_ignore_unused`。后面的轮次删过其中一部分，又加过别的。所以第一件事是读 `/proc/cmdline`，一次只拿掉一个标记。

基线 `8f48f0aa`。`mem=4608M`、`console=ttyGS0`、`qcom_wdt.arm_at_probe=1` 不许删。不许关硬件看门狗，不许把 `mem_sleep` 改成 deep 作为第一步。

| 交付 | 状态 |
|---|---|
| `scripts/cmdline_matrix.py` | 静态检查通过。一次只删一个诊断标记 |
| `scripts/sleep-stage.sh` | 静态检查通过。默认不写 `power/state`。有 `cpuidle.off=1` 时拒绝 freeze |
| 内核补丁 | 没有。还没证明是驱动而不是诊断参数 |
