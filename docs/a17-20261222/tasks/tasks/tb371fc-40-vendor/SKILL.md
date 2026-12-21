---
name: tb371fc-40-vendor
description: 用于 TB371FC AOSP 17 的 Vendor 原生化。仅在推进或复核 40 时使用。
---

# 40 · Vendor 原生化

## 交接时的证据

原生服务多项可用，仍需运行态残留检查。

## 第一项动作

对照服务列表、实际映射、rc、VINTF、库、标签和驱动，按组件找首次错选。

## 验收与停止

新实现通过即清除重复旧入口，启动与热插拔都不再拉起废弃服务。

若缺现场或授权，记录条件并挂起。实际状态和上次断点见 NEXT.ps1 显示的本题记录。每次只取一个必要证据，不遍历其他目录。

## 只在需要时读

- [runtime-issue.md](../../handoff-20261219/review-1216/runtime-issue.md)
- [system.md](../../guides/system.md)
