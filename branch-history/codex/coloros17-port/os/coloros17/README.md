# ColorOS 17 移植入口

2026-12-12 已完成 M4.1 离线构建。底座冻结标签 `tb371fc-ack61865-base-v1.0.0`（8d1048f93）。先阅读 [LOS 验收与已知限制](../../docs/validation/2026-12-12-los-v2.md)、[v3 私有输入](../../docs/resources/README.md) 和 [统一架构](../../docs/architecture.md)。

**M4.1 仅完成构建（BUILD_ONLY，flashable=false）。** C17 尚未刷写，启动状态为 UNKNOWN。请先读[交接文档](port/HANDOFF-2026-12-12-C17-M4.1.md)、[构建说明](port/README.md)和[候选清单](port/evidence/m4.1/BUILD.json)。

保留普通 A 槽启动、物理 UFS 和原厂 recovery_a 救援入口。用户已暂停刷机。LOS 的验证结果与授权仅适用于原镜像组合。

## 当前本地输入

- 原始 OTA：`/Users/xiuyityer/Downloads/OPD2413_17.0.0.103(CN01).zip`
- OTA SHA-256：`fae5f7b3406f5f3961aa0abfdbe3f26caf5a509661906a4c7dc4a20618b5b6d6`
- 离线审计：[`docs/2026-12-12-ota-audit.md`](docs/2026-12-12-ota-audit.md)
- 兼容性矩阵：[`docs/compatibility-matrix.md`](docs/compatibility-matrix.md)
- 审计镜像和文本产物：仓库外的 `artifacts/2026-12-12/coloros17-audit/`

目标包的硬件来源为 OnePlus/OPPO `ossi`、SM8750、原厂 6.6.118。其设备专属 kernel、DTB、vendor HAL、固件和分区布局不进入 TB371FC 适配层。ColorOS 专属用户空间输入必须经过本目录的清单和兼容性检查后才能进入构建。

## 当前开发检查点

[输入准备](scripts/README.md)、[启动接口对照](docs/2026-12-12-boot-interfaces.md)、[fstab](fstab/README.md) 和 [init](init/README.md) 记录了前期适配。完整 super 已在本地生成。LOS 上的候选 VINTF 常规检查通过，全标志检查仍报 AVB 不匹配。下一步按交接文档继续离线排查。

## 目录职责

`manifest/` 保存版本、来源和输入哈希。`configs/` 保存目标属性和构建配置。`init/` 与 `fstab/` 保存 TB371FC 专用启动配置。`vintf/`、`sepolicy/` 和 `hal/` 保存接口兼容层。`graphics/`、`media/` 和 `framework/` 保存对应 subsystem 的适配输入。`overlays/` 保存资源覆盖，`patches/` 保存可回退补丁，`scripts/` 保存可重复工具，`tests/` 保存离线和实机测试定义，`docs/` 保存审计与决策记录。

每个目录的正式输入都必须能从固定 OTA、冻结 TB371FC 底座和私有资源重新生成。原始解包树和实验产物继续留在 `artifacts/`，不作为源码输入。
