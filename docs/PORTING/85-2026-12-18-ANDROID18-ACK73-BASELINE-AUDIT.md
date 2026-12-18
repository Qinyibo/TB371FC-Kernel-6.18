# Android 18 / ACK 7.3 基线开启与补丁兼容审计（2026-12-18）

本分支 `android-18` 以新公开仓库 `Qinyibo/TB371FC-Kernel-6.18` 的 `android-17`（提交 `8578490`）为参考起点。旧私有仓库 `TB371FC-Kernel-Evolution` 已废弃，其 Android 18 草稿不再作为工作基底。

## 1. 固定上游

| 项目 | 值 |
| --- | --- |
| 上游 | Android common kernel `https://android.googlesource.com/kernel/common` |
| 分支 | `android18-7.3` |
| 固定 commit | `c8157a596a8a3513bc569fd77e2d9ab5230395b2` |
| Linux 版本 | `7.3.2`（Makefile `VERSION=7` `PATCHLEVEL=3` `SUBLEVEL=2`） |
| 观察日期 | 2026-12-18 |
| 锁定记录 | 本文第 1 节及 [02-SOURCE-MANIFEST.md](02-SOURCE-MANIFEST.md) |

获取方式为深度 1 的 detached fetch：

```sh
git init /path/to/ack-7.3-android18
git -C /path/to/ack-7.3-android18 remote add origin https://android.googlesource.com/kernel/common
git -C /path/to/ack-7.3-android18 fetch --depth=1 origin android18-7.3
git -C /path/to/ack-7.3-android18 checkout --detach FETCH_HEAD
git -C /path/to/ack-7.3-android18 rev-parse HEAD   # 必须等于上面的固定 commit
```

`android18-7.3` 是移动分支，再次获取必须核对固定 SHA。同仓库另有 `android18-7.3-lts`（观察时为 Linux `7.3.5`，`01edf3f5`），本次未采用。

工具链：**未锁定**。6.18 基线使用的 Clang `r596125` 未在 7.3.2 上验证。补丁应用结果树：**未生成**。

## 2. 补丁兼容性检查

将 `android18-7.3` 浅克隆到干净目录后，用 `scripts/android18/audit-patch-compat.py` 对补丁逐项执行 `git apply --check`。

复现命令：

```sh
python3 scripts/android18/audit-patch-compat.py /path/to/ack-7.3-android18        # 仅 patches/ack-61865
python3 scripts/android18/audit-patch-compat.py /path/to/ack-7.3-android18 --all  # 另加 kernel/display/platform/touch/peripherals
```

### 2.1 `patches/ack-61865`（16 个补丁）

独立检查结果：**2/16 可干净应用，14/16 需要重基**。

| 补丁 | 结果 | 失败文件 |
| --- | --- | --- |
| `0001-clk-fix-genpd-sync-state-leak-for-dispcc.patch` | FAIL | `drivers/clk/clk.c` |
| `0002-mm-port-memfd-ashmem-shim.patch` | FAIL | `mm/Kconfig`、`mm/memfd-ashmem-shim.c`（7.3 已自带同名实现） |
| `0003-diag-nmi-wdt-bark-heartbeat-121b.patch` | FAIL | `drivers/gpu/drm/msm/adreno/a6xx_gmu.c`、`drivers/watchdog/qcom-wdt.c` |
| `0004-panel-nt36523-60hz-vfp-control-123.patch` | FAIL | `drivers/gpu/drm/panel/panel-novatek-nt36523.c` |
| `0005-input-nt36523-resume-after-panel-enable.patch` | FAIL（缺前置） | 需先应用 `patches/touch/0001`；应用后仍与 7.3 上下文冲突 |
| `0006-input-nt36523-skip-probe-fw-update-when-panel-follower.patch` | FAIL | 补丁本身格式错误（`corrupt patch at line 42`） |
| `0007-drm-panel-nt36523-tb371fc-120hz-and-60hz-modes.patch` | FAIL | `drivers/gpu/drm/panel/panel-novatek-nt36523.c` |
| `0007-input-nt36523-lenovo-tb371fc-4byte-0x7b-pen-enable.patch` | OK（需前置） | 先应用 `patches/touch/0001` 后可应用 |
| `0008-spmi-pmic-arb-quiesce-inherited-irqs-before-chained-handler.patch` | OK | — |
| `0009-bluetooth-allow-af-bluetooth-in-non-init-netns.patch` | OK | — |
| `0010-drm-panel-nt36523-add-tb371fc-144hz-mode.patch` | FAIL | `drivers/gpu/drm/panel/panel-novatek-nt36523.c` |
| `0011-drm-msm-dsi-set-tb371fc-panel-refresh-rate.patch` | FAIL | `drivers/gpu/drm/msm/dsi/dsi_manager.c` |
| `0012-media-venus-vdec-fix-dmabuf-rebind-and-merge-separate-csd.patch` | FAIL | `drivers/media/platform/qcom/venus/vdec.c` |
| `0013-usb-dwc3-keep-awake-while-gadget-connected.patch` | FAIL | `drivers/usb/dwc3/gadget.c` |
| `0015-power-supply-qcom-pm8150b-pd-pps-icl-sync.patch` | FAIL | `drivers/power/supply/qcom_pm8150b_charger.c`（7.3 无此文件） |
| `0016-usb-typec-ps5169-optional-reset-gpio.patch` | OK（需前置） | 先应用 `patches/peripherals/0005` 后可应用 |

