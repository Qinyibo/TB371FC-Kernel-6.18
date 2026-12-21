---
name: tb371fc-07-power-key
description: 用于 TB371FC AOSP 17 的 电源键偶发不唤醒。仅在推进或复核 07 时使用。
---

# 07 · 电源键偶发不唤醒

## 交接时的证据

长按临时切换至电源菜单后机主确认可见，短按失灵仍待复发。

## 第一项动作

复发当次对照 SPMI、按键 IRQ、evdev、PowerManager、背光，不强行与供电并案。

## 验收与停止

现场一次短按看到完整上下沿及屏幕状态变化，长按菜单另测。

若缺现场或授权，记录条件并挂起。实际状态和上次断点见 NEXT.ps1 显示的本题记录。每次只取一个必要证据，不遍历其他目录。

## 只在需要时读

- [power-issue.md](../../handoff-20261219/review-1216/power-issue.md)
- [power.md](../../guides/power.md)
