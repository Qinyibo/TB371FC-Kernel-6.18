---
name: tb371fc-18-memory
description: 用于 TB371FC AOSP 17 的 内存、zRAM 和休眠调度。仅在推进或复核 18 时使用。
---

# 18 · 内存、zRAM 和休眠调度

## 交接时的证据

FS48 上已见 zram0。历史 NoSwapUsage 提示需按当前态复核。

## 第一项动作

核早期启动、PSI、回收和休眠路径，再用受控内存压力回归。

## 验收与停止

开机自动可用，压力后恢复，无 ANR 或异常唤醒；不可把配置打开视为实测。

若缺现场或授权，记录条件并挂起。实际状态和上次断点见 NEXT.ps1 显示的本题记录。每次只取一个必要证据，不遍历其他目录。

## 只在需要时读

- [runtime-issue.md](../../handoff-20261219/review-1216/runtime-issue.md)
- [system.md](../../guides/system.md)
