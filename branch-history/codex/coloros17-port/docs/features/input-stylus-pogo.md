# 触控、AP500U 手写笔和 POGO 键盘

- 控制器：NT36523 SPI 触控、AP500U 协议、I2C HID 键盘/触控板（17EF:6175）。
- 来源：`patches/touch/`、`patches/ack-61865/0007-input-nt36523-lenovo-tb371fc-4byte-0x7b-pen-enable.patch`、`patches/peripherals/0001-hid-i2c-add-optional-wake-gpio.patch`、`docs/PORTING/55-2026-12-05-POGO-MAGNETIC-KEYBOARD-TOUCHPAD.md`、`docs/PORTING/57-2026-12-05-AUTOROTATE-41-SENSORS-AND-AP500U-STYLUS-VERIFIED.md`。
- 有效修复：SPI 传输边界、panel enable 后 resume、4 字节 `{0x50,0x7b,0x01,0x00}` 笔启用命令和 `0x00` ACK 校验，PM8150L POGO 供电防自锁。
- 配置：`CONFIG_INPUT_TOUCHSCREEN_NT36523`、SPI、I2C HID、HID multitouch、Novatek pen DT properties。
- 实机：冷启动、落笔、4096 级压感、倾角、悬停、双侧键、多指触控板和磁吸键盘枚举。
- 跨 ROM：InputReader 映射和 stylus framework 属于 ROM 层，保持 Linux input ABI 与设备节点。
- 状态：`DEVICE_VERIFIED`。
