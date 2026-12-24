<div align="center">

# TB371FC Kernel 6.18

**Lenovo 小新 Pad Pro 12.7 2023 · SM8250-AC `kona` · Linux 6.18 / ACK 6.18.65 · Android 17 QPR2**

[![Android](https://img.shields.io/badge/Android-17%20QPR2-3DDC84?logo=android&logoColor=white)](https://github.com/Qinyibo/TB371FC-Kernel-6.18/tree/android-17)
[![Kernel](https://img.shields.io/badge/Kernel-ACK%206.18.65-0B5FFF?logo=linux&logoColor=white)](https://github.com/Qinyibo/TB371FC-Kernel-6.18/tree/android-17)
[![SELinux](https://img.shields.io/badge/SELinux-Enforcing-success)](https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/tag/v0.2.0-enforce-20261222)
[![Release](https://img.shields.io/github/v/release/Qinyibo/TB371FC-Kernel-6.18?label=release&color=blue)](https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/latest)
[![License](https://img.shields.io/badge/License-GPL--2.0-yellow)](COPYING)

[**简体中文**](README.md) · [English](README.en.md) · [日本語](README.ja.md)

[⬇️ 最新发行版](https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/latest) · [📚 增量归档](https://github.com/Qinyibo/TB371FC-Kernel-6.18/blob/android-17/docs/a17-20261222/README.md) · [🧾 已知问题](KNOWN-ISSUES.md) · [🌿 分支说明](BRANCHES.md)

</div>

---

> **当前状态（2026-12-22 实装）**：`W16-ENFORCE` + `V25-ENFORCE` + `S04-SHADE47` · **SELinux Enforcing** · 真冷启动 `42.5 s` / 二次重启 `28.4 s` / 休眠唤醒通过 · 零新增 tombstone

## ✨ 核心亮点

| 领域 | 当前能力 |
| --- | --- |
| 🚀 **启动可靠性** | W10-FINAL 根治偶发启动黑屏挂死 / DRAM 吞吐坍塌：**连续 60/60 轮 ACK→ACK 重启通过** |
| 🛡️ **系统安全** | **SELinux Enforcing**（W16-ENFORCE + V25-ENFORCE），`/dev` 为 tmpfs，`KDEVTMPFS_AVC=0` |
| 🖥️ **显示 / HDR** | 144 Hz · AB30 10 位合成 · HDR10 / HLG / HDR10+（`[2,3,4]`，420.0 / 0.323 nits）· EGL 10 位 |
| 🎵 **音频** | 4× TFA9894 扬声器 + **JamesDSP** 原生 AIDL 挂载（Effect ID 19） |
| 🎬 **媒体** | Venus V4L2 HDR10+ · HEVC Main 硬编 V11（16/16 HEVC + 10/10 AVC）· V18 CSD 修复 |
| ⚡ **性能 / 流畅度** | PowerHAL V7 + ADPF · Mesa 26.3.3 / Vulkan 1.3.363（190 扩展）· W11 GPU devfreq · V22 启动去模糊 |
| ⌨️ **外设** | POGO 磁吸键盘/触控板（W12-POGOFIX）· **霍尔保护套开合盖（V23-HALL 已修复）** · USB 共享 / MTP / PTP · 相机 / 闪光灯 / 手写笔 |
| 🧰 **刷机** | 一键脚本 `flash-tb371fc.ps1` / `.sh` 同步最新基线，默认 `enforce`、可选 `permissive` 回退，DryRun 与回滚演练通过 |

## 🚀 最新发行版

**[`v0.2.0-enforce-20261222`](https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/tag/v0.2.0-enforce-20261222)** — *TB371FC 6.18 + Android 17 QPR2 — W16-ENFORCE / V25-ENFORCE / S04-SHADE47（2026-12-22）*

- **当前基线**：`boot-W16-ENFORCE-dbee83c3.img` · `vendor-V25-ENFORCE-09c1218b.img` · `system-S04-SHADE47-79b9d64c.img`
- **回退镜像**：`boot-W12-POGOFIX-v2-140878e0.img` · `vendor-V24-ENFORCE-b93a3fde.img` · `system-MEDIA32-HDR10P2-SF10-28978187.img`（S03）
- **其它资产**：`dtbo_a.img` · `vbmeta_a.img` · `vbmeta_system_a.img` · `SHA256SUMS.txt`
- 历史发行版：[`v0.1.0-preview-20261217`](https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/tag/v0.1.0-preview-20261217)（QMP01 / PNO01 / MEDIA32 首次预览）

## 📦 当前实装基线（2026-12-22）

| 分区 | 版本 | 大小（Bytes） | SHA-256 |
| --- | --- | ---: | --- |
| `boot_a` | **W16-ENFORCE** | 31,686,656 | `dbee83c3ac462c0e21116872e4b4a9f82768ee4b5816229504614fc00e6338fe` |
| `vendor_a` | **V25-ENFORCE** | 111,837,184 | `09c1218b2ef1b6df027bf614df10ff6b597b3f2c6447a31fad83ba1fd6fc9b4b` |
| `system_a` | **S04-SHADE47** | 1,329,352,704 | `79b9d64c74b8d5d24a8e319fa58b614b8ef8112f13e208af6d042ccd4e2502cd` |

- **验证**：首刷冷启动 `42.5 s`、二次真实重启 `28.4 s`、休眠/唤醒前后均 `Enforcing`；`BOOT_COMPLETED=1`、约 303 项服务、零新增 tombstone（`64 → 64`）。
- **回退链**：`boot` W16 → W12-v2 (`140878e0…`) → W12 → W11 → W10 → W02 → W01 → K2；`vendor` V25 → V24 (`b93a3fde…`) → V23-HALL → V22 → V21 → V20 → V19 → V18；`system` S04 → S03 (`28978187…`)。

## 🛠️ 内核与系统进展（2026-12-18 → 2026-12-22）

| 里程碑 | 改动 | 验证 |
| --- | --- | --- |
| **W10-FINAL** | `0011` DPU teardown + `0012` 首次 MDSS enable 提前停掉 bootloader 残留双 DSI continuous splash，根治启动黑屏挂死 / DRAM 吞吐坍塌 | **60/60 轮 ACK→ACK 重启通过** |
| **W11-DEVFREQ** | `0013` GPU devfreq：`polling_ms 20` · `upthreshold 45` · `downdifferential 12` | 10/10 重启通过，`power_v2_probe` 0 失败 |
| **W12-POGOFIX** | `0014` 修正 POGO 键盘离线误报 / 开机鼠标光标 / 误判硬键盘；`device_release_driver/attach` 完整重绑定 | 双轮通过，实插键盘 `status=0x03 online=1` 自动重绑 |
| **W16-ENFORCE** | `DEVTMPFS=y`、`DEVTMPFS_MOUNT=n`、`NET_SCH_INGRESS=y`、`NET_CLS_BPF=y` + 7 项 netfilter 对齐；V24/V25 最小 sepolicy | 冷启动 + 重启 + 休眠唤醒 **Enforcing**；8 条非 App 拒绝待 V26 |
| **V23-HALL** | 原生 sensors multihal 通过 `/dev/uinput` 创建 `TB371FC Hall Lid Switch`（`EV_SW/SW_LID`），由 `bu52053nvx` 驱动；+1 条 sepolicy | 双轮通过，Pass 2 实测 **6 轮连续 SLEEP/WAKE**；零新增守护进程 / 零 root |
| **V19 → V22** | PowerHAL V7 + ADPF · Mesa 26.3.3 · V22 关闭启动全屏模糊（`config_enableAppLaunchBlur=false`） | 启动 jank `1.78% → 0.33%/0.56%`，`SCRIM_FOUND=0` |
| **FS48** | `/data` F2FS 挂载加标准 `check`（`c5756ff`） | 121/121 模块 ID 一致，跨历史复发窗口 |

> 完整补丁、收据与复现脚本见 [`docs/a17-20261222-w10-final/`](https://github.com/Qinyibo/TB371FC-Kernel-6.18/blob/android-17/docs/a17-20261222-w10-final/README.md) 与 [`docs/a17-20261222-p2p3/`](https://github.com/Qinyibo/TB371FC-Kernel-6.18/blob/android-17/docs/a17-20261222-p2p3/README.md)；W13–W16 过程记录在私有开发仓与交接文档 `HANDOFF-20261222.md`。

## 📚 文档与归档

| 内容 | 入口 |
| --- | --- |
| 12-18 → 12-22 总归档（状态 / 交接 / 队列 / 补丁 / 证据） | [`docs/a17-20261222/README.md`](https://github.com/Qinyibo/TB371FC-Kernel-6.18/blob/android-17/docs/a17-20261222/README.md) |
| W10-FINAL 启动修复复现包 | [`docs/a17-20261222-w10-final/README.md`](https://github.com/Qinyibo/TB371FC-Kernel-6.18/blob/android-17/docs/a17-20261222-w10-final/README.md) |
| P2/P3 增量（W11/W12、V19–V23、V23-HALL） | [`docs/a17-20261222-p2p3/README.md`](https://github.com/Qinyibo/TB371FC-Kernel-6.18/blob/android-17/docs/a17-20261222-p2p3/README.md) |
| 最新已知问题与状态 | [`KNOWN-ISSUES.md`](KNOWN-ISSUES.md) |
| 历史 49 分支族谱 | [`BRANCHES.md`](BRANCHES.md) · [`branch-history/`](branch-history/) |

## 🌿 分支

| 分支 | 内容 |
| --- | --- |
| `linux-6.18` | Linux 6.18 纯内核硬件 bring-up（显示、触控、Adreno 650、PCIe/WLAN、UFS 等） |
| `android-16` | ACK 6.18.65 + Android 16 / LineageOS 23 原生 UFS 启动与硬件适配 |
| `android-17` | **当前开发/验证线**：AOSP 17 QPR2 + ACK 6.18.65，W16-ENFORCE + V25-ENFORCE + S04-SHADE47，含本轮全部归档 |
| `main` | 仓库导航、最新状态摘要、已知问题与公共说明 |

## ⚠️ 仍待确认

- `#HALL`：V23-HALL 已修复并双轮验证，**机主日常开合盖体感**与**长时间 s2idle 深睡后开盖唤醒**待确认。
- `#47`：真实镜像投屏前 / 中 / 后三阶段人工复核（内屏下拉已通过）。
- `#08D`：无线 ADB 拔线长睡（>10–60 分钟）3 轮与耗电；短睡 W02+V12 已通过。
- `#10C`：PPS / SMB1396 维持 `enable=N`（按机主要求暂停）。
- SELinux V26 待补 8 条非 App `permissive=0` 拒绝；`#24` Widevine / 4K120 等按 P2 暂结。

<details>
<summary>📜 历史预览基线（v0.1.0-preview-20261217）</summary>

- `boot_a` / QMP01：31,657,984 B，`3a376b41672bd28a7bafb423257abe2fcdf22b0468c5a18b66cac09297e388e6`
- `vendor_a` / PNO01：110,534,656 B，`a3e011a718688dafda9c812d358dd755025c1e47d4e49ed14d1d16550572874c`
- `system_a` / MEDIA32：1,330,266,112 B，`c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf`
- 验证点：`sys.boot_completed=1`、64 位 `mediaserver64` 静默 H.264 解码、USB/无线 ADB 同启动、`/data` F2FS `CP: Good`

</details>

---

<div align="center">

**许可**：[GPL-2.0](COPYING)（内核及内核补丁）· 文档/脚本仅用于本项目说明与复现  
**声明**：本项目与 Lenovo、Qualcomm、Google、vivo 无关联；刷机有变砖与数据丢失风险，后果自负。  
可刷写镜像 / 原始日志 / 密钥 / 私有 blobs 仅通过 Release 附件发布，不入公开 Git 树。

[⬆️ 回到顶部](#tb371fc-kernel-618) · [English](README.en.md) · [日本語](README.ja.md)

</div>
