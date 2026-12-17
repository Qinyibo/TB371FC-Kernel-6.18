# 65 · USB OTG 双角色切换（exFAT + `vold` 自动挂载）实机验收与深度待机/蓝牙音频体检

- **日期**：2026-12-06 18:10–18:55 CST（UTC+8）
- **设备**：`device-01`（Lenovo TB371FC / SM8250，A 槽，`product: spinel`，`unlocked: yes`）
- **内核**：`6.18.65-tb371fc-android16-firststage+`（启用 `CONFIG_EXFAT_FS=y`、`CONFIG_SND_USB_AUDIO=m`）
- **协作分支**：`collab/ack618-usb-bugfix`
- **新增配置**：[usb-audio.config](../../configs/los23/usb-audio.config)
- **更新脚本**：[pack-ack618-ufs-cloud.sh](../../scripts/los23/native/pack-ack618-ufs-cloud.sh)
- **脱敏原始证据**：[2026-12-06-usb-otg-exfat-vold-verified.txt](../../evidence/android/2026-12-06-usb-otg-exfat-vold-verified.txt)

---

## 一、实机验收结果汇总

| 验证项目 | 验证等级 | 关键实机证据 |
| --- | --- | --- |
| USB Host (OTG) 双角色自动切换与 5V VBUS 供电 | `DEVICE_VERIFIED` | DTB 将 `usb@a600000` 切换为 `dr_mode="otg"` + `usb-role-switch` + `role-switch-default-mode="peripheral"`，并与 `typec@1500/connector`（`power-role="dual"`、`try-power-role="sink"`、`data-role="dual"`）建立双向 OF graph 端点；插入 U 盘自动 `SRC_READY` + `VBUS on` + `xhci-hcd` 枚举 `usb-storage`（`[sdg]`），插回电脑自动无缝恢复 ADB |
| Android `vold` U 盘自动挂载 + exFAT/FAT32 支持 | `DEVICE_VERIFIED` | 内核开启 `CONFIG_EXFAT_FS=y`，`/vendor/fstab0`（及 `fstab.tb371fc`/`fstab.qcom`）追加 `/devices/platform/soc@0/a6f8800.usb* auto auto defaults voldmanaged=usbotg:auto`；用户实机插 U 盘直接识别弹出并正常浏览 |
| 息屏深度待机与唤醒源体检 | `DEVICE_VERIFIED` | `/sys/power/mem_sleep` 为 `[s2idle]`，检查 `debugfs/wakeup_sources` 确认除有线连机时的 `a600000.usb`（0013 防息屏断连锁，拔线自动 `pm_relax`）外无异常常驻唤醒源；息屏 8s 有线 USB 仍保持 `configured` |
| 蓝牙音频 HAL 状态体检 | `PARTIAL` | `android.hardware.bluetooth.audio-service-system`、`android.hardware.bluetooth-service.btlinux` 与 `com.android.bluetooth` 均已在线运行（蓝牙耳机实机 A2DP 播放待用户连接耳机时复测） |
| 板载麦克风录音排查 | `PARTIAL` | 已确认当前 `TB371FCFirstTFA` 声卡仅含 `MultiMedia1` 播放通路，平板双麦硬件走 `TX_MACRO` (`TX_CDC_DMA_TX_3`) + `DMIC1/DMIC2`，留作下一专项补齐 capture DAI 与 mixer 路由 |

---

## 二、构建产物哈希（不入 Git）

- `boot_a.img`：`699bd1a8565016c7b6bc8b85deba66772759ac6aa2fc33530650fbf13357364e`
- `dtbo_a.img`：`45fc5e3255adb44d9c3979bb6af9b87508da1508a9230585c38c976be45274c8`
- `vendor-ufs.raw`：`b17d0c68c69b75dea5a589f0a173457a147bed690dc350568c69b33e0f2e3484`
- `super.img`：`e76fd51f46c90eba947407961434518f582fb826eb12727abc5f1f55eceefbd9`
