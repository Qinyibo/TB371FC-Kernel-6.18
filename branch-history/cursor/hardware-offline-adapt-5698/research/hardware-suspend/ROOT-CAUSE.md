# 休眠故障树

| 假说 | 支持 | 反证 |
|---|---|---|
| H1 `cpuidle.off=1` 还在，s2idle 无路可走 | test-123 有这个参数；它直接关掉 cpuidle | 成功镜像的 cmdline 未入库 |
| H2 `clk_ignore_unused` 让时钟下不来 | 同一份 test-123 cmdline | 同上 |
| H3 只是 Android 不息屏，内核休眠没试过 | 没有 freeze 试验记录 | 无 |
| H4 显示 runtime PM 或面板复位把系统打挂 | 早期 DSI 对电源顺序敏感；触控固件会丢 | test-156 已能在 prepare 后重载。未在息屏路径复测 |
| H5 4.19 留下的调节器/唤醒源 | kexec 架构如此 | 没有 `/sys/kernel/debug/wakeup_sources` 快照 |
| H6 必须关看门狗才能睡 | 无 | 禁止。看门狗是回 Fastboot 的保险 |

顺序：H3 的只读清点 → H1 的单参数开机 → H2。H4/H5 只在前三项不再挡住 `echo freeze` 之后做。

## 恢复矩阵

下一次开机只删队列中第一个仍存在的标记：

1. `cpuidle.off=1`
2. `cpufreq.off=1`
3. `nohz=off`
4. `clk_ignore_unused`
5. `csdlock_debug=1`
6. `trace_buf_size=32K`
7. 整个 `trace_event=...` 标记

不删：`mem=4608M`、`console=ttyGS0`、`qcom_wdt.arm_at_probe=1`。`irqchip.gicv3_pseudo_nmi=1` 先留着，它不是第一嫌疑。

`cmdline_matrix.py` 在缺 `mem=4608M` 时直接拒绝，避免把试验 cmdline 用到旧的全内存镜像上。

## 成功 / 失败

成功：某一次只删一个标记之后，RTC 15 秒能把 `freeze` 唤醒，桌面还在，`mem=4608M` 还在，看门狗没有被写成 0。息屏亮屏单独记，不和 freeze 混成一次通过。

失败：没醒、或醒了但黑屏。不要加长看门狗。CDC 断开后等 Fastboot，记录阶段一的 PON 原因（历史记录是 PS_HOLD hard reset）。把当时 cmdline 和删掉的那一个标记写清楚。不要一次删光再试。
