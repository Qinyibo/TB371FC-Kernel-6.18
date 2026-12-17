# 245 · ACK 机内 UFS 对照验证天马 60/120 Hz

2026-12-04 20:54，<DEVICE-SERIAL>，A 槽。复用协作分支 [6f84e38](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/commit/6f84e38) 的天马面板补丁，并将 120 Hz 的 VFP、VSYNC、VBP 固定为 26、2、182 行。60 Hz 沿用 VBP 182，两套模式共用 858540 kHz 像素时钟。

## 离线校验与镜像

以 236 的可启动载荷为基线，用同一 ACK 6.18.65 源码和模块符号表编译。旧、新模块的 vermagic、模块名和全部导入符号 CRC 一致。解包比较后，确认内核 gzip、DTB、命令行、其余 initramfs 文件、文件权限和设备节点一致。

| 产物 | 字节 | SHA-256 |
| --- | ---: | --- |
| test-245.img | 26,845,184 | 010e365a38098005f13ce42760fa0270cdd6b90b1fe4b86acb268256aa3d9929 |
| panel-novatek-nt36523.ko | 845,728 | 117b31ad14cba202b8e6e3725cebb48c6e7aa60ca68947cb31caf50b49b6c214 |

## 真机通过

本轮只写入 recovery_a。CDC 在内核 3.986 秒记录面板模块加载，在 8.993 秒记录 DSI-1 模式 2944×1840。Android 继续从只读机内 UFS 启动，51.06 秒经认证 ADB 读到 sys.boot_completed=1。DRM 连接器为 connected、enabled，Android 内置屏枚举出 120.00001 和 60.0 Hz，默认模式 ID 为 1，对应 120 Hz。取样时的 renderFrameRate 为 60.000004 Hz，设备没有导出 DRM debugfs state。主动切换频率和两半屏实物画面仍待本机复验。

同机按 ADB 指令返回 Fastboot，原 TWRP 已恢复。recovery_a 整分区 SHA-256 为 2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7，boot_a 整分区 SHA-256 为 123f86d1650656ad2581687d59d5bc587b3948d6852ed8e667415dc501833626。最后为 TWRP，电量 63%。

原始构建、镜像、CDC、ETW、显示采样、认证 ADB 和恢复日志留在 D:/capture/test-245-ack-dual-panel-modes/。display-state.txt SHA-256 为 74431d2d1a628d2f659fa99ea376459bab7414b6ff63baa8743a10a7b269b0b9。device/cdc.bin SHA-256 为 27f176c248b586f63f110813b1b64f294dfe9d3417acc1ff473781a4f15db8a0。usb-245.etl SHA-256 为 f4d1311d102b24814d82d2abe595ae7d3a44886df5b3e6c0734e02b5b6a5c188。
