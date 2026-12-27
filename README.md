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
  <a href="docs/install/zh.md"><b>RC2 刷机教程</b></a> ·
  <a href="https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/tag/v0.3.0-rc2">RC2 测试版</a> ·
  <a href="https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/tag/v0.2.0-enforce-20261222">历史镜像 v0.2.0</a> ·
  <a href="https://github.com/Qinyibo/TB371FC-Kernel-6.18/blob/android-17/docs/a17-20261222/README.md">文档与记录</a> ·
  <a href="KNOWN-ISSUES.md">已知问题</a> ·
  <a href="BRANCHES.md">分支说明</a>
</p>

> **[RC2 测试版](https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/tag/v0.3.0-rc2)** · 全新安装会清空内部存储，替换原系统。RC2 尚未完成其他平板的实机首刷验收。 [请先看安装指南，确认风险和备份。](docs/install/zh.md)

## 这个项目在做什么？

**一句话：用开源生态把联想小新 Pad Pro 12.7（2023 款）的硬件潜力挖到极致，做成一块干净、能持续逼近硬件上限的 Android 17 + Linux 6.18 移植基座。**

官方系统已停止大版本更新。我们的**初心**是尽量用 Linux 6.18、AOSP、Mesa Turnip、JamesDSP、`v4l2_codec2` 这些开源组件，把这台平板的屏幕、扬声器、GPU 和摄像头真正能做的事都挖出来，同时让移植 ROM 尽可能更轻松、更可控。

三条底线：

- **全链路打通**：每个硬件都在真机上跑通。
- **SELinux 强制开启**：开机、重启、休眠唤醒后都保持 Enforcing，不靠关安全保护图省事。
- **无胶水层**：问题都在原生组件里修，不加常驻守护进程、包装层或黑盒补丁。

它不是拿来当日常主力机的成品 ROM；适合想继续挖硬件潜力、做移植或二次开发的人。

## 核心亮点

- **开源 HDR10+ 全链路**：144 Hz、10 位色（8 抖 10，官方原生方案），HDR10 / HDR10+ / HLG 从解码到显示全程开源，B 站 HDR 视频直接能播。
- **JamesDSP 原生音效**：四扬声器直接接入系统原生音效框架，声音稳、不卡顿，音效不靠外挂。
- **开源 GPU + 硬件编解码**：开源驱动跑起 Adreno 650，64 位硬件编解码支持 HEVC，B 站 HDR 4K 起播正常。
- **开源双摄 + 24 色色卡校色**：前后摄全开源，直接处理 RAW10 原始画面，用 24 色色卡校正白平衡和色彩，拍照录像一致自然。
- **原生性能调度**：自研 PowerHAL + ADPF，性能和省电都交给原生组件，高刷和启动动画更流畅。
- **SELinux 强制开启**。开发机曾验证重启、休眠唤醒、USB 和无线连接。W09 与 W10 共完成 60 次重启测试。RC2 的全新安装体验还需要独立测试。

## 硬件、驱动与开源情况

> 一句话：**驱动和系统组件几乎全部开源，目前只剩极少数原厂固件/二进制无法开源**（如高通 ADSP/SLPI/GPU/Venus/Wi‑Fi/蓝牙固件、触控与音频调音固件、Goodix 指纹库等），它们只作为必要的固件/最小 blob 保留，不放进公开 Git 树。

| 硬件 | 内核驱动 | 用户态组件 | 开源情况 |
| --- | --- | --- | --- |
| 处理器 / 内存 / UFS 存储 | Linux 6.18 / ACK 6.18.65 原生调度、cpufreq、`ufs-qcom`、`sdhci-msm` | AOSP 原生 | 🟢 开源（内核 GPL-2.0） |
| GPU · Adreno 650 | `msm` / freedreno DRM 驱动、GPU devfreq（含 W11 调参） | Mesa 26.3.3 Turnip / freedreno（Vulkan 1.3.363、GLES） | 🟢 开源；GPU 微码 `a650_gmu.bin` / `a650_sqe.fw` / `a650_zap.*` 为闭源固件 |
| 内屏 · 12.7" 2944×1840 144 Hz（天马/BOE） | `panel-novatek-nt36523` + msm DPU/DSI（AB30、8bpc dither 实现 8 抖 10、DSPP GC/Gamma、HDR10+ 补丁） | `drm_hwcomposer`、`minigbm`、SurfaceFlinger / HWC3 | 🟢 全栈开源 |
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

