---
name: tb371fc-20-venus-recovery
description: 用于 TB371FC AOSP 17 的 Venus 固件首次异常和恢复。仅在推进或复核 20 时使用。
---

# 20 · Venus 固件首次异常和恢复

## 交接时的证据

重载缺件已补，旧 FW06 记录 11 件。首次 fatal 仍需复核。

## 第一项动作

只核当前固件与进程加载、编码切解码时会话释放和最早错误。

## 验收与停止

连续切换 AVC、HEVC 编解码无 fatal，正常释放重入。

若缺现场或授权，记录条件并挂起。实际状态和上次断点见 NEXT.ps1 显示的本题记录。每次只取一个必要证据，不遍历其他目录。

## 只在需要时读

- [venus-issue.md](../../handoff-20261219/review-1216/venus-issue.md)
- [media.md](../../guides/media.md)
