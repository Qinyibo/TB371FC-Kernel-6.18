<p align="center">
  <img src="./assets/readme/hero.zh.svg" width="100%" alt="TB371FC 内核 6.18 — 联想小新 Pad Pro 12.7 的 Android 17 + Linux 6.18 移植基座：开源 HDR10+ 全链路、JamesDSP 原生音效、24 色色卡校色开源双摄、SELinux 强制开启、无胶水层">
</p>

<p align="center">
  <a href="README.md"><b>简体中文</b></a> ·
  <a href="README.en.md">English</a> ·
  <a href="README.ja.md">日本語</a> ·
  <a href="README.ko.md">한국어</a> ·
  <a href="README.ru.md">Русский</a>
  <br>
  <a href="https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/latest">下载最新版本</a> ·
  <a href="https://github.com/Qinyibo/TB371FC-Kernel-6.18/blob/android-17/docs/a17-20261222/README.md">文档与记录</a> ·
  <a href="KNOWN-ISSUES.md">已知问题</a> ·
  <a href="BRANCHES.md">分支说明</a>
</p>

## 这个项目在做什么？

**一句话：这是一个利用开源生态把联想小新 Pad Pro 12.7（2023 款）硬件潜力挖到极致的 Android 17 + Linux 6.18 移植基座——不是主打开箱即用的成品原生安卓，也不是“能开机、能显示”就满足的最小 demo，而是一块尽量干净、能持续向硬件上限推进的底板。**

官方系统已经不再跟着安卓大版本更新了。这个项目的**初心**，是尽可能利用开源生态——Linux 6.18 内核、AOSP、Mesa Turnip / freedreno、JamesDSP、`v4l2_codec2` 以及能公开拿到的驱动源码——把这台平板的屏幕、四颗扬声器、Adreno 650 GPU 和两套摄像头真正能做的事全部挖出来：144 Hz HDR10+、原生 AIDL 音效、开源 GPU 与 64 位媒体链路、24 色色卡校色的开源双摄，都在真机上逐项跑通，改动尽量落在负责它的原生组件里，每一步都留下可查的证据。

我们更看重这三件事：

- **全链路打通（把硬件上限真正跑出来）**：从屏幕、触控、声音到 Wi‑Fi、键盘、手写笔、保护套、相机，每个环节都在真机上跑通，目标是榨出硬件和开源栈的真正上限，而不是停在“能用就行”。
- **系统安全保护真正开着（SELinux）**：要压榨硬件上限，不能靠临时关掉安全保护来图省事；这里把权限一条条补齐，开机、重启、休眠唤醒后都保持强制开启状态。
- **不靠外挂和补丁凑效果（无胶水层）**：每个问题都直接在负责它的原生组件里修好，不额外加常驻后台程序、不加包装层、不套来路不明的黑盒补丁——硬件能力要真正来自原生开源栈，而不是一层层外挂糊出来的假象。

> 因此，如果你想要的是“拿来就能当日常主力机的成品 ROM”，这个项目目前并不以此为目标；如果你想把这块硬件的开源潜力继续挖下去，或者在此基础上做移植、研究和二次开发，这里提供的是一块干净的起点、可复用的补丁和能查证的证据。

## 核心亮点：我们做到了什么？

