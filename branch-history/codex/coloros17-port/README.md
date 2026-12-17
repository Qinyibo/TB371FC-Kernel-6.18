# TB371FC 第三方 Android 统一移植底层

本分支 `codex/third-party-os-base` 是 Lenovo TB371FC（SM8250）的第三方 Android 统一硬件基线。固定上游是 ACK 6.18.65，启动链路是普通 `boot_a`、`dtbo_a` 与机内物理 UFS `super`。LineageOS 23 是已经有完整实机记录的参考系统，ColorOS 17、AOSP 和 OriginOS 只在各自目录中维护接口与待办，不能把目录存在误认为适配完成。

新会话先阅读 [AGENTS.md](AGENTS.md)、[docs/architecture.md](docs/architecture.md)、[docs/features/README.md](docs/features/README.md)、[docs/resources/README.md](docs/resources/README.md) 和 [docs/known-issues.md](docs/known-issues.md)。历史交接和实机原始证据仍保留在 `HANDOFF-*.md`、`docs/PORTING/` 与 `evidence/` 中。

## 已冻结的统一底座

2026-12-12 按已测范围冻结 `tb371fc-ack61865-base-v1.0.0`。实机组合为 afe7fb4c boot、45fc5e32 DTBO、633bfa1f super。使用 [v3 私有包](docs/resources/README.md)，详见 [验收范围及保留问题](docs/validation/2026-12-12-los-v2.md)。当前已进入 [ColorOS 17](os/coloros17/README.md)。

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

`DEVICE_VERIFIED` 只表示指定硬件和指定镜像在实机上通过。`BUILD_ONLY` 只表示编译完成。早期 d216aa2d 候选发生黑屏循环重启，不能作为基准，历史可启动镜像和对应证据见 [docs/PORTING/2026-12-12-FINAL-ACCEPTANCE-RECOVERY.md](docs/PORTING/2026-12-12-FINAL-ACCEPTANCE-RECOVERY.md)。Venus、QS、指纹与 Codec2 输入已归档并通过本机恢复校验。后续 afe7fb4c 已正常启动，最新镜像与实机状态见 [LOS 收尾报告](docs/validation/2026-12-12-los-v2.md)，构建步骤见 [LOS 入口](os/lineage/README.md)。

设备操作必须保留 `recovery_a` 原厂 TWRP 救援入口。TB371FC 的 `fastboot boot` 已实测返回 `FAILED (remote: 'unknown command')`，设备验证使用已授权的 `boot_a`、必要时的 `dtbo_a` 或 `super` 刷写并记录实际返回。

## 常用入口

```sh
python3 scripts/third-party/kernel.py prepare /path/to/ack-61865
python3 scripts/third-party/kernel.py check /path/to/ack-61865
python3 scripts/third-party/apply-patches.py check
python3 scripts/third-party/resources/recover.py --help
RESOURCE_ROOT=/path/to/restored-v3 bash scripts/third-party/build-tb371fc-fixes.sh KERNEL_SOURCE KERNEL_OUT OUTPUT_DIR
```

所有产物必须生成 `BUILD.json`、`SHA256SUMS` 和验证状态。补丁应用遇到依赖、重复路径或冲突时立即停止。
