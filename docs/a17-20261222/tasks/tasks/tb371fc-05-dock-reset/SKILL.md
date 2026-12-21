---
name: tb371fc-05-dock-reset
description: 用于 TB371FC AOSP 17 的 拔坞附近意外重启。仅在推进或复核 05 时使用。
---

# 05 · 拔坞附近意外重启

## 交接时的证据

历史一次，尚无复位源。不与 F2FS 的用户态循环合并。

## 第一项动作

自然事件记录同次 boot_id、uptime、USB 时间线、PMIC 与 pstore。

## 验收与停止

区分真实内核重启、系统服务重启和单纯断流，禁止盲试热拔。

若缺现场或授权，记录条件并挂起。实际状态和上次断点见 NEXT.ps1 显示的本题记录。每次只取一个必要证据，不遍历其他目录。

## 只在需要时读

- [qmp-QMP-REVIEW.md](../../handoff-20261219/review-1216/qmp-QMP-REVIEW.md)
- [dock.md](../../guides/dock.md)
