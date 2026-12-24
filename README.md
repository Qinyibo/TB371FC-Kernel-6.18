<p align="center">
  <img src="./assets/readme/hero.svg" width="100%" alt="TB371FC Kernel 6.18 — Linux 6.18 / ACK 6.18.65 on Android 17 QPR2: 60/60 reboots, SELinux Enforcing, 6/6 Hall SLEEP/WAKE cycles, latest release v0.2.0">
</p>

<p align="center">
  <a href="README.md"><b>简体中文</b></a> ·
  <a href="README.en.md">English</a> ·
  <a href="README.ja.md">日本語</a> ·
  <a href="README.ko.md">한국어</a> ·
  <a href="README.ru.md">Русский</a>
  <br>
  <a href="https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/latest">最新发行版</a> ·
  <a href="https://github.com/Qinyibo/TB371FC-Kernel-6.18/blob/android-17/docs/a17-20261222/README.md">文档归档</a> ·
  <a href="KNOWN-ISSUES.md">已知问题</a> ·
  <a href="BRANCHES.md">分支说明</a>
</p>

**Lenovo 小新 Pad Pro 12.7（2023 / TB371FC / SM8250-AC）的 Linux 6.18 & ACK 6.18.65 移植工程。** 目标是把 Android 17 QPR2 原生运行在这台平板的全部硬件上：可复现、可回退、尽量少补丁，并把每一步的内核与系统验证证据公开。

> **当前实装（2026-12-22）**：`W16-ENFORCE` + `V25-ENFORCE` + `S04-SHADE47` · **SELinux Enforcing** · 冷启动 `42.5 s` / 二次重启 `28.4 s` / 休眠唤醒通过 · 零新增 tombstone

## 快速开始

1. **下载镜像**：前往最新发行版 [`v0.2.0-enforce-20261222`](https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/tag/v0.2.0-enforce-20261222)，按需取当前基线或回退镜像。
2. **校验完整性**：下载后先核对附件中的 `SHA256SUMS.txt`，例如 `sha256sum -c SHA256SUMS.txt`（Windows 可用 `Get-FileHash` 对照）。
3. **了解刷写与回退**：仅适用于 TB371FC（A 槽，无 `vendor_boot` / `init_boot` 分区）。刷写前请保留可启动回退组合，详细基线、分区与回退链见下方文档；刷机有变砖与数据丢失风险，后果自负。

最新发行版资产：

- **当前基线**：`boot-W16-ENFORCE-dbee83c3.img` · `vendor-V25-ENFORCE-09c1218b.img` · `system-S04-SHADE47-79b9d64c.img`
- **回退镜像**：`boot-W12-POGOFIX-v2-140878e0.img` · `vendor-V24-ENFORCE-b93a3fde.img` · `system-MEDIA32-HDR10P2-SF10-28978187.img`（S03）
- **其它**：`dtbo_a.img` · `vbmeta_a.img` · `vbmeta_system_a.img` · `SHA256SUMS.txt`
- 历史发行版：[`v0.1.0-preview-20261217`](https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/tag/v0.1.0-preview-20261217)

## 当前基线（2026-12-22）

| 分区 | 版本 | 大小（Bytes） | SHA-256 |
| --- | --- | ---: | --- |
| `boot_a` | **W16-ENFORCE** | 31,686,656 | `dbee83c3ac462c0e21116872e4b4a9f82768ee4b5816229504614fc00e6338fe` |
| `vendor_a` | **V25-ENFORCE** | 111,837,184 | `09c1218b2ef1b6df027bf614df10ff6b597b3f2c6447a31fad83ba1fd6fc9b4b` |
| `system_a` | **S04-SHADE47** | 1,329,352,704 | `79b9d64c74b8d5d24a8e319fa58b614b8ef8112f13e208af6d042ccd4e2502cd` |

**已验证**：首刷冷启动 `42.5 s`、二次真实重启 `28.4 s`、休眠/唤醒前后均 `Enforcing`；`BOOT_COMPLETED=1`、约 303 项服务、零新增 tombstone（`64 → 64`）、`/dev` 为 `tmpfs`。

**回退链**：`boot` W16 → W12-v2 (`140878e0…`) → W12 → W11 → W10 → W02 → W01 → K2；`vendor` V25 → V24 (`b93a3fde…`) → V23-HALL → V22 → V21 → V20 → V19 → V18；`system` S04 → S03 (`28978187…`)。

## 核心能力

- **启动可靠**：W10-FINAL 根治启动黑屏挂死 / DRAM 吞吐坍塌，**60/60 轮 ACK→ACK 重启通过**。
- **系统安全**：**SELinux Enforcing**（W16-ENFORCE + V25-ENFORCE），最小原生策略收口。
- **显示 / HDR**：144 Hz、AB30 10 位合成、HDR10 / HLG / HDR10+（`[2,3,4]`，420.0 / 0.323 nits）、EGL 10 位。
- **音频 / 媒体**：4× TFA9894 + JamesDSP 原生 AIDL 挂载；Venus V4L2 HDR10+、HEVC Main 硬编 V11、V18 CSD 修复。
- **性能 / 流畅度**：PowerHAL V7 + ADPF、Mesa 26.3.3 / Vulkan 1.3.363、W11 GPU devfreq、V22 启动去模糊。
- **外设**：POGO 键盘/触控板（W12-POGOFIX）、**霍尔保护套开合盖（V23-HALL 已修复）**、USB 共享 / MTP / PTP、相机 / 闪光灯 / 手写笔。

