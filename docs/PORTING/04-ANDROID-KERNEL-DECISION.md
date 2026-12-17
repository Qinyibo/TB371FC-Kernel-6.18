# Android 内核与 ROM 组合决策

2026-11-20 初筛。当前端先用已取得的镜像、历史记录和源码做离线比对。

| system 与 vendor 组合 | boot / 内核 | 当前处理 |
| --- | --- | --- |
| 历史 ColorOS 16 R5 / Lenovo 衍生 vendor（API 30、FCM 5） | boot v2 + R108 KB50 4.19 + 同代 DTBO | 正对照。历史记录支持已启动，R5 清单仍明确保留整体验证范围 |
| OriginOS iter35 历史样本（system Android 16 / SDK 36，vendor API 30、FCM 5） | boot v2 + 独立 vendor/odm 镜像 + 同一候选 DTBO 哈希 | 继续离线比对。记录中出现的同型号运行结果只绑定到其具体镜像 |
| Linux 用户空间 / TB371FC DTS | Linux Stable 6.18.64 | 独立硬件研究线，可先评估设备树、平台和驱动 |
| Android 16 + 与设备匹配的 vendor | `android16-6.12` | 官方版本方向。先核对 legacy boot v2、DTB、ramdisk、模块 ABI、VINTF 和闭源 HAL |
| Android 17 + 与设备匹配的 vendor | `android17-6.18` | 官方版本方向。需先取得 Android 17 实际 system 与 vendor 组合 |
| Android 16 + `android17-6.18` | Android 17 ACK | 从常规集成候选排除。AOSP 的支持矩阵列出 Android 17 起支持此分支 |
| 原 R108 vendor 模块直接用于 6.12/6.18 | 原 4.19 vermagic 和 modversions | 排除直接复用，待选定源码、配置及目标模块构建方式 |
| 原样套用需要独立 `vendor_boot`/`init_boot` 的镜像布局 | Android GKI 常见镜像布局 | R5 历史布局无对应分区。先验证现有 boot v2 布局的板级启动方案 |

R5 与 OriginOS iter35 的 kernel、嵌入 DTB 和独立 DTBO 文件分别一致，ramdisk、system、vendor 和 odm 不同。两个样本的八个已声明加载的 vendor 模块和 ramdisk 内的 `fstab.qcom` 逐一哈希一致，`init` 不同。差别进一步定位到不同首阶段入口与相同的基础 init，抽查的 VINTF 与关键 HAL 文件也相同。两份 vendor CIL 不同。下一步用 system/vendor/odm 配套矩阵与策略确定候选组合。见[首阶段与厂商接口对照](../../evidence/android/2026-11-20-init-vintf-selinux.md)。R5 图形库中已有 KGSL 接口痕迹，DRM/MSM 与现有闭源图形栈的兼容性单独验证。

AOSP 的矩阵说明平台和 ACK 分支的官方支持范围。TB371FC 的厂商模块、内核符号和闭源用户态接口要单独证明。当前移植中的 ROM 尚未绑定到具体样本，Android 集成分支保留条件选择。参见 [AOSP Android Common Kernel 兼容矩阵](https://source.android.com/docs/core/architecture/kernel/android-common#compatibility-matrix)。

[ACK KMI/VINTF 初筛](../../evidence/android/2026-11-20-ack-kmi-vintf.md)显示，Android 16 ARM64 GKI 清单覆盖 429 项旧模块符号中的 266 项。OriginOS iter35 的 framework 包含 FCM 202504 的 6.12 项，具体 kernel release、配置与 HAL 匹配须对选定候选运行检查。

已从存档 fstab 确认两个 Android 16 样本的首阶段 ext4、逻辑分区与 AVB，以及 `/data` 的 F2FS 与文件加密。ACK GKI defconfig 声明所需的 Device Mapper、DM Verity、F2FS 和文件加密配置。见[构建输入与首阶段存储](../../evidence/android/2026-11-20-ack-build-inputs-boot-storage.md)。

离线证据见[镜像核对](../../evidence/android/2026-11-20-offline-image-audit.md)。
