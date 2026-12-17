# Android 内核与 ROM 组合决策

2026-11-20。选定曾在 TB371FC 启动的 **ColorOS 16 v27 / R108 KB50 R5** 作为 Android 16 集成基线。以完整 R5 的 `system`、`system_ext`、`product`、`vendor`、`odm` 和原 #50 boot 建立对照。实验候选优先用 `android16-6.12`，在同一套 Android 用户空间中逐项验证内核变更。

| system 与 vendor 组合 | boot / 内核 | 当前处理 |
| --- | --- | --- |
| ColorOS 16 R5 / Lenovo 衍生 vendor（API 30、FCM 5） | boot v2 + R108 KB50 4.19 + 设备原有 DTBO | Android 集成基线。历史记录支持 R5 启动和部分功能验证 |
| OriginOS iter35 历史样本（system Android 16 / SDK 36，vendor API 30、FCM 5） | boot v2 + 独立 vendor/odm 镜像 + 同一候选 DTBO 哈希 | 离线接口对照；保留该组合自己的实测记录 |
| Linux 用户空间 / TB371FC DTS | Linux Stable 6.18.64 | 独立硬件研究线，可先评估设备树、平台和驱动 |
| Android 16 + 与设备匹配的 vendor | `android16-6.12` | 官方版本方向。先核对 legacy boot v2、DTB、ramdisk、模块 ABI、VINTF 和闭源 HAL |
| Android 17 + 与设备匹配的 vendor | `android17-6.18` | 官方版本方向。需先取得 Android 17 实际 system 与 vendor 组合 |
| Android 16 + `android17-6.18` | Android 17 ACK | 从常规集成候选排除。AOSP 的支持矩阵列出 Android 17 起支持此分支 |
| 原 R108 vendor 模块直接用于 6.12/6.18 | 原 4.19 vermagic 和 modversions | 排除直接复用，待选定源码、配置及目标模块构建方式 |
| 原样套用需要独立 `vendor_boot`/`init_boot` 的镜像布局 | Android GKI 常见镜像布局 | R5 历史布局无对应分区。先验证现有 boot v2 布局的板级启动方案 |

## R5 来源与本地复核

