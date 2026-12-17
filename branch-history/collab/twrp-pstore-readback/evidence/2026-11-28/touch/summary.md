# TB371FC device01 天马触控实机验收 · 2026-11-28

基线为同一台平板通过显示验收的 `6.18.64-tb371fc-diag-m2+`。沿用其 Image、命令行、构建产出的三个模块和同机内存映射。云端增量编译触控设备树，增加 `spi@880000/touchscreen@0`，封装 `novatek_ts_tm_fw_6.bin` 与 CDC evdev 取证脚本。驱动经 SPI 将触控固件加载到控制器 SRAM。

- `device01 / spinel / A 槽` 仅写入 `recovery_a`。候选 `43fbb4251ef1f8a8a8c3a07a2d0ad741a86af3f23584a811706690e8b2bb7cbf`，75,304,960 字节，Fastboot 发送和写入返回 `OKAY`。
- 第二阶段完整 CDC 报告到达。依次加载 KTZ8866、天马面板、Novatek 触控模块。触控输入节点 `NVTCapacitiveTouchScreen` 通过 SPI 注册，可采集 evdev 数据。
- 采集 96 个 ARM64 evdev 事件，含 3 个接触 ID、2 个接触结束事件和变化的坐标（X 9589–11365, Y 4980–11594）。坐标是驱动原始值。彩条模式用于测试时辨认屏幕。
- 采集完成后经 CDC 回到 bootloader Fastboot，保留触控候选。本次验收覆盖划动和点按产生的内核输入事件。坐标校准、休眠恢复和 Android 输入链路未测。

原始证据位于 `test-001/`，包括 `touch-events.json`、`touch-status.log`、`dmesg.log` 和 `returned-fastboot.json`。候选与载荷清单在 `candidate/`。
