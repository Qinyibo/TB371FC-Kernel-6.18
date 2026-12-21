---
name: tb371fc-36-dp-rollback
description: 用于 TB371FC AOSP 17 的 DP 失败回滚与外屏。仅在推进或复核 36 时使用。
---

# 36 · DP 失败回滚与外屏

## 交接时的证据

带电扩展坞两面 2560×1440 60 Hz 实显已过。v2 曾隔离编译，现存性待核。

## 第一项动作

核 on_stream 失败清理与 DRM disable 的唯一释放者，找 v2 原件，避免旧版重复释放。

## 验收与停止

离线故障注入确认无多关钟和资源泄漏。有条件才测 HPD、EDID、链路及内外屏恢复，4K 和外屏音频另验。

若缺现场或授权，记录条件并挂起。实际状态和上次断点见 NEXT.ps1 显示的本题记录。每次只取一个必要证据，不遍历其他目录。

## 只在需要时读

- [dpverify-issue.md](../../handoff-20261219/review-1216/dpverify-issue.md)
- [qmp-QMP-REVIEW.md](../../handoff-20261219/review-1216/qmp-QMP-REVIEW.md)
- [dock.md](../../guides/dock.md)
