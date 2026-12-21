---
name: tb371fc-42-selinux
description: 用于 TB371FC AOSP 17 的 SELinux 正式收口。仅在推进或复核 42 时使用。
---

# 42 · SELinux 正式收口

## 交接时的证据

机主要求功能修复后再做，当前为 Permissive。

## 第一项动作

按真实调用方、标签和最小权限逐项归因，禁止批量放行。

## 验收与停止

正式 enforcing 冷启和完整使用回归通过，不能用临时切换代替。

若缺现场或授权，记录条件并挂起。实际状态和上次断点见 NEXT.ps1 显示的本题记录。每次只取一个必要证据，不遍历其他目录。

## 只在需要时读

- [runtime-issue.md](../../handoff-20261219/review-1216/runtime-issue.md)
- [system.md](../../guides/system.md)
