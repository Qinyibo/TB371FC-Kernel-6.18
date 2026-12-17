# test-081 R2 · 两轮异常复位时间线与共同特征

时间：2026-11-30 23:47–23:58（Asia/Shanghai）
镜像：`vendor-graphics-v2.raw 3c51c02d…` + recovery r2 `9224a76c…`
**结论先行：两轮都在 stage2 起来后约 162–166 秒被复位，且复位前内核控制台已静默约 70–120 秒；捕获到的控制台没有 panic / oops / BUG，恢复阶段的转储里 PMIC 看门狗 bark/snarl 计数有增长。**

> **更正上一轮判断**：先前把 `Power-on reason: Triggered from Hard Reset and 'cold' boot`
> 当作「人为断电」是错的。用户确认未触碰平板，且 076 历史复位也有同样记录。
> 该记录只说明 PMIC 看到了一次硬复位，**不能区分人为、看门狗、PMIC 复位**。

---

## 1. 两轮时间线

### Run 1（23:47 引导）

| 时刻 | 事件 | 来源 |
|---|---|---|
| 23:47:24.536 | `fastboot reboot recovery`（**我主动发的**） | 主控命令 |
| 23:47:41.470 | R108 stage1 枚举 | events.jsonl |
| 23:47:43.564 | marker `online CPUs: 0` | events.jsonl |
| 23:47:48.877 | marker `6.18 handoff ready` | events.jsonl |
| 23:47:59.033 | `handshake_sent`（ready 后 6 s，正确） | events.jsonl |
| 23:48:19.736 | stage1 退出，`android_usb`（PID 0104→0106） | events.jsonl |
| 88.07 s uptime | AUTOCONFIG START（zygote `<unset>`） | console |
| 88.18–88.85 s | memfd / dexopt / audio / lights / pdb / fingerprint 六项 OK | console |
| 88.9 s | `starting service 'surfaceflinger'` pid 781 | console |
| **89.61 s** | **控制台最后一条内核时间戳** | console |
| 23:49:46.674 | 主机最后一次收到该通道新字节 | console-chunks |
| **23:51:01.236** | **USB 消失（复位）** | events.jsonl |
| 23:51:12.127 | R108 stage1 重新枚举（消失 11 s） | events.jsonl |

- 从 `android_usb` 出现到复位：**161.5 s**
- 从 `handshake_sent` 到复位：**182.2 s**
- 控制台最后时间戳 89.6 s，复位发生在内核启动后约 215 s → **约 125 s 无控制台输出**

### Run 2（23:53 独立引导，未重刷）

| 时刻 | 事件 | 来源 |
|---|---|---|
| 23:53:34 | `fastboot reboot recovery`（**我主动发的**） | 主控命令 |
| 23:53:54.643 | R108 stage1 枚举 | events.jsonl |
| 23:54:02.018 | marker `6.18 handoff ready` | events.jsonl |
| 23:54:11.909 | `handshake_sent` | events.jsonl |
| 23:54:32.471 | stage1 退出，`android_usb` 出现 | events.jsonl |
| 88.18–88.85 s | AUTOCONFIG 六项 OK（pdb → loop54） | console |
| 88.9 s | `starting service 'surfaceflinger'` pid 781 | console |
| **92.95 s** | **控制台最后一条内核时间戳** | console |
| **23:57:18.159** | **USB 消失（复位）** | events.jsonl |
| 23:57:36.096 | R108 stage1 重新枚举（消失 18 s） | events.jsonl |

- 从 `android_usb` 出现到复位：**165.7 s**
- 从 `handshake_sent` 到复位：**186.3 s**
- 控制台最后时间戳 92.9 s → 复位前 **约 120 s 无控制台输出**

## 2. 共同特征（两轮一致）

| 特征 | Run 1 | Run 2 |
|---|---|---|
| stage2 存活 | **161.5 s** | **165.7 s** |
| 控制台最后 uptime | 89.6 s | 93.0 s |
| 复位前控制台静默 | ~125 s | ~120 s |
| AUTOCONFIG 六项 | 全 OK | 全 OK |
| `surfaceflinger` 已启动 | 是（pid 781） | 是（pid 781） |
| system_server 是否起来 | **否**（zygote 仍 `<unset>`） | **否**（同样 `<unset>`） |
| R108 重新枚举 | 11 s 后 | 18 s 后 |
| kernel panic / oops / BUG | **无** | **无** |

**两轮差值只有 4 秒**，同一失效点。

## 3. 看门狗证据

恢复阶段控制台里出现 `/proc/interrupts` 转储，PMIC 看门狗两路中断计数：

```
487:  pmic_arb 559939620 Edge   wdog-snarl
488:  pmic_arb 560005156 Edge   wdog-bark
```

两轮转储中都出现从 `0` 递增到 **`wdog-snarl=8` / `wdog-bark=4`** 的序列。

