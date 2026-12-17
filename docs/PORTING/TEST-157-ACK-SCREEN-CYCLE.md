# test-157 · 156 镜像开机及息屏对照

## 真机结果

2026-12-02，测试机 `<DEVICE-SERIAL>`、`spinel`、A 槽。从 bootloader Fastboot 执行 `reboot recovery`，复用原有 156 recovery。本次无刷写，无 TF 卡操作。二阶段为 ACK 6.18.65，命令行含 `mem=4608M`。RAM `/data` 是 loop2，六个 UFS LUN 均为只读。沿用 RAM 内 PDB 目录与背光权限设置。

| 时刻 | 观察 |
| --- | --- |
| 内核 185.820–186.057 s | 首次触控固件初始化通过。固件 0x1A、PID 0x6068、触控范围 18400×29440。 |
| 内核 187.964–188.669 s | 第二次面板初始化后下载固件，随后 `nvt_check_fw_reset_state` 重试 51 次失败，`nvt_ts_resume` 返回 -1。 |
| 诊断采样 231.55 s | `boot_completed=1`、`bootanim=stopped`，认证 ADB 在线。 |
| 采样 235.54 s | Android Awake，内置屏 ON 1840×2944@60 Hz，KTZ8866 请求及实读亮度均为 102，最大 255。system_server PID 8261，SurfaceFlinger PID 7917。NVT event0 在位，触控 IRQ 计数为 0。 |
| 主机 19:22:49.967 | ADB 回报已发送 `KEYCODE_SLEEP`。Android 日志确认 `sleep_button`。 |
| 内核 237.442–237.924 s | 两条 DSI 传输、触控 `panel_unpreparing` 回调，之后记录 `PM: suspend entry (s2idle)`、文件系统同步完成。 |
| 主机 19:22:51.474 起 | USB DIAG 消失，COM8 和 ADB 随即消失，后续 ADB 唤醒命令未送达。至 19:28:54 采集结束，未重新识别同机 Fastboot。 |

157 无现场触摸记录。156 的现场可用反馈发生在 363 s 的 SPI 在线解绑重绑之后。两轮均有自动触控恢复失败证据，Android 枚举输入节点也未证明硬件中断可用。

最后一条内核日志是文件系统同步。在本轮可见日志中，未记录恢复、panic、看门狗预超时或软件重启。无法从 USB 消失区分正常进入休眠后缺少可用 USB 唤醒、设备电源回调卡住或后续复位。此次远程息屏把关闭面板和整机 autosuspend 一起触发，无法单独评价 DSI 的唤醒。

## 下一轮

恢复 USB 通道后，先复用 156 并启动独占采集。用 Android 标准 `PARTIAL_WAKE_LOCK` 在 RAM 数据内保持系统醒着，确认 `dumpsys power` 列出有效锁才发送息屏。原镜像的内核配置未启用 `CONFIG_PM_WAKELOCKS`，因此使用标准 Android API。采集期间确认屏幕 OFF → ON、启动 ID 一致、USB 连续在线，核对每次面板回调、触控固件结果与 IRQ。脚本退出时尝试卸载临时应用，锁最多保持 120 秒。

诊断 APK 已用 SDK 35 编译并通过 `apksigner verify`，只申请 `android.permission.WAKE_LOCK`。本机签名件在 `outputs/tb371fc-linux618-android16/test-158-screen-cycle-tool/tb371fc-screen-cycle-wake-lock.apk`，SHA-256 `8df5caf3cf5975025bc21fc0bf57d3d8f5b7ba8062ebf258c6b8a7d153c690dc`。在研究分支工作树内运行 `python scripts/tb371fc-ack-screen-cycle.py <已建好的采集附件目录> --wake-lock-apk <诊断 APK 路径>`。APK 和脚本仅完成离线检查。

独立的整机挂起实验需有经过真机验证的硬件唤醒或可用的独立唤醒源。触控代码可优先针对现有 `drm_panel_follower` 的 `panel_enabled` 事件做最小对照。须确认它在双 DSI 启用之后调用，并保留能够区分固件下载与 ReK 检查失败的日志。基线 DTB 文件已验证，生成相同 DTB 的完整源码配方还需回收，Wi-Fi 先保留离线准备。

## 镜像及证据

| 文件 | SHA-256 |
| --- | --- |
| `D:/capture/test-156-touch-panel-follower-img/tb371fc-android16-firststage.img`（81,289,216 B） | `056c54869d71da561412cfe613db8495902cd9dd1468df887c4b9f2cfb3ae9e2` |
| `D:/capture/test-157-ack-screen-cycle/kernel-kmsg.txt` | `abe93ac61bc95a9bc7f59e3f25f786e4a795d43ca53f5ec91e6f56a6b73da1ba` |
| `D:/capture/test-157-ack-screen-cycle/console-cdc.txt` | `8b92982a90ec4eafcdc3ace894a47d23e6be7f38b486edb75aaee9a3f3d8bce1` |
| `D:/capture/test-157-ack-screen-cycle/android-logcat.txt` | `bcef08d387c651f1087afb2114e40a282cb47703921af5fae855bb3c9f23bf19` |
| `D:/capture/test-157-ack-screen-cycle/events.jsonl` | `d001a77d726e7298c27c7da62f78e08e5d05ff8871f422cfbbc42ea5cfbf7183` |
| `D:/capture/test-157-ack-screen-cycle-aux/screen-cycle.txt` | `0997765a06c0f2c20dfa8f6d66a3ecc9774721a1b27b1bafca6f202f95e3cc7a` |
