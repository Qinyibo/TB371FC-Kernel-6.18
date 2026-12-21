---
name: tb371fc-39-config
description: 用于 TB371FC AOSP 17 的 内核配置耦合。仅在推进或复核 39 时使用。
---

# 39 · 内核配置耦合

## 交接时的证据

原 291 条中 248 match、43 review，review 不等于失败。

## 第一项动作

只核当前变动组件的 Kconfig、最终 .config、模块、DT、服务、消费者和回归。

## 验收与停止

将过时规则与真实缺口分开，禁止为清零检查盲开功能。

若缺现场或授权，记录条件并挂起。实际状态和上次断点见 NEXT.ps1 显示的本题记录。每次只取一个必要证据，不遍历其他目录。

## 只在需要时读

- [config-audit](../../TB371FC-Kernel-Evolution/aosp17/kernel/config-audit/)
- [system.md](../../guides/system.md)
