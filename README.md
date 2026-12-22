# TB371FC ACK 6.18.65 原生 UFS Android 17 移植工作区

本项目目标是在 **Lenovo TB371FC（小新 Pad Pro 12.7 / SM8250）** 上基于 **ACK 6.18.65 + 普通 `boot_a` + `dtbo_a` + 机内物理 UFS `super`（Android 17）** 打通全硬件功能。

> **新会话快速接手**：请先阅读根目录交接文档 [HANDOFF-2026-12-05-ACK618-UFS.md](HANDOFF-2026-12-05-ACK618-UFS.md) 与协作约束 [AGENTS.md](AGENTS.md)。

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

## 2026-12-18 → 2026-12-22 增量归档

2026-12-18 之后由 Codex/ChatGPT 与 Google Antigravity（Gemini）在本地产生的 Android 17 / ACK 6.18.65 增量成果已按原分支追加归档，未新建分支、未改写既有内容：

- 总览与阅读顺序：[docs/a17-20261222/README.md](docs/a17-20261222/README.md)
- 状态与基线快照：[docs/a17-20261222/status/BASELINE.md](docs/a17-20261222/status/BASELINE.md)
- 补丁索引：[docs/a17-20261222/PATCHES.md](docs/a17-20261222/PATCHES.md)
- 56 项任务队列状态：[docs/a17-20261222/QUEUE-STATUS.md](docs/a17-20261222/QUEUE-STATUS.md)
- 来源与哈希清单：[docs/a17-20261222/INDEX.csv](docs/a17-20261222/INDEX.csv)
- FS48 F2FS 挂载前检查修复（对应私有仓 `exp/a17-qpr2-batch3` 提交 `c5756ff`）：[docs/a17-20261222/handoffs/fs48/RECOVERY.md](docs/a17-20261222/handoffs/fs48/RECOVERY.md)

截至 2026-12-21 20:56 的实装基线：`boot_a` W02（`e3380fad…`）、`vendor_a` V18（`8c7bf659…`）、`system_a` S04-SHADE47（`79b9d64c…`）。镜像本体与原始日志不入库。

## 2026-12-22 · W10-FINAL 增量更新

- 总览：[docs/a17-20261222-w10-final/README.md](docs/a17-20261222-w10-final/README.md)
- 最新基线快照（2026-12-22 09:24）：[docs/a17-20261222-w10-final/BASELINE.md](docs/a17-20261222-w10-final/BASELINE.md)
- 里程碑交接：[docs/a17-20261222-w10-final/W10-FINAL-20261222.md](docs/a17-20261222-w10-final/W10-FINAL-20261222.md)
- 补丁：[0011-dpu-kms-w07-clean.patch](docs/a17-20261222-w10-final/patches/0011-dpu-kms-w07-clean.patch)、[0012-msm-mdss-w10-halt-fw-scanout.patch](docs/a17-20261222-w10-final/patches/0012-msm-mdss-w10-halt-fw-scanout.patch)
- 实机验证：`W09-HALT-EARLY` 30/30 + `W10-FINAL` 30/30 = 连续 60/60 轮 ACK→ACK 重启通过（原约 22% 失败率）
- 最新实装基线：`boot_a` W10-FINAL（`4995f8c0…`，31,674,368 B）、`vendor_a` V18（`8c7bf659…`）、`system_a` S04-SHADE47（`79b9d64c…`）；回退链 W10-FINAL → W02 → W01 → K2
- 私有仓 `exp/a17-qpr2-batch3` 对应提交：`0febb83ecc57fe0eb148d02c8336e27b58ef8b9d`（补丁+证据）、`f263e0b2e3cd11847721d3ddbd5177caf7f01928`（里程碑文档）

## 2026-12-22 11:50 · W12-POGOFIX / V23-HALL 增量更新（P2/P3）

- 总览与复现：[docs/a17-20261222-p2p3/README.md](docs/a17-20261222-p2p3/README.md)
- 最新基线快照：[docs/a17-20261222-p2p3/BASELINE.md](docs/a17-20261222-p2p3/BASELINE.md)
- 机主阶段签收：[P2-20261222.md](docs/a17-20261222-p2p3/docs/P2-20261222.md)、[P3-20261222.md](docs/a17-20261222-p2p3/docs/P3-20261222.md)
- 核心修复：**V23-HALL**（霍尔传感器：原生 `sensors-multihal-hall-lid.patch`，`/dev/uinput` 创建 `TB371FC Hall Lid Switch`，Pass 2 捕获 6 轮 SLEEP/WAKE，`#HALL`）、**W12-POGOFIX**（`0014-i2c-hid-w12-pogofix.patch`，POGO 键盘离线/重绑与开机鼠标光标）、**V22-NOLAUNCHBLUR**（`config_enableAppLaunchBlur=false` 修复启动打断模糊）、**W11-DEVFREQ**（`0013-msm-gpu-devfreq-w11.patch` GPU devfreq 20 ms/45/12）、**V19-POWERV2 → V20-MESA2633 → V21-MESA2633-ADPF2**（PowerHAL V7+ADPF、Mesa 26.3.3/Vulkan 1.3.363、EGL 60）
- 最新实装基线：`boot_a` W12-POGOFIX（`8227dc49…`，31,690,752 B）、`vendor_a` V23-HALL（`cd29371b…`，111,837,184 B）、`system_a` S04-SHADE47（`79b9d64c…`）
- 私有仓 `exp/a17-qpr2-batch3` 对应提交：`4a35f89bb83e8b065ba174e7d35bee67313415bd`（W11/W12 内核补丁+里程碑）、`9ed8be5ed4abe1ecf4d8cb82c098a40e56d8a68f`（P2/P3 补丁/收据/配置/脚本/文档）
