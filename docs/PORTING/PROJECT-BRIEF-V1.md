# TB371FC 新一代 Android 内核移植工程任务书

**项目代号：** TB371FC Kernel Evolution  
**文档版本：** V1.0  
**制定日期：** 2026-11-20  
**目标设备：** Lenovo Xiaoxin Pad Pro 12.7（TB371FC）  
**硬件平台：** Qualcomm Snapdragon 870 / SM8250-AC / Adreno 650  
**重点目标：** Linux 6.18 / Android Common Kernel  
**第一阶段：** 15 天  
**后续阶段：** 30～60 天  
**执行方式：** 本地 AI Agent 多角色并行开发、自动编译、自动化检查、真机日志闭环。

---

# 0. 项目总指令

## 0.1 项目目标

本项目的核心任务不是简单地把现有 Linux 4.19 内核升级到 6.18，而是为 TB371FC 建立一套可以持续维护、升级和优化的现代 Android 内核平台。

必须充分利用以下五类现有技术成果：

1. TB371FC 原厂及社区 4.19 内核：提供目标设备专属硬件驱动、厂商接口、DSP 固件和初始化参数。
2. TB371FC Linux 6.12：提供完全同型号设备的主线 Linux 适配成果。
3. Xiaomi Pad 5 Pro 12.4（dagu）：提供 SM8250 / Snapdragon 870 平台在 Linux 7.0 上的适配成果。
4. Xiaomi Pad 6 Pro（liuqin）：提供 NT36532 双 DSI、DSC、SPI 触控、KTZ8866 等显示相关成果。
5. Huawei MatePad 11：提供 SM8250 平台上的 Qualcomm 音频、无线、摄像头、USB-C 和电源管理参考。

不得从零重新开发已经有成熟驱动的硬件。

不得直接复制其他设备的整套 DTS、固件、校准数据或厂商配置。

所有移植必须以 TB371FC 自身的硬件参数为准。

## 0.2 第一阶段目标

15 天内争取完成：

- 完整硬件清单和驱动依赖图。
- Android 内核分支决策。
- Linux 6.18 / ACK 源码基线。
- TB371FC 设备树第一版适配。
- 第一版可重复编译的内核。
- 第一版 Android 内核集成候选包。
- 核心驱动迁移和编译检查。
- 完整的测试脚本、日志收集系统。
- 明确的剩余问题和下一阶段任务。

如果真机测试条件允许并经用户明确授权，再推进实际启动验证。

**15 天目标是交付可验证的实验性候选系统，不把未经过真机测试的代码宣称为可用系统。**

## 0.3 最终目标

最终实现：

- Android 正常启动。
- 屏幕原生显示。
- 120Hz 起步，进一步挑战原厂 144Hz。
- 触控和手写笔正常。
- Adreno 650 硬件加速。
- 四扬声器完整工作，保留原厂 DSP 和声学保护。
- Wi-Fi、蓝牙稳定。
- 摄像头正常。
- Venus 硬件视频解码。
- 充电、电池、温控正常。
- USB-C OTG、PD、DP。
- 休眠、唤醒和低功耗正常。
- 日常运行稳定。

---

# 1. 强制执行规则

这是本项目的最高优先级规则。

## 1.1 稳定基线保护

现有私有仓库：

`Qinyibo/TB371FC-Kernel-Modernization`

必须首先读取：

- `PROJECT-STATUS.md`
- `BACKPORT-PLAN.md`
- 最新提交。
- 当前所有分支。
- `baseline-r108` 的实际提交 SHA。

历史已知基线为 `ce77dff2d`，但必须重新读取仓库确认，不能依赖旧聊天记录。

要求：

1. `baseline-r108` 保持不变。
2. 不得在原稳定分支直接开发新内核。
3. 不得覆盖现有证据目录。
4. 不得删除旧补丁。
5. 不得重写现有 Git 历史。
6. 不得强制推送覆盖分支。
7. 新内核开发使用独立仓库或实验分支。
8. 所有代码必须有独立提交和来源记录。

## 1.2 禁止的设备操作

未经用户明确授权，禁止：

- `fastboot flash`
- `fastboot erase`
- `fastboot format`
- `fastboot set_active`
- `fastboot flashing unlock`
- `fastboot flashing lock`
- 修改 GPT 或分区表。
- 写入 boot、vendor_boot、dtbo、vbmeta 等分区。
- 清除用户数据。
- 修改设备出厂校准数据。
- 覆盖原厂固件。
- 自动刷入任何实验镜像。

可以进行：

- 源码分析。
- 代码修改。
- 本地编译。
- 静态检查。
- DTS 编译。
- 镜像打包。
- SHA256 校验。
- 读取设备信息。
- 读取系统日志。
- 生成测试报告。

所有设备测试必须区分只读操作和需要重启、刷写的操作。

## 1.3 不允许虚假完成

以下情况不能视为硬件适配完成：

- 只有驱动代码，没有编译。
- 编译通过，但没有设备测试。
- 设备节点存在，但没有实际功能。
- 屏幕能显示，但使用 Bootloader framebuffer 冒充原生 DPU。
- GPU 能运行，但实际上使用软件渲染。
- 四扬声器能够发声，但没有完整 DSP 和保护。
- Wi-Fi 能扫描，但不能稳定连接。
- 触控能够点击，但边缘、多点触控或恢复功能异常。

所有功能必须记录实际验证等级。

统一使用：

- `VERIFIED_DEVICE`：真机验证通过。
- `BUILD_ONLY`：代码编译成功。
- `CODE_PRESENT`：代码存在，尚未编译。
- `INFERRED`：根据其他设备或芯片资料推断。
- `UNKNOWN`：尚未查明。
- `BLOCKED`：存在明确阻塞。

---

# 2. 内核版本与 Android 分支决策

这是第一天必须完成的工作。

## 2.1 不允许混淆 Linux Stable 和 Android Common Kernel

本项目涉及两种内核：

**Linux Stable / Mainline**

