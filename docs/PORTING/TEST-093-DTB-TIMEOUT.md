# test-093 · DTB timeout-sec=20 上机结果

**结论：DTB 的 `timeout-sec = <0x14>` 没有存活到 Android —— ADB 一上线读到的就是 `timeout=30`。自然复位窗口本轮是 91.98 秒（比之前的 62–77 秒更长，窗口本身在漂）。**

---

## 1. 镜像与验证

| 项 | 值 |
|---|---|
| recovery | `84652a80a00d4aab8610378e86400315feacc37722933d5690456353a4ff33d2`，80,601,088 B |
| 内嵌 `payload/board.dtb` | `630e24f367e2e526dcf1637eedfbbc6024d0246d45a3db7db44caaa4fe0e20e9`（113,161 B） |
| `fdtget -t x ... /soc@0/watchdog timeout-sec` | **`14`（=20 秒）**，节点属性已含该项 |
| 内嵌 `payload/Image` | `4cd21935a6c8385b0cb8d9f95a8c41917f752ed6e2c1d7934cac31acb9d9c780` |

## 2. 运行时读数（ADB 首次连上，uptime 93.67）

```
identity=qcom_wdt  state=active  timeout=30  pretimeout=1  max=32  min=1
pidof watchdogd=425     watchdogd-gsi=(空)
```

- `max=32`，所以 20 是合法值；
- 但读到的一直是 30，直到设备复位都没有变化；
- 说明 **`watchdogd`（interval 10 + margin 20）在打开 `/dev/watchdog` 时用 `WDIOC_SETTIMEOUT(30)` 覆盖掉了 DT 的 20**。

## 3. 本轮自然窗口

| 时刻 | 事件 |
|---|---|
| 10:43:13.748 | 诊断 USB `0106` 出现 |
| 10:43:15.151 | ADB 连上（首个可读时刻） |
| 10:44:45.732 | `0106` 消失 → **91.98 秒** |
| 10:44:46.685 | 设备失联（ADB 首见后 91.5 秒） |

喂狗全程正常：trace 里每次采样都能看到 `watchdog_ping: watchdog0 err=0`。

## 4. 窗口在漂，这点很重要

| 轮次 | 0106 → 失联 |
|---|---|
| 090 | 63.0 s |
| 091 | 63.0 s |
| 092b（停喂狗） | 停喂后 ~30–36 s 复位（硬件 bite） |
| 093 | **92.0 s** |

62 / 63 / 72 / 77 / 92 —— 窗口不是固定值。用「某个固定定时器」解释不了，用「喂狗中断停了 30 秒」也不完全对得上（那要求最后一 ping 恰好落在线前 30 秒）。

## 5. 下一步（已派）

驱动覆盖：在 `qcom_wdt_set_timeout()` 里把 timeout 钳到 20 秒，让 watchdogd 的 30 请求无效。
这样无论 watchdogd 怎么设，硬件 bite 都是 20 秒 —— 以此判断自然窗口是否随之下移。

## 6. 证据

`D:\capture\test-093\adb-093.log`、`events.jsonl`、`usb-timeline.jsonl`、`console-cdc.txt`
