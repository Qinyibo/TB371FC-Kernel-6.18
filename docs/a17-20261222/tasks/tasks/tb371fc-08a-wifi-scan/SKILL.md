---
name: tb371fc-08a-wifi-scan
description: 用于 TB371FC AOSP 17 的 Wi-Fi 指定网络搜不到。仅在推进或复核 08A 时使用。
---

# 08A · Wi-Fi 指定网络搜不到

## 交接时的证据

已有 ath11k 扫描时钟修复，当前不能假定所有 AP 都通过。

## 第一项动作

同一次扫网对照内核 BSS、native、框架与目标 AP 时基，不导出附近网络列表。

## 验收与停止

确认可见性、过期项过滤、关联、DHCP，禁止写死 SSID 或信道。

若缺现场或授权，记录条件并挂起。实际状态和上次断点见 NEXT.ps1 显示的本题记录。每次只取一个必要证据，不遍历其他目录。

## 只在需要时读

- [wifi-issue.md](../../handoff-20261219/review-1216/wifi-issue.md)
- [wifi.md](../../guides/wifi.md)
