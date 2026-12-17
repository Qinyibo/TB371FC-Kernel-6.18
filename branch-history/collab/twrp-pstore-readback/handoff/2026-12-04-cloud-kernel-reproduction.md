# 2026-12-04 云端内核复现

## 当前状态

**BUILD_ONLY**。北京时间 2026-12-04 15:57 完成 Linux 6.18.64 ARM64 pseudo-NMI Image 与 1,350 个模块的构建。本轮未打包 recovery 候选，也未执行设备操作。下一轮以现有无 TF 的 USB/NBD 载荷为对照，先在本机核验只替换内核的候选。

本轮在协作分支 `collab/twrp-pstore-readback` 上从 `96ad4878c1a2dbc5f4d0c9e529ab8aec38332625` 接续。GitHub 直连恢复，提交交接前确认协作分支远端为 `ee657b28df37eb5ebff401ad75ea5373132e2193`。

- `exp/linux618-source-rebuild` 为 `8ed7cacac3d666d81019fc2a65b3dfce358ae309`。提交增加了启动完成后的桌面采集流程。历史 test-078 实测进入 Phase 600 后复位，`sys.boot_completed` 仍为空，未捕获故障现场的伪 NMI 投递或硬锁死回溯，复位发起者未知。
- `exp/native-display-6.18` 为 `9ae8564d2bb961dc32ed95da5c4d776c1bf8749f`，该分支头提交归档了板级固件。它与 LOS23 复现分支的树不同。
- `exp/android16-6.12` 为 `c09f2734e3d7eb74d4f5e4145d576ed302607e89`，选定 ColorOS 16 R5 作为 ACK 集成基线。该工作可供接口对照，无 TF 的 LOS23 本轮继续以 NBD 路径为基线。

## 云端环境与输入

- SSH 目标：用户提供的新构建机，端口 `13694`。凭据不记录在仓库。
- 云端工作目录：`/hy-tmp/tb371fc-cloud-20261204/`。
- 云端系统：Ubuntu 22.04.3，容器 CPU 配额 8 核、内存约 31.5 GiB，`/hy-tmp` 约 50 GiB。
- 工具链：LLVM/Clang/LLD 21.1.8，ARM64 Linux kernel 构建依赖。
- 上游源码：Linux 6.18.64 官方源码包。detached signature 已用 Greg Kroah-Hartman 发布密钥验证。项目固定源码提交为 `fd7cfd39c88596fec816639ad83cbf3e9d316372`。
- 云端迁移输入包摘要：`59c59676948e0ff7740f4989195a682230bcf30494814f37f742f713df959b64`，与本地迁移清单一致。
- 在项目补丁与上游 test-076 memfd ashmem shim 输入上构建。配置以 `configs/los23/kernel-023.config` 为基础，启用 NBD、Tianma panel、backlight、OSM L3/CSD 与 `CONFIG_MEMFD_ASHMEM_SHIM=y`。

## 基础构建

- 云端基础产物目录为 `/hy-tmp/tb371fc-cloud-20261204/out/kernel-base-076/`。本地副本在 `artifacts/2026-12-04/cloud-build/kernel/`。
- Image SHA-256：`d94576a34806346efa7e13a5ecc494e360d2d75cd333acd4e761c2810dbe5bd3`
- 有效 `.config` SHA-256：`fc272e6af0cdde42e0d9f768f18c0341cf55aeaeb41b78af2a49add1b34a7bfa`
- `Module.symvers` SHA-256：`7176acbc0163d99c303521ff2a96892c4912b90df8a5ef93cdfad3e53e8c76d2`
- `System.map` SHA-256：`5874686e7e2d88d2fd4497cf1c4ac1076503c5a2158b19e2cd9e501a978048d7`
- ARM64 模块数量：1,350。
- `System.map` 含 `memfd_ashmem_shim_ioctl`，Image 识别为 ARM64 boot executable。

## Pseudo-NMI 构建

复用了 test-078 配方 `293770f936083eaf0a2bc039bdb2dd26a5420309` 中的 Kconfig 设置。以已打补丁的 Linux 6.18.64 源码和基础版输出为输入，启用 `ARM64_PSEUDO_NMI`、`HARDLOCKUP_DETECTOR` 和 `HARDLOCKUP_DETECTOR_PERF`。有效配置保留内建 NBD、memfd ashmem shim、NT36523 面板及 TB371FC KTZ8866 背光。此次 Image 的哈希与上游 test-078 的 Image 不同。

