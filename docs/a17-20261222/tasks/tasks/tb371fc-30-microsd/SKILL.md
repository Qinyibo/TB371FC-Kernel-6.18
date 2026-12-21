---
name: tb371fc-30-microsd
description: 用于 TB371FC AOSP 17 的 microSD 和 exFAT。仅在推进或复核 30 时使用。
---

# 30 · microSD 和 exFAT

## 交接时的证据

FAT 公开卷能用，exFAT 和唤醒后恢复未全验。与 UFS 开机无依赖。

## 第一项动作

等独立测试卡，先核只读识别和供电状态。

## 验收与停止

安全挂载、授权样本校验、弹出和恢复，无格式化或擦写旧卡。

若缺现场或授权，记录条件并挂起。实际状态和上次断点见 NEXT.ps1 显示的本题记录。每次只取一个必要证据，不遍历其他目录。

## 只在需要时读

- [periph-issue.md](../../handoff-20261219/review-1216/periph-issue.md)
- [periph.md](../../guides/periph.md)
