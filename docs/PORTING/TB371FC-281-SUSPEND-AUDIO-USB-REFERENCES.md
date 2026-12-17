# TB371FC 281 后续参考：息屏／唤醒、四扬声器和 USB-C redriver

日期：2026-12-05。本文只归档源码和已留存的取证，不更改现有 boot、DTBO、真机或 281 预发布附件。以下区分参考树验证和本项目验证。

补充：[原厂 ZUI 实机配置与 smith-dog v2.2 审计](TB371FC-ZUI16-SMITH-CONFIG-AUDIT.md)。test-246 是带 #53 定制内核的同机对照，不是未修改的 ZUI；原厂配置现已独立核对。

## 1. 息屏死机：先查 DRM/DSI 时序，不先认定是 DRM 或整机休眠

本项目 281 跑的是 ACK 6.18.65 的 MSM DRM/DPU，Tianma NT36532 双 DSI，不是下游 4.19 的 `techpack/display`。第 7 轮第二次关屏／触控 suspend 开始于内核 46.917452 s；DRM 快照完成于 47.129769 s，串口最后一条约 47.568384 s；主机估计双断发生在内核 48.122 s（约晚 1.205 s），ADB 回 bootloader 命令未送达。没有明确系统 suspend 标记，也未捕获 panic/复位原因。四次正常回退对照的 CDC 下线则在 ADB 成功请求回 bootloader **之后** 3–5 ms。不要把面板 power-off、DWC3/PHY runtime PM、系统 suspend 或硬锁死混为一谈。[本项目第 6／7 轮记录](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/blob/0e3820c6f8425741beb09783105c141e5e3694f2/evidence/android/ufs-native-276-physical-fbe.md)。