在云端项目目录运行以下命令。有效配置归档在 [kernel-nmi-20261204.config](../configs/los23/kernel-nmi-20261204.config)。

```sh
export PATH=/usr/lib/llvm-21/bin:$PATH
make -C source/linux-6.18.64-release O="$PWD/out/kernel" ARCH=arm64 LLVM=1 -j8 Image modules
```

无 TF 输入包 `input/tb371fc-no-tf-kernel-inputs.tar.gz` 的 SHA-256 为 `2fd74757a8982cd1dec6678b095b9d187da7f8b1b24d052346648f132e1cbd73`，含基础配置与 Tianma、watchdog、DRM 诊断、configfs 补丁。test-076 参考输入 `input/tb371fc-upstream-076-inputs.tar.gz` 的 SHA-256 为 `55d38a64aba3e74736372339e66be62f7edccf41219c2887c516c18b20ccd3c9`，内含 `los23-ack-memfd-ashmem.patch`。独立重建前仍须核对基础源码树及实际补丁应用顺序。

| 文件 | SHA-256 |
| --- | --- |
| `Image`，48,302,088 字节 | `5923583705a945cc168fafcc031b961d6f6f2e80eca8e3e6d06b55e006844c3d` |
| `.config` | `dcaa1668b261d5276afbff4581e5f58893d38c3124ac809f386ce61b24a21ae9` |
| `Module.symvers` | `c9d754099804ea5695cc77b29f2656da9c2ba7e5adc7f948c0ef3325d625a6f5` |
| `System.map` | `46391ca91b10952468954fc24e7ef8c71cebf51c8d044a346bc863faa99a7a31` |

上述四个文件已取回 `artifacts/2026-12-04/cloud-build/kernel-nmi/`，逐项匹配云端哈希。同目录保存了完整构建日志、哈希清单和有 1,350 条记录的 `modules.order`。Image 是 4 KiB 页的 ARM64 启动镜像，内嵌配置逐字节匹配 `.config`，符号表中可见 `watchdog_hardlockup_check` 与 `memfd_ashmem_shim_ioctl`。内核版本为 `6.18.64-tb371fc-android16-firststage`。

云端 `out/kernel/` 保留增量对象和模块，`out/kernel-nmi-build.log` 为完整日志。SSH 已用本机现有项目公钥在新端口验证，SCP 可用。云端 `/hy-tmp` 存在回收风险。二进制及完整日志保存在本地忽略目录，模块二进制仍在云端。

## 无 TF 图形链路复现情况

云机迁移缓存中有上轮开源 Composer v4 安装树，路径为 `/hy-tmp/tb371fc-cloud-20261204/work/runs/codex-nbd.MySyhb/open-composer/install/`。Composer 二进制 `bin/hw/android.hardware.composer.hwc3-service.drm` 的 SHA-256 为 `604517317d20b557daea90036dbdcc9dae367637e99f50f8958884acd9099bd5`。检索云端迁移输入和轮次文件后，没有发现 test-074 实机验证所用的 Allocator/Mapper 二进制，也没有发现 Mesa 运行库交付件。

本轮已复现内核 shim 和 pseudo-NMI 配置。图形 vendor 仍缺与现有 Composer ABI 匹配的 Allocator、Mapper 和 Mesa 运行库。图形变更应另作对照，以便独立归因 Phase 600 之后的复位。

## 下一步

1. 选取有 Phase 600 记录的本地无 TF NBD 候选。参考 [重打包脚本](../scripts/los23/native/repack-configfs-ncm-cloud.sh)，核对 Image 替换和基线哈希检查，离线读回候选的 DTB、initramfs、cmdline 及载荷清单。若模块在启动中加载，核对其 ABI 并使用本次匹配模块。上游 test-078 的 NMI 启动参数可用于后续独立对照。
2. 真机测试前重新确认产品、匿名设备标识、A 槽及原 recovery 恢复记录。上次看到的是 ADB 模式的 `OPD2413`，本轮未重新核对槽位。历史 bootloader 对 `fastboot boot` 返回 `FAILED (remote: 'unknown command')`。按项目已有 recovery 授权执行后续测试，记录 watchdog、复位和 `sys.boot_completed` 证据。跳过 QEMU。
3. 图形链路另行核验 Allocator、Mapper 和 Mesa 输入的来源、SHA-256 及 Composer ABI。完整 Android 开机及桌面仍待真机验证。
