---
name: tb371fc-apex-apex-boot
description: 用于 TB371FC AOSP 17 的 APEX 早期启动异常。仅在推进或复核 APEX 时使用。
---

# APEX · APEX 早期启动异常

## 交接时的证据

曾记录 bootstrap-apexd-failed，尚无完整首错现场。

## 第一项动作

自然复发时先收 bootreason、apexd、init 和挂载时间线。

## 验收与停止

确认最先失败的具体包或路径，同版重启回归，不能从复位原因倒推。

若缺现场或授权，记录条件并挂起。实际状态和上次断点见 NEXT.ps1 显示的本题记录。每次只取一个必要证据，不遍历其他目录。

## 只在需要时读

- [runtime-issue.md](../../handoff-20261219/review-1216/runtime-issue.md)
- [system.md](../../guides/system.md)
