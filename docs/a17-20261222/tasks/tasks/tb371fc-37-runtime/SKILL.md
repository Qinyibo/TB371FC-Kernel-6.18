---
name: tb371fc-37-runtime
description: 用于 TB371FC AOSP 17 的 内核和模块配套。仅在推进或复核 37 时使用。
---

# 37 · 内核和模块配套

## 交接时的证据

FS48 已实测 121/121 模块 ID，106 boot 加 15 vendor，6895 导入无冲突。

## 第一项动作

变更后从最新镜像解包比对实际 boot.load、依赖、版本符号和加载顺序。

## 验收与停止

同次启动取全部 Build ID，旧 101 条清单不适用。

若缺现场或授权，记录条件并挂起。实际状态和上次断点见 NEXT.ps1 显示的本题记录。每次只取一个必要证据，不遍历其他目录。

## 只在需要时读

- [fs48-live-ids.tsv](../../handoff-20261219/fs48/evidence/fs48-live-ids.tsv)
- [system.md](../../guides/system.md)