补丁是增量开发的，部分失败仅因缺少前置补丁。预先应用 `patches/touch/0001` 与 `patches/peripherals/0005` 后，独立复查 `patches/ack-61865` 为 **4/16 可应用**（`0007-input-pen`、`0008`、`0009`、`0016`）。

### 2.2 其余内核补丁组（`--all`）

| 组 | 可独立应用 / 总数 | 说明 |
| --- | --- | --- |
| `patches/kernel` | 1 / 1 | `0014-qcom-scm-export-qseecom-compat-helpers` 可直接应用 |
| `patches/display` | 3 / 9 | 可应用：`0002`、`0004`、`0005`；`0001`/`0007-ktz8866`/`0008` 依赖前序自建文件或已移除 binding |
| `patches/platform` | 3 / 6 | `0003`/`0006` 需先有 `sm8250-lenovo-tb371fc.dts`（由 `0002` 引入）；`0004` 的 `sdhci-msm.yaml` 在 7.3 已不存在 |
| `patches/touch` | 1 / 2 | `0001` 可应用；`0002` 依赖 `0001` |
| `patches/peripherals` | 3 / 6 | `0001`、`0003`、`0005` 可应用；其余依赖前序 DTS/PS5169 补丁或 Makefile 顺序变化 |
| 合计（`--all`） | 13 / 40 | 静态检查；未按顺序实际应用 |

## 3. 关键发现

1. **`mm/memfd-ashmem-shim.c` 与上游撞车**：ACK 7.3.2 已自带 `mm/memfd-ashmem-shim.c`。6.18 时代的 `0002` 不能直接覆盖，应评估复用上游实现，只保留 TB371FC 需要的差异。
2. **部分 DT binding 文档已在 7.3 移除**：`dsi-phy-7nm.yaml`、`sdhci-msm.yaml` 不存在，相关 hunk 需删除或改写。
3. **面板/触控/显示驱动上下文变化明显**：`panel-novatek-nt36523.c`、`dsi_manager.c`、`dsi_phy_7nm.c`、`dpu_encoder_phys_vid.c` 在 7.3 与 6.18 有结构差异，`0004`/`0007`/`0010`/`0011`/`display 0003` 需要逐 hunk 重基。
4. **若干基础补丁本身需先修**：`0006-input-nt36523-skip-probe-fw-update-when-panel-follower.patch` 在仓库内即为格式损坏（hunk 行数不匹配），重基前需重做该补丁。
5. **SM8250 主线支持仍在**：7.3.2 保留 `sm8250.dtsi`、`sm8250-mtp.dts` 与 `gki_defconfig`，但无 TB371FC 设备树/配置；现有配置仍是 ACK 6.18.65 版，进入 7.3 前还需 6.18→7.3 配置符号审计（未做）。

## 4. 验证边界与下一步

当前状态：**分支与基线文档已建立；补丁静态可应用性审计完成；未生成 7.3 应用结果树，未编译，未生成镜像，未刷机，Android 18 实机状态 `UNKNOWN`。**

后续闸门：

1. 先修 `0006` 补丁格式，再按依赖顺序重基 `patches/ack-61865`，优先处理仅上下文漂移的项。
2. 明确 `0002` 与上游 `memfd-ashmem-shim` 的取舍策略。
3. 固定 7.3 对应工具链（Clang 版本待定），生成 `BUILD_ONLY` 配置并做 6.18→7.3 符号审计。
4. 锁定 Android 18 系统镜像来源后再做真机验证；沿用 `boot_a` / `dtbo_a` / 物理 UFS `super` 路线，保留 `recovery_a`，实机写入需单独授权。
