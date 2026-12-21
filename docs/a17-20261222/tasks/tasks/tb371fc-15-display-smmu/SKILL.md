---
name: tb371fc-15-display-smmu
description: 用于 TB371FC AOSP 17 的 显示侧 SMMU 异常。仅在推进或复核 15 时使用。
---

# 15 · 显示侧 SMMU 异常

## 交接时的证据

旧 cb=13 报错与跑分卡顿时间没有重合。

## 第一项动作

对齐 fault 时刻、上下文、导入对象、释放和 fence。

## 验收与停止

按原任务负载复测映射生命周期，禁关闭 IOMMU。

若缺现场或授权，记录条件并挂起。实际状态和上次断点见 NEXT.ps1 显示的本题记录。每次只取一个必要证据，不遍历其他目录。

## 只在需要时读

- [graphics-issue.md](../../handoff-20261219/review-1216/graphics-issue.md)
- [ui.md](../../guides/ui.md)
