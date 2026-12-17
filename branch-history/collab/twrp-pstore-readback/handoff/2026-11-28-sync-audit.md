# 2026-11-28 开发归档与复现

## 分支与源码

GitHub `exp/linux618-source-rebuild` 的 `73193d6ae3634d133242b605c21ac4bf006f31e2` 是云端天马、触控、Adreno 和 Android 探针的项目输入。协作分支在 `2bf9253` 时尚未包含该分支的 `ee569e1`、`6692520`、`73193d6` 三个历史提交。三笔分别保存天马显示、Adreno/QCA6390，以及剩余的会话工具和证据。使用其固定 Git 树复查历史实验。 [上游源码树](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/tree/73193d6ae3634d133242b605c21ac4bf006f31e2)

`exp/native-display-6.18` 的 `9ae8564` 已包含于协作分支历史。GitHub 的 `exp/android16-6.12` 为 `c09f273`，本次追踪的是 6.18。SSH 上的 Linux 源码树以 detached HEAD 构建，新增源码差异来自工作树和暂存区。云端 QEMU 基线是 `cyjin-yl/qemu-tb371fc` 的 `efa5fff5a8d596cac0fe84f648cefeea25ae2f73`，LOS 板级改动见 [QEMU 补丁目录](../scripts/los23/qemu/)。

- [UFS 有效源码补丁](../patches/archive/2026-11-28/ufs-effective.patch) 和 [天马、触控、Adreno 有效源码补丁](../patches/archive/2026-11-28/tianma-effective.patch) 分别还原两套云端源码。每套从干净 Linux Stable `fd7cfd39c88596fec816639ad83cbf3e9d316372` 单独应用一个补丁。两个整合补丁含共同内容，应分别使用。两份均通过该基线的 `git apply --cached --check`。
- 原始分步补丁及配置片段用 [UFS 输入清单](../configs/archive/2026-11-28/ufs/inputs.sha256) 和 [天马输入清单](../configs/archive/2026-11-28/tianma/inputs.sha256) 的行序。清单中的绝对路径是历史云端路径，文件名和哈希可在项目及固定上游提交中交叉核对。内存 DTSI 从本机实测 FDT 和 iomem 计算，审计、有效配置和构建哈希见 [配置归档](../configs/archive/2026-11-28/)。
- [板级构建及测试脚本](../scripts/los23/board/) 包含触控取证、显示测试、GPU 设备树构建、打包和渲染测试。[LOS 复现入口](../scripts/los23/README.md) 链接到 Android 首阶段、CDC/Fastboot、QEMU 及 vendor 记录。

## 云端环境和输入

历史运行环境为 Ubuntu 22.04.5、Linux 5.15.0-161、XFS、Clang/LLD 21.1.8、AArch64 GCC 12.3.0 和 ccache 4.5.1。源码构建用 `ARCH=arm64`、`LLVM=/usr/lib/llvm-21/bin/`，时间戳和打包参数见 [构建脚本](../scripts/build-tb371fc-linux618-source.sh)。保持相同内核基线、工具链和有效配置时可复用独立的 `O=` 输出目录。触控和 Adreno 轮次沿用天马的 Image 与配置，仅增量重建目标 DTB。跨目录可保留 ccache，使用 `CC="ccache clang"` 显式选择，切换配置或工具链时创建独立的输出目录。

- [LOS GSI 来源](../evidence/2026-11-28/firststage/source-url.txt)、[输入校验值](../evidence/2026-11-28/firststage/SHA256SUMS) 和 [解包后的镜像审计](../evidence/2026-11-28/firststage/los-system-audit.txt)。获取对应 7z 后用 `7z x` 解包至实验目录的 `los-input/extracted/`。
- [4.19 vendor 来源](../evidence/2026-11-28/los-4.19-sources.md) 记录发布标签与校验值。将合法取得的 EROFS 输入放在首阶段运行目录的 `vendor-b-audit/vendor-b-final-erofs.img`。C17 对照从同机型原始 `super` 用 `lpunpack` 提取 `vendor_a`、`odm_a`，见 [C17 输入记录](../evidence/2026-11-28/firststage/c17-vendor-input.txt)。
- 天马触控和 Adreno 的配套固件需通过合法来源获取。将固件放入实验目录的 `firmware/` 后按 [Adreno 固件哈希](../evidence/2026-11-28/adreno/candidate/firmware.sha256) 以及上游的 [固件文件清单脚本](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/blob/73193d6ae3634d133242b605c21ac4bf006f31e2/scripts/tb371fc-adreno-firmware-files.sh) 核验。R108 载体和分区恢复输入须用测试设备授权取得的副本，具体打包参数见 [R108 脚本](../scripts/build-tb371fc-r108-recovery-load-check.sh)。原始厂商输入的授权和取得途径仍决定能否完整复刻历史镜像。

## 验证范围与阻塞

以下本地实机记录均属于匿名设备 `device01`，日期为 2026-11-28（北京时间）。实际操作时刻以归档日志为准，缺失时为 `UNKNOWN`。上游的设备证据以其独立记录为准。

| 轮次 | 级别与已验证范围 | 未验证项目与下一步 |
| --- | --- | --- |
| [A 档 UFS 与 CDC](../evidence/2026-11-28/ufs-cdc/summary.md) | DEVICE_VERIFIED，6.18.64 诊断内核、六个 UFS LUN、完整 CDC 报告 | Android 启动。继续沿已有 Android 探针验收。 |
| [天马显示](../evidence/2026-11-28/tianma/summary.md) | DEVICE_VERIFIED，2944×1840@120 Hz 彩条读回和双背光 | Android 图形链路和屏幕两半的独立记录。 |
| [天马触控](../evidence/2026-11-28/touch/summary.md) | DEVICE_VERIFIED，Novatek SPI 固件加载和 evdev 事件 | 坐标校准、休眠恢复和 Android 输入。 |
| [Adreno 650](../evidence/2026-11-28/adreno/summary.md) | DEVICE_VERIFIED，FD650 GLES 红绿像素读回 | GPU 电源、Android 图形链路。 |
| [A 档 QEMU](../evidence/2026-11-28/qemu-a/summary.md) | QEMU_VERIFIED，生成设备树下的诊断报告 | 板级 DTB 轮次的报告收尾、Android 框架。 |
| [LOS 真机 006–008](2026-11-28-los23-native.md) | PARTIAL，007 已切根并进入策略加载。008 到达只读锁定和首个 CDC 镜像请求。 | 重启现有 008 候选，以修正后的采集器取得策略加载后的首个状态。 |
| [LOS QEMU 022](../evidence/2026-11-28/qemu-022-excerpt.txt) | PARTIAL，netd 和 Zygote 启动，Zygote 随后收到 SIGKILL。 | 确认真正退出的进程和信号发送方，当前缺少框架启动完成证据。 |
| [C17/GSI 策略](../evidence/2026-11-28/firststage/c17-input/policy/compile.log) | BLOCKED，缺失 `atlasservice` 声明。4.19 vendor B 的同类合编已通过。 | 对 vendor B 完整运行 `checkvintf`，核实 HAL 兼容性。 |

归档后的脚本使用匿名目录后缀 `-device01-73193d6`。复用历史云端缓存时，将脚本所需的匿名目录映射到自己的实际运行目录。主机脚本通过 `TB371FC_DEVICE_SERIAL` 读取本机选定的设备序列号，录入值保存在操作者环境中。UFS 与板级源码补丁的可应用性已验证。厂商输入、早期运行环境和整机镜像仍需独立准备，尚未在全新工作区完成端到端复现。
