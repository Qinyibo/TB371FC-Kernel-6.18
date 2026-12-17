# TB371FC 第三方系统移植基线

本分支从 `collab/ack618-usb-bugfix` 的提交 `979d8de22826dbc33b22b85828ae4cda54898ce5` 创建。目标是把已经在 TB371FC 实机上工作的 ACK 6.18.65 硬件修复整理为可复用的底层基线，供其他 Android 第三方系统移植使用。

## 保留为通用底层的内容

- ACK 6.18.65 内核、TB371FC 设备树和普通 `boot_a` 启动链路。
- 原生 UFS、8 GiB 内存、显示、GPU、背光、刷新率、电源、充电和温控修复。
- USB ADB、UFS、PMIC、RTC、Wi-Fi、蓝牙控制器、传感器、自动旋转、POGO 键盘/触控板和 AP500U 手写笔相关内核与设备树修复。
- Goodix 指纹所需的 QSEECom、SG、指纹驱动和 Gatekeeper 输入，前提是目标系统提供兼容的 TEE/Gatekeeper 用户空间。
- S5K4H7、HI1339、GT9772、CAMSS、CCI 和闪光灯相关内核与设备树修复，前提是目标系统提供兼容的相机 HAL。
- Venus 内核驱动和 DMA-BUF/IOMMU 修复，前提是目标系统提供匹配的 Venus 固件与媒体用户空间。

## 必须从 LOS 适配层拆出的内容

- `scripts/los23/native/pack-ack618-ufs-cloud.sh` 中的 LineageOS 产品路径、GSI 产品名、Soong 图、Aperture、TrebleDroid 和 LOS 专属 init/vendor 文件。
- Android 用户空间 HAL、VINTF、SELinux、init、Codec2、相机服务和蓝牙 AIDL 服务。它们改为按目标系统单独实现或适配。
- `configs/los23/` 下的产品构建配置。通用内核配置应迁移到独立的 `configs/tb371fc/`，目标系统只覆盖必要的 Android ABI 选项。
- 证据和脚本中只服务于 LineageOS 的命令、包名、产品名和路径。

## 迁移规则

1. 先保持内核、设备树和固件输入不变，只替换用户空间适配层。
2. 每个目标系统建立独立的 `os/<name>/` 目录，保存 init、fstab、VINTF、SELinux、HAL 和打包入口。
3. 通用底层产物使用固定命名和 SHA-256。目标系统产物不得覆盖通用基线。
4. 只有在目标系统实机验证通过后，才能把对应功能标记为 `DEVICE_VERIFIED`。驱动加载、HAL 枚举或软件解码不能替代硬件验证。
5. 极度依赖 LOS 的修复保留为目标系统适配项，并在报告中明确依赖原因，不回写通用内核。

## 当前已知边界

- 2026-12-12 的新 UFS 候选在实机上发生黑屏循环重启，不能作为冻结基准。
- 当前可启动历史镜像仍是硬件验证参考，不能据此宣称新候选已通过验收。
- 完整 Venus `venus.mdt` 私有输入尚未恢复。
- QS 音频用户空间和树外输入需要单独归档。扬声器实测按用户要求跳过。

## 第一阶段工作项

- 从打包脚本提取通用内核、DTB、DTBO、模块和固件阶段。
- 将 LOS 专属用户空间动作移入 `os/lineage/` 兼容层，保留等价的目标系统接口。
- 为至少一个非 LOS Android 系统建立最小打包入口，并使用相同的内核 ABI、设备树和模块集合。
- 为每个硬件功能建立“内核层、固件层、HAL 层、Framework 层”的验证记录。

