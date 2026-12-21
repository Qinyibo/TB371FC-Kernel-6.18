---
name: tb371fc-29-bluetooth
description: 用于 TB371FC AOSP 17 的 蓝牙 A2DP 与 HID。仅在推进或复核 29 时使用。
---

# 29 · 蓝牙 A2DP 与 HID

## 交接时的证据

btlinux 控制器和基础开启已通过，外设长稳未齐。

## 第一项动作

先验证连接、休眠后回连和按键事件，核 sysbta 与实际音频路由。

## 验收与停止

HID 和 A2DP 分别验收，静默环境禁止播放。

若缺现场或授权，记录条件并挂起。实际状态和上次断点见 NEXT.ps1 显示的本题记录。每次只取一个必要证据，不遍历其他目录。

## 只在需要时读

- [periph-issue.md](../../handoff-20261219/review-1216/periph-issue.md)
- [periph.md](../../guides/periph.md)
