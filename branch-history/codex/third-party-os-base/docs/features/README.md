# TB371FC 硬件功能索引

每份功能文档都固定记录控制器、来源、补丁和设备树路径、内核配置、用户空间依赖、历史故障、有效修复、复现步骤、实机方法和跨 ROM 注意事项。下表汇总历史范围，最新镜像各项实测见 [LOS 收尾记录](../validation/2026-12-12-los-v2.md)。

| 功能 | 文档 | 状态 |
| --- | --- | --- |
| UFS、内存和启动 | [ufs-memory-boot.md](ufs-memory-boot.md) | `DEVICE_VERIFIED`，LOS v3 已启动 |
| 显示、GPU、背光、刷新率 | [display-gpu.md](display-gpu.md) | `DEVICE_VERIFIED` |
| 触控、手写笔和 POGO | [input-stylus-pogo.md](input-stylus-pogo.md) | `DEVICE_VERIFIED` |
| PMIC、充电、PPS、电量计、RTC | [power-charging.md](power-charging.md) | `DEVICE_VERIFIED` |
| USB、OTG、DP Alt Mode | [usb-typec.md](usb-typec.md) | `PARTIAL` |
| Venus、DMA-BUF、IOMMU | [venus-media.md](venus-media.md) | `PARTIAL` |
| 相机、对焦和闪光灯 | [camera.md](camera.md) | `PARTIAL` |
| 音频和四扬声器 | [audio.md](audio.md) | 四 QS 外放 `DEVICE_VERIFIED`，录音 `PARTIAL` |
| 指纹、QSEECom 和 Gatekeeper | [biometrics.md](biometrics.md) | `PARTIAL` |
| Wi-Fi 和蓝牙 | [wireless.md](wireless.md) | `DEVICE_VERIFIED` |
| 传感器、霍尔和自动旋转 | [sensors.md](sensors.md) | `DEVICE_VERIFIED` |
| 休眠、电源管理和温控 | [power-management.md](power-management.md) | `PARTIAL` |
| 资源与固件 | [firmware-resources.md](firmware-resources.md) | `BUILD_ONLY`，v3 已回解校验 |