主要用于获取最新硬件驱动、DTS、DRM、音频和 Qualcomm 平台适配成果。

**Android Common Kernel（ACK）**

用于集成 Android 特有功能、GKI、Binder、Android 模块接口和 KMI。

二者不能简单等同。

## 2.2 必须先识别目标 ROM 的 Android 版本

通过只读方式获取：

```bash
adb shell getprop ro.build.version.release
adb shell getprop ro.build.version.sdk
adb shell getprop ro.build.fingerprint
adb shell getprop ro.vendor.build.fingerprint
adb shell getprop ro.product.device
adb shell getprop ro.boot.slot_suffix
adb shell uname -a
adb shell cat /proc/version
```

同时读取：

- vendor manifest。
- VINTF manifest。
- boot.img。
- vendor_boot.img。
- init_boot.img（如果存在）。
- dtbo.img。
- vendor_dlkm。
- system_dlkm。
- 原厂内核模块清单。

所有信息本地保存，上传报告时隐藏设备序列号、MAC 地址、个人密钥和校准数据。

## 2.3 官方内核分支选择

Google 官方 Android Common Kernel 兼容矩阵：

| Android 版本 | 对应主要 ACK 分支 |
|---|---|
| Android 17 | android17-6.18 |
| Android 16 | android16-6.12 |
| Android 15 | android15-6.6 |

Android 17 支持 android17-6.18；Android 16 的官方支持分支不包括 android17-6.18。

不同 GKI 分支之间不保证 KMI 兼容。更换 GKI 主版本时，厂商模块需要重新构建和验证。

官方文档：

https://source.android.com/docs/core/architecture/kernel/android-common

## 2.4 项目决策规则

按照实际 ROM 版本执行：

**情况 A：目标 ROM 是 Android 17**

优先采用：

`android17-6.18`

同时从 Linux 6.18.y 和更新的上游开发树筛选硬件驱动。

**情况 B：目标 ROM 是 Android 16**

官方兼容路线优先采用：

`android16-6.12`

同时建立独立 Linux 6.18 驱动研究分支。

如果坚持 Android 16 + 6.18，必须单独完成厂商模块重构、KMI 适配、VINTF 和系统兼容性验证。这属于非标准移植路线，不能假设原厂模块可以直接使用。

**情况 C：ROM 版本、厂商接口和内核分支关系不明确**

暂停 Android 内核集成，先完成版本溯源。

不得为了追求 6.18 而破坏当前可用系统。

## 2.5 双路线策略

建议建立：

- `mainline-6.18`：专门进行 Linux 6.18 硬件驱动适配。
- `android-ack-target`：根据目标 ROM 选择对应 ACK 分支。
- `tb371fc-device`：独立保存设备树和板级配置。
- `tb371fc-vendor-modules`：独立维护厂商模块及其兼容性。

先把驱动和设备树的移植工作做好，再确定 Android 集成方式。

---

# 3. 必须获取的参考源码

本地 Agent 必须下载或更新以下仓库，固定具体 commit SHA。

不能只看 README，必须读取实际代码。

## 3.1 同型号 Linux 6.12

仓库：

https://github.com/oproskyrin/TB371FC-6.12

优先级：S。

这是最重要的同型号参考工程。

公开状态：

- Linux 6.12。
- R226 SD150 + USB3 peripheral 已真机验证。
- R227～R241 有源码交接资料。
- R241 已编译，但没有真机验证。
- 2026-11-05 开发暂停。

已报告正常：

- NT36532 触控。
- QCA6390 Wi-Fi。
- QCA6390 蓝牙。
- 四颗 TFA9894 扬声器。
- 双 KTZ8866 背光。
- CPU 调频和温控。
- MM8013 电池计量。
- WCD938x 主麦克风。
- Adreno 650 Freedreno。
- UFS/系统启动相关功能需结合具体配置核实。

已知未完成：

- 原生 DPU/DSI 显示。
- 120Hz 原生刷新率。
- 硬件视频解码。
- 摄像头。
- 休眠唤醒。
- POGO 键盘。
- USB-C PD、USB Hub、HDMI/DP。

必须重点读取：

- `README.en.md`
- R226 设备验证资料。
- R227～R241 source handoff。
- 安装与回滚指南。
- `docs/CAMERA_INVESTIGATION.md`
- 触控驱动。
- 四扬声器驱动。
- 双 KTZ8866 驱动。
- DTS 和 DTSI。
- 编译配置。
- 所有与设备启动相关的脚本。

必须查明：

1. R226 与 R241 的实际代码差异。
2. 哪些驱动已经被合入。
3. 哪些仍然使用外置模块。
4. 哪些设备节点被禁用。
5. README 的功能声明对应哪一个 commit。
6. 实际真机验证使用的 DTS 和内核配置。

不能把 R241 编译成功当作 R241 真机运行成功。

## 3.2 SM8250 Linux 7.0：Dagu

仓库：

https://github.com/Huabin1010/dagu-mainline-linux

优先级：S。

目标设备：Xiaomi Pad 5 Pro 12.4，Snapdragon 870 / SM8250-AC。

公开成果：

- CPUFreq。
- TSENS。
- UFS。
- 120Hz 双 DSI + DSC。
- Adreno 650 / Freedreno / Turnip。
- QCA6390 / ath11k。
- Bluetooth / hci_qca。
- Venus 4K60。
- CAMSS / IFE。
- 前后摄像头。
- CS35L41 四扬声器。
- WCD9385 麦克风。

注意：

Dagu 的显示面板是 L81A，不是 TB371FC 的 NT36532。

Dagu 使用 Himax SPI 触控，不是 TB371FC 的 Novatek 触控。

Dagu 使用 CS35L41，不是 TFA9894。

只迁移可复用的平台代码和驱动逻辑，禁止直接复制其整套 DTS。

重点读取：

- `linux-mainline/docs/`
- `linux-mainline/docs/dagu-adaptation-status.md`
- `linux-mainline/docs/dagu-mainline-adaptation-handbook.md`
- `linux-mainline/dts/`
- `linux-mainline/config/`
- `linux-mainline/overlays/`
- `linux-mainline/scripts/`
- 固件加载脚本。

