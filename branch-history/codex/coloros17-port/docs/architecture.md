# 统一底层架构

工程按依赖方向分为六层。

1. `upstream` 固定 ACK 6.18.65 源码、Clang 和公开构建工具。
2. `hardware/tb371fc` 保存 TB371FC 通用硬件补丁、设备树覆盖和内核配置。
3. `private-blobs` 保存原厂固件及其他受限输入，文件名、来源和 SHA-256 由资源清单管理。
4. `android` 保存可跨 ROM 复用的 ABI 适配和 HAL，例如 V4L2 Codec2。
5. `os/<rom>` 保存目标系统专属的 init、fstab、VINTF、SELinux、HAL、Framework 兼容、Vendor 覆盖和分区打包配置。
6. `artifacts` 只保存本地或云端构建产物和脱敏验证证据，不作为源码输入。

内核补丁由 `hardware/tb371fc/series.json` 描述，应用器必须检查固定上游 SHA、顺序、依赖、冲突、路径唯一归属和结果树。任何一个检查失败都停止。默认补丁只包含可复用硬件修复，`patches/diagnostic/`、失败方案和临时诊断保持显式选择。

LineageOS 的历史打包脚本继续保留作为证据和回退入口，但新的 ROM 适配不能调用其中未拆分的用户空间动作。[LOS 打包入口](../os/lineage/README.md) 只组合通用底层产物与 LineageOS 覆盖文件，其他 ROM 目录遵循同一接口。

固定输入和输出约定见 [docs/resources/README.md](resources/README.md)。硬件状态、根因、复现步骤和实机证据见 [docs/features/README.md](features/README.md)。