## RC2 刷机教程

> [!WARNING]
> 全新安装会清空内部存储，替换原系统。RC2 尚未完成其他平板的实机首刷验收。

仅限已解锁的 TB371FC（spinel）。备份到电脑，准备原厂恢复包。请先读完整教程，确认机型、底层固件和分区布局。

**[RC2 刷机教程](docs/install/zh.md)** · [TB371FC_A17_618_RC2.zip](https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/download/v0.3.0-rc2/TB371FC_A17_618_RC2.zip) · [SHA-256](https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/download/v0.3.0-rc2/TB371FC_A17_618_RC2.zip.sha256)

完整解压，运行 `START.exe`。选 3 校验文件，进 Bootloader Fastboot 后选 4 预检，确认可以清空才选 1。首次开机后选 2 做 55 项只读自检。

**开发者资料** · [TB371FC_W16_Kernel_Kit.zip](https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/download/v0.3.0-rc2/TB371FC_W16_Kernel_Kit.zip) · [SHA-256](https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/download/v0.3.0-rc2/TB371FC_W16_Kernel_Kit.zip.sha256)

RC2 沿用 W16 和 S04，修改了 V25 的首次启动配置。下方旧版散件和历史测试结果仅供对照。

## 还没有完全搞定的

- 保护套合盖/开盖已修复，但**长时间深度休眠后开盖唤醒**还需要继续实测，也需要机主确认日常手感。
- 投屏镜像后通知栏下拉的表现，还需要人工复核；平时屏幕内下拉已经正常。
- 无线调试在**拔线长时间休眠**后是否稳定，还没有跑完三轮长测。
- 快充里的 PPS 模式暂时按机主要求关闭；部分受保护视频（DRM）和 4K 120 帧播放暂时不做进一步测试。

<details>
<summary>技术细节与开发者入口（版本、校验码、补丁、分支、更新日志）</summary>

### 原机实测基线（2026-12-22，原始 V25）

| 分区 | 版本 | 大小（Bytes） | SHA-256 |
| --- | --- | ---: | --- |
| `boot_a` | **W16-ENFORCE** | 31,686,656 | `dbee83c3ac462c0e21116872e4b4a9f82768ee4b5816229504614fc00e6338fe` |
| `vendor_a` | **V25-ENFORCE** | 111,837,184 | `09c1218b2ef1b6df027bf614df10ff6b597b3f2c6447a31fad83ba1fd6fc9b4b` |
| `system_a` | **S04-SHADE47** | 1,329,352,704 | `79b9d64c74b8d5d24a8e319fa58b614b8ef8112f13e208af6d042ccd4e2502cd` |

- **验证**：首刷冷启动 `42.5 s`、二次真实重启 `28.4 s`、休眠/唤醒前后均 `SELinux Enforcing`；`BOOT_COMPLETED=1`、约 303 项服务、零新增 tombstone（`64 → 64`）、`/dev` 为 `tmpfs`、`KDEVTMPFS_AVC=0`。
- **回退链**：`boot` W16 → W12-v2 (`140878e0…`) → W12 → W11 → W10 → W02 → W01 → K2；`vendor` V25 → V24 (`b93a3fde…`) → V23-HALL → V22 → V21 → V20 → V19 → V18；`system` S04 → S03 (`28978187…`)。

### 历史分区镜像 `v0.2.0-enforce-20261222`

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
