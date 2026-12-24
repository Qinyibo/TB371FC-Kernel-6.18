<p align="center">
  <img src="./assets/readme/hero.zh.svg" width="100%" alt="TB371FC 内核 6.18 — 联想小新 Pad Pro 12.7 的 Android 17 + Linux 6.18 移植：SELinux 强制开启、144 Hz HDR10+ 屏幕、四扬声器原生音效、磁吸键盘手写笔、保护套合盖息屏开盖亮屏">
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

**简单说：让一台联想小新 Pad Pro 12.7（2023 款）用上最新的 Android 17 和 Linux 6.18 内核，并且让它“像原厂一样好用”。**

这台平板官方系统已经不再跟着安卓大版本更新了。这个项目的**初心**，是不让它因为软件停更而被丢在一边：用公开、干净、可查的方法，把新系统和内核移植到它身上，让屏幕、触控、声音、Wi‑Fi、键盘、手写笔、保护套等所有硬件都正常工作，而且每一步都能验证、出问题能退回、别人也能照着做出来。

我们希望做到三件事：

- **整台平板真正能用（全链路打通）**：从屏幕、触控、声音到 Wi‑Fi、键盘、手写笔、保护套、相机，每个环节都在真机上验证过，整条链路真正可用。
- **系统安全保护真正开着（SELinux）**：不是为了让刷机方便就临时关掉，而是把权限一条条补齐；开机、重启、休眠唤醒后都保持强制开启状态。
- **不靠外挂和补丁凑效果（无胶水层）**：每个问题都直接在负责它的原生组件里修好，不额外加常驻后台程序、不加包装层、不套来路不明的黑盒补丁，方便复现，也方便以后继续维护。

## 现在能做什么？

- **开机稳定**：修掉了偶发的启动黑屏/卡死问题，连续 **60 次**反复重启全部正常。
- **系统安全已开启**：系统安全保护（SELinux）处于强制开启状态，冷启动、重启、休眠唤醒后都保持开启。
- **屏幕显示**：144 Hz 高刷新率，支持 HDR 视频和 10 位色彩显示，亮度和色彩正常。
- **声音**：四个扬声器正常发声，内置音效处理不会卡顿。
- **视频播放**：支持硬件解码/编码，B 站 HDR 高清视频可以正常播放。
- **流畅度**：应用启动动画不再糊成一片，高刷屏和性能调度更顺滑。
- **键盘与保护套**：磁吸键盘和触控板可以正常使用；**保护套合上自动息屏、打开自动亮屏**已修复。
- **其它外设**：手写笔、USB 共享网络、文件传输、相机、闪光灯、Wi‑Fi、蓝牙等都可以使用。

## 怎么下载和安装？

1. 打开 **[最新版本下载页](https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/latest)**，下载你需要的镜像文件。
2. 用页面里的 `SHA256SUMS.txt` 核对文件是否完整，确认下载没有出错。
3. 按项目里的刷写说明操作。**只适用于小新 Pad Pro 12.7（2023 款）**，刷机前请先保留可以恢复的文件，刷机有变砖和数据丢失的风险。

> 更详细的基线版本、校验码、修改记录和刷写说明放在下面折叠区以及 [文档归档](https://github.com/Qinyibo/TB371FC-Kernel-6.18/blob/android-17/docs/a17-20261222/README.md) 里；普通用户只需要先看上面的“现在能做什么”。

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
  <sub><b>许可</b>：<a href="COPYING">GPL-2.0</a>（内核及内核补丁）· 文档/脚本仅用于本项目说明与复现<br>
  <b>声明</b>：与 Lenovo、Qualcomm、Google、vivo 无关联；刷机有变砖与数据丢失风险，后果自负。<br>
  可刷写镜像 / 原始日志 / 密钥 / 私有 blobs 仅通过 Release 附件发布，不入公开 Git 树。<br>
  <a href="#tb371fc-kernel-618">回到顶部</a></sub>
</p>
