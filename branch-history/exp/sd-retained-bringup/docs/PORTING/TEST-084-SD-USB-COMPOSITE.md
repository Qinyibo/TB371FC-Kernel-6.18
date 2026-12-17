# test-084 · USB 复合接口对照

以 082 为基线。保持卡在平板内，保留 082 的 Image、DTB、cmdline 和三份镜像清单。第二阶段 initramfs 的 45 个成员中只替换 `/init`，将 gadget 设备类由 `02/02/01` 调整为复合设备 `ef/02/01`。没有 083 的交接延时。回读通过的 80,601,088 字节 boot v2 recovery SHA-256 为 `5f74e010d96d56643973a9ebe5c5e26144108368513c10e651ac5587e71db06d`，执行端在 `outputs/tb371fc-linux618-android16/local-test-084-sd-usb-composite/`。核对 HA1W0JA3 后只刷写 `recovery_a`。

- Windows 在 PID `0106` 下通过 `usbccgp` 枚举父设备，`MI_00` 由 `usbser` 接管并出现 COM8，`MI_02` 单独由 WinUSB 接管。主机成功从 COM7 切换到 COM8，读到 Android 阶段的 watchdog 与框架记录。Oppo Connect 占用的 5037 ADB server 一度报告设备 `unauthorized`，本机已有授权的 SDK 5038 会话未取得 084 的 shell。
- 最后捕获的成功喂狗为内核 117.474 秒。126.277 秒报告 `enc33 frame done timeout`，之后仍见 127.88 秒 beacon。083 在 244.821 秒记录同一路径超时，两轮发生时间相差约 118.5 秒，接近 083 的 120 秒人为延时。仍缺直接因果证据。
- 北京时间 03:08:10.474 出现 `0106`，03:09:23.568 消失，间隔 73.094 秒。03:09:41.459 枚举 R108。未验收 `sys.boot_completed=1` 或桌面。

[启动记录、USB 描述符和 Windows 驱动栈](../../evidence/los23/local-test-084-sd-usb-composite/)
