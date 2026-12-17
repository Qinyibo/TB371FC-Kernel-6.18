# 首轮驱动移植矩阵

源提交见[锁定清单](02-SOURCE-MANIFEST.md)。目标路径为候选，未提交移植补丁。

| 优先级 | 子系统 | 已读文件或定位证据 | 离线比对 |
| --- | --- | --- | --- |
| P0 | SM8250 + 板级 DTS | 同型号 6.12 的 `mainline-port/arch/arm64/boot/dts/qcom/sm8250-lenovo-tb371fc.dts` 与 `-stage0.dts` | 对照 6.18 pinctrl、regulator、interconnect、PHY 和 binding。[UFS 供电和复位](../../evidence/dtb/2026-11-20-storage-rails.md)已核实并编译验证 |
| P0 | SDCC2 microSD | 两份合并 DTB、同型号 4.19 SDHCI 与 6.12 R226 | 已复编驱动对象及 DTB，验证卡检测、供电 GPIO、睡眠 pinctrl 和错误回退。冷启动切换与读取待测。[SDCC2 证据](../../evidence/dtb/2026-11-20-sdcc2-wiring.md) |
| P0 | NT36532 + DSC | 同型号基础 DTS 禁用 DSI0/1 与 PHY，显示试验 DTS 单独启用 Tianma 路径。面板候选文件为`mainline-port/backports/linux-6.12/panel-novatek-nt36523.c`；Dagu `linux-mainline/dts/sm8250-xiaomi-dagu*.dts` | [存档 DTBO](../../evidence/dtb/2026-11-20-r5-panel-topology.md)确认两种面板的 120 Hz、4 lane 和 DSC 736×20 参数。继续核对双 host、PPS 与供电 |
| P0 | SPI 触控 | 4.19 `drivers/input/touchscreen/nt36532/nt36xxx.c` 的 DRM 面板通知与固件更新；6.12 `mainline-port/patches/0002-input-touchscreen-add-nt36523-spi-pen.patch` | 对比 reset、IRQ、面板变体和恢复顺序，验证模块及 input API 差异 |
| P0 | TFA9894 | 4.19 `techpack/audio/asoc/codecs/tfa9894/Kbuild` 在通用 TFA98xx 之上加入 rotation 单元。6.12 同型号 DTS 记录 primary TDM 和四个地址 `0x34` 至 `0x37`。MatePad 11 DTS 的 TFA9874 由用户态配置，内核使用 codec stub | 核实 Qualcomm DSP / TDM 链路、四路映射、QS/YC 固件和声学保护。MatePad 的功放型号单列 |
| P1 | 双 KTZ8866 | 4.19 `drivers/video/backlight/ktz8866a.c` 和 `ktz8866b.c`；6.12 `mainline-port/backports/linux-6.12/tb371fc-ktz8866.c` | 显示试验 DTS 在 `i2c5` 与 `i2c11` 分别注册 `0x11`，`i2c5` 为 primary。继续用目标板数据核对总线、使能、bias 和恢复 |
| P1 | QCA6390 | 同型号 DTS `qca6390-pmu` 与 Dagu SM8250 DTS | 对比 PCIe/MSI、电源、GPIO 和 BT UART。固件、校准以目标设备为准 |

同型号参考的 R226 v2 报告安装启动、KDE、触控、150 MHz SD 和固定方向 USB3 peripheral。R241 的完整 TCPM/PMIC 源码用于 PD 日志诊断，项目记录仅有离线编译和打包。R226 的完整干净树构建仍待参考项目复现。见 [R226 说明](https://github.com/oproskyrin/TB371FC-6.12/blob/d157b92721fbeeab823f56a677b3593babf3afe6/experimental/r226/README.md) 和 [R241 交接](https://github.com/oproskyrin/TB371FC-6.12/blob/d157b92721fbeeab823f56a677b3593babf3afe6/experimental/community-handoff/README.md)。
