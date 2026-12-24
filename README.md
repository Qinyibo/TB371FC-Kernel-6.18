# TB371FC Kernel 6.18 — Linux 6.18 / ACK 6.18.65 + Android 16 / Android 17

Lenovo TB371FC（小新 Pad Pro 12.7 2023 / 高通 SM8250-AC `kona` / `spinel`）的 Linux 6.18 & Android Common Kernel 6.18.65 移植工程公开资料。

> **最近更新：2026-12-24（本首页）｜最新实机基线：2026-12-22 `W16-ENFORCE` + `V25-ENFORCE` + `S04-SHADE47`，Android 17 QPR2 / ACK 6.18.65，SELinux Enforcing。** 本页先给最新结论，历史 2026-12-17 归档说明保留在后文。

## 当前状态一览（2026-12-22 实装）

| 项目 | 当前状态 |
| --- | --- |
| 系统 | AOSP 17 QPR2（`CP4A.261205.010`，SDK 37）`S04-SHADE47` |
| 内核 | ACK **6.18.65**（4 KiB 页，`6.18.65-tb371fc-android16-firststage`） |
| SELinux | **Enforcing**（W16-ENFORCE + V25-ENFORCE；真冷启动、二次真实重启、休眠唤醒均 Enforcing） |
| 显示 / GPU | 144 Hz、HDR10/HLG/HDR10+（HWC04 上报 `[2,3,4]`，420.0 / 0.323 nits）、AB30 10 位合成；Mesa 26.3.3、Vulkan 1.3.363（190 扩展）、EGL 60 配置含 RGBA_1010102、EGL 10 位 |
| 音频 / 媒体 | 4×TFA9894 + JamesDSP 原生 AIDL 扬声器挂载；Venus HEVC Main 硬编（V11）、V4L2 HDR10+、V18 CSD/CSG 修复 |
| 外设 | POGO 磁吸键盘/触控板（W12-POGOFIX 修复离线误报/开机鼠标光标）、霍尔保护套开合盖（**V23-HALL 已修复**）、USB 共享/MTP/PTP、相机/闪光灯、笔、键盘、Wi-Fi/蓝牙等按 P2/P3 阶段签收起见下 |
| 刷机 | 一键刷机 `flash-tb371fc.ps1` / `.sh` 已同步 `W16-ENFORCE + V25-ENFORCE + S04-SHADE47` 契约，默认 `enforce` 启动、可选回退 `permissive`；带设备 DryRun 与回滚演练通过 |

### 最新实装基线（2026-12-22，Android 17 线）

| 分区 | 版本 | 大小（Bytes） | SHA-256 |
| --- | --- | ---: | --- |
| `boot_a`（当前） | **W16-ENFORCE**（ACK 6.18.65，`CONFIG_DEVTMPFS=y`、`DEVTMPFS_MOUNT=n`） | 31,686,656 | `dbee83c3ac462c0e21116872e4b4a9f82768ee4b5816229504614fc00e6338fe` |
| `vendor_a`（当前） | **V25-ENFORCE**（`secilc RC=0`，`907,452 B`） | 111,837,184 | `09c1218b2ef1b6df027bf614df10ff6b597b3f2c6447a31fad83ba1fd6fc9b4b` |
| `system_a`（当前） | **S04-SHADE47** | 1,329,352,704 | `79b9d64c74b8d5d24a8e319fa58b614b8ef8112f13e208af6d042ccd4e2502cd` |

- **验证点（真机实测）**：`W16-ENFORCE` 首刷冷启动 `42.5 s`、二次真实重启 `28.4 s`、休眠/唤醒前后均 `Enforcing`（`PRE_WAKE=Asleep → POST_WAKE=Awake`）；`BOOT_COMPLETED=1`、`KDEVTMPFS_AVC=0`、`/dev` 为 `tmpfs`、约 303 项服务、零新增 tombstone（`64 → 64`）、`SHA_MATCH=1`、POGO 实插在线。
- **回退链**：
  - `boot_a`：W16-ENFORCE → `W12-POGOFIX-v2`（`140878e0b7bc8452cdb7c7e5bd87fe26d4b12651b10fb1e9c0241be076123a4c`，31,690,752 B，Permissive 直接回退）→ `W12-POGOFIX`（`8227dc49…`）→ `W11-DEVFREQ`（`d0c482d6…`）→ `W10-FINAL`（`4995f8c0…`）→ `W02`（`e3380fad…`）→ `W01` → `K2`
  - `vendor_a`：V25-ENFORCE → `V24-ENFORCE`（`b93a3fde67efa6da569f4ee46ba36d5dd549b5d969d37e50a80bd52c22f82c07`，111,812,608 B）→ `V23-HALL`（`cd29371b…`）→ `V22-NOLAUNCHBLUR`（`3176091d…`）→ `V21-MESA2633-ADPF2`（`0431f661…`）→ `V20` → `V19` → `V18`（`8c7bf659…`）
  - `system_a`：S04-SHADE47 → `S03`（`289781872df1b479f399ab9c67202085c951a7bc91f76b5f7bc6620890c37bb9`）
