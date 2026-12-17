# 281 FULL USB R2 · Android 实机有线接续（2026-12-05）

状态：有线 ADB 传输层已实测，认证 shell / boot_completed / 熄屏稳定 **未验收**。

- 同一实验机从独立 TWRP 起步，确认原机 boot/DTBO/recovery；当前安装的 186 原 system 候选范围经 mapper 和 super 物理范围两条路径读回，SHA-256 与原备份完全一致，vendor 也匹配。R2 写入范围经两条路径读回通过；只变更 system_a 前缀、boot_a 和 DTBO，未写 userdata、metadata、vbmeta、recovery、整个 super 或其他槽。
- 13:01:28（北京时间）Fastboot 发出正常 Android reboot。用 Windows `adb -d` 限定有线 USB，而非无线。重启请求后 **34.32–55.60 秒**收到连续 **8 条 `device unauthorized`**，无已认证的 shell 样本。R2 清除了预置实验 ADB 授权，这一结果与正常授权门槛一致；不关闭认证。
- 第一条随后 `no devices found` 出现在约 **58.63 秒**。没有屏幕观察、同步 CDC 或内核 PM 日志，不能把该次消失归为睡眠、内核 panic、驱动复位或用户拔线。不要写成自动授权已修或 USB 长时间稳定。
- 下一轮：只在原件恢复且同机具备独立救援后，保持亮屏，授权窗口出现即由机主确认本机指纹；订立合格线 `adb -d shell` 可用、`sys.boot_completed=1`、UDC+`sys.usb.ffs.ready=1`、至少 5 次连续采样。再单独做灭屏/唤醒。看到断联先做 Windows 枚举和面板事件对照，不覆盖其他分区。

配对 R2：[补丁和提米线索](../tools/ack-workflow/ufs-native-281/usb-r2/USB-R2-AND-TIMI-TRIAGE.md)。R2 本地完整 ZIP SHA-256 `872966a465426300333598d79d61827c58169bbcdc44befda7455bc8468f7e31`。
