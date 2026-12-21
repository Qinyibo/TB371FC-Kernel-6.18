---
name: tb371fc-22-player-jank
description: 用于 TB371FC AOSP 17 的 播放器及跑分视频卡顿。仅在推进或复核 22 时使用。
---

# 22 · 播放器及跑分视频卡顿

## 交接时的证据

现有线索指向应用搬运或 GC，未坐实。

## 第一项动作

用同一素材对比普通 MediaCodec 路径与目标应用，区分网络与解码。

## 验收与停止

同一片段连续播放和 seek，核内存、掉帧和时间戳。

若缺现场或授权，记录条件并挂起。实际状态和上次断点见 NEXT.ps1 显示的本题记录。每次只取一个必要证据，不遍历其他目录。

## 只在需要时读

- [venus-issue.md](../../handoff-20261219/review-1216/venus-issue.md)
- [media.md](../../guides/media.md)