## 近期里程碑（2026-12-18 → 12-22）

| 里程碑 | 内容 | 验证 |
| --- | --- | --- |
| **W10-FINAL** | `0011` DPU teardown + `0012` 首次 MDSS enable 提前停止 bootloader 残留双 DSI continuous splash，修复启动黑屏挂死 / DRAM 吞吐坍塌 | **60/60 轮 ACK→ACK 重启通过** |
| **W11-DEVFREQ** | `0013` GPU devfreq：`polling_ms 20` · `upthreshold 45` · `downdifferential 12` | 10/10 重启通过 |
| **W12-POGOFIX** | `0014` 修复 POGO 键盘离线误报导致的鼠标光标 / 误判硬键盘；完整 `device_release_driver/attach` 重绑定 | 双轮通过；实插键盘自动重绑 |
| **W16-ENFORCE** | `DEVTMPFS=y`、`DEVTMPFS_MOUNT=n`、网络/BPF 配置对齐 + V24/V25 最小 sepolicy；移除 `androidboot.selinux=permissive` | 冷启动 + 重启 + 休眠唤醒 **Enforcing**；8 条非 App 拒绝待 V26 |
| **V23-HALL** | 原生 sensors multihal 通过 `/dev/uinput` 创建 `TB371FC Hall Lid Switch`（`EV_SW/SW_LID`），由 `bu52053nvx` 驱动 | 双轮通过；**6 轮连续 SLEEP/WAKE**；零新增守护进程 / 零 root |
| **V19 → V22** | PowerHAL V7 + ADPF、Mesa 26.3.3、V22 关闭启动全屏模糊 | 启动 jank `1.78% → 0.33%/0.56%`，`SCRIM_FOUND=0` |
| **FS48** | `/data` F2FS 挂载加标准 `check`（`c5756ff`） | 121/121 模块 ID 一致，跨历史复发窗口 |

## 文档与归档

| 内容 | 入口 |
| --- | --- |
| 12-18 → 12-22 总归档（状态 / 交接 / 队列 / 补丁 / 证据） | [`docs/a17-20261222/README.md`](https://github.com/Qinyibo/TB371FC-Kernel-6.18/blob/android-17/docs/a17-20261222/README.md) |
| W10-FINAL 启动修复复现包 | [`docs/a17-20261222-w10-final/README.md`](https://github.com/Qinyibo/TB371FC-Kernel-6.18/blob/android-17/docs/a17-20261222-w10-final/README.md) |
| P2/P3 增量（W11/W12、V19–V23、V23-HALL） | [`docs/a17-20261222-p2p3/README.md`](https://github.com/Qinyibo/TB371FC-Kernel-6.18/blob/android-17/docs/a17-20261222-p2p3/README.md) |
| 最新已知问题与状态 | [`KNOWN-ISSUES.md`](KNOWN-ISSUES.md) |
| 历史 49 分支族谱 | [`BRANCHES.md`](BRANCHES.md) · [`branch-history/`](branch-history/) |

## 分支

| 分支 | 内容 |
| --- | --- |
| `linux-6.18` | Linux 6.18 纯内核硬件 bring-up（显示、触控、Adreno 650、PCIe/WLAN、UFS 等） |
| `android-16` | ACK 6.18.65 + Android 16 / LineageOS 23 原生 UFS 启动与硬件适配 |
| `android-17` | **当前开发/验证线**：AOSP 17 QPR2 + ACK 6.18.65，W16-ENFORCE + V25-ENFORCE + S04-SHADE47，含本轮全部归档 |
| `main` | 仓库导航、最新状态摘要、已知问题与公共说明 |

## 仍待确认

- `#HALL`：V23-HALL 已修复并双轮验证；**机主日常开合盖体感**与**长时间 s2idle 深睡后开盖唤醒**待确认。
- `#47`：真实镜像投屏前 / 中 / 后三阶段人工复核（内屏下拉已通过）。
- `#08D`：无线 ADB 拔线长睡（>10–60 分钟）3 轮与耗电；短睡 W02+V12 已通过。
- `#10C`：PPS / SMB1396 维持 `enable=N`（按机主要求暂停）；`#24` Widevine / 4K120 等按 P2 暂结。

<details>
<summary>历史预览基线（v0.1.0-preview-20261217）</summary>

- `boot_a` / QMP01：31,657,984 B，`3a376b41672bd28a7bafb423257abe2fcdf22b0468c5a18b66cac09297e388e6`
- `vendor_a` / PNO01：110,534,656 B，`a3e011a718688dafda9c812d358dd755025c1e47d4e49ed14d1d16550572874c`
- `system_a` / MEDIA32：1,330,266,112 B，`c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf`
- 验证点：`sys.boot_completed=1`、64 位 `mediaserver64` 静默 H.264 解码、USB/无线 ADB 同启动、`/data` F2FS `CP: Good`

</details>

---

<p align="center">
  <sub><b>许可</b>：<a href="COPYING">GPL-2.0</a>（内核及内核补丁）· 文档/脚本仅用于本项目说明与复现<br>
  <b>声明</b>：与 Lenovo、Qualcomm、Google、vivo 无关联；刷机有变砖与数据丢失风险，后果自负。<br>
  可刷写镜像 / 原始日志 / 密钥 / 私有 blobs 仅通过 Release 附件发布，不入公开 Git 树。<br>
  <a href="#tb371fc-kernel-618">回到顶部</a></sub>
</p>
