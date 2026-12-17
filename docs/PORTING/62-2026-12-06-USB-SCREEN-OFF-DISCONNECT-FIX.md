# 62. ACK 6.18.65 息屏 USB 丢失根因定位与 DWC3 唤醒源修复

- 日期：2026-12-06（CST）
- 验证层级：`DEVICE_VERIFIED`（实机 `device-01`，Lenovo TB371FC / SM8250，A 槽，`product: spinel`，`unlocked: yes`）
- 内核补丁：[0013-usb-dwc3-keep-awake-while-gadget-connected.patch](file:///Users/<HOSTUSER>/Documents/ChatGPT/6.18%20内核移植/patches/ack-61865/0013-usb-dwc3-keep-awake-while-gadget-connected.patch)
- 脱敏实机证据：[2026-12-06-usb-screen-off-stay-awake-verified.txt](file:///Users/<HOSTUSER>/Documents/ChatGPT/6.18%20内核移植/evidence/android/2026-12-06-usb-screen-off-stay-awake-verified.txt)

## 一、故障现象与根因

- **复现现象**：在有线 USB ADB 在线状态下息屏，约 2 秒后主机端 USB 立即断开，板端 `udc/state` 由 `configured` 变为 `not attached`，唤醒屏幕后亦无法自动重连，必须重新插拔 USB 线。
- **现场内核日志**：
  ```text
  [  893.145831] PM: suspend entry (s2idle)
  [  893.226497] dwc3-qcom-legacy a6f8800.usb: port-1 HS-PHY not in L2
  ```
- **代码根因**：
  1. 息屏后 Android `system_suspend` HAL 发起 `s2idle` 休眠；
  2. Linux 6.18 主线 `drivers/usb/dwc3/core.c` 中，`dwc3_runtime_checks()` 虽然会在 `dwc->connected == true` 时返回 `-EBUSY` 阻止 runtime suspend，但 `dwc3_suspend_common()` 在系统级 suspend 的 `DWC3_GCTL_PRTCAP_DEVICE` 分支下未做保护，直接调用 `dwc3_gadget_suspend(dwc)`（内部 `dwc3_gadget_soft_disconnect()` 拉低 D+ 上拉电阻断开连接）并执行 `dwc3_core_exit(dwc)` 关闭控制器；
  3. 随后的 `dwc3-qcom-legacy` 强行关闭时钟并报 `port-1 HS-PHY not in L2`，导致主机端活跃 USB 连接彻底中断。

## 二、修复方案

通过 [0013-usb-dwc3-keep-awake-while-gadget-connected.patch](file:///Users/<HOSTUSER>/Documents/ChatGPT/6.18%20内核移植/patches/ack-61865/0013-usb-dwc3-keep-awake-while-gadget-connected.patch) 对 `drivers/usb/dwc3/gadget.c` 与 `drivers/usb/dwc3/core.c` 做两处极简修复（零结构体/ABI 变更）：

1. **`gadget.c` 统一管理 `wakeup_source`**：新增 `dwc3_gadget_set_connected(struct dwc3 *dwc, bool connected)` 替换全部 4 处 `dwc->connected` 赋值并在 `dwc3_gadget_exit()` 中兜底释放：
   - 当 USB Gadget 与主机完成握手连接（`dwc->connected = true`）时调用 `pm_stay_awake(dwc->dev)`，通过内核原生 `wakeup_source` 通知 `system_suspend` 安静暂停 `s2idle`（无 suspend 重试风暴，同时屏幕/触控/显示管线照常息屏关闭）；
   - 当拔线断开（`disconnect` / `soft_disconnect` / `exit`）或仅插纯充电器无 USB 数据握手时调用 `pm_relax(dwc->dev)`，恢复正常 `s2idle` 深度省电。
2. **`core.c` 竞态兜底**：在 `dwc3_suspend_common()` 的 `DWC3_GCTL_PRTCAP_DEVICE` 分支增加 `if (dwc->connected) return -EBUSY;`，杜绝时序窗口下强行断开活跃 USB 连接。

## 三、实机验收结果

- 新 `boot_a.img` SHA-256：`e035606a1278ddbfcf03714a941cea0fd3d983c6a6a7d95dbba0945a123402dc`（仅刷写 `boot_a`）。
- 息屏（`mWakefulness=Dozing`）连续 30 秒每 3 秒实测 `adb shell` 交互：10/10 全部保持 `udc=configured speed=high-speed`，`suspend_stats/success=0 fail=0`，`dmesg` 零 `PM: suspend` 重试与零 `port-1 HS-PHY not in L2`。
- `KEYCODE_WAKEUP` 瞬间恢复 `mWakefulness=Awake`，Venus 硬解服务 `android.hardware.media.c2.IComponentStore/v4l2: found` 无回归。
