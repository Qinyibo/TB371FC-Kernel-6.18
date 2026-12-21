---
name: tb371fc-10b-fixed-pd
description: 用于 TB371FC AOSP 17 的 固定 PD 合约与换挡。仅在推进或复核 10B 时使用。
---

# 10B · 固定 PD 合约与换挡

## 交接时的证据

设备树 5V/3A、9V/3A、12V/2.5A。运行模块确认固定高压输入上限 24W，旧 65W 电源曾掉压。

## 第一项动作

核对从高压回 5V 时 allowance、AICL、ICL override 三者。分开检查接收 Source_Cap、请求前、PS_RDY、硬复位和拔线，禁止照猜测写寄存器。

## 验收与停止

比较纯 5V、9V、12V、低电流合同、重协商与多口分流。记录合同、ICL 回读、实测输入和热回落，不超过源端或板级上限。

若缺现场或授权，记录条件并挂起。实际状态和上次断点见 NEXT.ps1 显示的本题记录。每次只取一个必要证据，不遍历其他目录。

## 只在需要时读

- [qcom_pmic_typec_port.c](../../round1/board/drivers/usb/typec/tcpm/qcom/qcom_pmic_typec_port.c)
- [tcpm.c](../../round1/board/drivers/usb/typec/tcpm/tcpm.c)
- [power-issue.md](../../handoff-20261219/review-1216/power-issue.md)
- [power.md](../../guides/power.md)
