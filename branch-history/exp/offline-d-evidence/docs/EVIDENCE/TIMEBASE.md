# 时间基准对照表（TB371FC 采集）

用途：把 test-076 这类"内核日志突然停掉"的现象换算到主机时刻，并给出误差范围。
数据来源：两次 test-076 采集的 48 / 155 个 `(host_monotonic, /proc/uptime)` 锚点，
以及 `los23-evidence-collect.py` 收工时自动写出的 `timebase.json`。

## 1. 各基准

| 基准 | 来源 | 零点 | 分辨率 | 实测误差 | 备注 |
|---|---|---|---|---|---|
| 主机 CLOCK_MONOTONIC（QPC） | `time.monotonic_ns()` | 无纪元 | ~100 ns | 与主机墙钟的锚点误差 <1 ms | 只能同一次主机启动内比较 |
| 主机墙钟 | `time.time_ns()` / UTC ISO | Unix | 1 ms（输出精度） | NTP 台阶，可能跳变 | 与 monotonic 只锚定一次 |
| 主机 `GetTickCount64` | kernel32 | 主机启动 | 15.6 ms | 用于交叉校验 QPC | 挂起时包含/不包含的语义与 QPC 不同 |
| 设备 `/proc/uptime` | CLOCK_BOOTTIME | 内核启动 | 10 ms | 两次拟合残差 ≤42 ms / ≤33 ms | **含 suspend**；本机诊断期无 suspend |
| printk / `/dev/kmsg` 时戳（`,<usec>,`） | local_clock | 内核启动 | 1 µs | 与 uptime 的差 = suspend 累计 | test-076 无 suspend，两者可视为同一刻度 |
| tracefs（trace_pipe） | local clock | 内核启动 | ns 级 | 同上 | `watchdog-trace.txt` 用的是这个 |
| Android logcat `threadtime` RTC | 设备墙钟 | Unix | 1 ms | **未知**（设备无 NTP/GNSS） | 必须用 `date +%s` 锚点换算 |
| 主机 USB 检测 | `pnputil` 采样 | 主机 | 采样周期 | 旧实现 ±5.8 s；新实现 ±0.21 s | 200 ms 周期 + 单次 11 ms |
| PMIC 复位原因 | 下次 boot 0.579 s 的 printk | — | — | 无绝对时刻 | 只回答"是否 Hard Reset / PS_HOLD" |

## 2. 换算公式

同一内核 boot（同一 `boot_id`）内：

```
kernel_uptime_s ≈ intercept + slope × (host_monotonic_ns / 1e9)
```

由采集器每次成功快照的 `(host_monotonic_ns, /proc/uptime)` 最小二乘得到，
按 `boot_id` 分组；**跨内核必须重新拟合**（R108 的 4.19 与 6.18 是两个 boot_id）。

实测两次：

| 轮次 | slope | intercept | 残差上限 | 样本 |
|---|---|---|---|---|
| quiet-console | 1.000021592 | −21629.512 | 42 ms | 48 |
| watchdog-pretimeout | 1.000049445 | −22076.543 | 33 ms | 155 |

slope 偏离 1.0 的量即主机与设备时钟的相对漂移：+22 ppm / +49 ppm，
在 35 s 外推上只有 0.8–1.7 ms，可忽略。

反解某个主机时刻的设备 uptime：

```
uptime = intercept + slope × mono
误差 ≈ 拟合残差(≤42 ms) + slope 误差 × Δt(≈0) + 主机采样误差(≤0.21 s)
```

对本例（Δ≈35 s）：**总误差 <0.3 s**，远优于旧实现的 5.8 s。

## 3. 采集器怎么保证这些基准成对出现

`los23-evidence-collect.py` 每次快照在**同一个 adb shell 调用**里取：

```
cat /proc/uptime
printf "boot_id="; cat /proc/sys/kernel/random/boot_id
printf "rtc="; date +%s
printf "loglevel="; cat /proc/sys/kernel/printk
watchdog state/timeout/pretimeout/timeleft
```

因此 `(host_monotonic_ns, uptime, boot_id, rtc)` 是同一次往返，
不存在"两条命令之间设备重启"的歧义。收工时写 `timebase.json`：

- `boots[]`：每个 `boot_id` 一组 slope/intercept/残差/首末时刻/RTC 偏移中位数；
  **每个 boot 单独拟合**，R108 的 4.19 与 6.18 不会混在一起。
- `active_boot`：样本最晚且已拟合的 boot（只用于"最后一次快照"这一类汇总值）。
- `timeline{}`：关键时刻，见下面的三时刻表。
- `derived{}`：数值化结果，每个 uptime 都用**事件所属 boot** 的拟合换算，
  不会拿后来的 boot 外推前一个 boot 的事件。