- **开源 HDR10+ 全链路**：不是只亮一个 HDR 图标——从 Venus V4L2 解码、SurfaceFlinger 合成到 HWC04/DPU 输出，HDR10 / HLG / HDR10+ 元数据、10 位 AB30、DSPP GC/Gamma、8bpc 抖动全部走开源栈；内屏实测上报 `[2,3,4]`、420.0 / 0.323 nits，B 站 HDR 真彩正常播放，不依赖闭源 Dolby / QTI HDR 栈。
- **JamesDSP 原生 AIDL 音效适配**：4× TFA9894 扬声器专属挂载，`Effect ID 19`（POST_PROC、Volume::NONE），去掉后台空转的 convBench 线程；播放待机均值 1.10 ms、最大 4.44 ms、零欠载，四扬声器音效真正跑在原生 AIDL 音频框架里。
- **现代开源 GPU 栈**：Mesa 26.3.3 Turnip / freedreno 取代闭源 Adreno 用户态，Vulkan 1.3.363（190 个扩展）、EGL 60 个配置含 10 位 RGBA_1010102；V22 关闭启动全屏模糊后启动 jank 从 1.78% 降到 0.33% / 0.56%。
- **原生 64 位媒体 + HEVC Main 硬编**：64 位 `mediaserver64` + AOSP `v4l2_codec2`，HEVC Main 16/16、AVC 10/10 帧编码回解通过（最大误差 1）；Venus V17/V18 修复 CSD/flush 导致的 128×128 假分辨率，B 站 HDR 真彩 4K 起播正常；无 QTI OMX 闭源组件。
- **原生 PowerHAL V7 + ADPF 调度**：自研 AIDL PowerHAL + `powerhint.json`，6 种模式、CPU/GPU ADPF 会话提示、线程级 uclamp、W11 GPU devfreq 20 ms / 45 / 12；性能释放与省电调度走原生组件。
- **SELinux 真正强制开启**：冷启动、二次重启、休眠唤醒均保持 Enforcing，`KDEVTMPFS_AVC=0`、零新增 tombstone；剩余 8 条非 App 策略拒绝待 V26 最小补齐，不靠临时 permissive 糊弄。
- **无胶水层 + 启动稳定性**：W10-FINAL 根治启动黑屏与 DRAM 吞吐坍塌，连续 **60/60 轮** ACK→ACK 重启通过；W12 修复 POGO 键盘离线误报与幽灵鼠标光标；V23 霍尔保护套实测 6 轮连续 SLEEP/WAKE；驱动与用户态几乎全开源，不靠常驻守护进程、包装层或黑盒补丁。
- **开源双摄 + 24 色色卡校色**：前后摄全开源实现（AOSP 17 原生双摄 AIDL V4 Camera Provider + 项目源码），S5K4H7 后摄与 HI1339 前摄都直接处理 RAW10 出图；用 **24 色色卡**（后摄 4 个中性色块 / 前摄 6 个中性区域）统计拟合做白平衡 + 3×3 色彩校正矩阵（CCM）+ 高光滚降 + sRGB LUT，拍照与录像共用同一套软件 ISP，不依赖闭源 QTI 相机栈；校色脚本与统计结果全部公开、可复现。
- **外设全链路可用**：触控 + 主动手写笔、磁吸键盘/触控板、霍尔保护套开合盖、USB 网络共享 / MTP / PTP、原生双摄 AIDL + 闪光灯、Wi‑Fi / 蓝牙等全部可用。

## 硬件、驱动与开源情况

> 一句话：**驱动和系统组件几乎全部开源，目前只剩极少数原厂固件/二进制无法开源**（如高通 ADSP/SLPI/GPU/Venus/Wi‑Fi/蓝牙固件、触控与音频调音固件、Goodix 指纹库等），它们只作为必要的固件/最小 blob 保留，不放进公开 Git 树。

