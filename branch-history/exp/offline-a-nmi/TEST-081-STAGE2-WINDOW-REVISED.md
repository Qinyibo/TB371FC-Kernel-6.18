> **⚠ 本文 §0-2 与 §8 中"H4 已被 PS_HOLD 排除"的结论已撤销。** `PS_HOLD` 是硬件看门狗 bite、内核 panic 重启、Android 主动 reboot 三者的**共同签名**，不能用来排除任何一方。修正与判据见 `TEST-081-ANDROID-REBOOT-PATHS.md`。

# TEST-081 · stage2「相近故障窗口」复位调查（修订版）

**本文取代 `e83696e` 的「固定 73 秒超时」结论。** 那一版把 72.844/72.656 两轮当成恒定值，第三轮 62.711 秒不成立，因此前提作废，改为「相近故障窗口」。
数据：`evidence/los23/test-081-r2-reset/`（run1/run2 来自 `6d21afd`，run5 来自 `2a66b04`）、`D:\capture\test-081-run1/`、`D:\capture\test-081-run5/`。本轮未接触设备。

---

## 0. 结论先行

1. **不是已证实的固定超时。** 三轮 0106→USB 消失为 **72.844 / 72.656 / 62.711 s**，极差 **10.13 s**。前两轮的 0.188 s 差异小于采集量化（USB 采样 0.2 s，见 §1），真正需要解释的是 run5 少的 10 秒。
2. **复位不是用户态主动重启。** 复位后那一次启动的 PMIC 记录（run1 `console-cdc.txt:63191-63192`，run5 `run5-console.txt:31358-31359`）都是
   `Power-on reason: Triggered from Hard Reset` + **`Power-off reason: Triggered from PS_HOLD`**。
   用户态 `sys.powerctl` 会留下 `SOFT`（同一次启动里 SID2/SID4 就是 `SOFT`，可作对照）。**H4（Android init 主动复位）在这两轮被排除。**
3. **`watchdog0` 的 `state=inactive` 不能读成"看门狗没开"。** run5 的 initramfs 在 3.76/35.77/73.59/74.49/74.83 s 五次记录 `timeleft=unavailable watchdog_timeout=30 watchdog_state=inactive`（`run5-console.txt:18757-18793`）。`state` 是**用户态是否 open** 的标志，不是硬件使能位；判断硬件是否在跑必须看 `bootstatus` 与 WDT_EN。`timeleft=unavailable` 则确认 `qcom_wdt` 没有 `get_timeleft`（`drivers/watchdog/qcom-wdt.c:156-164` 的 ops 表无此项）。
4. 现在能确定的只有：**复位是 SoC 级硬复位（PS_HOLD），发生在 0106 重新枚举后 62.7–72.8 s 的窗口内，窗口宽度随轮次变化约 10 s。** 三条主候选（APCS 看门狗 / PMIC 看门狗 / 内核卡死导致停喂）都还没有能定论的证据。

---

## 1. 三轮窗口与量化

| | run1 | run2 | run5 |
| --- | --- | --- | --- |
| PID 0106 出现 | 15:49:48.392 | 15:56:05.503 | 16:12:53.821 |
| USB 消失 | 15:51:01.236 | 15:57:18.159 | 16:13:56.540 |
| **0106 → 消失** | **72.844 s** | **72.656 s** | **62.719 s**（文档口径 62.711） |
| 0104 出现 → 0106 出现 | 88.656 s | 93.032 s | 92.781 s（中间 1.219 s 空档） |
| 0104 出现 → R108 重新枚举 | 172.375 s | 183.625 s | 165.016 s |
| USB 采样间隔 | 0.2 s | 0.2 s | 0.2 s |

量化说明：两个端点各带 ±0.2 s 误差，差值不确定度约 ±0.4 s。**run1/run2 的 0.188 s 落在噪声内，可视为同一值；run5 的 10.13 s 远超噪声，是真实差异。**

---

## 2. 三条必须先钉住的事实（本轮新增/更正）

### 2.1 PID 0106 是 CDC-ACM，不是 ADB（更正 e83696e）
`2a66b04` 的主机侧属性读取：0106 节点的 CompatibleIds 是 `USB\Class_02&SubClass_02&Prot_01`（CDC-ACM）、Service=WINUSB、Status=OK，**没有** `Class_FF&SubClass_42&Prot_01`（ADB）。所以 `los23-tb371fc-adb.rc:13` 虽然把 idProduct 写成了 0x0106，**adb function 并没有挂上去**。0106 = "Android init 执行了该 rc，但 gadget 里只有诊断 CDC"。

这一点改变了锚点的含义：**0106 出现不是 adbd 就绪，而是 Android init 完成了一次 gadget 重配置。** 它仍然是一个稳定的主机可见事件，可以作为窗口起点，但不能当作"adbd 生命周期"的证据。

### 2.2 复位是硬复位（PS_HOLD），不是软件重启
见 §0-2 的行号。注意 `PMIC@SID0` 才是 AP 关机原因；SID2/SID4 的 `SOFT` 是它们自己的状态，不能拿来反推。

