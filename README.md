# TB371FC Android 18 移植线（基于 android-17 / ACK 6.18.65 工作基底）

本项目目标是在 **Lenovo TB371FC（小新 Pad Pro 12.7 / SM8250）** 上基于 **ACK 6.18.65 + 普通 `boot_a` + `dtbo_a` + 机内物理 UFS `super`（Android 17）** 打通全硬件功能。

> **新会话快速接手**：请先阅读根目录交接文档 [HANDOFF-2026-12-05-ACK618-UFS.md](HANDOFF-2026-12-05-ACK618-UFS.md) 与协作约束 [AGENTS.md](AGENTS.md)。

## Android 18 移植线（本分支 `android-18`）

本分支基于 `android-17`（提交 `8578490`）开启 Android 18 / ACK 7.3 适配，后续内容以 `android-17` 的补丁、配置与真机记录为参考。

- 固定上游：ACK `android18-7.3`，commit `c8157a596a8a3513bc569fd77e2d9ab5230395b2`（Linux 7.3.2）
- 基线审计：[docs/PORTING/85-2026-12-18-ANDROID18-ACK73-BASELINE-AUDIT.md](docs/PORTING/85-2026-12-18-ANDROID18-ACK73-BASELINE-AUDIT.md)
- 审计脚本：`scripts/android18/audit-patch-compat.py`
- 当前状态：**仅完成基线锁定与静态补丁审计，尚未编译、未生成镜像、未实机验证（`UNKNOWN`）**

以下 Android 17 内容作为上位线参考保留。

## 当前目录结构（已清理过时 `recovery_a` / kexec / NBD 历史文件）

- `HANDOFF-2026-12-05-ACK618-UFS.md`：最新全盘交接文档（已验收硬件、镜像哈希、云端路径、下一步待办）
- `AGENTS.md`：原生 UFS `boot_a` 协作规范与 GitHub 同步审计要求
- `scripts/los23/native/pack-ack618-ufs-cloud.sh`：云端一键打包 `boot_a.img` / `dtbo_a.img` / `vendor-ufs.raw`
- `scripts/los23/host/make_super_and_vbmeta.py`：本地打包稀疏 `super.img` 与 `vbmeta_disabled.img`
- `patches/ack-61865/`、`patches/sensors/`、`patches/display/`、`patches/touch/`、`patches/platform/`：当前内核与 `hexagonrpcd` 补丁集
- `configs/tb371fc-ack61865-planA-full.config`：ACK 6.18.65 完整内核配置
- `docs/PORTING/52..58-*.md`：原生 UFS 阶段实机验收报告
- `evidence/android/2026-12-05-*.txt`：脱敏后的最新实机验收原始证据
- `artifacts/`（Git 忽略）：本地 `platform-tools`（`adb`/`fastboot`）、原厂救援备份与当前在跑镜像

## 当前实机已验收核心进展

- 原生 UFS 启动 + 8GB 物理内存解锁（~6.49 GiB 可用）
- 显示 + Adreno 650 GPU（Mesa Turnip / Open Composer / Gralloc5）
- 有线 USB ADB 冷启动自动上线（`18d1:4ee7`）
- ADSP PAS + QRTR + PDR + QDSP6 APR 全栈
- SLPI PAS + 主线 FastRPC (`hexagonrpcd`) + 全套 41 项传感器 + 自动旋转
- 联想原装磁吸 POGO 键盘与多指触控板（`17EF:6175`）
- AP500U 主动手写笔（联想 4 字节 `0x7B 0x01 0x00` 启用协议，落笔即写）
- QCA6390 Wi-Fi / MM8013 电量计 / PM8150 RTC / 硬件按键

## Integrated QS speaker status

This branch combines the two collaboration histories. See [scope, validation and remaining audio gates](docs/PORTING/TB371FC-INTEGRATED-QS-STATUS.md). Historical recovery, boot and validation material remains available for reference; it is not the current deployment workflow. Repository documentation does not authorize partition writes.
