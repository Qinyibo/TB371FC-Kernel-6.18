# USB、OTG 和 DP Alt Mode

- 控制器：DWC3 `a600000.usb`、PS5169 Type-C redriver/mux，USB ADB 设备 ID `18d1:4ee7`。
- 来源：`patches/ack-61865/0013-usb-dwc3-keep-awake-while-gadget-connected.patch`、`patches/ack-61865/0016-usb-typec-ps5169-optional-reset-gpio.patch`、`patches/peripherals/0005-usb-typec-stage-ps5169-redriver-driver.patch`、`docs/PORTING/62-2026-12-06-USB-SCREEN-OFF-DISCONNECT-FIX.md`、`docs/PORTING/73-2026-12-07-TYPEC-DP-ALTMODE-PS5169.md`。
- 有效修复：gadget 连接时保持唤醒、PS5169 reset GPIO、I2C 错误传播和屏幕关闭时 USB 不断线。
- 实机：有线 ADB 冷启动、`adb push`、OTG、正反插、DP Alt Mode 和错误重试。
- 跨 ROM：UsbDeviceManager、Vold 和 DisplayPort policy 属于 ROM 层，不能把 LOS init 服务复制到其他 ROM。
- 状态：ADB/OTG 有 `DEVICE_VERIFIED`，PS5169 DP 正反插仍为 `PARTIAL`。
