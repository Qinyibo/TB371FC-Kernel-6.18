---
name: tb371fc-38-rebuild
description: 用于 TB371FC AOSP 17 的 同源全量构建。仅在推进或复核 38 时使用。
---

# 38 · 同源全量构建

## 交接时的证据

D 盘不可用，已恢复最小 E 盘环境与部分源树。

## 第一项动作

核 ACK、AOSP、工具链、设备树、固件及清单，先从已验输出反推缺项。

## 验收与停止

独立构建、空打包和门禁可复现，未经批准不写 system_a。

若缺现场或授权，记录条件并挂起。实际状态和上次断点见 NEXT.ps1 显示的本题记录。每次只取一个必要证据，不遍历其他目录。

## 只在需要时读

- [README.md](../../TB371FC-Kernel-Evolution/aosp17/kernel/unified/README.md)
- [system.md](../../guides/system.md)
