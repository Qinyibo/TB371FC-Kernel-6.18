---
name: tb371fc-48-f2fs
description: 用于 TB371FC AOSP 17 的 定期卡启动动画。仅在推进或复核 48 时使用。
---

# 48 · 定期卡启动动画

## 交接时的证据

FS48 实机修复第 146 段，源码 c5756ff，已解锁并跨过历史复发窗口。

## 第一项动作

仅复发时读同一次启动的 fsck、dm 映射和 GC 首错。不得复用旧授权修盘。

## 验收与停止

CP Good、检查点推进、GC 成功且无新停检。损坏最初来源未知。

若缺现场或授权，记录条件并挂起。实际状态和上次断点见 NEXT.ps1 显示的本题记录。每次只取一个必要证据，不遍历其他目录。

## 只在需要时读

- [FS48.patch](../../handoff-20261219/fs48/FS48.patch)
- [long-verify.txt](../../handoff-20261219/fs48/evidence/long-verify.txt)
- [system.md](../../guides/system.md)