### 2.3 `watchdog0` 的正确读法
- `state`：用户态 open 标志（`watchdog_open` 置 `WDOG_ACTIVE`）。`inactive` ≠ 硬件关闭。
- `timeout=30`：run5 五次记录一致。
- `timeleft`：`unavailable` → 该驱动没有 `get_timeleft`，**任何"剩余时间"推断都不成立**。
- 要判断硬件是否在跑：`bootstatus`（含"running at boot"位）与 WDT_EN 寄存器；本批数据**都没有**。

---

## 3. 五条假设逐一核对

> 核对纪律：以下每一条都按 **identity / driver / timeout / pretimeout / bootstatus / 实际打开者 / 真实喂狗事件** 七项列出"已知 / 未知"。**没有一项被推断为"已接管"。**

### H1 · Qualcomm APCS watchdog（`qcom_wdt`）
| 项 | 状态 |
| --- | --- |
| identity | `watchdog0`（QCOM_WDT=y 内置）；`drivers/watchdog/qcom-wdt.c` |
| driver | `qcom_wdt_ops`：start/stop/ping/set_timeout/set_pretimeout/restart，**无 get_timeleft**（`:156-164`） |
| timeout | **30 s**（run5 console 五次读回；test-080 快照同值） |
| pretimeout | 1 s（076/080）；076/078 中 Android watchdogd 接管后改为 15 s 并读回 |
| bootstatus | **未知**（三轮都没读） |
| 打开者 | 076/078 是 `watchdogd`（pid 424, fd 4 → /dev/watchdog）；**test-081 三轮无证据**（无 ADB、console 在 0106 前已断） |
| 真实喂狗事件 | 076/078 有 `watchdog_ping` trace（10 s 间隔）；**test-081 三轮完全没有** |
| 能否解释 62.7–72.8 | **不能单独解释**：30 s 硬超时需要额外假设"最后一帧喂狗在 0106+32.7～42.8 s"。 |
| 判据（下轮） | 喂狗时间序列 + `bootstatus` + `wdt_bark` 计数；若"最后一帧 + 30 s = 消失时刻"在 ±1 s 内成立 → 成立。 |

### H2 · PMIC watchdog
| 项 | 状态 |
| --- | --- |
| identity | `pmic_arb` 下的 `wdog-bark`(IRQ 488) / `wdog-snarl`(IRQ 487)（run1 `console-cdc.txt:351-352`） |
| driver | `CONFIG_PM8916_WATCHDOG=m` —— **只是模块存在，不能据此推断已加载或已接管硬件** |
| timeout / pretimeout | **未知**，由 XBL/PMIC 配置，不在本仓库 |
| bootstatus | 未知 |
| 打开者 | 未知（若模块加载，会出现第二个 `/sys/class/watchdog/watchdogN`） |
| 真实喂狗事件 | 无 |
| 能否解释 | 能（若其 bite 就在 62–73 s 量级），但**目前零直接证据** |
| 判据（下轮） | `lsmod | grep wdt`、`/sys/class/watchdog/*/{identity,timeout,state,bootstatus}`、复位前一刻 `wdog-bark/snarl` 计数。**恢复期计数不能归属上一次内核**（是新启动的观测），bark ≠ bite。 |

### H3 · 内核调度 / CPU 卡死 / 中断异常
| 项 | 状态 |
| --- | --- |
| 078 真机记录 | `nmi_watchdog=1`、`watchdog_thresh=4`、`watchdog_cpumask=0-7` 读回；102.30–108.38 s 内 `arm-pmu` 在 CPU 0/1/2/3/7 增长；**未见 GIC 伪 NMI 初始化标记、未见预超时 IRQ、未见硬锁死回溯**；最后一次成功喂狗 249.239 s；最后一条内核日志 258.408 s |
| 078 能证明什么 | 只能证明"计数在动 + watchdog 参数就位"，**不能证明故障现场的 NMI 投递** |
| test-081 | 三轮在窗口内都没有任何 kmsg/RCU/SError/hardlockup 证据（console 在窗口开始前就断了） |
| 能否解释 | 能（CPU 卡死 → 停喂 → APCS bite 30 s），但同样需要喂狗数据 |
| 判据（下轮） | 窗口内的 `watchdog_ping` + `hardlockup`/`soft lockup` 文本；不重做正对照（按指令） |

### H4 · Android init 主动复位（reboot_on_failure / 服务失败重启）
| 项 | 状态 |
| --- | --- |
| 证据 | run1/run5 复位后那次启动的 PMIC@SID0 = **PS_HOLD**，不是 `SOFT` |
| 结论 | **这两轮被排除**；run2 缺同位置的 PON 记录，待补 |
| 注意 | 若某轮出现 `SOFT`，才需要去查 Android 服务超时/重试计数（那属于 Android 源树，不在本仓库） |

### H5 · 固件 / 电源管理触发
| 项 | 状态 |
| --- | --- |
| 证据 | 三轮都没有 thermal / PMIC fault / 电池保护记录；PM8150B SMB5 的 USB 相关消息正常 |
| 能否解释 | 可能性低；但没有"复位瞬间"的电源侧快照，不能完全排除 |
| 判据（下轮） | 复位后读 PMIC fault 寄存器与温度；窗口内 `pm8150b` 的 IRQ 计数 |