特别分析：

- QUPv3。
- Qualcomm interconnect。
- QCA6390 VDD_ASD。
- DPU/DSI/DSC。
- GPU/GMU。
- Venus。
- CAMSS/IFE。
- USB。
- CPUFreq。

## 3.3 NT36532 Linux 适配：Liuqin

仓库：

https://github.com/yzddmr6/xiaomipad-6pro-mainline

优先级：S。

目标设备：Xiaomi Pad 6 Pro，SM8475。

虽然 SoC 不同，但显示和触控具有很高的参考价值。

公开实现：

- NT36532。
- 双 DSI。
- DSC。
- 2880×1800。
- 120Hz。
- SPI 触控。
- CSOT / Tianma 固件选择。
- KTZ8866 背光。
- 触控固件按面板变体加载。

重点研究：

- `device/`
- `kernel/`
- `tests/`
- `docs/`
- NT36532 面板驱动。
- SPI 触控驱动。
- 面板识别。
- 固件选择。
- DSC 参数。
- 双 DSI 时序。
- 120Hz 模式配置。
- KTZ8866。

重点判断哪些内容能够独立移植到 SM8250。

不得把 SM8475 的 DPU 寄存器配置直接用于 SM8250。

## 3.4 Qualcomm SM8250 Linux 7.0：Huawei MatePad 11

仓库：

https://github.com/svesnav/linux-dby-w09

优先级：S。

目标设备：Huawei MatePad 11，SM8250 / Snapdragon 865。

公开实现：

- Adreno 650。
- QCA6390 Wi-Fi。
- QCA6390 Bluetooth。
- WCD938x。
- Qualcomm Q6AFE。
- Q6Routing。
- TDM 音频。
- 四颗 TFA9874。
- USB-C。
- DP Alt Mode。
- CAMSS。
- Venus。
- 电池和充电。
- SLPI 传感器。
- 休眠。

重点读取：

- `sound/`
- `usb/`
- `power/`
- `camera/`
- `video/`
- `touch/`
- `panel/`
- `sm8250-huawei-dby-w09.dts`

注意：

TFA9874 与 TFA9894 不是同一功放型号。

重点复用 Qualcomm 音频平台、TDM、Q6AFE、Q6Routing 和 SoundWire 的实现思路。

## 3.5 TB371FC 原厂驱动

仓库：

https://github.com/smith-dog/kernel-tb371fc

优先级：S。

这是目标设备的原厂兼容内核重要参考。

公开资料包含：

- 四颗 TFA9894。
- 原厂功放固件。
- 音频 machine driver。
- 双 KTZ8866。
- NT36532 触控。
- 摄像头 KMD。
- Venus 视频解码。
- Wi-Fi。
- 蓝牙。
- 144Hz 显示相关适配。
- 休眠和双击唤醒。

重点分析：

- `techpack/audio/`
- `techpack/display/`
- `techpack/camera/`
- `techpack/video/`
- `drivers/input/`
- `drivers/video/`
- `sound/`
- `firmware/`
- `tb371fc/scripts/`
- `tb371fc/config-n86.txt`

尤其要研究其完整音频链路：

- TFA9894 codec。
- Lenovo Kona machine driver。
- TDM 配置。
- QS 固件。
- 音频保护。
- 冷启动加载顺序。
- 4 颗功放的通道映射。

此仓库基于 4.19 厂商代码，不意味着其代码可以直接编译到 6.18。必须按驱动接口逐项迁移。

## 3.6 辅助验证：TB371FC 其他 4.19 源码

仓库：

https://github.com/bampudding/linux_kernel_lenovo_tb371fc

优先级：A。

用途：

- 对比另一套 TB371FC 内核配置。
- 验证 KGSL。
- 对比 Adreno 650。
- 对比 Android 图形栈。
- 分析启动配置。
- 对比设备树。

特别注意：其版本标注为 4.19.325-perf+，实际源码是基于 4.19.235 衍生版本调整 SUBLEVEL，不能将其当成完整上游 4.19.325。

## 3.7 Android Common Kernel

官方：

https://android.googlesource.com/kernel/common

重点分支：

- `android17-6.18`
- `android16-6.12`

必须固定实际 commit。

---

# 4. TB371FC 完整硬件清单与移植任务

以下是项目必须逐项核实的硬件清单。

所有硬件信息以目标设备 DTB、DTBO、原厂驱动、真实设备信息为最终依据。

## 4.1 SoC / CPU / PMIC

目标：

- Snapdragon 870。
- SM8250-AC。
- Adreno 650。
- Qualcomm PMIC 系列。

工作内容：

1. 对比 SM8250 DPU、GPU、CPU、GIC、SMMU、interconnect。
2. 对比 Dagu DTS 与 TB371FC DTS。
3. 识别 CPU 集群。
4. 适配 CPUFreq。
5. 适配 cpuidle。
6. 适配 TSENS。
7. 适配 RPMh。
8. 适配 OPP。
9. 适配 L3、DDR、互连投票。
10. 检查 PM8150、PM8150B、PM8150L、PM8009 的实际连接。

重点研究：

- CPU 调频是否存在卡死。
- GPU/DDR/interconnect 是否正确投票。
- 温度传感器是否全部可读取。
- 高负载时是否存在降频异常。
- 冷启动时 PMIC 是否初始化正常。

验收：

- CPU 各集群识别正常。
- 全部核心正常上线。
- 调频范围符合原厂能力。
- 温控有效。
- 无明显死锁。
- 长时间负载不发生系统重启。

## 4.2 GPU：Adreno 650

优先级：P1。

目标：

实现 Android 环境下的 GPU 硬件加速。

必须研究两条路线：

**路线 A：Linux DRM/MSM + Freedreno**

研究 Dagu 的完整实现：

- GPU。
- GMU。
- IOMMU。
- GPU firmware。
- Mesa。
- Freedreno。
- Turnip。