本地整包 `ColorOS16_TB371FC_v27_r108_KB50_20261112_R5_CANDIDATE.zip` 为 7,460,676,276 B，重新计算的 SHA256 为 `1cea5ee53f162254481eea7557ace17d04d86ef700c2cb6b5eb7b33ad2d4a326`，与原归档一致。ZIP 有 385 个 `super` 稀疏分片，包内 `boot_a.img`、`vbmeta_a.img`、`vbmeta_system_a.img` 的 SHA256 逐一匹配发布清单。旧内核为 `4.19.325-perf+ #50`，ROM 标识为 `OPD2413_16.0.0.210(CN01)`。原清刷包使用 A 槽并清空数据，保留设备上的 DTBO 和 bootloader。部署前需核对设备当前组合。参见 [R5 归档与实机反馈](https://github.com/Qinyibo/TB371FC-ColorOS16/blob/0ab807e9fcbedff589fe9261ed204dc6103e5b9d/rom-build/release-v27-r108-KB50-R5/INDEX.md)与[发布清单](https://github.com/Qinyibo/TB371FC-ColorOS16/blob/0ab807e9fcbedff589fe9261ed204dc6103e5b9d/rom-build/release-v27-r108-KB50-R5/manifest.json)。

| 已上传的记录 | 在实验分支的用途 |
| --- | --- |
| [R108 #50 源码和构建溯源](https://github.com/Qinyibo/TB371FC-Kernel-Modernization/blob/ce77dff2d8c71667e0dad4e5bef5656c88d16842/K0-PROVENANCE.md) | 以 R5 清单里的 `.config` 和 `Module.symvers` 哈希交叉确认对应的内核，追查原驱动初始化与板级时序 |
| [r107 黑屏与供电排查](https://github.com/Qinyibo/TB371FC-ColorOS16/blob/0ab807e9fcbedff589fe9261ed204dc6103e5b9d/docs/black-screen-handoff-20261103.md)、[wake-r4 实机记录](https://github.com/Qinyibo/TB371FC-ColorOS16/blob/0ab807e9fcbedff589fe9261ed204dc6103e5b9d/docs/wake-hardreset-r4.md) | 为显示、触控和待机回归分别记录固件 INIT、REK 就绪和实际触摸事件；供电归属的假设需实测 |
| [干净母包重适配记录](https://github.com/Qinyibo/tb371fc-coloros16-rebase/tree/9ec0c0f5aebbafa93f918fe879941f25049c8878/wifi-compat) | 提供 Wi-Fi 固件及 HAL 的排查入口，实际集成仍用 R5 的配套厂商镜像 |

## 真机验证顺序

1. 第一轮用[USB2 诊断镜像](../../evidence/android/2026-11-20-ack16-tb371fc-diagnostic-boot.md)尝试一次内存启动。可保留现有 ROM。看到主机 USB 串口上的 `TB371FC-ACK16-DIAG` 和在线 CPU 列表即获得内核入口和 USB 的首个运行证据。该变体关闭 UFS，Android、显示和 ADB 留在后续验证。若 bootloader 拒绝，保留原始错误并结束本轮启动尝试。
2. 进入 Android 集成前，用原 #50 boot 确认 R5 可启动，并记录同一设备的显示刷帧、触控事件、在线 CPU 和温度区、GPU 渲染器、USB/ADB、Wi-Fi 扫描连接与传输。设备若已运行匹配的 R5，可直接用它做对照。
3. 在同一套 R5 system/vendor/odm 上试可回退的候选，每次只改动一组可独立定位的接口。先看存储、首阶段 init 和 ADB，再依次验收显示、触控、CPU 与温控、GPU 硬件渲染、Wi-Fi。真机启动或写入须获得用户明确授权，验证级别绑定具体产物和日志。

## 待解决的接口

R5 与 OriginOS iter35 的 kernel、嵌入 DTB 和独立 DTBO 文件分别一致，ramdisk、system、vendor 和 odm 不同。两个样本的八个已声明加载的 vendor 模块和 ramdisk 内的 `fstab.qcom` 逐一哈希一致，`init` 不同。抽查的 VINTF 与关键 HAL 文件也相同，两份 vendor CIL 不同。R5 图形库中已有 KGSL 接口痕迹，DRM/MSM 与现有闭源图形栈的兼容性单独验证。见[首阶段与厂商接口对照](../../evidence/android/2026-11-20-init-vintf-selinux.md)。

AOSP 的矩阵说明平台和 ACK 分支的官方支持范围。TB371FC 的厂商模块、内核符号和闭源用户态接口要单独证明。参见 [AOSP Android Common Kernel 兼容矩阵](https://source.android.com/docs/core/architecture/kernel/android-common#compatibility-matrix)。

[ACK KMI/VINTF 初筛](../../evidence/android/2026-11-20-ack-kmi-vintf.md)显示，Android 16 ARM64 GKI 清单覆盖 429 项旧模块符号中的 266 项。OriginOS iter35 的 framework 包含 FCM 202504 的 6.12 项，具体 kernel release、配置与 HAL 匹配须对选定候选运行检查。

已从存档 fstab 确认两个 Android 16 样本的首阶段 ext4、逻辑分区与 AVB，以及 `/data` 的 F2FS 与文件加密。ACK GKI defconfig 声明所需的 Device Mapper、DM Verity、F2FS 和文件加密配置。见[构建输入与首阶段存储](../../evidence/android/2026-11-20-ack-build-inputs-boot-storage.md)。

离线证据见[镜像核对](../../evidence/android/2026-11-20-offline-image-audit.md)。
