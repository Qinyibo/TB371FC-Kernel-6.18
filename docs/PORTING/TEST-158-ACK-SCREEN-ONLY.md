# test-158 · 只关屏对照真机记录

2026-12-02，Windows 再次枚举 `<DEVICE-SERIAL>/spinel` A 槽 bootloader Fastboot。沿用已刷入的 156 recovery，原镜像 SHA-256 为 `056c54869d71da561412cfe613db8495902cd9dd1468df887c4b9f2cfb3ae9e2`。158 无刷写，无 TF 卡操作。ADB 初次连接时读取到 pstore 已挂载、目录为空，没取得 157 断联后的残留日志。

| 步骤 | 真机结果 |
| --- | --- |
| 开机 | 229.457369 秒出现 `TB371FC_NATIVE_SYS_BOOT_COMPLETED=1`。 |
| 屏幕打开 | uptime 232.84 秒，Awake，屏幕 ON，亮度请求和实读同为 102。 |
| 隔离整机挂起 | 21:26:24.222，`dumpsys power` 列出 `tb371fc-display-cycle` 的 `PARTIAL_WAKE_LOCK`。 |
| 关屏 | uptime 246.47 秒，Android Asleep，屏幕 OFF，背光实读 0，`bl_power=4`，ADB 在线。 |
| 开屏 | uptime 251.19 秒，Android Awake，屏幕 ON，背光实读恢复到 102，`bl_power=0`。 |
| 回退 | Android 保持可达至 uptime 303.05 秒，主动执行 `adb reboot bootloader`。21:27:35.771 再次识别同机 Fastboot。 |

三份快照的 boot ID 均为 `0b18205b-a2ce-4ce3-bb5b-586fa2b861ff`，system_server PID 8164、SurfaceFlinger PID 7813。采集范围内无 `s2idle` 入口。开屏后 ADB 截取了 1840×2944 的画面，前台是 LineageOS SetupWizard；本次无现场目视记录。诊断 APK 卸载成功。关开测试后临时将 RAM 数据里的屏幕超时延至 600 秒，使设备在有序回退前保持可达。

原触控在冷启动第二次面板初始化的 188.495537 秒及受控开屏后的 248.177510 秒均出现 `retry=51`、状态 `0xA0`。输入节点存在，NVT IRQ 计数在三份快照均为零。161 保持其它载荷一致，验证移到面板启用后的触控恢复。

## 本机记录

日志位于 `D:/capture/test-158-ack-screen-only` 和同名 `-aux` 目录。

| 文件 | SHA-256 |
| --- | --- |
| `console-cdc.txt` | `bc553e76020c044edca491deb012c9f8680635653a6f2161a830759a453a0013` |
| `kernel-kmsg.txt` | `f6ab5e4409c3cf6a32a6e59eb0ddcf96d14eb88c8158de0fdd9bccfc679814d0` |
| `events.jsonl` | `c779767322e82c7cb2a73c7215b23b67dc759cc78d455a38df0520e31e337b9f` |
| `screen-cycle.txt` | `9c30a5e6d789aa407a2e2ddbd38dbf6feb46dec76a90fbe988b2746a06c45d18` |
| `first-adb-pstore.txt` | `6c30855d8eeae70f0a9440f20d8dcdf9b9c04298f777fb6ec61449fbed3e4afd` |
| `after-wake.png` | `ddcc11349add258e731a8d7491c8c36e309e5c8a58f3384be147d74500a2152d` |
