# TB371FC 与 ColorOS 17 兼容性矩阵

审计基准为 2026-12-12 的 `OPD2413_17.0.0.103(CN01)` OTA 和冻结的 TB371FC ACK 6.18.65 底座。

| 层次 | 目标包实际输入 | TB371FC 可复用输入 | 当前判断 |
| --- | --- | --- | --- |
| Android 系统 | Android 17，SDK 37，`qssi-user`，构建 `CP2A.260605.016` | 由 TB371FC 的系统适配层提供设备覆盖 | 可作为用户空间移植输入 |
| system 设备标识 | `oplus/ossi/ossi` | TB371FC 设备标识和 product 配置 | 必须替换设备属性 |
| SoC 与设备族 | `SM8750`、`OPSM8750` | Snapdragon 870、SM8250、TB371FC | 不兼容 |
| 原厂内核 | 6.6.118 | ACK 6.18.65 | 不复用目标内核 |
| vendor VINTF | target-level 202404，Gatekeeper AIDL | TB371FC 已验证 Gatekeeper/QSEECom 输入 | 逐项合并接口 |
| system VINTF | 202404、202504、202604、Android 17 矩阵并存 | TB371FC 自有 manifest 与矩阵 | 需要生成 TB371FC 专用组合 |
| vendor HAL | Oplus/Qualcomm `sun`、`tuna`、`kera` 组件 | TB371FC 已验证显示、音频、媒体、相机和传感器 HAL | 目标硬件 HAL 不复用 |
| 图形 | 目标包面向 SM8750 图形栈 | Mesa FD650 与 TB371FC DRM/KGSL 底座 | 需要 TB371FC 图形适配 |
| 媒体 | 目标包含 QTI C2 服务配置 | TB371FC Codec2 DMA-BUF 修复和 1b5ce456 运行库 | 保留 TB371FC 媒体实现，适配服务接口 |
| 文件系统 | system/vendor/odm/product 多为 EROFS，vendor_dlkm 为 ext4 | TB371FC 物理 UFS 和既有分区组合 | 不能照搬目标分区布局 |
| 启动流程 | boot v4、vendor_boot v4、init_boot、多个 `my_*` 逻辑分区 | TB371FC 普通 `boot_a`、`dtbo_a`、物理 UFS super | 只提取 ramdisk 配置作为参考 |
| SELinux | Android 17 platform policy 与 vendor policy 分层 | TB371FC 已验证 policy 和服务上下文 | 需要重新生成兼容策略 |
| Oplus 专属服务 | camera、性能、电源、投屏、传感器等服务配置 | TB371FC 对应硬件服务有限 | 按服务逐项裁剪和替换 |

## 已识别的硬件服务入口

目标 `vendor/etc/init/` 注册了 Qualcomm/Oplus 硬件服务，包括 Gatekeeper、KeyMint、health、power、thermal、USB、Wi-Fi、camera provider、显示 allocator/composer/color/demura、lights、perf2、sensors、audio ADSP、C2 media、Venus 相关服务、QSEECom、DSP、WFD/HDCP 和多项 QSPA/QSPM 服务。这些 rc 文件只能用于接口和启动顺序参考，服务二进制与依赖库面向 `SM8750`，不能直接放入 TB371FC vendor。

system framework manifest 还声明了 Oplus 的 `commondcs`、`hummingbird`、`oplusSensor`、`osense.client` 和 `urcc` AIDL HAL，以及 Qualcomm systemhelper、qccsyshal 和 Wi-Fi keystore HIDL HAL。TB371FC 适配需要先确认这些服务是否被 ColorOS framework 强制调用，再决定复用、实现兼容服务或从 framework 配置中有证据地裁剪。

## 当前可进入适配层的内容

- Android 17 的 system framework、APEX、权限 XML 和非硬件应用资源。
- Oplus framework 服务的接口定义和不依赖 SM8750 的配置。
- system 侧 VINTF 版本矩阵作为生成 TB371FC 兼容矩阵的参考。
- Oplus overlayfs、`my_*` 分区覆盖机制的行为模型，不能直接照搬挂载目标。

## 当前必须由 TB371FC 提供的内容

- kernel、DTB/DTBO、boot 和 vendor_boot 的硬件部分。
- GPU、显示、触控、音频、相机、Venus、蓝牙、Wi-Fi、传感器和电源 HAL。
- vendor_dlkm、固件、QSEECom、Goodix TA、QS 音频组件和 Codec2 运行库。
- 物理 UFS 分区布局、fstab、AVB 链和 SELinux 设备策略。

该矩阵用于约束后续适配，目标包中的设备专属二进制不会因为能从 OTA 提取就被纳入 TB371FC 构建。

首阶段挂载、FCM 5 与 VNDK 30、SELinux 编译结果以及 ELF 样本见 [2026-12-12 启动接口对照](2026-12-12-boot-interfaces.md)。
