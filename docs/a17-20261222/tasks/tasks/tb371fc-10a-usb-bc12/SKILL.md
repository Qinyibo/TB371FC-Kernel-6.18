---
name: tb371fc-10a-usb-bc12
description: 用于 TB371FC AOSP 17 的 USB-A 和普通 Type-C 充电识别。仅在推进或复核 10A 时使用。
---

# 10A · USB-A 和普通 Type-C 充电识别

## 交接时的证据

实机 APSD 0x10 曾把目标抬到 1600mA，AICL 当时只报 500mA。候选已通过主机逻辑测试，未编译上机。

## 第一项动作

先核后台 apk 进程，按构建卡修好 LLVM 头文件搜索，再独立编译 0010 补丁。核实 0mA 是否只在默认 Rp 的 5V 下允许 BC1.2。

## 验收与停止

用 host 负例证明旧 APSD 工作不能覆盖显式低电流。真机按 SDP/CDP/DCP/FLOAT 与 Type-C 默认、1.5A、3A 分组，验证回插、数据共存和实际输入。

若缺现场或授权，记录条件并挂起。实际状态和上次断点见 NEXT.ps1 显示的本题记录。每次只取一个必要证据，不遍历其他目录。

## 只在需要时读

- [0010-typec-contract-priority.patch](../../round1/charge/0010-typec-contract-priority.patch)
- [power-test.py](../../round1/power-test.py)
- [power-issue.md](../../handoff-20261219/review-1216/power-issue.md)
- [power.md](../../guides/power.md)
