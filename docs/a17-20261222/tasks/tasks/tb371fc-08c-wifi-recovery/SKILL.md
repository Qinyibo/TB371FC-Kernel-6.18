---
name: tb371fc-08c-wifi-recovery
description: 用于 TB371FC AOSP 17 的 ath11k 异常恢复。仅在推进或复核 08C 时使用。
---

# 08C · ath11k 异常恢复

## 交接时的证据

WR01 相关恢复补丁有过评审，是否在机须按模块 ID 核实。

## 第一项动作

先核 RDDM、重配置、thermal 注销与注册次数的资源配对。

## 验收与停止

离线故障与重入通过后等自然异常佐证，不诱发固件崩溃。

若缺现场或授权，记录条件并挂起。实际状态和上次断点见 NEXT.ps1 显示的本题记录。每次只取一个必要证据，不遍历其他目录。

## 只在需要时读

- [wifi-recovery.patch](../../handoff-20261219/review-1216/wifi-recovery.patch)
- [wifi-issue.md](../../handoff-20261219/review-1216/wifi-issue.md)
- [wifi.md](../../guides/wifi.md)
