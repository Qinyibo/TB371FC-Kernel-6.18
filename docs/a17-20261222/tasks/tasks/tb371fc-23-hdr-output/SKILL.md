---
name: tb371fc-23-hdr-output
description: 用于 TB371FC AOSP 17 的 内屏 10 位 HDR 输出。仅在推进或复核 23 时使用。
---

# 23 · 内屏 10 位 HDR 输出

## 交接时的证据

2026-12-21 B01。TU03 已实装，26 次回读通过。AB30 已实装，8 个平面支持 10 位 RGB，31 号 sRGB 主层实际扫出 AB30。PQ、HLG 仍为 AB24 SDR。

## 第一项动作

保持 AB30，从 TU03 到 TU03-HWC01 单换合成器，核验后实装。先测 PQ / HLG 的客户端目标及 SDR 切回，再验实际面板输出。见 [现场索引](../../live-1221-fc-r5/ANTIGRAVITY-INDEX.md) 和 [B01 实测](../../live-1221-01a2965a-r6/install-01/b01-kms.json)。

## 验收与停止

真实 HDR 模式、色阶和 SDR 切回都要验，不能只改属性。

遇阻记录具体条件，继续推进同链路独立项。实际状态和上次断点见 NEXT.ps1 显示的本题记录。每次只取一个必要证据，不遍历其他目录。

## 只在需要时读

- [venus-issue.md](../../handoff-20261219/review-1216/venus-issue.md)
- [media.md](../../guides/media.md)
