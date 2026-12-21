---
name: tb371fc-13-launch
description: 用于 TB371FC AOSP 17 的 应用启动动画顿挫和错位。仅在推进或复核 13 时使用。
---

# 13 · 应用启动动画顿挫和错位

## 交接时的证据

历史有掉帧和宽幅跨步，空间跳变未坐实。

## 第一项动作

同次追踪 Launcher、窗口过渡、SurfaceFlinger 与首帧，分开冷暖启动。

## 验收与停止

无连续漏帧，首末坐标和时序完整。只用允许的非隐私系统应用。

若缺现场或授权，记录条件并挂起。实际状态和上次断点见 NEXT.ps1 显示的本题记录。每次只取一个必要证据，不遍历其他目录。

## 只在需要时读

- [graphics-issue.md](../../handoff-20261219/review-1216/graphics-issue.md)
- [ui.md](../../guides/ui.md)
