---
name: tb371fc-08d-wifi-pno
description: 用于 TB371FC AOSP 17 的 熄屏自动重连与默认策略。仅在推进或复核 08D 时使用。
---

# 08D · 熄屏自动重连与默认策略

## 2026-12-21 接手断点

先看 [V11 后的交接](../../live-1221-01a2965a-w08/GEMINI-HANDOFF.md)。W01 有 Fastboot 写入记录，尚缺启动和回读收据。V12 未写。先核实同机和启动状态，保留 b01.attempt。下述 PNO 条目为早期证据。

## 交接时的证据

PNO01 资源保留。开关为 true 时历史 4/4，不能代表全新安装。

## 第一项动作

核实际 DeviceConfig、RRO 和深睡背景扫描，区分配置与真实失联。

## 验收与停止

现场拔线后 3 轮找回、DHCP、DNS、HTTPS 和耗电，禁止清数据制造新装。

若缺现场或授权，记录条件并挂起。实际状态和上次断点见 NEXT.ps1 显示的本题记录。每次只取一个必要证据，不遍历其他目录。

## 只在需要时读

- [wifi-issue.md](../../handoff-20261219/review-1216/wifi-issue.md)
- [wifi.md](../../guides/wifi.md)
