---
name: tb371fc-11-recents
description: 用于 TB371FC AOSP 17 的 最近任务中段掉帧。仅在推进或复核 11 时使用。
---

# 11 · 最近任务中段掉帧

## 交接时的证据

旧样本 241 帧中 15 个标记，关联的晚呈现帧 GPU 合成和 Display HAL 各 3，不能外推现版。

## 第一项动作

预热后最短 FrameTimeline，按同帧关联 CPU 提交、GPU fence、HWC 和 vblank，先查丢事件。

## 验收与停止

同条件晚呈现不超过 3% 且无连续漏帧可先收口。禁全局提频掩盖问题。

若缺现场或授权，记录条件并挂起。实际状态和上次断点见 NEXT.ps1 显示的本题记录。每次只取一个必要证据，不遍历其他目录。

## 只在需要时读

- [graphics-issue.md](../../handoff-20261219/review-1216/graphics-issue.md)
- [ui.md](../../guides/ui.md)
