---
name: tb371fc-08b-wifi-loss
description: 用于 TB371FC AOSP 17 的 Wi-Fi 自然断流。仅在推进或复核 08B 时使用。
---

# 08B · Wi-Fi 自然断流

## 交接时的证据

历史负载下无线断流，ADB 掉线本身不能证明固件崩溃。

## 第一项动作

保留首个断连事件、固件日志、链路、IP、DNS 与时间线。

## 验收与停止

区分 AP、驱动、网络验证和应用故障，不以重启无线作为修复。

若缺现场或授权，记录条件并挂起。实际状态和上次断点见 NEXT.ps1 显示的本题记录。每次只取一个必要证据，不遍历其他目录。

## 只在需要时读

- [wifi-issue.md](../../handoff-20261219/review-1216/wifi-issue.md)
- [wifi.md](../../guides/wifi.md)
