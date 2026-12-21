---
name: tb371fc-43-crash-log
description: 用于 TB371FC AOSP 17 的 跨重启证据留存。仅在推进或复核 43 时使用。
---

# 43 · 跨重启证据留存

## 交接时的证据

RP01 调整 max_reason 后 pstore 仍空，已回退。主机 kmsg 抓到过 F2FS 首错。

## 第一项动作

对照原生保留区、引导器覆盖、消费者清理与主机端事件捕获。

## 验收与停止

用自然重启的非空证据确认链路。不得制造 panic、借用未知分区或写私有标记。

若缺现场或授权，记录条件并挂起。实际状态和上次断点见 NEXT.ps1 显示的本题记录。每次只取一个必要证据，不遍历其他目录。

## 只在需要时读

- [runtime-issue.md](../../handoff-20261219/review-1216/runtime-issue.md)
- [system.md](../../guides/system.md)
