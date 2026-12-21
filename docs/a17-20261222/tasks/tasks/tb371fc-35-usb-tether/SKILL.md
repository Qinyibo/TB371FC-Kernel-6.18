---
name: tb371fc-35-usb-tether
description: 用于 TB371FC AOSP 17 的 USB 网络共享。仅在推进或复核 35 时使用。
---

# 35 · USB 网络共享

## 交接时的证据

设备 Tethering 选 RNDIS，内核已开，UG03 缺网络组合。两份 DeepSeek 候选仅完成初读。

## 第一项动作

复查候选相对 UG03 的完整差异、OS descriptor、权限与拔插清理。独立编译 AIDL V2 服务。

## 验收与停止

验证 RNDIS 与 RNDIS+ADB、主机网卡、DHCP/DNS/HTTPS、停共享回原 USB 组合，MTP/PTP 不退化。

若缺现场或授权，记录条件并挂起。实际状态和上次断点见 NEXT.ps1 显示的本题记录。每次只取一个必要证据，不遍历其他目录。

## 只在需要时读

- [UsbGadget.cpp](../../handoff-20261219/usb-rndis/UsbGadget.cpp)
- [init.tb371fc.gadget.rc](../../handoff-20261219/usb-rndis/init.tb371fc.gadget.rc)
- [UsbGadget.cpp](../../round1/ug03/aosp17/device/lenovo/tb371fc/usb/gadget/UsbGadget.cpp)
- [usb-issue.md](../../handoff-20261219/review-1216/usb-issue.md)
- [usb.md](../../guides/usb.md)
