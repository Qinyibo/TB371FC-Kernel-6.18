# TB371FC 服务映射初稿

该映射基于 2026-12-12 LOS v3 成品中的 init 对照文件和已验证硬件记录。它定义 ColorOS 17 适配时的替换方向，当前不代表 ColorOS 实机验证。

| 功能 | TB371FC 已验证入口 | ColorOS 目标入口 | 处理方向 |
| --- | --- | --- | --- |
| 显示 | `vendor.lenovo.hardware.display@1.0-service.rc`、ACK DRM/DPU、Mesa FD650 | `vendor.qti.hardware.display.*` | 保留 TB371FC 显示栈，适配 framework 属性和服务声明 |
| 触控/手写笔 | `vendor.lenovo.hardware.touchscreen@1.0-service.rc`、NT36523 驱动 | 目标包未提供 TB371FC 输入实现 | 保留 TB371FC 输入服务和设备树 |
| 音频 | `init.tb371fc.audio.rc`、QS TFA98xx 模块、实机 286ddb0b HAL | `audiohalservice_qti.rc`、QTI audio ADSP | 保留 TB371FC 音频组合，按 framework 音频接口适配 |
| 媒体 | `init.tb371fc.video.rc`、Venus、Codec2 1b5ce456 | `vendor.qti.media.c2*.rc`、C2PA | 保留 TB371FC Venus/Codec2，适配服务启动和库搜索路径 |
| 相机 | TB371FC S5K4H7、HI1339、GT9772 与 camera HAL | `vendor.qti.camera.provider-service_64.rc` | 保留 TB371FC camera provider 和传感器链路 |
| 电源/充电 | `init.tb371fc.power.rc`、SMB1396、PM8150B | `android.hardware.power-service.rc`、`poweropt-service.rc` | 保留 TB371FC 电源实现，单独适配 Oplus 性能调用 |
| 传感器 | TB371FC 传感器 HAL 与内核输入 | `android.hardware.sensors-service-multihal.rc`、`vendor.qsap.sensors.rc` | 保留 TB371FC HAL，核对 Oplus sensor feature 依赖 |
| 指纹/安全 | Goodix、QSEECom、Gatekeeper、TEE | `android.hardware.gatekeeper-service-*`、KeyMint、QSEECom | 保留 TB371FC 安全输入，禁止直接使用 SM8750 TA 或模块 |
| USB/Type-C | TB371FC DWC3、PS5169、USB rc | `android.hardware.usb-service.qti.rc` | 保留 TB371FC DWC3/PS5169，重写设备属性和端口配置 |
| Wi-Fi/蓝牙 | TB371FC WLAN、蓝牙固件和 Linux BT 服务 | `android.hardware.wifi-service.rc`、Bluetooth AIDL | 保留 TB371FC 固件和 HAL，逐项核对 Oplus framework 调用 |
| 温控 | TB371FC 电源/温控内核实现 | `android.hardware.thermal-service.qti.rc`、`init_thermal-engine-v2.rc` | 先使用 TB371FC 温控输入，Oplus 策略单独验证 |

目标包中的 rc 文件用于识别接口、服务名和启动依赖。它们不作为 TB371FC 的可刷写 vendor 输入。
