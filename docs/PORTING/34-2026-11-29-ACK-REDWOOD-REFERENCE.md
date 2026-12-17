# ACK / Redwood 6.18 参考评估

日期：2026-11-29。此记录用于决定 SM8250 TB371FC 是否应以 Android Common Kernel (ACK) 为 Android 内核基线，并审查 Redwood 项目的具体移植经验。未从参考仓库复制或 cherry-pick 代码。

## 结论

对 Android 产品来说，ACK 是应认真评估的基线：它包含 Android 所需的 GKI/KMI、vendor hook 和 Android 内核集成。选择分支时仍需对齐 Android 版本、SoC 支持和设备配置。LineageOS 23 当前目标是 Android 16；官方 kernel/common 在本次检查可见 `android16-6.12` / `android16-6.12-lts` 和 `android17-6.18` / `android17-6.18-lts` 分支，而非 Android 16 对应的 6.18 分支。[Android 16 6.12](https://android.googlesource.com/kernel/common/%2B/refs/heads/android16-6.12) · [Android 17 6.18 LTS](https://android.googlesource.com/kernel/common/%2B/refs/heads/android17-6.18-lts)

当前 TB371FC 以 Linux stable 6.18.64 构建；同一内核已真机跑通双 DSI 显示、背光、触控事件、GPU、Wi-Fi 扫描和诊断启动。换到 ACK android17-6.18 会同时改变内核基线、Android 补丁、模块 ABI 与 Qualcomm SoC 适配，不能当成纯粹切换分支，也不能视为 LineageOS 23 的直接匹配。ACK 值得做独立、可回退的对照，不宜在正在缩小的 Android 启动/USB 故障上混入多个变量。

## Redwood 项目的可复用部分

参考仓库目标是 Redmi Note 12 Pro 5G / POCO X5 Pro 5G 的 SM7325（yupik），以 ACK `android17-6.18` 为基底，并另合入 `android17-6.18-lts` 和 Qualcomm lahaina/yupik 驱动；它不是通用 ACK 原样可用的配置，也不是 SM8250 板级树。[内核说明](https://github.com/suvojeet-sengupta/redwood-6.18-kernel) · [设备树与移植状态](https://github.com/suvojeet-sengupta/redwood-6.18-devicetrees)

优先审查的具体记录：

- SMMU 页表域大小与 reserved IOVA 区域修正；作者报告 Wi-Fi 固件访问保留 IOVA 超界时崩溃。
- `IOMMU_IO_PGTABLE_FAST` 与 Qualcomm fastmap DMA 路径；作者报告缺少后 UFS DMA 读到旧数据，影响 odex/dex2oat。需要对照 TB371FC 的 SM8250 IOMMU、UFS DMA 路径和实际配置，再设计单变量真机测试。当前 Android system/vendor/data 都从 RAM loop 启动，实体 UFS 只读，故这条记录不是目前 CDC 写超时或 Android init 停止的直接解释。
- SMMU unmap 的 TLB 失效及其暂时使用严格同步刷新的差异。
- 该项目记录的 USB 修复是 UCSI 在 RX worker 外处理 connector change。TB371FC 当前排查的是 USB device gadget 的 CDC ACM / NCM 大块传输；二者不等价，不能据此认定 Redwood 已修复 CDC 写超时。

上述经验有助于检查 6.18 Qualcomm 移植缺口，但 SM7325 和 SM8250 的 IOMMU/SoC 资源、固件、SMMU 流映射及 UFS DMA 拓扑需逐项核实。不得只因 config 符号名称相同就跨平台照搬补丁。

## 与 test-032 / test-033 的关系

test-032 的三份 Android RAM 镜像经 NCM 传输和板端哈希通过，随后卸载 NCM；Android init 到达 `earlyBootEnded` 服务启动，ADB 仍未枚举。test-033 只用 CDC；system 与 vendor 板端哈希通过，但 data 传输期间 Windows 串口写入超时，尚未进入 Android。两轮合起来说明：NCM 是当前更可靠的 RAM 镜像传输通道，CDC-only 大文件路径确实不稳定；还没有证据证明某个 ACK USB 补丁能解决这个故障。

## 迁移时机与工作计划

**当前启动基线**。060 已通过 microSD 启动，在 update_verifier 等待 Boot Control。062 验证 RAM 后端的 /misc，随后启动 Zygote、SurfaceFlinger 和 adbd，已看到原厂 QTI Composer 段错误和主线 configfs 对 UDC none 返回 EBUSY。063 回移 Android 通用内核的 UDC 解绑行为，先推进认证 ADB 和开源原生桌面。[最新真机进度](33-2026-11-29-LOS23-PERMISSIVE-WATCHDOG.md) · [ACK USB 实现](https://github.com/aosp-mirror/kernel_common/blob/android17-6.18/drivers/usb/gadget/configfs.c)

1. 眼下用 6.18.64 完成 ADB、稳定 Zygote / system_server / SurfaceFlinger、sys.boot_completed=1、可见桌面和触控。归档可重复启动的 Image、DTB、模块、Android 载荷与回 Fastboot 证据。源码准备可并行。核对 SM8250 设备树与保留内存、GPIO28–31 和 PDC、UFS/SDCC2、USB、显示/触控、GPU、Wi-Fi、电源、看门狗及回退。
2. 迁移主目标为官方 ACK 6.18（android17-6.18 或 android17-6.18-lts）。在独立 worktree 固定官方提交、工具链与板级补丁。首轮保留现有 LineageOS 23 载荷，仅用于对照内核差异，单独记录证据。待 ACK 6.18 硬件路径稳定，再独立切换并验收官方匹配的 Android 17 用户态。android16-6.12 作为 LineageOS 23 的官方匹配对照或备选。[AOSP 平台与内核兼容矩阵](https://source.android.com/docs/core/architecture/kernel/android-common)
3. 自用 TB371FC 基线使用设备配置和同构建模块。暂不要求 gki_defconfig、GKI 认证或稳定 KMI 承诺。按照实际配置记录 Module.symvers、vermagic、Image、DTB 和模块 SHA-256。ACK 已有的通用功能沿用上游实现。诊断用的 RAM misc、抽样校验和附加日志保持可选。[AOSP 稳定 KMI 的适用条件](https://source.android.com/docs/core/architecture/kernel/stable-kmi)
4. ACK 真机对照验收两次独立启动，检查认证 ADB、桌面、双半屏及亮度、实际触控、存储、联网和同机 Fastboot。留存 6.18.64 可启动基线和同机回退。验收后才将 ACK 设为持续开发基座，跟进对应维护分支的安全更新，并复验受影响链路。

### 已有 ACK 资产

研究仓库的 `exp/android16-6.12` 已保存 `c09f273` 与之前的 USB2、UFS、CPU/thermal、SPI 触控构建记录。锁定 manifest 使用 `kernel/common@14d40582269013a9bc6df12b2479da18f27e3d33`。旧诊断记录为 BUILD_ONLY，且依赖当时尚未验证的 fastboot boot 路径。复用源码及配置证据时换用同机已验证的 R108 两阶段 recovery_a 路径。[现有 ACK 研究分支](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/tree/c09f2734e3d7eb74d4f5e4145d576ed302607e89)

北京时间 2026-11-29 的官方远端快照为 `android16-6.12@5a9b268fa91d4a7dd6501b35be8cd969e4cff1fd`、`android16-6.12-lts@2b5d34ceceb6f9055905f60332e737525ef2bf8d`、`android17-6.18@531718cea1e32dd7cc6c91731f0f6a07c8aae153`、`android17-6.18-lts@c22205f6c5bc5c483d45ffd8d39340a505976a2a`。这些提交用于离线差异审计，正式候选以迁移时重新核对并记录的提交为准。
