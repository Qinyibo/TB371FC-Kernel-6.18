---
name: tb371fc-06-power-detect
description: 用于 TB371FC AOSP 17 的 USB 传输在线但受电离线。仅在推进或复核 06 时使用。
---

# 06 · USB 传输在线但受电离线

## 交接时的证据

ADB 正常时曾有充电观察器 online=0，数据和受电要分别核验。

## 第一项动作

同一插入周期对齐 VBUS、CC、PMIC 中断、online、限流和电量计读数。

## 验收与停止

区分未受电与系统负载超过输入，插拔后无陈旧在线状态。

若缺现场或授权，记录条件并挂起。实际状态和上次断点见 NEXT.ps1 显示的本题记录。每次只取一个必要证据，不遍历其他目录。

## 只在需要时读

- [power-issue.md](../../handoff-20261219/review-1216/power-issue.md)
- [power.md](../../guides/power.md)
