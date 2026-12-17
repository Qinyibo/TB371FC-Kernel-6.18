# test-091 · ADB 恢复 + DAC 修复 + watchdog 实例确认

**结论：ADB 通了（认证、uid=0，uptime 84.72 秒即连上，比之前早约 130 秒）；两项 DAC 修复已自动执行并读回确认；watchdog 实例确认为 `qcom_wdt`，`timeout=30 / pretimeout=1`，但 sysfs 写入被拒，超时调整失败。复位窗口仍在（0106 后约 63–70 秒）。**

---

## 1. ADB 为什么之前连不上（主机侧根因）

Windows 的设备枚举**本身是对的**，注册表里能看到完整的复合拆分：

```
USB\VID_1D6B&PID_0106        → usbccgp      （复合父设备）
USB\VID_1D6B&PID_0106&MI_00  → usbser       （CDC，COM8）
USB\VID_1D6B&PID_0106&MI_02  → WINUSB       （ADB 接口）
```

问题是 **Oppo Connect 自带的 adb 36.0.1 常驻 5037，并且会重生**：它先抢到 `MI_02` 的 WinUSB 接口，
SDK 的 adb 37.0.3 在 5038 上就完全枚举不到设备（不是 unauthorized，是空表）。
084 那次记录的「Oppo 报 unauthorized、已授权的 SDK 会话拿不到 shell」是同一件事的另一面。

**修法**：主机侧常驻一个守卫，每 2 秒杀掉所有非 SDK 路径的 `adb.exe`，并维持 SDK server 在 5038。
本轮就是这个守卫生效后 ADB 才连上的 —— 没有动内核、没有重编。

## 2. DAC 修复（自动执行 + 读回）

```
before: 700 0 0 /sys/class/backlight        700 0 0 /dev/block/bootdevice        700 0 0 .../by-name
after : 755 0 0 /sys/class/backlight        711 0 0 /dev/block/bootdevice        711 0 0 .../by-name
```

与 085 文档记录的两项完全一致，读回确认。

## 3. watchdog 实例与调整尝试

| 项 | 值 |
|---|---|
| 实例 | 只有一个 `watchdog0`，`identity=qcom_wdt` |
| 状态 | `state=active`、`timeout=30`、`pretimeout=1`、`bootstatus=0` |
| `timeleft` | **节点不存在**（该驱动不导出） |
| 喂狗 | beacon trace 捕获 `pings_ok=[watchdog0@80.744623]`，120.77 秒也有过一次 |
| 改超时 | `echo 40 > .../timeout` → **Permission denied**；`echo 15 > .../pretimeout` → **Permission denied** |
| cmdline | `watchdog.open_timeout=1120`（这是 open 超时，不是运行中的 30 秒） |

sysfs 不可写，所以「调大有效超时看复位窗口是否平移」这个实验**没有做成**。
下一步只能从内核侧（cmdline 参数或模块参数）入手，或者用受控方式停喂狗做对照。

## 4. 本轮时间线

| 时刻 | 事件 |
|---|---|
| 10:01:46 | 引导 |
| 10:02:44 | 握手触发串送达 |
| 10:04:26.702 | **ADB 认证连接成功**（uptime 84.72，`uid=0`、`ro.adb.secure=1`） |
| 10:04:27 | DAC 修复完成并读回 |
| 10:04:28 | watchdog 盘点完成，sysfs 写入被拒 |
| 10:04:59 | 最后一次成功采样（uptime 117.40） |
| 10:05:52 | ADB 断开（`error: closed`） |
| — | 之后重新枚举 R108 stage-1 |

`dpu_to=0`：从 uptime 86 到 117 的每次采样里，`frame done timeout` 计数都是 **0**。

## 5. 对 090 报告的更正

按指示修正：090 那次**最后一条 CDC 数据在 09:51:00.802，USB 消失在 09:51:29.489**，
中间有约 **29 秒盲区**。因此不能断言 `enc33 frame done timeout`（128.76 秒）发生在实际断线之后 ——
它落在盲区或之前都有可能。同理，服务/组件「found」也只说明注册状态，不等于图形链路健康。

## 6. 仍未解决

- 复位窗口本身没变（0106 后约 63–70 秒），DPU 补丁没有消除它；
- TF 通道仍 `tf=off`（vold FUSE，beacon 判不出来）；
- watchdog 超时无法从 sysfs 调整。

## 7. 证据

`D:\capture\test-091\adb-091.log`、`host-guard.log`、`D:\capture\test-091c\{events.jsonl,usb-timeline.jsonl,console-cdc.txt}`