经 GitHub 的 `techpack/display` 路径历史及提交变更核对，下游参考为 [smith-dog/kernel-tb371fc 固定快照](https://github.com/smith-dog/kernel-tb371fc/tree/c3df39c507c11eebb124224bd34e3ab701b6d1f3/techpack/display)。优先阅读：

| 4.19 提交 | 移植时对照内容 |
|---|---|
| [`8c0df44` D144](https://github.com/smith-dog/kernel-tb371fc/commit/8c0df44b94e3caa6d82b36b305a66ec9f1eb0854) | 面板 disable/unprepare 生命周期；先对照灭屏、发关屏命令、断电的责任边界。 |
| [`9e58ba8` D142](https://github.com/smith-dog/kernel-tb371fc/commit/9e58ba86b11c1ea172a7302044fa1f3a1786f21e) | 供电、手势唤醒保留 bias 及失败回退；不要把旧树每次保电的行为直接搬进主线。 |
| [`3aa0e6f` D161](https://github.com/smith-dog/kernel-tb371fc/commit/3aa0e6f8bb2e2b7863f17955d8b5104ae5479791) | 删除重复 blank notifier；在新树核对触控通知是否遗漏、重复或顺序错。 |
| [`2c4f42f` D67b](https://github.com/smith-dog/kernel-tb371fc/commit/2c4f42f91eeae66d2af49bca4600cbc645cb842f) | 同型机触控与面板共享复位／电源的下游证据，作者在 4.19 报告 DT2W 复测通过。不是 ACK 系统休眠通过。 |
| [`76d6649` D129](https://github.com/smith-dog/kernel-tb371fc/commit/76d6649606eadf0de9350f9a37e103abfd12c7e2) | DSI 命令调度对照；只在日志指向传输或命令时序后细查。 |

**主线走法：不要硬移整个 techpack。** 将板级时序移植到实际的 panel callbacks、[MSM bonded DSI manager](https://github.com/torvalds/linux/blob/v6.18/drivers/gpu/drm/msm/dsi/dsi_manager.c)、[DSI host](https://github.com/torvalds/linux/blob/v6.18/drivers/gpu/drm/msm/dsi/dsi_host.c) 与 [DPU encoder](https://github.com/torvalds/linux/blob/v6.18/drivers/gpu/drm/msm/disp/dpu1/dpu_encoder.c)。验证顺序：先恢复并读回原件，建立独立于 ADB/CDC 的记录；做屏幕常亮基线，再做只息屏但持唤醒锁的对照，最后才放开真正的系统 suspend。记录双 DSI host/DPU 的最后回调、TE/IRQ、panel reset/bias、触控通知、runtime PM、系统 suspend 进入/返回及复位原因。关屏未 suspend 仍复现，优先审查显示/触控关停及 USB runtime PM；只有 suspend 时才复现，再追系统 PM 和唤醒源。

## 2. 四扬声器：走 TFA9894，不按 WSA881x 节点个数选驱动

- test-246 同机 运行 FDT 中 `/soc/i2c@884000` 下的四个 TFA 节点使用 `tfa,tfa98xx`，地址 `0x34/35/36/37`，重置 GPIO 按地址为 `115/117/118/116`。同一个原厂 FDT 也有四个 `qcom,wsa881x` SoundWire 节点；四个 WSA 节点在**这一份运行 FDT**没有显式 `status`，不能把“在另一份 DTS/覆盖里关闭”泛化到这份，更不能把出现节点或驱动当成实际扬声器路线。真正的证据看已绑定的 codec、声卡的 DAI/DAPM、TDM 映射及播放回读。
- [原厂 DTBO index 2 的反编译参考](../../host-work/board-reference/dtbo-dts/port-dtbo.2.dts)与 [同型机 6.12 DTS 的 TFA 四节点](https://github.com/oproskyrin/TB371FC-6.12/blob/d157b92721fbeeab823f56a677b3593babf3afe6/mainline-port/arch/arm64/boot/dts/qcom/sm8250-lenovo-tb371fc.dts#L551-L592)可交叉对照。后者四个 **TFA** 节点明确禁用，理由是要先确认配套 QS/YC 声学容器；这不是四个 WSA 节点的状态。
- [smith-dog `6a3a19d`](https://github.com/smith-dog/kernel-tb371fc/commit/6a3a19d468e3f471bf7eaaf4c8f6410917c5414c)记录 4.19 四颗 TFA 出声、DAI 名称、DAPM 和容器分配；[`ed06152`](https://github.com/smith-dog/kernel-tb371fc/commit/ed061527550eb204a7138a809430a8d15ca1e9d9)修正转屏映射；[`175b982`](https://github.com/smith-dog/kernel-tb371fc/commit/175b9825d670d205a19f499faedbc59520469585)记录料号选择和固件时序。不要把 4.19 的改法整搬、把容器硬编码，或把物料选型当成已验证。
- 281 原始运行 FDT 的 ADSP PAS 节点禁用，未见四颗 TFA 节点；Android 的 Speaker 端口只是路由声明。第 6／7 轮 PAS 注册后固件查找仍返回 `-ENOENT`，没有 running 和出声证据。先完成 ADSP 固件与 ASoC/PCM 的受控验证，再核对机型 QS/YC、四路路由、音量与功放保护；不写 MTP，不绕保护。参看[本项目驱动矩阵](05-DRIVER-PORTING-MATRIX.md)。

## 3. USB-C：分开记录 stock、社区 DTS 与我们 281

| 对照 | 实际核到的内容 |
|---|---|
| test-246 同机，解包 Image 的 IKCONFIG | `# CONFIG_USB_REDRIVER_NB7VPQ904M is not set`；`CONFIG_USB_REDRIVER_PS5169=y`。 |
| test-246 同机 运行 FDT | `/soc/i2c@884000/redriver@1c` 的 compatible 是通用下游 `onnn,redriver`，不是主线 NB7 专用字符串；另有 `/soc/i2c@a84000/hq_redriver@28`，compatible `hq_redriver,ps5169`。仅凭这份树和配置不能断定 0x1c 实物料号或每个节点实际绑定。 |
| [社区 6.12 DTS](https://github.com/oproskyrin/TB371FC-6.12/blob/d157b92721fbeeab823f56a677b3593babf3afe6/mainline-port/arch/arm64/boot/dts/qcom/sm8250-lenovo-tb371fc.dts#L518-L549) | 在 `i2c15` 明确声明 `typec-mux@1c` / `onnn,nb7vpq904m`，加入 Type-C endpoint、orientation/retimer 配置。能定位到社区引用树，不等于原厂已声明或该料号已实测。 |
| 我们 test-281 的 IKCONFIG + 运行 FDT | `CONFIG_TYPEC_MUX_NB7VPQ904M=m`（[主线符号，不同于 4.19](https://github.com/torvalds/linux/blob/v6.18/drivers/usb/typec/mux/Kconfig)），但这份 **运行 FDT** 没有 `onnn,nb7vpq904m`，也没有上述两种原厂 redriver 节点。唯一声明 `maximum-speed` 的 USB gadget DWC3 为 `/soc@0/usb@a6f8800/usb@a600000`，值 `high-speed`（USB 2.0）。不能把编为模块当作已绑定，更不能把 281 的 USB2 ADB/CDC 丢失归咎于一个未见运行节点的 SuperSpeed redriver。 |
| 项目已有 [PS5169 驱动准备补丁](../../patches/peripherals/0005-usb-typec-stage-ps5169-redriver-driver.patch) | 该补丁引入 PS5169 构建项，不新增 NB7 设备树节点；仍须用对应板型证实电源、复位、I2C 与端口拓扑。 |

下一步：如要审查另一个候选中“新增 NB7”的提交，要求提供**候选 SHA、最终合并 FDT 和端点路径**，不要只看草稿 DTS 或配置截图；在原厂只读取证中比对 I2C 绑定／料号、Type-C 翻面、USB2/USB3 连接和 DP Alt Mode。未证实前不把 NB7 当默认，不自动启用，也不把移除它写成已修复。281 先复现 USB2 与息屏的关联，再单独做 USB3/DP 课题，两者不混测。

取证指纹：test-246 同机运行 FDT SHA-256 `d3c4cb61193ffa8b0ed4cd7e592a6071b9ffbfddf027cbaf0f73dc0d796909fa`；test-281 运行 FDT SHA-256 `15c272ba6cb261dbf2897948cd787e7ac60c3284c658eecce4ffbc59bae79cee`。节点来自这两份二进制 FDT 遍历；配置直接从两份 boot 的实际 kernel payload 中解出 IKCONFIG，不用其他版本的 defconfig 推断。FDT 整份及原始设备日志未追加到仓库。