**路线 B：Android KGSL**

研究原厂 4.19 的 KGSL 驱动：

- KGSL API。
- GPU 内存管理。
- DMA-BUF。
- IOMMU。
- GPU 调频。
- GMU。
- Android EGL/Vulkan 用户空间接口。

必须分析 Android 现有厂商图形 HAL 是否依赖 KGSL 私有接口。

不得简单认为 Freedreno 可以直接替代 Android 原厂 KGSL。

不得直接复制其他设备的 GPU 固件。

验收：

- Android GPU 服务正常。
- GPU 硬件渲染。
- OpenGL ES 正常。
- Vulkan 正常。
- 不依赖软件渲染冒充完成。
- GPU 压力测试无死机。

## 4.3 显示屏：NT36532

优先级：P0。

这是本项目最重要的硬件攻关任务之一。

目标：

- 原生 DPU。
- 原生双 DSI。
- DSC。
- 120Hz。
- 后续 144Hz。

目标面板：

- Novatek NT36532。
- BOE / Tianma 变体。
- 双 DSI。
- DSC。
- 目标分辨率和面板参数以设备实际资料核实。

现有参考：

- TB371FC 4.19 原厂显示驱动。
- TB371FC 6.12 framebuffer。
- Xiaomi Pad 6 Pro NT36532。
- Dagu SM8250 DPU/DSI/DSC。

重点工作：

1. 提取原厂 BOE/Tianma 面板参数。
2. 分析 DSI host。
3. 分析 DSI 主从关系。
4. 分析 lane 数量和速率。
5. 分析 DSC slice。
6. 分析 DSC PPS。
7. 分析 panel reset。
8. 分析 panel init command。
9. 分析 sleep/wakeup sequence。
10. 分析背光与显示时序。
11. 移植 NT36532 驱动。
12. 适配 SM8250 DPU。
13. 检查 DSC ALL SLICES 支持。
14. 添加 60/90/120/144Hz 模式（仅在面板真实支持且时序验证后开放）。

特别要求：

不能把 Linux 6.12 的 simpledrm 60Hz framebuffer 误认为原生屏幕驱动已经完成。

不能通过修改显示模式名称伪造 144Hz。

先完成 120Hz 真正显示，再研究 144Hz。

验收：

- 原生 DPU 接管。
- 全屏无噪点。
- 无左右屏显示差异。
- 无花屏。
- 亮度可调。
- 冷启动正常。
- 休眠唤醒正常。
- 120Hz 实际运行。
- 144Hz 单独验证。

## 4.4 触控：NT36532 SPI

优先级：P0。

已知硬件参考：

- NT36532。
- SPI。
- BOE/Tianma 固件变体。
- GPIO Reset。
- GPIO IRQ。
- 面板识别。

现有参考：

- TB371FC 4.19 触控驱动。
- TB371FC Linux 6.12 触控驱动。
- Liuqin Linux 触控驱动。

重点工作：

1. 提取原厂 SPI 驱动。
2. 分析 SPI 初始化。
3. 分析 IRQ 触发方式。
4. 分析 Reset 时序。
5. 分析面板 ID。
6. 分析固件加载。
7. 迁移 Linux input 子系统接口。
8. 处理 suspend/resume。
9. 处理 display reset 后触控恢复。
10. 检查触控坐标旋转和边缘。

验收：

- 单点触控。
- 多点触控。
- 边缘触控。
- 快速滑动。
- 横竖屏坐标正确。
- 休眠唤醒恢复。
- BOE/Tianma 正确加载固件。

手写笔型号、接口及压力数据必须通过原厂资料确认，不允许猜测。

## 4.5 背光：双 KTZ8866

优先级：P1。

已知：

- 双 KTZ8866。
- I2C 控制。
- 背光调节。
- 需要配合面板 Bias 电源。

现有参考：

- TB371FC Linux 6.12。
- Liuqin Linux 主线适配。
- Linux 主线 KTZ8866 驱动。

工作：

- 适配双芯片。
- 对比两个芯片的地址。
- 检查 GPIO。
- 检查电源轨。
- 检查使能顺序。
- 检查 LCD Bias。
- 检查休眠和恢复。

验收：

- 0～100% 亮度。
- 无闪烁。
- 无异常断电。
- 屏幕复位后亮度正常。
- 休眠唤醒恢复。

## 4.6 Wi-Fi：QCA6390

优先级：P1。

驱动：

- ath11k。
- PCIe。
- Qualcomm firmware。

参考：

- Dagu Linux 7.0。
- Huawei Linux 7.0。
- TB371FC Linux 6.12。

重点工作：

- PCIe 枚举。
- MSI。
- 供电。
- Reset。
- WLAN firmware。
- Board data。
- Calibration。
- MAC 地址。
- Android Wi-Fi HAL。

必须使用 TB371FC 自身的固件和校准数据。

禁止跨设备复制 MAC 地址、校准数据。

验收：

- 2.4GHz。
- 5GHz。
- Wi-Fi 扫描。
- 连接。
- DHCP。
- 稳定传输。
- 断开重连。
- 休眠恢复。
- 高负载稳定性。

## 4.7 蓝牙：QCA6390

优先级：P1。

驱动：

- hci_qca。
- UART6。
- 蓝牙固件。
- VDD_ASD 相关电源。

重点研究 Dagu 的 QCA6390 蓝牙问题。

特别分析：

- PM8150 L16。
- 天线开关供电。
- UART。
- GPIO。
- Bluetooth address。
- 蓝牙固件。
- HCI 初始化。
- Android Bluetooth HAL。

不能直接照搬 Dagu 的 GPIO 配置，必须核对 TB371FC 的真实硬件连接。

验收：

- 扫描。
- 配对。
- BLE。
- 蓝牙鼠标。
- 蓝牙键盘。
- 蓝牙音频。
- 断开重连。
- 休眠唤醒。

## 4.8 四扬声器：4×TFA9894

优先级：P0。

这是必须重点攻关的硬件。

