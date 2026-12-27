# TB371FC · RC2 全新安装指南

**简体中文** · [English](en.md) · [日本語](ja.md) · [한국어](ko.md) · [Русский](ru.md)

[TB371FC](../../README.md) · [RC2 测试版](https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/tag/v0.3.0-rc2) · Android 17 QPR2 · ACK 6.18.65

> [!WARNING]
> **全新安装会清空内部存储，替换原系统。RC2 尚未完成其他平板的实机首刷验收。**

## 1. 这个版本适合谁

适合有恢复经验、愿意验证首装流程的测试者。从 4.19 迁移前请先核对背标。只支持 **联想小新 Pad Pro 12.7（2023，骁龙 870），TB371FC / spinel**。仅看旧内核版本无法判断兼容性。

Bootloader 已解锁，A 槽联想底层固件完好，`persist` 校准数据可用，标准 `super` 为 12 GiB。底层状态不明、改过物理分区表或正在合并 OTA 快照时请停下。程序只核对部分状态和容量，无法验证全部固件内容。

把重要数据备份到电脑，确认能打开，备好对应型号的原厂救援包和恢复方法。安装会重写两个槽共用的 `super`、`boot_a`、`dtbo_a`、`vbmeta_a`、`vbmeta_system_a` 和 `metadata`，清空 `userdata`，最后启用 A 槽。切换到 B 槽不能恢复原系统。工具不自动备份、解锁或回滚，安装后不要重锁。

## 2. 准备电脑和文件

使用 Windows 10/11 x64、.NET Framework 4.8，预留至少 4 GB 空间，提前装好 Bootloader 和 Android ADB 驱动。平台工具已随包提供。平板电量至少 60%，电脑接电并关闭自动睡眠。取出存储卡，断开扩展坞及其他设备，用可靠的 USB 数据线直连。

在 [RC2 测试发行页](https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/tag/v0.3.0-rc2) 选择下面的安装包及其校验文件。普通用户只需这一套。不要使用 GitHub 自动生成的 Source code 压缩包或混用旧版散件。

**下载** · [TB371FC_A17_618_RC2.zip](https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/download/v0.3.0-rc2/TB371FC_A17_618_RC2.zip) · 1,480,357,038 B · [校验](https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/download/v0.3.0-rc2/TB371FC_A17_618_RC2.zip.sha256)

在下载目录打开 PowerShell，运行下面的命令。屏幕上的 SHA-256 必须与校验文件首列和这里的摘要一致。大小写不影响比较。不同请停止。

```powershell
Get-FileHash -Algorithm SHA256 .\TB371FC_A17_618_RC2.zip
```

**SHA-256** `7841e61c97515768eadf72614655fe0220ab1256b1f961bd2ebca57a4edf97dd`

解压整个 ZIP 到电脑上可写的短路径，如 `C:\TB371FC`，保留子目录。确认来源和校验结果后再运行 `START.exe`，这是未签名的本地构建程序。

## 3. 中文菜单

| 菜单 | 功能 |
| ---: | --- |
| **1** | 全新安装，会清除数据，输入确认词前直接回车可以取消。 |
| **2** | 进入 Android 后执行 55 项只读自检。 |
| **3** | 只校验电脑里的文件，无需连接平板。 |
| **4** | 在 Bootloader Fastboot 检查设备，不写分区。 |
| **5** | 仅补齐可选的熄屏断网找回开关，需授权 ADB 并单独输入 `PNO`。 |

## 4. 安装顺序

1. 先选 **3** 验证解压后的文件。重启平板时按住音量减进入 **Bootloader Fastboot**。若显示 `fastbootd`，选择 `Reboot to bootloader`。无需 TWRP。重新打开程序选 **4**，核对检查结果。即使当前在 B 槽，也必须确认 A 槽底层固件完好。
2. 备份完成且预检通过后，重新打开程序选 **1**。确认愿意清空时，普通安装输入 `ERASE TB371FC`。如需同时恢复测试机曾使用的熄屏断网找回设置，改输入 `ERASE TB371FC PNO`。任选一个即可。
3. 等待传输、清空和自动重启完成。不要拔线、断电、关窗口或切换模式。首次开机会建立加密存储，可能需要几分钟。进入系统后解锁屏幕，只对信任的电脑确认 USB 调试授权。

> **PNO** 只在系统缺少 `wifi/software_pno_enabled` 时一次性设为 `true`，不会覆盖已有值。它有助于熄屏断网后寻找已保存网络，可能增加耗电。它不能解决所有 Wi-Fi 故障。错过首次授权时，之后选 **5** 即可，无需重刷。

## 5. 开机验收和故障处理

连接 Wi-Fi，打开蓝牙，选 **2**。`通过` 表示该项满足条件，`待查` 可能是未授权或设备未连接，`异常` 要先排查，`可选` 可按需启用。日志在 `Logs`。传输回执无法证明平板已启动或分区已完整回读。

实际测试网页、熄屏后自动重连、USB 文件传输与 OTG、前后摄、扬声器、触控笔、指纹、旋转、144 Hz 和休眠唤醒。至少再做一次冷启动。电脑直连按 USB 2.0 验收，PPS 默认关闭。

已进入桌面但电脑未识别时，检查数据线、ADB 驱动、调试授权和 USB 文件传输模式，选 **2** 复测，不要重复清空。写入中断时尽量保持 Fastboot，保存日志并按原厂救援方案处理，不要重锁。

[报告问题](https://github.com/Qinyibo/TB371FC-Kernel-6.18/issues/new) · 反馈请附背标型号、原系统、原槽位、失败步骤和脱敏后的 `Logs`。请先遮盖序列号、账户和网络信息。

---

### 开发者资料

内核资料包用于研究与构建，含 W16 配置、符号表、设备树和单独的 `overlay.ko`。该模块没有实机加载记录，不会随 RC2 自动安装。

[TB371FC_W16_Kernel_Kit.zip](https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/download/v0.3.0-rc2/TB371FC_W16_Kernel_Kit.zip) · 360,363,497 B · [校验](https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/download/v0.3.0-rc2/TB371FC_W16_Kernel_Kit.zip.sha256)

**SHA-256** `ddc709b8ff593444b6d8d532728dae29db0cb9faf9dfaa5028884436fca47575`
