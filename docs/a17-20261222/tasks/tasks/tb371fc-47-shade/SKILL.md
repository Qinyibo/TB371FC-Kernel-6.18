---
name: tb371fc-47-shade
description: 用于 TB371FC AOSP 17 的 通知栏下拉与残留指针。仅在推进或复核 47 时使用。
---

# 47 · 通知栏下拉与残留指针

## 交接时的证据

机主最新反馈近期未复现。历史 StatusBar 双前台和已移除触控板 cursor 只属线索。

## 第一项动作

只在自然复发时按同次 downTime、displayId 对齐输入分发、转发、SceneContainer、弹窗。

## 验收与停止

验证有无键盘及横屏两侧，确认正常双指和多显示器不受影响。未经专项授权不改 Framework、不刷 system_a。

若缺现场或授权，记录条件并挂起。实际状态和上次断点见 NEXT.ps1 显示的本题记录。每次只取一个必要证据，不遍历其他目录。

## 只在需要时读

- [shade-issue.md](../../handoff-20261219/review-1216/shade-issue.md)
- [ui.md](../../guides/ui.md)
