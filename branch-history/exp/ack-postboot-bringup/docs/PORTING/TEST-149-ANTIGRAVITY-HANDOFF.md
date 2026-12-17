# Antigravity test-145 至 test-149 交接

2026-12-02。依据 `D:/capture` 的原始采集和远端 `review/offline-round1` 的 `4dc7c97` 复核。实机使用 6.18.65 ACK 和原有 Android 16 GSI。测试镜像和完整日志保留在执行机。

| 试验 | 直接证据 | 可得结论 |
| --- | --- | --- |
| 145、146 | Zygote 未启动，146 的 DRM/GPU 也尚未加载。匿名页连续写到第 285 个 4 MiB 块，最后一条成功采样的最大物理地址为 `0x1d3418000` | 早期硬锁死可以脱离 Android 和图形复现。最后成功地址邻近的物理内存路径需要核查，尚未读到实际失效页，也未区分 RAM、地址映射或总线。 |
| 147 | `mem=4096M` 时第二阶段 `/system/bin/init` 报缺 `libc.so` | 本轮未达 ADB。 |
| 148 | `mem=4608M` 下 ADB 保持超过 1,000 秒。排除两项诊断 RAM 路径权限问题后，1085.01 秒读到 `sys.boot_completed=1` | 启动完成可以实机达到。保存的 PNG 仍是三点启动动画，桌面需要单独取证。 |
| 149 | 451.76 秒再次读到 `sys.boot_completed=1`，457.16 秒 ADB 仍响应，458.203 秒最后一条内核日志是 DRM snapshot `step=atomic`。12:48:39（北京时间）回到同机 Fastboot | 开机完成可复现，完整稳定桌面仍待验证。快照记录提供了最末执行位置，没有内核栈证明它触发复位。 |

149 recovery 为 80,977,920 字节，SHA-256 `999e5d15b67caa5a741aa917cb0fa93bb8eff92c9b9abdfa4daebc0b9d19758e`。从实际刷入的镜像解出 Image、DTB、第二阶段 initramfs 和 cmdline，逐项与 WSL 载荷核对。运行时 `cmdline` 明确包含 `mem=4608M`。

第一项对照沿用 149 的 TF 卡、DTB、initramfs、cmdline 和背光及 RAM 块路径处理，仅跳过显示故障快照里的 DRM atomic state 锁与复制，保留双 DSI/KMS 寄存器采样。判据为采到 `atomic-skipped`、拿到开机完成后的截图，以及同一 `system_server` 和 SurfaceFlinger 继续运行至少 120 秒。诊断补丁命中后若仍复位，下一轮应根据实际调用点收窄，避免把完整故障快照一并移除。

[149 复核证据](../../evidence/los23/test-149-antigravity-handoff/)
