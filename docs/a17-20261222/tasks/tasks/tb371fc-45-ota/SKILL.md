---
name: tb371fc-45-ota
description: 用于 TB371FC AOSP 17 的 A/B OTA 与回滚。仅在推进或复核 45 时使用。
---

# 45 · A/B OTA 与回滚

## 交接时的证据

A 槽成功位可用，B 槽与 OTA 未验。

## 第一项动作

只读核 update_engine、快照与分区布局。

## 验收与停止

切槽、OTA、失败演练需单独授权及备份，禁止自动 set_active。

若缺现场或授权，记录条件并挂起。实际状态和上次断点见 NEXT.ps1 显示的本题记录。每次只取一个必要证据，不遍历其他目录。

## 只在需要时读

- [runtime-issue.md](../../handoff-20261219/review-1216/runtime-issue.md)
- [system.md](../../guides/system.md)
