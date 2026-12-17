# 硬件清单

这里的验证等级针对本项目，参考项目的结果在备注中注明。分辨率、地址、时序、GPIO、电源轨和校准仍需对照目标板的 DTB/DTBO。

| 模块 | 设备或候选 | 等级与依据 |
| --- | --- | --- |
| 平台 | SM8250、RPMh、PMIC、互连、TSENS、QUPv3 | `CODE_PRESENT`，同型号 6.12 DTS 和既有 4.19 配置 |
| 原生显示 | NT36532、双 DSI、DSC | `CODE_PRESENT`，同型号 6.12 基础 DTS 关闭两个 DSI host 和 PHY，并保留 simple-framebuffer。Tianma 显示试验 DTS 与面板补丁单列 |
| 触控 | Novatek SPI、面板识别和恢复时的固件加载 | `CODE_PRESENT`，4.19 驱动及同型号补丁。R226 v2 报告触控工作 |
| 手写笔 | SPI 触控链路存在笔支持候选 | `UNKNOWN`，硬件型号、协议和实际功能待取证 |
| 背光 | 双 KTZ8866 与 LCD Bias | `CODE_PRESENT`，4.19 分立驱动及 6.12 双芯片实现 |
| GPU | Adreno 650、GMU/IOMMU、Android KGSL 或 DRM/MSM | `CODE_PRESENT`，平台和 vendor 源码存在，Android 路线待评估 |
| WLAN / 蓝牙 | QCA6390，PCIe / UART 与供电 | `CODE_PRESENT`，同型号 DTS 有 PMU、电源与使能节点 |
| 音频输出 | 4×TFA9894、ADSP、Q6AFE/Q6Routing、TDM | `CODE_PRESENT`，4.19 codec、6.12 TFA98xx 补丁可审查。DSP、保护和通道映射待核查 |
| 音频输入 | WCD938x、SoundWire、LPASS | `INFERRED`，目标料号和双麦克风数据待确认 |
| 摄像头 | 前后摄、CAMSS / CSI | `UNKNOWN`，候选驱动和探测 DTS 不直接证明传感器身份 |
| 视频 | Qualcomm Venus / IOMMU / 固件 | `INFERRED`，待核对 TB371FC 的硬件和 Android 媒体栈 |
| 电源 | PMIC、MM8013 候选、充电与温控 | `INFERRED`，电源轨、极限和拓扑待设备证据 |
| 存储 | UFS、microSD/SDHCI | `CODE_PRESENT`，同型号 6.12 R226 v2 报告单张卡 SDR104 150 MHz |
| USB-C | DWC3、USB3、PD、DP | `CODE_PRESENT`，R226 v2 报告固定方向 USB3 peripheral；R241 PD 跟踪为构建级 |
| 传感器 / 键盘 | SLPI、POGO、磁吸键盘 | `UNKNOWN`，待核对传感器型号、固件路径和启用链路 |