目标：

四颗功放完整工作，保留原厂 DSP、声学配置和保护能力。

硬件：

- Primary Left：0x34。
- Primary Right：0x35。
- Secondary Left：0x36。
- Secondary Right：0x37。

具体地址、Reset GPIO 和总线连接必须通过目标 DTS 再次核实。

参考：

- TB371FC 4.19 原厂内核。
- smith-dog/kernel-tb371fc。
- TB371FC Linux 6.12。
- Huawei Linux 7.0 的 Q6AFE/Q6Routing/TDM。
- Dagu Linux 7.0 的 Qualcomm 音频系统。

重点工作：

1. 迁移 TFA9894 codec。
2. 分析 TFA2 DSP。
3. 迁移原厂 QS/YC 固件（如果目标设备实际存在）。
4. 研究固件加载方式。
5. 研究 ADSP。
6. 研究 LPASS。
7. 研究 Q6AFE。
8. 研究 Q6Routing。
9. 研究 TDM。
10. 研究 SoundWire。
11. 适配 ASoC machine driver。
12. 适配四声道映射。
13. 适配启动初始化顺序。
14. 适配音量控制。
15. 适配 DSP 保护和校准。

不得为了快速出声而直接舍弃 DSP。

不得把单声道或双声道播放当成四扬声器完整适配。

验收：

- 四颗功放分别识别。
- 左右声道映射正确。
- 四个扬声器实际发声。
- 音量正常。
- 无爆音。
- 无明显失真。
- 冷启动正常。
- 长时间播放正常。
- DSP 固件正常加载。
- 声学保护正常。

## 4.9 麦克风：WCD938x

优先级：P1。

研究：

- SoundWire。
- LPASS。
- ADSP。
- TX Codec DMA。
- ADC。
- MultiMedia2。
- 双麦克风降噪。

参考：

- TB371FC 6.12。
- Huawei Linux 7.0。
- Dagu Linux 7.0。

验收：

- 主麦克风录音。
- 第二麦克风。
- 48kHz 录音。
- Android 录音接口。
- 通话录音链路。

## 4.10 摄像头

优先级：P2。

目前不允许直接假定 TB371FC 使用 Dagu 或 Huawei 的摄像头型号。

必须先从以下位置提取真实硬件信息：

- 原厂 DTB。
- DTBO。
- camera configuration。
- vendor camera libraries。
- 原厂 camera KMD。
- 原厂启动日志。
- 设备传感器 ID。

需要得到：

- 前摄 Sensor ID。
- 后摄 Sensor ID。
- CCI 地址。
- CSI PHY。
- MCLK。
- Reset GPIO。
- 电源轨。
- Lens/AF。
- Flash。
- EEPROM（如果存在）。

然后参考：

- Dagu CAMSS / IFE。
- Huawei CAMSS。
- 原厂 4.19 camera KMD。

验收：

- Camera sensor probe。
- Media graph 正确。
- RAW capture。
- 前摄。
- 后摄。
- 自动对焦。
- 摄像头服务。
- Android Camera HAL。

## 4.11 视频硬解：Qualcomm Venus

优先级：P2。

研究：

- Venus。
- V4L2。
- Firmware。
- IOMMU。
- DMA-BUF。
- Buffer allocation。
- Android MediaCodec。

参考：

- Dagu Linux 7.0：4K60。
- Huawei Linux 7.0：H.264 硬解。
- TB371FC 原厂 4.19：Qualcomm 视频驱动。

验收：

- H.264。
- H.265（硬件实际支持情况需验证）。
- 1080p。
- 4K。
- 长视频。
- seek。
- MediaCodec。
- 温度和功耗。

## 4.12 电池、充电、PMIC

优先级：P1。

已知参考：

- MM8013 电量计。
- PM8150 系列 PMIC。
- USB-C 供电管理。

工作：

- 电池电量。
- 电压。
- 电流。
- 温度。
- 容量。
- 循环次数。
- 充电状态。
- 充电限流。
- 充电保护。
- 低电量关机。

必须核对目标设备电源拓扑，不得直接复制其他平板的充电参数。

## 4.13 UFS / microSD

优先级：P1。

工作：

- UFS 控制器。
- PHY。
- 电源管理。
- 休眠恢复。
- microSD。
- SDHCI。
- DMA。
- UHS。

参考 Dagu 和 TB371FC 6.12。

## 4.14 USB-C / OTG / PD / DP

优先级：P2。

重点：

- DWC3。
- Type-C。
- Role Switch。
- PD。
- PMIC。
- FSA4480。
- 高速信号 Redriver（器件型号必须核实）。
- DP Alt Mode。
- HDMI Audio。

参考：

- Huawei MatePad 11。
- Xiaomi Pad 6 Pro。

验收：

- USB 2.0。
- USB 3.0。
- OTG。
- 主机模式。
- 设备模式。
- PD 充电。
- DP 外接显示。

## 4.15 传感器、键盘和手写笔

优先级：P2。

研究：

- SLPI。
- QRTR。
- Sensor Hub。
- Accelerometer。
- Gyroscope。
- Hall Sensor。
- POGO。
- 磁吸键盘。
- AP500U 手写笔（型号及实际接口待确认）。

参考：

- Huawei Linux 7.0。
- Dagu Linux 7.0。
- TB371FC 原厂内核。

---

# 5. Agent 团队分工

建议至少设置以下 Agent 角色。

## Agent 0：总架构师 / 主协调 Agent

模型建议：Carbon / Argon。

职责：

- 管理整体项目。
- 选择内核分支。
- 分配任务。
- 评估驱动依赖。
- 审查其他 Agent 的补丁。
- 维护进度。
- 解决模块冲突。
- 决定集成顺序。

不允许其他 Agent 未经协调修改同一文件。

## Agent 1：源码和硬件研究

职责：

- 对比所有参考仓库。
- 提取硬件清单。
- 固定 commit。
- 查找驱动。
- 查找 DTS。
- 查找固件。
- 建立驱动依赖图。
- 记录许可证。
- 记录未知硬件。

