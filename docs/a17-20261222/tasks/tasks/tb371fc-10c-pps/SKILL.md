---
name: tb371fc-10c-pps
description: 用于 TB371FC AOSP 17 的 PPS 与 SMB1396 异常退出。仅在推进或复核 10C 时使用。
---

# 10C · PPS 与 SMB1396 异常退出

## 交接时的证据

同机旧版有 PPS 激活记录。A17 enable=0，v2 只在隔离目录，尚未交付。

## 第一项动作

复核失败锁存、禁用时零硬件写、功率反馈延迟、过温或断开退出、remove 锁序，先做对象构建和负例。

## 验收与停止

保持禁用。只有机主另行批准且独立电流反馈、保护位、实机电芯和热边界有证据后才能实充。关闭时必须读回关泵并安全退出。

若缺现场或授权，记录条件并挂起。实际状态和上次断点见 NEXT.ps1 显示的本题记录。每次只取一个必要证据，不遍历其他目录。

## 只在需要时读

- [tb371fc_smb1396_pps.c](../../round1/pps/tb371fc_smb1396_pps.c)
- [power-issue.md](../../handoff-20261219/review-1216/power-issue.md)
- [power.md](../../guides/power.md)