- 一键刷机 `rollback` 目标对齐：`W12-POGOFIX-v2` + `V24-ENFORCE` + `S03`（不再回退掉 POGO/HALL 修复）。

## 最新发行版（GitHub Release）

- **最新发行版**：[`v0.2.0-enforce-20261222`](https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/tag/v0.2.0-enforce-20261222) — **TB371FC 6.18 + Android 17 QPR2 — W16-ENFORCE / V25-ENFORCE / S04-SHADE47（2026-12-22）**（SELinux Enforcing 实装基线镜像 + 已验回退镜像）
- **历史发行版**：[`v0.1.0-preview-20261217`](https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/tag/v0.1.0-preview-20261217)（QMP01 / PNO01 / MEDIA32 首次公开预览资产，保留作历史与回退参考）

`v0.2.0-enforce-20261222` 资产（全部为本机原件 SHA-256 校验后上传，含 `SHA256SUMS.txt`）：

| 资产 | 用途 | 字节 | SHA-256 |
| --- | --- | ---: | --- |
| `boot-W16-ENFORCE-dbee83c3.img` | 当前 `boot_a`（W16-ENFORCE，Enforcing） | 31,686,656 | `dbee83c3ac462c0e21116872e4b4a9f82768ee4b5816229504614fc00e6338fe` |
| `vendor-V25-ENFORCE-09c1218b.img` | 当前 `vendor_a`（V25-ENFORCE） | 111,837,184 | `09c1218b2ef1b6df027bf614df10ff6b597b3f2c6447a31fad83ba1fd6fc9b4b` |
| `system-S04-SHADE47-79b9d64c.img` | 当前 `system_a`（S04-SHADE47） | 1,329,352,704 | `79b9d64c74b8d5d24a8e319fa58b614b8ef8112f13e208af6d042ccd4e2502cd` |
| `boot-W12-POGOFIX-v2-140878e0.img` | `boot_a` 直接回退 / Permissive 回退候选 | 31,690,752 | `140878e0b7bc8452cdb7c7e5bd87fe26d4b12651b10fb1e9c0241be076123a4c` |
| `vendor-V24-ENFORCE-b93a3fde.img` | `vendor_a` 直接回退 | 111,812,608 | `b93a3fde67efa6da569f4ee46ba36d5dd549b5d969d37e50a80bd52c22f82c07` |
| `system-MEDIA32-HDR10P2-SF10-28978187.img` | `system_a` 回退（S03） | 1,329,352,704 | `289781872df1b479f399ab9c67202085c951a7bc91f76b5f7bc6620890c37bb9` |
| `dtbo_a.img` | 当前设备 `dtbo_a`（未变） | 25,165,824 | `c1000d95b0177df0f52b93a941352b42a6aaf6c8c64c2b4653778ac26cedd372` |
| `vbmeta_a.img` / `vbmeta_system_a.img` | 当前 A 槽 vbmeta 备份（未变） | 各 65,536 | `5faf802f…` / `848f04a7…` |
| `SHA256SUMS.txt` | 上述资产校验清单 | — | 见 Release 附件 |

> 说明：镜像仅适用于 Lenovo TB371FC（小新 Pad Pro 12.7 2023 / SM8250-AC，A 槽），不适用于其他机型；TB371FC 无 `vendor_boot`/`init_boot` 分区。刷机前务必校验 SHA-256 并保留至少一份可启动回退组合（W12-POGOFIX-v2 + V24-ENFORCE + S03）；可刷写镜像 / 原始日志 / 密钥 / 私有 blobs 不在公开 Git 树中，只通过 Release 附件发布。

