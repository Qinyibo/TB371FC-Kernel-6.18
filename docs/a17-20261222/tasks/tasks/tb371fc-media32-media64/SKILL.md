---
name: tb371fc-media32-media64
description: 用于 TB371FC AOSP 17 的 mediaserver 崩溃。仅在推进或复核 MEDIA32 时使用。
---

# MEDIA32 · mediaserver 崩溃

## 交接时的证据

06eacc849 启用动态 64/32 位服务，MEDIA32 真机已运行。

## 第一项动作

只验 mediaserver64 稳定、依赖和 tombstone 增量，禁止重刷旧 System。

## 验收与停止

无 mapper 缺失或重复崩溃，重启后保持。

若缺现场或授权，记录条件并挂起。实际状态和上次断点见 NEXT.ps1 显示的本题记录。每次只取一个必要证据，不遍历其他目录。

## 只在需要时读

- [venus-issue.md](../../handoff-20261219/review-1216/venus-issue.md)
- [media.md](../../guides/media.md)
