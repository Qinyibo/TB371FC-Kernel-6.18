# Android 16 候选的构建输入与首阶段存储 · 2026-11-20

## 官方 ACK 构建输入

官方 `common-android16-6.12` manifest 提交为 `1e6983be370c1baf010f37ca80f93abb419ebc39`。官方 superproject 提交 `545c7390e968b1beb701b0a0371c898d116410c3` 包含 50 个 Gitlinks，每项都对应 manifest 中一个项目。按 Gitlinks 固定所有项目修订版，保留原有上游分支提示与 linkfiles。完整输入见[锁定清单](../../manifests/android16-6.12.lock.xml)，SHA256 为 `73f5025e41ebf873f7a296ab2388406cfbd66f28778f77c52021a12038e992ca`。

| 可复核输入 | 提交或版本 |
| --- | --- |
| `common` | `14d40582269013a9bc6df12b2479da18f27e3d33`，Makefile 版本 6.12.96 |
| `build/kernel` | `8eaf234d68766e91ec331a09ef35eece009a3657`，提供 Kleaf 与 `tools/bazel` 链接 |
| Linux x86 Clang 预编译仓库 | `77c95e8253c2c82ffd4fee92c0ad9f5ac1e8ca04`，内核常量声明 Clang `r536225` |
| Rust | `5c78b1e636b2bf68d46a6980437590fddca64147`，内核常量声明 `1.82.0.p2` |
| `tools/mkbootimg` | `167f905b0c2bf311fedb039e8b30840176750ae8` |

在依赖齐备的隔离工作区，Android 官方 ARM64 GKI 入口是 `tools/bazel run //common:kernel_aarch64_dist`。本轮取得的是 manifest、superproject 的 Gitlinks 和用于核对的构建配置。官方 Repo 解析器 `d7c431b9968d928373fe9b463a51d304d3b2c48a` 在隔离目录离线解析成功，核对 50 项、绝对远端路径、Git 修订版及 `tools/bazel` linkfile。完整依赖同步、Kleaf 构建和 `Module.symvers` 待实测。来源为 [AOSP 构建文档](https://source.android.com/docs/setup/build/building-kernels)、[官方 manifest](https://android.googlesource.com/kernel/manifest/+/1e6983be370c1baf010f37ca80f93abb419ebc39/default.xml)与 [superproject](https://android.googlesource.com/kernel/superproject/+/545c7390e968b1beb701b0a0371c898d116410c3)。

## R5 / OriginOS iter35 首阶段挂载所需能力

从 [已归档 boot v2](2026-11-20-offline-image-audit.md) 以页对齐读取 gzip/cpio ramdisk，检查 SHA256 相同的 `fstab.qcom` 条目。

| 挂载点 | 文件系统和挂载阶段 |
| --- | --- |
| `/system`、`/system_ext`、`/product`、`/vendor`、`/odm` | ext4、逻辑分区、按槽选择、AVB、首阶段只读挂载 |
| `/metadata` | ext4、首阶段挂载 |
| `/data` | F2FS、后期挂载、文件加密 |

Linux 6.18 参考 defconfig 启用 ext4。Device Mapper 为模块，DM Verity、F2FS 与 EROFS 未启用。锁定的 ACK 源 `arch/arm64/configs/gki_defconfig` 则声明内建 Device Mapper、DM Verity、DM Default Key、ext4、F2FS、EROFS 与文件加密。上述差异确认了参考 Linux 与 Android 的选择理由。目标 ROM 确定后要用它自己的镜像及实编 ACK 配置复核文件系统、AVB、文件加密和 first-stage 模块可用性。源码见 [锁定的 ACK GKI defconfig](https://android.googlesource.com/kernel/common/+/14d40582269013a9bc6df12b2479da18f27e3d33/arch/arm64/configs/gki_defconfig)。