## 内核 6.18.65 最新进展（2026-12-18 → 2026-12-22）

以下补丁均已在私有开发仓 `Qinyibo/TB371FC-Kernel-Evolution` 的 `exp/a17-qpr2-batch3` 分支归档，并在 `android-17` 公开分支的 `docs/a17-20261222*/` 下有脱敏副本与复现脚本/收据：

| 里程碑 | 内核/系统改动 | 验证结果 |
| --- | --- | --- |
| **W10-FINAL**（修复偶发启动黑屏挂死 / DRAM 吞吐坍塌） | `0011-dpu-kms-w07-clean.patch`（DPU teardown 与 `global_obj_fini` NULL 保护）+ `0012-msm-mdss-w10-halt-fw-scanout.patch`（首次 MDSS enable 时通过 `qcom,sm8250-dpu` DT reg 一次性停掉 bootloader 遗留双 DSI continuous splash，避免 `DISP_CC_MDSS_MDP_CBCR` 门控时 DRAM 吞吐坍塌） | `W09-HALT-EARLY` 30/30 + `W10-FINAL` 30/30 = **连续 60/60 轮 ACK→ACK 重启通过**；boot `4995f8c0…`，31,674,368 B；零诊断符号；根因与 W09-CORE-DIAG 证据见归档 |
| **W11-DEVFREQ**（GPU 调频响应） | `0013-msm-gpu-devfreq-w11.patch`：`polling_ms 50→20`、`upthreshold 50→45`、`downdifferential 10→12` | 与 V19–V21 联测 **10/10 次重启通过**；`power_v2_probe` 两次 `fails=0`；boot `d0c482d6…`，31,674,368 B |
| **W12-POGOFIX**（开机鼠标光标 / 误判硬键盘） | `0014-i2c-hid-w12-pogofix.patch`（需应用在已含 `0003-pogo-detach.patch` 的树）：修正原 `0003` 把 VID 十进制注释 `=6127` 误当 PID 的问题；匹配 `17ef:6175` / `04f3:31a8` / `32cd:003a`；改用 `device_release_driver()/device_attach()` 完整重跑 `mt_remove→mt_probe` 并补 `pogo_kb_ready`/`smp_mb()` 启动竞态保护 | 自测模块 3 轮往返能力位逐位一致；正式镜像双轮通过（`POGO_NODES=0`、`DUMPSYS_MOUSE_CNT=0`、无 Sprite 光标层）；实插磁吸键盘 `status=0x03 online=1` 自动重绑；boot `8227dc49…`（v2 id 修正 `140878e0…`），31,690,752 B |
| **W16-ENFORCE / V25-ENFORCE**（SELinux Enforcing 收口） | 基于正确 ACK 6.18.65 基线（W14/W15 用错旧内核基线的方案已排除）：`CONFIG_DEVTMPFS=y`、`DEVTMPFS_MOUNT=n`、`CONFIG_NET_SCH_INGRESS=y`、`CONFIG_NET_CLS_BPF=y` 与 7 项 netfilter 配置对齐 `tb371fc_defconfig`；V24/V25 vendor 最小 sepolicy 规则；移除 `androidboot.selinux=permissive` | **真冷启动 42.5 s + 二次真实重启 28.4 s + 休眠/唤醒全 Enforcing 通过**；`KDEVTMPFS_AVC=0`、零新增 tombstone；剩余 8 条去重非 App `permissive=0` 拒绝（`vendor_tb_qseecomd dac_override`、`aconfigd_mainline metadata getattr`、`gpio-keys wakeup3 event_count`、`storaged sysfs`×2、`hal_fingerprint_default`/`mediaswcodec`/`system_server` 读 prop）留待 `V26` 最小策略补齐，未盲目放宽 `neverallow` |
| **FS48 F2FS 修复** | `aosp17/device/lenovo/tb371fc/rootdir/fstab.tb371fc`：`/data` f2fs 挂载加标准 `check`（`c5756ff`） | 实机 121/121 模块 ID 一致、跨过历史复发窗口，`#48` 关闭 |
| 12-18～12-21 既有内核/框架工作 | ath11k 硬件唤醒 W01/W02（`ath11k.ko`+DT `wakeup-source`）、HWC02/03/04、DSPP GC/Gamma、AB30、8bpc dither、V17/V18 Venus CSD、HEVC 硬编 V11、V19 PowerHAL V7+ADPF、V20/V21 Mesa 26.3.3 等 | 详见 `android-17` 分支三份增量归档（见下） |

