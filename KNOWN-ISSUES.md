# TB371FC 已知问题与测试范围

## [RC2 首装测试版](https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/tag/v0.3.0-rc2) · 2026-12-27

**尚未完成另一台平板从 4.19 全新安装的实机验收。** 主机模拟和校验结果不能代替开机、联网或外设实测。请先读[刷机教程](docs/install/zh.md)。

- 安装会清空内部数据并覆盖两个槽共用的 `super`。不保留可直接启动的 B 槽系统。A 槽底层固件、原厂校准和物理分区必须兼容。
- RC2 使用原 W16 内核、S04 系统和修订后的 V25。已补 Wi-Fi 模板和首次运行目录、USB Host 声明、指纹与传感器目录、按键唤醒节点标签。各项在新设备上的表现仍需反馈。
- Wi-Fi 请区分开关、扫描、连接、联网与熄屏重连。PNO 为可选项。USB 请区分充电、ADB、文件传输和 OTG。请在反馈中注明原系统、原槽位、复现步骤及脱敏日志。

## 历史验证范围

> **原机实测记录（2026-12-22，实装 `W16-ENFORCE` + `V25-ENFORCE` + `S04-SHADE47`，Android 17 QPR2 / ACK 6.18.65，SELinux Enforcing）**
>
> **已修复并真机验证**
> - `#48` F2FS：`/data` fstab 加标准 `check`（私有仓 `c5756ff`），121/121 模块 ID 一致、跨过历史复发窗口。
> - `#HALL` 霍尔传感器保护套（**V23-HALL**，已修复）：`sensors-multihal-hall-lid.patch` 在既有 sensors multihal 内通过 `/dev/uinput` 创建 `TB371FC Hall Lid Switch`（`EV_SW/SW_LID`），由 `bu52053nvx`（type 33171002）驱动；Pass 2 实测 **6 轮连续 SLEEP/WAKE**（合盖 `SW_LID=1 → SLEEP reason=lid_switch`；开盖 `SW_LID=0 → WAKE reason=WAKE_REASON_LID`）；`AVC_HALL=0`、零新增守护进程/零 root。**待机主主观体感确认及长时间 s2idle 深睡后开盖唤醒（未测）**。V23-HALL vendor `cd29371b…`。
> - **启动偶发黑屏挂死 / DRAM 吞吐坍塌**（W10-FINAL）：`0011`+`0012` 提前停掉 bootloader 遗留双 DSI continuous splash；`W09-HALT-EARLY` 30/30 + `W10-FINAL` 30/30 = 连续 60/60 轮 ACK→ACK 重启通过。
> - **W11-DEVFREQ**（`0013`，GPU devfreq 20 ms/45/12，10/10 重启通过）；**W12-POGOFIX**（`0014`，POGO 键盘离线误报/开机鼠标光标/误判硬键盘，实插键盘自动重绑验证通过）。
> - **V19-POWERV2 → V20-MESA2633 → V21-MESA2633-ADPF2**（PowerHAL V7+ADPF、Mesa 26.3.3、Vulkan 1.3.363/190 扩展、EGL 60 配置）；**V22-NOLAUNCHBLUR**（`config_enableAppLaunchBlur=false`，启动 jank 1.78%→0.33%/0.56%，SCRIM_FOUND=0）。
> - 早期已验：`#MEDIA32`、`#19` HEVC Main 硬编（V11，16/16 HEVC + 10/10 AVC）、`#23/#24` HDR/HDR10+/HWC04 420.0/0.323 nits/JamesDSP、`#17` EGL 10 位/Mesa、`#47` 通知栏内屏下拉（S04-SHADE47 6/6）、`#03/#07/#35/#34/#01/#26/#39/#40/#32` 等；P2 图形/多媒体与 P3 外设/硬件（除 `#HALL` 现已修复）已按机主意见暂结。
> - **SELinux Enforcing（W16-ENFORCE + V25-ENFORCE）**：真冷启动 `42.5 s` + 二次真实重启 `28.4 s` + 休眠/唤醒 `Enforcing` 全通过；`KDEVTMPFS_AVC=0`、零新增 tombstone（64→64）、303 项服务；`boot_a` `dbee83c3…`（31,686,656 B）、`vendor_a` `09c1218b…`（111,837,184 B）、`system_a` `79b9d64c…`（1,329,352,704 B）。
> - **对应历史发行版**：`v0.2.0-enforce-20261222`（镜像附件：W16-ENFORCE / V25-ENFORCE / S04-SHADE47 + 回退 W12-POGOFIX-v2 / V24-ENFORCE + dtbo/vbmeta/SHA256SUMS）。
>
> **仍开放 / 待现场或人工确认**
> - `#HALL`：机主日常开合盖体感、**长时间 s2idle 深睡后开盖唤醒**（未测）；`#47`：真实镜像投屏前/中/后三阶段人工复核（内屏下拉已通过）；`#08D`：无线 ADB 拔线长睡（>10–60 分钟）3 轮与耗电（短睡 W02+V12 已过）。
> - `#10C`：PPS/SMB1396 维持 `enable=N`（按机主要求暂停）；`#24` Widevine/受保护内容、4K120 等按 P2 暂结，不推定所有片源/DRM 等级；USB 3.x 直连超出范围。
> - SELinux V26 待补 8 条去重非 App `permissive=0` 拒绝（`vendor_tb_qseecomd dac_override`、`aconfigd_mainline metadata getattr`、`gpio-keys wakeup3`、`storaged sysfs`×2、`hal_fingerprint_default`/`mediaswcodec`/`system_server` 读 prop）——不影响当前 Enforcing 通过状态，不盲目放宽 `neverallow`。
> - `Launcher3` 未创建活跃 ADPF `HintSession`、`3×` 高频打断残留 `LAUNCHER_APP_CLOSE_TO_HOME` 超帧、历史 F2FS 受损两包等独立项保留；`#44` 长期稳定性 / `#46` 跨开发者复刻仍在推进。
>
> 详细证据与归档：[android-17 `docs/a17-20261222/README.md`](https://github.com/Qinyibo/TB371FC-Kernel-6.18/blob/android-17/docs/a17-20261222/README.md)、[W10-FINAL](https://github.com/Qinyibo/TB371FC-Kernel-6.18/blob/android-17/docs/a17-20261222-w10-final/README.md)、[P2/P3 增量（含 V23-HALL）](https://github.com/Qinyibo/TB371FC-Kernel-6.18/blob/android-17/docs/a17-20261222-p2p3/README.md)；W13–W16 过程记录在私有仓与交接文档 `HANDOFF-20261222.md`。
>
> ---
>
> **以下为 2026-12-17 历史清单（原样保留）**

状态说明：已验 = 真机验证通过；待推进 = 有分析/候选但仍需修复或现场验证；受阻 = 缺硬件/现场条件或专项授权/构建环境。

## 已验（2）

- `#MEDIA32` 32 位 mediaserver 崩溃 — 已修复并验证：64 位 `mediaserver64` 稳定运行，静默 H.264 解码通过。
- `#32` POGO 键盘 — 打字与触控板已验证；合盖见 `#HALL`。

## 待推进（23）

- `#48` 启动约 1.5 小时后 F2FS CP Error 导致 `/data` 写入 EIO、Zygote 崩溃循环停在启动动画 — **当前最严重问题，仍在处理中**。
- `#04` QMP 初始化超时和 PIPE 时钟重复关闭 — QMP01 当前已验证；带坞 DP 首错复测待条件。
- `#01` 电脑向平板传大文件时停传 — LPM02 隔离候选，未刷入；需安全现场对照。
- `#03` 拔坞后有线 ADB 偶发不能自动恢复 — DWC3 诊断补丁已留，未上机。
- `#36` HDMI 完整能力和持续热插拔 — v2 隔离候选，未编译上机。
- `#05` 拔坞或接回电脑附近异常重启 — 缺同轮决定性日志/复位源证据。
- `#02` 视频与坞内 USB Hub 共存 — 缺带坞安全现场连续取证。
- `#06` 电脑直连能传数据，偶发供电离线 — 缺现场 Vbus/APSD 单变量数据。
- `#07` 电源键偶发无法唤醒 — 缺异常窗同步物理短按全链路证据。
- `#09` 正常关机、闪烁光标与离线充电 UI — 根因未现场分流。
- `#10` 充电兼容、错误限流与 PPS 保护 — v2 隔离候选就绪未上机；SMB1396 充电泵保持禁用。
- `#08` 无线网络间歇失联与自动找回 — 缺自然异常/深睡/全新默认验证。
- `#43` 异常重启后没有上一次的末期记录（持久日志缺失）。
- `#18` 内存与休眠调度 — 缺运行时压力与 s2idle 验收。
- `#19` HEVC 硬编码没有进入正式服务。
- `#20` Venus 首次固件 fatal 与恢复。
- `#21` 4K 高帧率真实播放上限。
- `#22` 第三方播放器和跑分视频卡顿。
- `#23` 内屏仍为 SDR。
- `#24` HDR10+ 和加密内容。
- `#37` 当前内核、模块和镜像运行时配套 — 缺完整同启动只读快照。
- `#39` 未裁定的内核配置和模块。
- `#40` Vendor 原生服务与旧路径残留。
- `#41` 4 KiB 在机与 16 KiB 兼容边界。

## 受阻（26）

- `#47` 横屏左右两边都不能下拉 — 候选修改 `InputDispatcher`，需 framework/系统构建与专项授权。
- `#HALL` 键盘合盖与输入注册。
- `#APEX` bootstrap-apexd-failed 启动异常。
- `#11` 最近任务中部横滑晚呈现。
- `#12` 最近任务左右到头回弹无法接管。
- `#13` 应用启动动画顿挫和疑似位置跳变。
- `#14` 游戏和大型应用持续性能。
- `#15` 显示侧 SMMU 成组错误。
- `#16` 高刷设置入口和应用切换策略。
- `#17` OpenGL ES 与 Vulkan 能力边界。
- `#25` 前后摄完整体验。
- `#26` 闪光灯模块类型读取失败。
- `#27` A17 人脸识别。
- `#28` USB-C 音频。
- `#29` 蓝牙 A2DP、HID 与长稳。
- `#30` microSD、exFAT 和恢复。
- `#31` 手写笔。
- `#33` 直连电脑仍未协商 SuperSpeed。
- `#34` MTP 与 PTP 的实际文件交换。
- `#35` USB 网络共享。
- `#38` 同源全量构建。
- `#42` SELinux 正式收口。
- `#44` 长期稳定性与待机。
- `#45` A/B 更新、成功标记与回滚。
- `#46` 跨开发者复刻。

（共 51 项：已验 2、待推进 23、受阻 26；全部技术分析与证据文本见归档仓库与各分支文档。）
