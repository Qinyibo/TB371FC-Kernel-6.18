# TB371FC TWRP 界面恢复 · 2026-11-26

本轮先在已稳定的无界面 recovery 通过 init 启动原 TWRP 服务。运行中的 TWRP 3.7.1_12-0 使用 DRM 完成 atomic commit 并进入 `main2`，证明 #789 内核上的 TWRP 界面可启动。

新增 `--ui-warm-snapshot` 构建选项，使用原版 TWRP 的 UI 服务配置和等待 recovery.log 的 Qualcomm init 流程，同时保留 init 阶段的 pstore 快照。构建时继续使用 `--disable-apps-watchdog --disable-wlan`。独立解包与上一轮 headless 候选比较，内核、三个主 DTB、recovery DTBO 与快照脚本均一致，ramdisk 只恢复了两份 UI 相关 init 配置。

- 候选 `artifacts/2026-11-26/twrp-ui/twrp-tb371fc-ui-wlan-off.img`
- 镜像 SHA256 `28d648051a88e987e86904bded7a7edb187908fbbd8a0c66d579a716c3471e3b`
- 大小 85,630,976 字节
- 目标为同一台 TB371FC `spinel` 的 A 槽 `recovery_a`。Fastboot 写入成功，并通过 recovery ADB 读回镜像区段，SHA256 一致。按操作者要求保留测试候选。

真机冷启动后，TWRP 服务自动进入 `running`，日志确认 atomic commit 成功并进入主菜单 `main2`。内置 DSI 为 `connected` 和 `enabled`，内核枚举了 `NVTCapacitiveTouchScreen`。运行时 DTB 中 recovery CNSS 仍为 `disabled`，早期 pstore 快照可正常取回。原版 TWRP 用户空间按其默认行为挂载了 `/data`。

本轮原始证据在 `artifacts/2026-11-26/twrp-ui/`。R108 → Linux 6.18 的跨复位日志验证见[重启原因和暖重启对照](16-2026-11-26-TWRP-WLAN-RESET.md)。

## 触控松手修复

操作者确认主菜单显示正常，但「设置」按钮有按下反馈，松手后没有进入；自动锁屏后的滑条也无法解锁。原始 Novatek 触控中，单指松手按顺序发送 `ABS_MT_TRACKING_ID=-1`、`ABS_MT_TOUCH_MAJOR=0`、`BTN_TOUCH=UP` 和 `SYN_REPORT`。在该版 minui 中，处理第二条会把第一条设置的 tracking-ID 松手状态覆盖掉。用同一物理坐标回放点击，仅省去 `TOUCH_MAJOR=0` 时，原候选能进入设置。

构建新增 `--fix-touch-release`，对输入哈希已锁定的 AArch64 `libminuitwrp.so` 修改一字节跳表，将 `ABS_MT_TOUCH_MAJOR` 导向已有忽略路径，对这台设备实现 `TW_IGNORE_MAJOR_AXIS_0` 的行为。保留 `ABS_MT_TRACKING_ID`、`ABS_MT_PRESSURE` 与其他事件的处理。关联系统代码可对照 [TeamWin minui 事件转换](https://github.com/TeamWin/android_bootable_recovery/blob/android-12.1/minuitwrp/events.cpp)。

- 最终候选 `artifacts/2026-11-26/twrp-ui/twrp-tb371fc-ui-touch-fixed.img`
- SHA256 `80dfaf0bb12b2e03243f526cd37e99972cc7bcef4af82c489a34a228abbff6d8`
- 与有界面候选相比，独立解包确认只有 minui 的这一字节变化。实机已写入 `recovery_a`，镜像区段读回一致。保留完整原始松手序列回放验证，TWRP 进入 `settings` 后返回 `main2`。

操作者随后确认实际操作恢复正常。真机日志在回放验证之后另行记录了手指进入设置、语言、返回主菜单及高级页面。最终测试候选保留在 `recovery_a`。