**判读保留**：这两路计数可能是跨启动累计（PMIC 计数器未必随重启清零），
两轮数值完全相同也支持「累计」这一解释。**目前只能说「有看门狗活动」，不能说「本轮被看门狗咬了几次」。**

另外，stage1 自己打过一行：

```
[   22.823336] TB371FC R108 source handoff: 6.18 handoff armed: kernel shutdown without explicit UDC unbind
```

说明 6.18 内核结束方式**不是**正常的 UDC unbind 收尾。

## 4. 未取到的证据（如实标注）

| 要求 | 状态 | 原因 |
|---|---|---|
| 复位时内核 uptime | 只能给到**最后可见 89.6 / 93.0 s** | 控制台在复位前约 2 分钟已静默 |
| 最后成功喂狗时间 | **未取到** | ADB 全程没上来，无法读 `watchdog/*/timeleft` |
| 复位前最后 60 秒 kmsg | **未取到** | 控制台该时段无输出 |
| 复位前最后 60 秒 logcat | **未取到** | ADB 从未上线（`adb devices` 全程为空） |
| AUTOCONFIG 七项实际结果 | 前六项 OK，**第七项 console 与 DONE 不可见** | 第七项本身是 `dmesg -n 4`，执行后 loglevel=4 会**压掉后续 6 级标记**，这是设计副作用 |
| Framework 最后阶段 | `zygote` 仍 `<unset>`，`system_server` 未起 | 两轮一致 |
| PMIC PON/POFF 原始记录 | 已存（见第 6 节） | 完整行 |
| USB 断开与 R108 重新枚举 | 已存 | events.jsonl + usb-timeline.jsonl |

## 5. 脚本是否发过复位命令

- 采集器：源码声明「No device command is issued by this file」，实跑日志里只有握手写串
  （`handshake-writes.txt` = 17 字节 `TB371FC-LINUX618\n`）。
- **我主动执行的复位只有两次**：`fastboot reboot recovery` @ 23:47:24 与 23:53:34，
  用于把设备引导进已刷好的 recovery。两次都早于各自那一轮的 stage2 启动。
- 两次异常复位（23:51:01、23:57:18）**没有任何我方进程发出过 reboot 类命令**。

## 6. PMIC 原始记录（两轮相同）

```
[    0.466372] qcom,qpnp-power-on ... PMIC@SID0 Power-on reason: Triggered from Hard Reset and 'cold' boot
[    0.466931] qcom,qpnp-power-on ... PMIC@SID2 Power-on reason: Triggered from CBL (External Power Supply) and 'cold' boot
[    0.467123] qcom,qpnp-power-on ... PMIC@SID4 Power-on reason: Triggered from PON1 (Secondary PMIC) and 'cold' boot
```

## 7. 证据位置

- 第一轮完整冻结：`D:\capture\test-081-run1-FROZEN-20261130-235712\`
  （console-cdc.txt 4,387,947 B，sha256 `e5c86dac…4e6`；events.jsonl；usb-timeline.jsonl；usb-monitor.jsonl）
- 第二轮：`D:\capture\test-081-run2\`（未覆盖第一轮）
- 两轮各自独立的采集目录与握手会话，**旧采集器在第二轮启动前已停止**，没有重复发送触发串。

## 8. 待裁决

按指令已**停止重复引导**，设备停在 stage1 等待超时回 bootloader，不再发触发串。

请裁定下一步技术路线：是否继续追这个「stage2 约 160 秒后静默并复位」的共同失效点，还是先改采集手段（例如必须在 stage2 早期就拿到 ADB，或改用不经 dwc3 的独立通道）再跑。

---

## 9. 追加：用户现场观察（2026-12-01 00:16）

用户确认，在其中一次引导中**屏幕上出现了开机动画**（三个白点转圈），
动画卡住一段时间后设备自动复位。

这条观察的意义：

- 开机动画由 `bootanim` 服务绘制，`bootanim` 依赖 **SurfaceFlinger 已注册并可用**；
- 所以本轮**图形栈是真正工作的**：AIDL allocator 起来了、Mesa/minigbm 被加载、
  SurfaceFlinger 完成了 init，这与控制台里 `starting service 'surfaceflinger'` pid 781 一致；
- 对比 test-079（`dumpsys SurfaceFlinger` → `Can't find service`、`screencap` 0 字节），
  这是本轮最实质的进展：**黑屏问题已经被这一版图形 vendor 解决**，剩下的失效点变成「约 60–73 秒后的自动复位」。

用户同时确认：

- 两次电源键只是跳过 bootloader 的解锁提示，**不是他重启的**；
- 复位发生在他按键之前（USB 记录有毫秒级时间戳）。

因此后续主线应当拆成两条：
1. **保住图形栈**（已可用，不要再引入变量）；
2. **定位自动复位**（B 线），并在拿到 ADB 或独立通道前，用 C 线的低频诊断补上观测。