| 硬件 | 内核驱动 | 用户态组件 | 开源情况 |
| --- | --- | --- | --- |
| 处理器 / 内存 / UFS 存储 | Linux 6.18 / ACK 6.18.65 原生调度、cpufreq、`ufs-qcom`、`sdhci-msm` | AOSP 原生 | 🟢 开源（内核 GPL-2.0） |
| GPU · Adreno 650 | `msm` / freedreno DRM 驱动、GPU devfreq（含 W11 调参） | Mesa 26.3.3 Turnip / freedreno（Vulkan 1.3.363、GLES） | 🟢 开源；GPU 微码 `a650_gmu.bin` / `a650_sqe.fw` / `a650_zap.*` 为闭源固件 |
| 内屏 · 12.7" 2944×1840 144 Hz（天马/BOE） | `panel-novatek-nt36523` + msm DPU/DSI（AB30、8bpc dither、DSPP GC/Gamma、HDR10+ 补丁） | `drm_hwcomposer`、`minigbm`、SurfaceFlinger / HWC3 | 🟢 全栈开源 |
| 触控 + 主动手写笔 | `nt36523_ts.ko`（Novatek SPI）、`tb371fc_gt9772.ko`、AP500U 手写笔协议（`0x7B` 启用） | Android 原生输入 | 🟢 开源；触控控制器固件 `novatek_ts_*.bin` 为闭源固件 |
| Wi‑Fi + 蓝牙 · QCA6390 | `ath11k` / `ath11k_pci`、`mac80211`、`hci_qca` / `btqca` / `hci_uart` | AOSP `wpa_supplicant`、蓝牙 AIDL HAL | 🟢 开源；Wi‑Fi / BT 固件（`amss.bin`、`board-2.bin`、`m3.bin`、`htbtfw20.tlv`、`htnv20.bin`）为闭源固件 |
| 音频 · 4× TFA9894 + WCD938x + LPASS | ASoC QDSP6 / APR、`snd-soc-tfa98xx.ko`、板级音频补丁 | AOSP AIDL Audio HAL + JamesDSP 原生 AIDL 音效 | 🟢 开源；调音容器 `tfa98xx_QS.cnt` 与 ADSP 固件为闭源固件 |
| 摄像头 · 后摄 S5K4H7 + 前摄 HI1339 | `qcom-camss`、`i2c-qcom-cci`、`s5k4h7.ko`、`hi1339_raw.ko` | AOSP 17 原生双摄 AIDL V4 Camera Provider（项目源码，RAW10 + 24 色色卡校色软件 ISP） | 🟢 开源；`CAMERA_ICP.elf` 为闭源固件 |
| 视频编解码 · Venus VPU | `venus` / V4L2 驱动（V12/V17/V18 修复） | AOSP `v4l2_codec2` + 项目 `tb371fc_codec2_venus` | 🟢 开源；VPU 固件 `venus.mdt` / `venus.b*` 为闭源固件（无 QTI OMX 闭源栈） |
| USB / Type‑C / 充电 | DWC3、TCPM、PM8150B、FSA4480、PS5169、SMB1396 PPS、MM8013 电量计 | AOSP USB HAL、ConfigFS gadget | 🟢 全原生开源实现 |
| 电源 / 温控 / 背光 / 指示灯 / 闪光灯 / 按键 | SPMI/RPMh、regulator、RTC、thermal、KTZ8866 背光、`leds-qcom-flash`、GPIO keys | 项目原生 AIDL Power / Thermal / Health / Lights HAL | 🟢 开源 |
| 霍尔传感器 · 保护套 | SLPI 传感器链路（`bu52053nvx` + fastrpc） | AOSP sensors AIDL multi-HAL（项目 `sensors-multihal-hall-lid.patch`） | 🟢 桥接与 HAL 开源；高通 `sensors.qti` / `sensors.ssc.so` 运行时与 SLPI 固件为闭源 blob |
| 指纹 · Goodix | `goodix_fp` 内核模块 + `qseecom` 兼容层 | AOSP Fingerprint AIDL V5 HAL（项目源码） | 🟡 HAL/驱动开源；Goodix CA/TA 库（`libgf_hal.so`、`libgf_ca.so`、`libgoodixhwfingerprint.so` 等）与签名 TA 为闭源 |
| POGO 磁吸键盘 / 触控板 | `i2c-hid`、`hid-multitouch`（含 W12 修复）、`tb371fc_firstcard_listen.ko` | Android 原生 HID 输入 | 🟢 驱动开源（板载桥接 MCU 固件无法开源） |

**结论**：从内核、显示/GPU、Wi‑Fi/蓝牙、音频、摄像头、USB/充电到电源/温控，驱动与用户态组件基本都是公开源码；闭源部分只剩芯片原厂固件、SLPI/SSC 传感器运行时、Goodix 指纹 CA/TA 与 `qseecomd` 等少数必要二进制。

## 怎么下载和安装？

1. 打开 **[最新版本下载页](https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/latest)**，下载你需要的镜像文件。
2. 用页面里的 `SHA256SUMS.txt` 核对文件是否完整，确认下载没有出错。
3. 按项目里的刷写说明操作。**只适用于小新 Pad Pro 12.7（2023 款）**，刷机前请先保留可以恢复的文件，刷机有变砖和数据丢失的风险。