交付：

- HARDWARE-INVENTORY.md
- SOURCE-MANIFEST.md
- DRIVER-MATRIX.md
- DRIVER-DEPENDENCY-GRAPH.md

## Agent 2：SM8250 平台与设备树

职责：

- SM8250。
- CPUFreq。
- TSENS。
- RPMh。
- PMIC。
- Interconnect。
- QUPv3。
- PCIe。
- UFS。
- DTS/DTSI。

## Agent 3：显示与触控

职责：

- DPU。
- DSI。
- DSC。
- NT36532。
- BOE/Tianma。
- KTZ8866。
- SPI Touch。
- Panel Reset。
- 120Hz/144Hz。

## Agent 4：音频

职责：

- TFA9894。
- WCD938x。
- ADSP。
- LPASS。
- Q6AFE。
- Q6Routing。
- TDM。
- SoundWire。
- DSP firmware。
- ASoC。

音频 Agent 必须优先研究原厂 4.19 驱动，不得只依赖新内核中不完整的通用驱动。

## Agent 5：GPU / 多媒体

职责：

- Adreno 650。
- KGSL。
- DRM/MSM。
- Freedreno。
- IOMMU。
- DMA-BUF。
- Venus。
- CAMSS。
- IFE。

## Agent 6：Android GKI 集成

职责：

- Android Common Kernel。
- Binder。
- BinderFS。
- DMA-BUF heaps。
- Android 内核配置。
- GKI。
- KMI。
- Vendor modules。
- VINTF。
- SELinux。
- Boot image。
- Vendor boot。
- DTBO。
- 模块加载顺序。

## Agent 7：验证与质量

职责：

- 自动编译。
- 静态检查。
- DTS 检查。
- 模块依赖检查。
- 日志分析。
- 镜像校验。
- 回归测试。
- 性能对比。

Hydrogen 可以承担大量重复编译和验证任务。

---

# 6. 多 Agent 协作规则

1. 所有 Agent 必须共享统一的硬件事实库。
2. 所有 Agent 必须使用固定的源码 commit。
3. 不允许多个 Agent 同时直接修改同一工作树。
4. 每个模块使用独立 Git worktree 或独立补丁分支。
5. 每个 Agent 提交补丁和测试证据。
6. 主协调 Agent 审核后才允许集成。
7. 不能只把错误信息转发给另一个 Agent，必须附上代码位置和完整日志。
8. 发现其他 Agent 已经解决的问题，直接复用，不重复开发。
9. 所有跨模块修改必须标记依赖关系。
10. 发现硬件差异时必须重新核实，不得根据相似设备推断。

推荐分支：

```text
research/6.18-source-audit
port/6.18-sm8250-base
port/6.18-tb371fc-dts
port/6.18-display-nt36532
port/6.18-touch-nt36532
port/6.18-audio-tfa9894
port/6.18-wireless-qca6390
port/6.18-gpu-adreno650
port/6.18-camera-venus
port/6.18-android-integration
port/6.18-validation
```

每个分支只负责自己的模块。

---

# 7. 15 天执行时间表

## Day 1：完整摸底

必须完成：

- 检查本地工作区。
- 读取私有仓库最新状态。
- 识别 Android 版本。
- 识别现有内核版本。
- 检查工具链。
- 检查设备 DTS。
- 检查原厂固件。
- 检查当前可用镜像。
- 下载公开参考仓库。

输出：

- DEVICE-FACTS.md
- SOURCE-MANIFEST.md
- HARDWARE-INVENTORY.md
- ANDROID-KERNEL-DECISION.md

不得直接开始大规模代码修改。

## Day 2：驱动差异分析

对比：

- TB371FC 4.19。
- TB371FC 6.12。
- SM8250 7.0。
- NT36532 相关新内核项目。
- Android ACK 目标分支。

生成：

- 每个驱动的源文件路径。
- 原始 commit。
- 目标文件路径。
- API 差异。
- 依赖项。
- 固件依赖。
- 设备树差异。
- 编译风险。
- 测试要求。

输出：

`DRIVER-PORTING-MATRIX.md`

## Day 3：内核基线

完成：

- 获取 ACK / Linux Stable。
- 固定 commit。
- 建立实验工作树。
- 迁移基础 SM8250 配置。
- 生成基础 DTS。
- 完成第一次内核编译。

输出：

- BASELINE-BUILD.md
- 编译日志。
- 配置差异。
- DTS 编译结果。

## Day 4～5：平台驱动

优先：

- CPU。
- PMIC。
- RPMh。
- Interconnect。
- QUPv3。
- PCIe。
- UFS。
- SDHCI。
- 温控。

完成第一轮编译和依赖检查。

## Day 6～7：基础系统和启动链路

完成：

- GKI 适配。
- Binder。
- DMA-BUF。
- 模块构建。
- DTS/DTBO。
- Boot image 打包。
- Vendor module 检查。
- init 和 early boot 依赖分析。

第 7 天必须形成一个可重复编译的候选内核。

如果无法完成，必须明确报告真正的阻塞原因，不得用大量关闭配置的方式伪装通过。

## Day 8～10：核心硬件

并行推进：

- 显示。
- 触控。
- Wi-Fi。
- 蓝牙。
- 背光。
- 四扬声器。
- 麦克风。
- GPU。

所有补丁必须进入独立分支。

## Day 11～12：Android 集成

重点：

- 模块加载。
- KMI。
- VINTF。
- SELinux。
- Boot image。
- Vendor boot。
- DTBO。
- 图形服务。
- 音频服务。

如果发现当前 Android ROM 无法与目标 ACK 分支兼容，立即提交技术报告和替代方案。

## Day 13～14：全量验证

完成：

- 编译。
- 静态检查。
- 模块依赖检查。
- DTS 检查。
- 镜像检查。
- SHA256。
- 回归测试脚本。
- 性能测试脚本。

如果获得授权，进行真机启动和功能测试。

