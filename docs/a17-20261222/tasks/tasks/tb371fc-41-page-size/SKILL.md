---
name: tb371fc-41-page-size
description: 用于 TB371FC AOSP 17 的 4 KiB 与 16 KiB 页兼容。仅在推进或复核 41 时使用。
---

# 41 · 4 KiB 与 16 KiB 页兼容

## 交接时的证据

当前内核 4 KiB，仅已核准 17 SSC 和 9 QSEE/指纹专有件例外。

## 第一项动作

按模块和确切哈希核对，其他源码 ELF 保持 16 KiB 对齐。

## 验收与停止

不能全局豁免、改闭源字节或提前宣称支持 16 KiB 内核。

若缺现场或授权，记录条件并挂起。实际状态和上次断点见 NEXT.ps1 显示的本题记录。每次只取一个必要证据，不遍历其他目录。

## 只在需要时读

- [runtime-issue.md](../../handoff-20261219/review-1216/runtime-issue.md)
- [system.md](../../guides/system.md)
