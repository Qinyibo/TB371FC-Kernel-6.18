# TB371FC 第三方 Android 统一移植底层

本分支 `codex/third-party-os-base` 是 Lenovo TB371FC（SM8250）的第三方 Android 统一硬件基线。固定上游是 ACK 6.18.65，启动链路是普通 `boot_a`、`dtbo_a` 与机内物理 UFS `super`。LineageOS 23 是已经有完整实机记录的参考系统，ColorOS 17、AOSP 和 OriginOS 只在各自目录中维护接口与待办，不能把目录存在误认为适配完成。

新会话先阅读 [AGENTS.md](AGENTS.md)、[docs/architecture.md](docs/architecture.md)、[docs/features/README.md](docs/features/README.md)、[docs/resources/README.md](docs/resources/README.md) 和 [docs/known-issues.md](docs/known-issues.md)。历史交接和实机原始证据仍保留在 `HANDOFF-*.md`、`docs/PORTING/` 与 `evidence/` 中。

## 目录层次

- `upstream/` 记录固定内核版本、获取方式和工具链锁定。
- `hardware/tb371fc/` 保存设备专属补丁系列、设备树覆盖与配置入口。
- `patches/` 保存按功能分类的可审计补丁。`diagnostic/` 与失败方案不默认启用。
- `private-blobs/` 和 `docs/resources/` 管理受限固件、校验值和恢复方法。
- `android/` 保存可跨 ROM 复用的 Android HAL/兼容层，例如 `c2-v4l2`。
- `os/lineage/`、`os/coloros17/`、`os/aosp/`、`os/originos/` 保存目标系统自己的 init、fstab、VINTF、SELinux、HAL、Vendor 覆盖和打包配置。
- `docs/features/` 为每项硬件功能提供来源、依赖、证据、复现步骤和当前状态。
- `scripts/third-party/` 提供准备源码、校验资源、应用补丁、构建和输出清单的统一入口。

## 验证状态

`DEVICE_VERIFIED` 只表示指定硬件和指定镜像在实机上通过。`BUILD_ONLY` 只表示编译完成。2026 年 12 月 12 日的新候选发生黑屏循环重启，不能作为基准，历史可启动镜像和对应证据见 [docs/PORTING/2026-12-12-FINAL-ACCEPTANCE-RECOVERY.md](docs/PORTING/2026-12-12-FINAL-ACCEPTANCE-RECOVERY.md)。完整 Venus 固件和 QS 音频树外依赖仍需恢复。

设备操作必须保留 `recovery_a` 原厂 TWRP 救援入口。TB371FC 的 `fastboot boot` 已实测返回 `FAILED (remote: 'unknown command')`，设备验证使用已授权的 `boot_a`、必要时的 `dtbo_a` 或 `super` 刷写并记录实际返回。

## 常用入口

```sh
python3 scripts/third-party/kernel.py prepare /path/to/ack-61865
python3 scripts/third-party/kernel.py check /path/to/ack-61865
python3 scripts/third-party/apply-patches.py check
python3 scripts/third-party/resources/recover.py --help
scripts/third-party/build-tb371fc-fixes.sh KERNEL_SOURCE KERNEL_OUT OUTPUT_DIR
```

**配置修正**（当前主推，不做 GKI 分层）：

设备 defconfig 从 msm-4.19 继承，在 6.18 上有系统性的语义缺口。修正版是
`hardware/tb371fc/configs/tb371fc_6.18_defconfig`：

```sh
cp hardware/tb371fc/configs/tb371fc_6.18_defconfig KERNEL/arch/arm64/configs/
make -C KERNEL O=OUT ARCH=arm64 LLVM=1 LLVM_IAS=1 tb371fc_6.18_defconfig
make -C KERNEL O=OUT ARCH=arm64 LLVM=1 LLVM_IAS=1 olddefconfig
make -C KERNEL O=OUT ARCH=arm64 LLVM=1 LLVM_IAS=1 -j4 Image modules
```

修正内容与依据见 `docs/PORTING/93-2026-12-12-419-TO-618-CONFIG-AUDIT.md`：`BOOT_CONFIG`、
`PM_WAKELOCKS`、32 位 SWP 模拟、nftables/iptables 热点与防火墙、UFS 内联加密、
`NR_CPUS`、161 项无关驱动清理。

**GKI 化构建**（仿联想 TB321 形式：平台核心全部模块化，Image 只留通用核心）：

```sh
python3 scripts/third-party/kernel-gki.py build KERNEL_SOURCE OUT_GKI CLANG_R596125 FIRMWARE_DIR \
    --jobs 4 --fragment hardware/tb371fc/configs/vendor/tb371fc_GKI.config
python3 scripts/third-party/kernel-gki.py package OUT_GKI OUT_PACKAGE
# OUT_PACKAGE/vendor_boot/lib/modules -> 打进 boot ramdisk（first-stage，55 个模块，gzip 7.8 MB）
# OUT_PACKAGE/vendor/lib/modules      -> /vendor/lib/modules（61 个模块）
scripts/third-party/ramdisk-gki-modules.sh OUT_PACKAGE/vendor_boot/lib/modules /lib/modules
```

说明见 `docs/PORTING/92-2026-12-12-TB321-GKI-FORM.md`（对比 `91-...-GKI-KERNEL-MIGRATION.md` 的早期做法：91 只把显示拆出去，平台核心仍编死，已被 92 取代）。

所有产物必须生成 `BUILD.json`、`SHA256SUMS` 和验证状态。补丁应用遇到依赖、重复路径或冲突时立即停止。