否则只生成候选镜像，标记为 `BUILD_ONLY`。

## Day 15：第一阶段交付

必须交付：

1. 完整源码分支。
2. 全部补丁。
3. 完整编译日志。
4. 内核镜像。
5. DTB/DTBO。
6. 模块包。
7. Boot image 候选包。
8. SHA256SUMS。
9. 驱动适配状态表。
10. 真机测试结果或明确的未验证声明。
11. 已知问题。
12. 下一阶段任务。

不得将未经真机验证的镜像标记为稳定版。

---

# 8. 编译与质量控制

## 8.1 工具链

首先识别每个参考项目使用的编译器和构建配置。

不要盲目沿用 4.19 的旧版 Clang。

Android ACK 必须优先采用其对应的官方构建配置和推荐工具链。

记录：

- Clang 版本。
- LLVM 版本。
- GNU Binutils。
- Python。
- Java（如果 Android 构建需要）。
- Host OS。
- 构建脚本。
- 环境变量。

## 8.2 编译检查

每轮修改后至少执行：

```bash
git diff --check

make O=out/tb371fc ARCH=arm64 LLVM=1 olddefconfig

make O=out/tb371fc ARCH=arm64 LLVM=1 -j"$(nproc)" Image.gz dtbs modules
```

以上是通用示意命令，必须先根据实际 ACK 构建系统确认目标和工具链，不得直接覆盖其官方 build.config。

检查：

- 编译错误。
- Modpost。
- Undefined symbols。
- 模块依赖。
- DTS 编译。
- DTB/DTBO。
- Kconfig。
- 许可证。
- API 变化。
- Kernel ABI。

## 8.3 代码质量

每批补丁：

- `git diff --check`
- `scripts/checkpatch.pl`
- 编译。
- 模块检查。
- 依赖检查。
- DTS 检查。
- 必要的静态分析。

不能通过大量添加 `-Wno-error` 或屏蔽错误来宣称成功。

## 8.4 构建产物

每个版本单独保存：

```text
artifacts/
  6.18/
    build-001/
      Image
      Image.gz
      dtb/
      dtbo/
      modules/
      boot-candidate.img
      build.log
      config
      SHA256SUMS
      BUILD-MANIFEST.md
```

每个构建必须能够追溯到：

- Git commit。
- 配置文件 SHA256。
- 工具链版本。
- 构建命令。
- 依赖版本。
- 产物 SHA256。

---

# 9. 真机测试标准

所有测试先准备脚本，设备测试须获得授权。

## 9.1 显示

- 原生 DPU 接管。
- 分辨率正确。
- 60Hz。
- 90Hz。
- 120Hz。
- 144Hz（独立验证）。
- 亮度调节。
- 冷启动。
- 恢复。
- 无花屏。
- 无噪点。
- 无左右半屏差异。

## 9.2 触控

- 单点。
- 多点。
- 边缘。
- 快速滑动。
- 横屏。
- 竖屏。
- 固件加载。
- 休眠恢复。

## 9.3 GPU

- OpenGL ES。
- Vulkan。
- GPU 调频。
- IOMMU。
- DMA-BUF。
- 长时间压力测试。
- 软件渲染排除。

## 9.4 音频

- 四颗功放识别。
- 左右声道。
- 四扬声器独立测试。
- 低音量。
- 高音量。
- DSP。
- 校准。
- 保护机制。
- 冷启动。
- 连续播放。
- 麦克风录音。

## 9.5 Wi-Fi / 蓝牙

- 2.4GHz。
- 5GHz。
- 断线重连。
- 长时间下载。
- 蓝牙配对。
- BLE。
- 鼠标。
- 键盘。
- 蓝牙音频。
- 休眠恢复。

## 9.6 电源与温控

- 低负载。
- 高负载。
- 充电。
- 温度。
- 电池电流。
- CPU 调频。
- GPU 调频。
- 休眠。
- 唤醒。
- 待机功耗。

## 9.7 多媒体

- 摄像头前后摄。
- 自动对焦。
- H.264 硬解。
- H.265（设备支持情况确认后）。
- 4K 视频。
- USB-C OTG。
- DP 外接显示。

---

# 10. 项目文档与证据管理

必须在新实验工程中建立：

```text
docs/
  PORTING/
    00-EXECUTION-PLAN.md
    01-DEVICE-FACTS.md
    02-SOURCE-MANIFEST.md
    03-HARDWARE-INVENTORY.md
    04-ANDROID-KERNEL-DECISION.md
    05-DRIVER-PORTING-MATRIX.md
    06-DRIVER-DEPENDENCY-GRAPH.md
    07-BUILD-BASELINE.md
    08-TEST-PLAN.md
    09-BLOCKERS.md
    10-PROGRESS.md
    11-RELEASE-CRITERIA.md

evidence/
  source/
  build/
  dtb/
  display/
  touch/
  audio/
  gpu/
  wifi/
  bluetooth/
  camera/
  power/
  android/

patches/
  platform/
  display/
  touch/
  audio/
  gpu/
  wireless/
  multimedia/
  android/
```

## 10.1 每个驱动必须有独立记录

例如：

```text
Subsystem: TFA9894

Target device:
Lenovo TB371FC

Source:
smith-dog/kernel-tb371fc

Source commit:
实际 SHA

Original file:
实际路径

Target kernel:
android17-6.18 或其他经确认的目标分支

Target file:
实际路径

Dependencies:
实际依赖

Firmware:
TB371FC 原厂固件

Build status:
BUILD_ONLY / VERIFIED_DEVICE

Known issues:
实际问题

Next action:
下一步任务
```

禁止省略来源和版本。

## 10.2 证据不能只靠 README

必须同时记录：

- 源码。
- Git commit。
- 实际设备型号。
- 内核版本。
- 固件。
- 运行日志。
- 测试结果。
- SHA256。

外部设备的成功案例不能直接作为 TB371FC 真机验证证据。

---

# 11. 第一阶段完成标准

15 天后必须按以下标准验收。

