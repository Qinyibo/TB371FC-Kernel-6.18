---
name: tb371fc-16-refresh-rate
description: 用于 TB371FC AOSP 17 的 高刷入口与应用切换。仅在推进或复核 16 时使用。
---

# 16 · 高刷入口与应用切换

## 交接时的证据

实机 2944×1840 当前 144Hz，60/120/144 均列出，Settings RRO 为 true，最小和峰值读数均 144。

## 第一项动作

先区分用户设置与系统默认，读 DisplayModeDirector 限制和 vblank，勿擅改持久设置。

## 验收与停止

到场确认入口可见，按授权切换并恢复，核桌面、视频、应用和唤醒后的实际刷新率，不凭列表推断。

若缺现场或授权，记录条件并挂起。实际状态和上次断点见 NEXT.ps1 显示的本题记录。每次只取一个必要证据，不遍历其他目录。

## 只在需要时读

- [rro](../../TB371FC-Kernel-Evolution/aosp17/device/lenovo/tb371fc/rro/)
- [graphics-issue.md](../../handoff-20261219/review-1216/graphics-issue.md)
- [ui.md](../../guides/ui.md)