### 3.1 三个必须分开的时刻

| `timeline` 键 | 含义 | 076 实测 |
|---|---|---|
| `log_last_output` | 最后一条日志字节（kmsg 或 CDC；`channel` 指明是哪条） | 253.712 s（kmsg） |
| `adb_lost` | 设备被看见过之后第一次 ADB 失联（`cause`：`device_absent` / `server_unreachable` / `snapshot_stall`） | 253.712 s（`device_absent`） |
| `usb_disconnect_detected` | 第一个"有效但无匹配接口"的 USB 样本 | 288.207 s |

`kernel_log_last_output` / `console_last_output` / `usb_last_present` /
`usb_reappeared` / `adb_last_seen` 是同族的辅助锚点；`derived` 里给出
`adb_loss_to_usb_disconnect_s` 与 `unlogged_window_s`。

每个条目都带 `source`、`host_monotonic_ns`、`utc`；能拟合时还带 `boot_id`、
`kernel_uptime_s`、`extrapolation_s`（越过该 boot 最后一次快照多少秒）和
`fit_residual_max_s`。**外推误差**按 `extrapolation_s × slope 偏差 + 残差` 估，
076 的 34.5 s 外推合计 < 0.3 s（见 §2）。

### 3.2 失联与断开的判定规则（避免把"没采样到"当成"掉了"）

| 现象 | 判定 | 不判定的情况 |
|---|---|---|
| ADB 启动阶段没出现 | `adb_not_yet_visible`，**不是失联**，不延长窗口 | 从没被看见过就不算丢失 |
| ADB 从 server 列表消失 | `adb_lost`（`cause=device_absent`） | — |
| server 不响应 | `adb_lost`（`cause=server_unreachable`） | — |
| server 仍列设备但连续 N 次快照超时 | `adb_lost`（`cause=snapshot_stall`，N 默认 3） | 单次超时只记 `snapshot_failing` |
| pnputil 非零退出 / 超时 / 输出里没有 `Instance ID` | `usb_sample_failed`，**USB 状态保持不变** | 绝不转换成"空设备列表" |
| 有效样本里没有匹配接口 | `usb_absent`（唯一可判定物理断开的路径） | 需要先有过"存在"状态 |
| CDC 端口不在枚举里 | `console_detached`（`reason=port_vanished`） | 与 USB 断开互不牵连 |

## 4. 用真实 076 时序做的回放校验

`los23-evidence-076-pretimeout-replay.json` 是从
`outputs/.../local-test-076-watchdog-pretimeout-collector` 的
`snapshots.jsonl` + `events.jsonl` 生成的时序文件（原文件保留，未重新生成），用
`los23-evidence-collect.py <out> --simulate <json>` 回放，得到：

```
log_last_output               2026-11-30T06:28:23.451+00:00  (kernel-kmsg)
adb_lost                      2026-11-30T06:28:23.451+00:00  (device_absent)
usb_disconnect_detected       2026-11-30T06:28:57.944+00:00

last_snapshot_uptime_s        248.54
last_kmsg_uptime_s            253.712
adb_lost_uptime_s             253.712
usb_absence_detected_uptime_s 288.207
last_evidence_uptime_s        253.712
unlogged_window_s             34.495
adb_loss_to_usb_disconnect_s  34.495
fit_residual_max_s            0.025
```

与手工按同一拟合算出的 288.21 / 34.5 s 一致，说明换算链路本身没有偏差。
（该回放文件不含 console 字节——真实那一轮也没抓 console，这正是 §2 的缺口；
回归测试专门断言"不许凭空造 console 字节"。）

再以 `--seconds 300` 回放一次：采集器在第 300 秒停住，`usb_disconnect_detected`
为 `null`——到点就停，不会把时序文件后半段的断开算进来。

## 5. 已知限制

1. `/proc/uptime` 是 BOOTTIME：若设备进入 suspend，它与 printk 的 local_clock 会分叉，
   拟合残差会明显变大——看见残差 >200 ms 就先查是否有 suspend。
2. 设备 RTC 没有可信时间源：`threadtime` 只能靠同一快照里的 `date +%s` 与主机墙钟
   做一次偏移，偏移量本身有 ±1 s 的量化误差。
3. USB 检测时刻是"主机发现它没了"，不是"它掉了"；两者差一个采样周期，
   再加上 gadget 拆除/bootloader 的时间（观察值 7.5–9.3 s）。
4. 主机 `CLOCK_MONOTONIC` 与 `GetTickCount64` 在挂起后语义不同，
   采集器两个都记，跨挂起的事件用 tick 交叉校验。