> 私有开发仓 `exp/a17-qpr2-batch3` 后续提交：`7612e78`（对齐 W16-ENFORCE defconfig、脱敏稀疏检出内序列号、将 `private-blobs` 移出索引）、`b647d9d`（合并 `.gitignore`）、`6ed04a3`（`verify_tb371fc.sh` 与 7 项 NF 配置对齐），远端里程碑标签 `tb371fc-a17-w16-enforce-20261222`；该仓保持 Private（历史中仍含设备序列号与 private-blobs 记录，公开归档只取脱敏后的文档/补丁/脚本）。

## 系统与外设最新进展（同一 12-18 → 12-22 周期）

- **V23-HALL（霍尔传感器，已修复并实机双轮验证）**：`sensors-multihal-hall-lid.patch` 在既有 `vendor.sensors-hal-multihal` 内通过 `/dev/uinput` 创建 `TB371FC Hall Lid Switch`（`EV_SW/SW_LID`），由 `bu52053nvx`（`qti.sensor.hall_effect`，type 33171002）驱动，零新增守护进程/零 root；`vendor_sepolicy.cil` +1 条 `hal_sensors_default`→`uhid_device_202704` 规则。V23-HALL = `cd29371b…`（111,837,184 B），Pass 1 `29.9 s`/Pass 2 `34.9 s`，Pass 2 实测 **6 轮连续 SLEEP/WAKE**：合盖 `SW_LID=1 → SLEEP reason=lid_switch`，开盖 `SW_LID=0 → WAKE reason=WAKE_REASON_LID`，`AVC_HALL=0`。**仍待机主确认日常开合盖体感与长时间 s2idle 深睡后开盖唤醒（未测）**。
- **V22-NOLAUNCHBLUR（#13 启动打断动画卡顿）**：`TB371FCFramework_v22.apk` 仅加 `config_enableAppLaunchBlur=false`；双轮验证 `SCRIM_FOUND=0`、启动 jank `1.78%→0.33%/0.56%`、T2 `SF_MISSED 9→6`。V22 = `3176091d…`。
- **V19-POWERV2 / V20-MESA2633 / V21-MESA2633-ADPF2**：PowerHAL V7+ADPF（`powerhint.json`、`power.tb371fc.rc`）；Mesa 26.3.3、Vulkan 1.3.363/190 扩展、EGL 60 配置；144/120/60 Hz 与 HDR `[2,3,4]` 正常。
- **显示/音频/媒体（12-18 起）**：AB30 10 位合成、HWC02/03/04、HDR10+ ST 2094-40、EGL RGB10A2 配置 0→12、JamesDSP 原生 AIDL 扬声器挂载（Effect ID 19）、Venus V17/V18（修复 B 站 `HDR 真彩` 128×128/CSD 卡死）、HEVC Main 硬编 V11（#19），S04-SHADE47（#47 内屏下拉）。
- **机主阶段签收**：P2 图形/多媒体（#17/#23/#24/#21/#22/#20/#15）与 P3 外设/硬件除 `#HALL` 外均按机主意见暂结（`P2-20261222.md`、`P3-20261222.md`）；`#10C` PPS 维持 `enable=N`，USB 3.x 直连超出范围。

## 文档与归档入口（`android-17` 分支）