---

## 4. 为什么三轮窗口是 72.8 / 72.7 / 62.7（三种可测解释）

1. **触发点绑定 Android 进度，而不是墙钟。** run5 的 console 里**没有** `AUTOCONFIG`/`surfaceflinger` 记录（run1/run2 在 ~88 s 有），说明 run5 的 Android 走得更浅；10 s 的差与"少走一个阶段"的量级相符。→ 检验：下轮在窗口内记录 `init` 的服务进度时间戳。
2. **同一硬件看门狗，但"最后一帧喂狗"相对 0106 漂移 10 s。** 0106 是主机可见事件，喂狗是设备侧事件，两者之间没有绑定关系。→ 检验：`watchdog_ping` 时间序列。
3. **两个不同机制各占一部分。** 例如 panic（`panic=10`，见 076/078 的 Android 级 cmdline）与 APCS bite（30 s）在不同轮次分别命中。→ 检验：panic 文本 / `bootstatus` 的"was reset by watchdog"位。

**这三种解释都能同时容纳 62.7 与 72.8；目前没有证据能排除其中任何一种。** 因此本文不再给出"固定超时"式的结论。

---

## 5. 每一轮能用什么证据区分（时间点 × 证据）

| 时间点 | 可采证据 | 能区分 |
| --- | --- | --- |
| 0106 出现前 2 s（console 还在） | `cat /sys/class/watchdog/watchdog*/{identity,timeout,bootstatus}`、`lsmod`、`pidof watchdogd`、`/proc/interrupts` 的 `wdt_bark`/`wdog-*` | H1 vs H2（是否有第二个实例）、H1 的 bootstatus |
| 窗口内（62–73 s） | 独立通道上的内核日志（不能是 adbd） | H3（卡死/停喂）、H4（panic/reboot 文本） |
| 复位后第一次启动 | PMIC@SID0 `Power-off reason`（`SOFT` vs `PS_HOLD`） | H4（已用于排除 run1/run5） |
| 复位后第一次启动 | `watchdog0/bootstatus`（"was reset by watchdog"位） | H1/H2 vs 其它 |
| 全程 | `watchdog_ping` 事件时间序列 | H1 定量判据（最后一帧 + 30 s） |

---

## 6. 下一轮上机最小指标（不依赖 ADB，全部走 CDC 或复位后读数）

1. 0106 前 2 s 的 **watchdog 全清单**：`/sys/class/watchdog/watchdog*/{identity,timeout,state,bootstatus}` + `lsmod | grep -i wdt` + `pidof watchdogd` + `/proc/interrupts` 中 `wdt_bark`、`wdog-bark`、`wdog-snarl` 三行。
2. **窗口内的独立内核通道**（CDC 保留到 Android 阶段，或 UART）——没有它，H3/H4 永远无法判定。
3. **`watchdog_ping` 时间序列**（私有 ftrace 实例落盘）。
4. 复位后第一次启动的 **PMIC@SID0 PON** 与 **`watchdog0/bootstatus`**。
5. 窗口内 Android `init` 的服务进度时间戳（用于检验 §4-1）。

---

## 7. 078 的 NMI 记录能提供什么、不能提供什么

- **能**：证明伪 NMI 相关 sysctl 与 PMU 计数在真机上就位；给出 `watchdog_thresh=4`、`watchdog_cpumask=0-7`、`timeout=30/pretimeout=15` 的实机值；给出"最后一次成功喂狗 249.239 s、最后内核日志 258.408 s"这种可对照的量级。
- **不能**：证明故障现场有 NMI 投递（本轮未见 GIC 伪 NMI 初始化标记、未见硬锁死回溯）；也**不能**把 078 的 249 s 喂狗时刻搬到 test-081 上——那是不同内核、不同 cmdline、不同启动阶段。
- 按指令，**不重新开展 hardlockup 正对照实验**；078 的数据只作为参数与量级参照。

---

## 8. 本轮明确撤销/排除的推断

| 推断 | 状态 |
| --- | --- |
| "存在固定 73 秒超时" | **撤销**（run5 = 62.711 s，极差 10.13 s） |
| "0106 出现 = adbd FFS 就绪" | **撤销**（0106 是 CDC-ACM，见 §2.1） |
| "项目里的 70 s / 120 s 定时器是根因" | **已排除**（数值与调用路径都不符，见 `e83696e` 的证伪，结论仍成立） |
| "PMIC 有 bark/snarl 中断 ⇒ PMIC watchdog 咬过" | **不成立**（bark ≠ bite，且恢复期计数属于新启动） |
| "CONFIG_PM8916_WATCHDOG=m ⇒ 驱动已加载并接管" | **不成立**（未核对 lsmod/实例） |
| "用户态 reboot" | **run1/run5 排除**（PS_HOLD，非 SOFT）；run2 待补 |
| "复位 = USB 掉线" | 不成立（R108 在 9.5–17.9 s 后重新枚举，是真复位） |