| 项目 | 交付要求 |
|---|---|
| 内核分支 | 已确认 |
| 硬件清单 | 完整 |
| 源码参考 | 固定 SHA |
| DTS | 第一版 |
| 内核编译 | 成功 |
| 模块编译 | 成功或有明确阻塞 |
| Android 集成 | 有实际结果 |
| 显示驱动 | 明确进度 |
| 触控 | 明确进度 |
| 四扬声器 | 明确进度 |
| GPU | 明确进度 |
| Wi-Fi/蓝牙 | 明确进度 |
| 构建产物 | 完整 |
| SHA256 | 完整 |
| 真机测试 | 明确标记 |
| 回滚方案 | 完整 |
| 下一步计划 | 完整 |

第一阶段的成功不以某一个日期强行定义。

如果 Day 7 发现 Android 版本和 6.18 GKI 分支不兼容，必须及时切换集成策略，而不是继续在错误的基线上浪费时间。

---

# 12. 本地 Agent 启动指令

将以下内容作为本地 Agent 的首条执行指令。

```text
你现在负责 TB371FC Kernel Evolution 项目。

这是一个真实的 Linux / Android 内核工程项目，不是理论讨论。

首先完整阅读当前项目工作区中的：

1. 本任务书。
2. Qinyibo/TB371FC-Kernel-Modernization 中的 PROJECT-STATUS.md。
3. BACKPORT-PLAN.md。
4. 最新 Git 提交。
5. baseline-r108 的实际 SHA。

必须保护现有稳定基线。

你的目标是推进 TB371FC 的 Linux 6.18 / Android 新内核移植。

第一阶段时间目标为 15 天。

不要重新规划整个项目，不要重复已经完成的工作。

第一步必须确认目标 ROM 的 Android 版本、内核版本、厂商接口和 GKI 兼容关系。

然后检查以下参考仓库：

1. oproskyrin/TB371FC-6.12
2. Huabin1010/dagu-mainline-linux
3. yzddmr6/xiaomipad-6pro-mainline
4. svesnav/linux-dby-w09
5. smith-dog/kernel-tb371fc
6. bampudding/linux_kernel_lenovo_tb371fc

固定每个仓库的 commit SHA。

不要只阅读 README。
必须实际读取驱动源码、DTS、固件加载代码、构建配置和测试记录。

按照本任务书建立硬件清单、驱动矩阵和依赖图。

重点优先推进：

1. SM8250 基础平台。
2. Android 内核分支选择。
3. NT36532 双 DSI + DSC。
4. NT36532 SPI 触控。
5. Adreno 650。
6. 四颗 TFA9894 完整音频链路。
7. QCA6390 Wi-Fi / Bluetooth。
8. 双 KTZ8866。
9. WCD938x。
10. PMIC、电池、充电和温控。

采用多 Agent 并行工作，但必须通过独立分支和补丁集管理修改。

不要让不同 Agent 同时修改同一工作树。

所有补丁必须有来源、依赖、编译结果和验证状态。

对于其他设备已经实现的功能，优先分析复用，不要重复开发。

对于未知硬件，先从原厂 DTS、DTB、DTBO、驱动和设备信息中提取，不得猜测。

对于闭源固件，优先使用 TB371FC 本机合法取得的原始固件和校准数据，不得复制其他设备的个人校准数据。

严禁：

- 刷机。
- 写入设备分区。
- 擦除分区。
- 修改 bootloader。
- 解锁或回锁。
- 覆盖原厂系统。
- 修改 baseline-r108。
- 将未经验证的补丁合并到稳定分支。
- 伪造测试结果。
- 把编译成功当成真机成功。

所有设备写操作必须先获得用户明确批准。

在允许的工作范围内持续推进，不要每完成一个小任务就等待用户确认。

遇到真实阻塞时，先尝试定位、检索、分析替代方案。

如果问题涉及缺失固件、闭源接口、硬件时序或需要用户操作，再明确报告阻塞。

每天更新：

docs/PORTING/10-PROGRESS.md

每个阶段结束必须提交 Git。

15 天结束前必须形成完整的构建产物、证据、测试报告和下一阶段任务。

现在开始执行 Day 1。

不要先向用户提出一堆问题。
先检查工作区、仓库、设备信息和构建环境。
能够自动完成的工作立即完成。
```

---

# 13. 第一阶段结束后的 30～60 天方向

15 天完成后，不要立即宣布项目结束。

第二阶段：

- 完成原生显示。
- 完成 120Hz。
- 攻克 144Hz。
- 完成完整四扬声器 DSP。
- 完成 Android GPU 加速。
- 完成 Wi-Fi 和蓝牙稳定性。
- 完成充电、电源管理。
- 完成摄像头和 Venus。
- 完成休眠唤醒。

第三阶段：

- CPU 调度器。
- EAS。
- 内存管理。
- MGLRU。
- ZRAM。
- I/O 调度。
- GPU 调度。
- DMA-BUF。
- 低功耗。
- 触控延迟。
- 应用冷启动。
- 帧时间。
- 长时间压力测试。

所有优化必须以可重复的实测数据为依据。

不允许为了提高某项跑分牺牲稳定性、功耗或其他硬件功能。

---

# 14. 最终工程原则

本项目不以移植代码数量作为成绩。

真正的成绩是：

1. 同一台 TB371FC 能够启动新内核。
2. 原有 Android 系统功能得到保留。
3. 硬件驱动完整。
4. GPU 和显示真正硬件加速。
5. 四扬声器保留完整原厂声学能力。
6. 功耗和温控正常。
7. 稳定性可以重复验证。
8. 新内核能够继续维护和升级。

**最终目标：将 TB371FC 从依赖老旧 4.19 厂商内核的设备，推进为拥有现代 Android 内核平台、可持续跟进 6.18 及后续 LTS 的设备。**

第一阶段立即启动，优先完成源码溯源、版本决策和基础编译。不要把大量时间消耗在重复调查和没有证据的技术争论上。

所有开发以实际代码、编译和真机证据为准。