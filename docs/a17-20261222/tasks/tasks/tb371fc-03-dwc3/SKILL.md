---
name: tb371fc-03-dwc3
description: 用于 TB371FC AOSP 17 的 拔坞后 ADB 不回连。仅在推进或复核 03 时使用。
---

# 03 · 拔坞后 ADB 不回连

## 交接时的证据

曾报 ep0out 启动失败。旧 EP01 基于更早内核，仅可参考。

## 第一项动作

围绕当前 QMP01 核对 UDC bind 之后 EP0 配置首错、IRQ 清理、soft_reset 返回值，区分主机未枚举。

## 验收与停止

接回电脑能自动恢复，不靠重启 adbd。IRQ、EP0 双向和角色重入都要核对。

若缺现场或授权，记录条件并挂起。实际状态和上次断点见 NEXT.ps1 显示的本题记录。每次只取一个必要证据，不遍历其他目录。

## 只在需要时读

- [ep0pack-dwc3.patch](../../handoff-20261219/review-1216/ep0pack-dwc3.patch)
- [qmp-QMP-REVIEW.md](../../handoff-20261219/review-1216/qmp-QMP-REVIEW.md)
- [dock.md](../../guides/dock.md)