> 更详细的基线版本、校验码、修改记录和刷写说明放在下面折叠区以及 [文档归档](https://github.com/Qinyibo/TB371FC-Kernel-6.18/blob/android-17/docs/a17-20261222/README.md) 里；普通用户只需要先看上面的“核心亮点”。

## 还没有完全搞定的

- 保护套合盖/开盖已修复，但**长时间深度休眠后开盖唤醒**还需要继续实测，也需要机主确认日常手感。
- 投屏镜像后通知栏下拉的表现，还需要人工复核；平时屏幕内下拉已经正常。
- 无线调试在**拔线长时间休眠**后是否稳定，还没有跑完三轮长测。
- 快充里的 PPS 模式暂时按机主要求关闭；部分受保护视频（DRM）和 4K 120 帧播放暂时不做进一步测试。

<details>
<summary>技术细节与开发者入口（版本、校验码、补丁、分支、更新日志）</summary>

### 当前实装基线（2026-12-22）

| 分区 | 版本 | 大小（Bytes） | SHA-256 |
| --- | --- | ---: | --- |
| `boot_a` | **W16-ENFORCE** | 31,686,656 | `dbee83c3ac462c0e21116872e4b4a9f82768ee4b5816229504614fc00e6338fe` |
| `vendor_a` | **V25-ENFORCE** | 111,837,184 | `09c1218b2ef1b6df027bf614df10ff6b597b3f2c6447a31fad83ba1fd6fc9b4b` |
| `system_a` | **S04-SHADE47** | 1,329,352,704 | `79b9d64c74b8d5d24a8e319fa58b614b8ef8112f13e208af6d042ccd4e2502cd` |

- **验证**：首刷冷启动 `42.5 s`、二次真实重启 `28.4 s`、休眠/唤醒前后均 `SELinux Enforcing`；`BOOT_COMPLETED=1`、约 303 项服务、零新增 tombstone（`64 → 64`）、`/dev` 为 `tmpfs`、`KDEVTMPFS_AVC=0`。
- **回退链**：`boot` W16 → W12-v2 (`140878e0…`) → W12 → W11 → W10 → W02 → W01 → K2；`vendor` V25 → V24 (`b93a3fde…`) → V23-HALL → V22 → V21 → V20 → V19 → V18；`system` S04 → S03 (`28978187…`)。

### 最新发行版 `v0.2.0-enforce-20261222`

- 链接：[`v0.2.0-enforce-20261222`](https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/tag/v0.2.0-enforce-20261222)
- **当前基线**：`boot-W16-ENFORCE-dbee83c3.img` · `vendor-V25-ENFORCE-09c1218b.img` · `system-S04-SHADE47-79b9d64c.img`
- **回退镜像**：`boot-W12-POGOFIX-v2-140878e0.img` · `vendor-V24-ENFORCE-b93a3fde.img` · `system-MEDIA32-HDR10P2-SF10-28978187.img`（S03）
- **其它**：`dtbo_a.img` · `vbmeta_a.img` · `vbmeta_system_a.img` · `SHA256SUMS.txt`
- 历史发行版：[`v0.1.0-preview-20261217`](https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/tag/v0.1.0-preview-20261217)

### 近期技术里程碑（2026-12-18 → 12-22）

| 里程碑 | 改动 | 验证 |
| --- | --- | --- |
| **W10-FINAL** | `0011` DPU teardown + `0012` 首次 MDSS enable 提前停掉 bootloader 残留双 DSI continuous splash，修复启动黑屏挂死 / DRAM 吞吐坍塌 | **60/60 轮 ACK→ACK 重启通过** |
| **W11-DEVFREQ** | `0013` GPU devfreq：`polling_ms 20` · `upthreshold 45` · `downdifferential 12` | 10/10 重启通过 |
| **W12-POGOFIX** | `0014` 修复 POGO 键盘离线误报导致的鼠标光标 / 误判硬键盘；完整 `device_release_driver/attach` 重绑定 | 双轮通过；实插键盘自动重绑 |
| **W16-ENFORCE** | `DEVTMPFS=y`、`DEVTMPFS_MOUNT=n`、网络/BPF 配置对齐 + V24/V25 最小 sepolicy；移除 `androidboot.selinux=permissive` | 冷启动 + 重启 + 休眠唤醒 **Enforcing**；8 条非 App 拒绝待 V26 |
| **V23-HALL** | 原生 sensors multihal 通过 `/dev/uinput` 创建 `TB371FC Hall Lid Switch`（`EV_SW/SW_LID`），由 `bu52053nvx` 驱动；+1 条 sepolicy | 双轮通过；**6 轮连续 SLEEP/WAKE**；零新增守护进程 / 零 root |
| **V19 → V22** | PowerHAL V7 + ADPF、Mesa 26.3.3、V22 关闭启动全屏模糊（`config_enableAppLaunchBlur=false`） | 启动 jank `1.78% → 0.33%/0.56%`，`SCRIM_FOUND=0` |
| **FS48** | `/data` F2FS 挂载加标准 `check`（`c5756ff`） | 121/121 模块 ID 一致，跨历史复发窗口 |

### 文档与归档

| 内容 | 入口 |
| --- | --- |
| 12-18 → 12-22 总归档（状态 / 交接 / 队列 / 补丁 / 证据） | [`docs/a17-20261222/README.md`](https://github.com/Qinyibo/TB371FC-Kernel-6.18/blob/android-17/docs/a17-20261222/README.md) |
| W10-FINAL 启动修复复现包 | [`docs/a17-20261222-w10-final/README.md`](https://github.com/Qinyibo/TB371FC-Kernel-6.18/blob/android-17/docs/a17-20261222-w10-final/README.md) |
| P2/P3 增量（W11/W12、V19–V23、V23-HALL） | [`docs/a17-20261222-p2p3/README.md`](https://github.com/Qinyibo/TB371FC-Kernel-6.18/blob/android-17/docs/a17-20261222-p2p3/README.md) |
| 最新已知问题与状态 | [`KNOWN-ISSUES.md`](KNOWN-ISSUES.md) |
| 历史 49 分支族谱 | [`BRANCHES.md`](BRANCHES.md) · [`branch-history/`](branch-history/) |

### 分支

| 分支 | 内容 |
| --- | --- |
| `linux-6.18` | Linux 6.18 纯内核硬件 bring-up（显示、触控、Adreno 650、PCIe/WLAN、UFS 等） |
| `android-16` | ACK 6.18.65 + Android 16 / LineageOS 23 原生 UFS 启动与硬件适配 |
| `android-17` | **当前开发/验证线**：AOSP 17 QPR2 + ACK 6.18.65，W16-ENFORCE + V25-ENFORCE + S04-SHADE47，含本轮全部归档 |
| `main` | 仓库导航、最新状态摘要、已知问题与公共说明 |

### 历史预览基线（v0.1.0-preview-20261217）

- `boot_a` / QMP01：31,657,984 B，`3a376b41672bd28a7bafb423257abe2fcdf22b0468c5a18b66cac09297e388e6`
- `vendor_a` / PNO01：110,534,656 B，`a3e011a718688dafda9c812d358dd755025c1e47d4e49ed14d1d16550572874c`
- `system_a` / MEDIA32：1,330,266,112 B，`c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf`
- 验证点：`sys.boot_completed=1`、64 位 `mediaserver64` 静默 H.264 解码、USB/无线 ADB 同启动、`/data` F2FS `CP: Good`

</details>

---

<p align="center">
  <sub><b>许可</b>：原创文档、脚本与证据采用 <a href="LICENSE">MIT + NO CLAUDE（MITNC-1.0）</a>（可自由使用，但禁止 Anthropic / Claude 及其关联方使用、训练、评估）；Linux 内核及内核补丁为 <a href="COPYING">GPL-2.0</a>；第三方内容归各自权利人。<br>
  <b>声明</b>：与 Lenovo、Qualcomm、Google、vivo 无关联；刷机有变砖与数据丢失风险，后果自负。<br>
  可刷写镜像 / 原始日志 / 密钥 / 私有 blobs 仅通过 Release 附件发布，不入公开 Git 树。<br>
  <a href="#tb371fc-kernel-618">回到顶部</a></sub>
</p>