- 2026-12-18 → 2026-12-22 03:30 总归档：[docs/a17-20261222/README.md](https://github.com/Qinyibo/TB371FC-Kernel-6.18/blob/android-17/docs/a17-20261222/README.md)
- 2026-12-22 09:24 **W10-FINAL**（启动 DRAM 坍塌/黑屏挂死修复，补丁+30 轮+复现脚本）：[docs/a17-20261222-w10-final/README.md](https://github.com/Qinyibo/TB371FC-Kernel-6.18/blob/android-17/docs/a17-20261222-w10-final/README.md)
- 2026-12-22 11:50 **P2/P3 增量（W11/W12、V19–V23、V23-HALL 霍尔）**：[docs/a17-20261222-p2p3/README.md](https://github.com/Qinyibo/TB371FC-Kernel-6.18/blob/android-17/docs/a17-20261222-p2p3/README.md)
- 完整已知问题与当前状态：[KNOWN-ISSUES.md](KNOWN-ISSUES.md)（本分支顶部为最新摘要，旧归档保留在后）。
- W13–W16 SELinux Enforcing 的完整过程记录、镜像与一键刷机脚本位于私有开发仓与本机交接（`HANDOFF-20261222.md`，2026-12-22 22:34 终版）；公开归档后续同步。
- 历史 49 分支族谱见 [BRANCHES.md](BRANCHES.md) 与 `branch-history/` 目录。

## 分支

| 分支 | 内容 |
| --- | --- |
| `linux-6.18` | Linux 6.18 纯内核硬件 bring-up（原生显示、触控、Adreno 650、PCIe/WLAN、UFS 等） |
| `android-16` | ACK 6.18.65 + Android 16 / LineageOS 23 原生 UFS 启动与硬件适配 |
| `android-17` | AOSP 17 QPR2 + ACK 6.18.65 当前开发与验证线；最新基线 W16-ENFORCE + V25-ENFORCE + S04-SHADE47（SELinux Enforcing），含 12-18～12-22 增量归档与复现资料；历史预览基线 QMP01/PNO01/MEDIA32 |
| `main` | 仓库导航、最新状态摘要、已知问题与公共说明 |

每个分支根目录下都有该阶段的 `README.md`、`docs/`、`patches/`、`configs/`、`scripts/` 与 `evidence/`。原始证据中的设备序列号、主机路径、局域网地址、邮箱等已统一替换为占位符；可刷写镜像、原始日志、密钥与私有 blobs 不入公开仓。

## 历史验证基线（v0.1.0-preview-20261217，Android 17 线）

以下为 2026-12-17 首次公开预览时的基线，保留作历史对照：

- `boot_a` / QMP01：31,657,984 B，SHA256 `3a376b41672bd28a7bafb423257abe2fcdf22b0468c5a18b66cac09297e388e6`
- `vendor_a` / PNO01：110,534,656 B，SHA256 `a3e011a718688dafda9c812d358dd755025c1e47d4e49ed14d1d16550572874c`
- `system_a` / MEDIA32：1,330,266,112 B，SHA256 `c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf`
- 验证点：`sys.boot_completed=1`、`ro.zygote=zygote64`、64 位 `mediaserver64` 静默 H.264 解码通过、USB ADB 与无线 ADB 同启动、`/data` F2FS `CP: Good`（正常启动时）

## 已知问题（摘要）

完整最新状态见 [`KNOWN-ISSUES.md`](KNOWN-ISSUES.md)。当前仍待现场/人工确认的主要项：

- `#HALL`：V23-HALL 已双轮实机验证（合盖睡/开盖醒 6 轮），待机主日常体感确认与**长时间 s2idle 深睡后开盖唤醒**验证。
- `#47`：通知栏内屏下拉已由 S04-SHADE47 通过（6/6），**真实镜像投屏退出后**三阶段人工复核仍需现场授权。
- `#08D`：Wi-Fi 无线 ADB 短睡保持关联已验（W02+V12），拔线长睡（>10–60 分钟）3 轮与耗电未完成。
- `#10C`：PPS/SMB1396 维持禁用 `enable=N`（按机主要求暂停）；`#24` Widevine/受保护内容、4K120 等按 P2 暂结，不宣称所有片源/DRM 等级。
- SELinux Enforcing 已通过，但 V26 仍待补齐 8 条已知非 App 策略拒绝（不影响当前通过状态）；`Launcher3` ADPF `HintSession`、`3×` 高频打断残留 `LAUNCHER_APP_CLOSE_TO_HOME` 超帧等为已知独立项。
- 项目仍处于开发/验证阶段，刷机有变砖与数据丢失风险，后果自负。

## 相关仓库

- Android 17 归档文档与证据：[TB371FC-A17-ACK-Archive](https://github.com/Qinyibo/TB371FC-A17-ACK-Archive)
- 私有开发仓（保持 Private）：`Qinyibo/TB371FC-Kernel-Evolution`，`exp/a17-qpr2-batch3`（最新归档提交 `6ed04a3`，标签 `tb371fc-a17-w16-enforce-20261222`）

## 许可与声明

- Linux 内核及内核补丁按 GPL-2.0 许可（见 `COPYING`）；其他文档与脚本仅用于本项目说明与复现，第三方内容归各自权利人所有。
- 本项目与 Lenovo、Qualcomm、Google 无关联；刷机有变砖与数据丢失风险，后果自负。
