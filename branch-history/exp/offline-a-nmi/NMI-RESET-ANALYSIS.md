# NMI-RESET-ANALYSIS · 076 启动后期整机复位（第一轮）

分支 `exp/offline-a-nmi`，基线 `965d0c2`。本文只做离线分析，未执行任何真机操作。
所有结论标明来源：`证据/行`。凡标"待确认"的，都是本轮拿不到数据、需要在下一轮真机里补的。

---

## 0. 一句话结论

**253.7 s 起 `/dev/kmsg` 停止输出，随后是"用户态先死、USB 仍枚举 34.5 s、然后突然硬复位"的形态。复位近因有两个平级候选：①Android watchdogd 停喂 → APCS 看门狗 bite；②RCU stall → 内核 panic（本轮 cmdline 里写着 `panic_on_rcu_stall=1`）→ `panic=10` 十秒后重启。两者都会留下同样的 PMIC（Hard Reset + PS_HOLD）记录，靠现有数据无法区分，并列待证。**
这 34.5 s 之所以是黑的：已确认的是**主机采集缺口** —— 设备侧的 `ttyGS0` 在 uptime 230.53 s 那一刻仍是启用的 printk 控制台（`/proc/consoles` 显示 `ttyGS0 -W- (EC p )`），而主机 `stage2-cdc.log` 止于 `[82.078]`。但"230.53 s 时已启用"**不等于**"253.7 s 之后一直在输出"：设备侧是否持续打印、控制台在 Android 重配 USB 后是否仍然存活，都还没有实测证据。

因此下一轮最优先的动作是修采集、并同时验证 ttyGS0 的持续性，而不是加内核补丁。

> 术语澄清：Phase 600 完成之后的 0.2–1.1 s 是**日志停止时间**（不同通道停止的时刻不同），**不是 USB 物理复位时间**；USB 物理消失发生在 288.22 s，与日志停止相差 34.5 s，两者不可混同。

同时纠正两处被当成事实的推论（详见 §2.1、§2.5）：

1. `250.659 s` 是**最后一次被观测到的**喂狗，不是最后一次喂狗；
2. "未观测到 pretimeout IRQ / bark IRQ 132" **不能**当作"bark 没有发生"的证据。

---

## 1. 时间基准：首次把 host 时钟与内核 uptime 对齐

以前几轮只有"大约 250.659 s"这类独立刻度，无法把 host 侧 USB 事件和内核时间放在同一条数轴上。本轮从原始采集里找到两个硬锚点：

| 锚点 | 内容 | 来源 |
| --- | --- | --- |
| A | host `2026-11-30T06:28:22.716Z` 的快照正文首行为 `252.99 1433.41` → uptime = 252.99 s | 执行端 `local-test-076-watchdog-pretimeout-collector/snapshots.jsonl`（末 8 条中第 1 条；摘录见 `evidence/los23/local-test-076-watchdog-pretimeout/snapshots-tail.jsonl`） |
| B | `trace_ready uptime=83.35`，同时 `events.jsonl` 记录 adb transport 就绪 `06:25:33.031Z` | `evidence/.../watchdog-trace.txt:1`、`evidence/.../events.jsonl:7` |

两锚点解出 **t0(uptime=0) = 2026-11-30T06:24:09.726Z**，互相偏差 4 ms，可视为同一基准。换算后全部关键事件如下（时间为 UTC，+8 即北京时间）：

| uptime (s) | host UTC | 事件 | 证据 |
| --- | --- | --- | --- |
| 83.35 | 06:25:33.08 | trace/ADC 通道就绪，ADB 起来 | watchdog-trace.txt:1, events.jsonl:7-8 |
| 90.6578 | 06:25:40.38 | 第 1 次 `watchdog_ping: watchdog0 err=0` | watchdog-trace.txt:2 |
| 92.31 | 06:25:42.04 | pretimeout 1→15 读回成功；`132: wdt_bark` 计数全 0 | watchdog-pretimeout.txt |
| 118.26 | 06:26:07.99 | bark 追踪就绪 `irq=132`，计数 0（此后无回读） | watchdog-bark-trace.txt |
| 230.53 | 06:28:00.26 | console loglevel 8→4 | console-level.txt |
| 230.69 | 06:28:00.42 | 启动新 Zygote（8253） | framework-activation.txt |
| **250.6595** | **06:28:20.386** | 最后一次**被观测到**的 ping，err=0 | watchdog-trace.txt:19 |
| **252.99** | **06:28:22.716** | 最后一次成功快照：`state=active`、`timeout=30`、`pretimeout=15` | snapshots.jsonl |
| **253.708** | **06:28:23.434** | 最后一条 kmsg：system_server 找不到 `android.hardware.gnss.IGnss/default` | kernel-tail.txt:8 |
| 254.11 | 06:28:23.838 | 下一个 ADB 快照**发出即超时**（此后 6 次全 124） | snapshots.jsonl |
| — | 06:28:52.47 | 最后一次 ADB 尝试（5 s 超时 → 06:28:57.47） | snapshots.jsonl 末条 |
| **288.22** | **06:28:57.947** | USB 设备消失 | events.jsonl:usb_changed（matching_interfaces=[]） |
| 305.87 | 06:29:15.593 | R108 stage-1 重新枚举（复位后 **+17.6 s**） | events.jsonl |
| 319.29 | 06:29:29.020 | 回到同机 A 槽 Fastboot（复位后 +31.3 s） | events.jsonl, returned-fastboot.json |

---

## 2. 250.659 s 之后，现有日志还能推出什么（逐条）

### 2.0 先看 Android 那一级内核真正拿到了什么 cmdline（本轮新读，改变了结论）

`local-test-078-ashmem-nmi/readback/cmdline`（test-078 的 Android 第二级内核实测 cmdline）里有这些与复位直接相关的项：

```
console=ttyMSM0,115200n8   console=ttyGS0
panic=10
sysctl.kernel.panic_on_rcu_stall=1
ftrace_dump_on_oops  trace_buf_size=32K
trace_event=ipi:ipi_raise,ipi:ipi_entry,csd:csd_queue_cpu,csd:csd_function_entry,csd:csd_function_exit
csdlock_debug=1   nohz=off   cpuidle.off=1   cpufreq.off=1
irqchip.gicv3_pseudo_nmi=1   nmi_watchdog=1   watchdog_thresh=4
```

由此得到三条此前没有的事实：

**(a) `panic=10` 是生效的。** 任何 panic 会在 10 s 后 `emergency_restart()`。这与"USB 一直枚举、ADB 已死 34 s、然后在某一刻突然消失"的形态完全吻合：panic 之后 10 s 内 USB 不会断，10 s 到点才复位。于是存在一条与看门狗**同样自洽**的候选：**panic @ uptime≈278.2 → 复位 @ 288.22（10.0 s）**。

**(b) `sysctl.kernel.panic_on_rcu_stall=1` 在本树里是无效参数。** 6.18.64 没有通用的 `sysctl.*` cmdline 解析（全树只有 `lib/alloc_tag.c:766` 一个专门的 `early_param("sysctl.vm.mem_profiling")`），`kernel/rcu/tree_stall.h` 里 `panic_on_rcu_stall` 只是一个 sysctl 变量；而 initramfs 的 `init` 里也没有任何写 `/proc/sys/kernel/panic_on_rcu_stall` 的动作（`local-test-078-ashmem-nmi/` 全目录 grep 只命中 cmdline 文本和 Image 里的字符串表）。**所以"RCU stall ⇒ panic"这道保险在 076/078 的每一轮里都没有真正打开过。** 这是一个必须单独立项的仪器缺陷：cmdline 上写了，实际没生效，没有任何一轮做过读回断言。
   （推论：之前几轮看到的 RCU stall 只打印不 panic，符合这一点。）

**(c) `console=ttyGS0` 是 Android 级内核的控制台，且在 230.53 s 那一刻仍然是启用的。** `console-level.txt` 里那份 `/proc/consoles` 转储（采样时刻 uptime=230.53 s）写着：

```
ttyGS0               -W- (EC  p  )  509:0
ramoops-1            -W- (E   p a)
```

`EC p` = ENABLED + printk，**不是**"已经断开"。也就是说 uptime 230 s 时内核仍然会往 ttyGS0 打 printk。而主机侧的 `stage2-cdc.log` 最后一行停在 `[82.078]`（`local-test-076-watchdog-pretimeout-device/stage2-cdc.log`），之后一个字都没有。

**必须分清两件事：**

| 已确认 | 未验证 |
| --- | --- |
| **主机采集缺口**：主机侧在 82.078 s 之后再没有采集这块 CDC 控制台（文件止于该行，且同时刻 ADB 于 83.35 s 接手采集） | **设备侧是否持续输出**：`/proc/consoles` 只能证明 230.53 s 那一刻 ttyGS0 处于启用状态，不能证明 253.7 s 之后仍有输出，也不能证明 Android 重配 USB gadget 后 ttyGS0 没有被解绑或没有数据丢弃 |

也就是说：**"主机没在读"是已确认的；"设备一直在写"仍待验证。** 这两件事必须分开下结论，否则会把一个采集问题当成设备事实。

如果设备侧确实一直在写，那么 07x 各轮"253.7 s 之后什么都看不到"本来**可能有输出**——`panic`/RCU stall 的报告、`ftrace_dump_on_oops` 的那 32 KB 转储，本该落在这块没人读的 ttyGS0 上。修法在主机侧，见 §5-P2'；但要同时验证设备侧持续性（下轮采集后看 `stage2-cdc.log` 是否在 82 s 之后仍有内核行，以及行尾是否有截断/丢字节）。

### 2.1 `250.659` 只是"最后一次被看到"，不是"最后一次喂狗"

ping 周期由 16 个样本测得为 **10.0001 s**，抖动 <0.12 ms（watchdog-trace.txt:2-19，`90.657797 → 250.659468`）。下一点应落在 **260.6596 s ↔ 06:28:30.386Z**，而 ADB 在 06:28:23.838Z 就已经超时——**下一个 ping 的时刻比观测通道死亡晚 6.5 s**。

因此 trace 停在 250.659 完全可以用"下一拍还没到、通道先死了"解释。上一轮据此算出"bite ≈ 280.66 s"是不可靠的。

### 2.2 用 30 s 硬超时反推复位时刻：bite 与 USB 消失几乎同刻

仓库里已有两次实测标定："CDC/USB 消失 ≈ 最后一帧喂狗 + 30 s"：

- test-045：`evidence/los23/local-test-045-watchdog-trace/`，最后一次成功 ping 后 **29.6 s** CDC 消失（`docs/PORTING/10-PROGRESS.md` 对应条目）；
- test-049：`evidence/los23/local-test-049-watchdog-pretimeout-ioctl-r2/`，最后一次成功 ping 后**约 30 s** CDC 消失。

把本轮 USB 消失时刻 **288.22 s** 代入这条标定：

- 若 288.22 就是 bite 造成的硬复位 → 最后一帧喂狗 ≈ **258.2 s**。
- 258.2 s **不在** 10.0001 s 网格上（250.659 + 10.0001n），所以那一帧只能是**延迟/掉拍**的 ping。这与"253.7 s 起系统已经停滞、watchdogd 定时器被拖后"完全自洽。
- 另一条解释是：最后有效喂狗仍在 250.659，bite 在 280.66 s，则 USB 消失比 bite 晚 **7.56 s**。这需要一个额外延迟来源（硬复位后 USB/PMIC 断电延迟，或 WDT 时钟 rate 误差 25%）；现有证据对 25% 的 rate 误差零支持，且 test-045/049 两次标定都在 30 s ±0.4 s。

**本轮判定：§2.2 的"延迟 ping → bite ≈ 288.2"是当前最自洽模型，但未确认。** 它是下一轮最该被一条证据钉死的点（见 §7）。

### 2.3 复位是"真的 SoC 复位"，不是 USB 单独掉线

- 288.22 s 消失后，设备在 **17.6 s** 后以 R108 stage-1 重新枚举；本次开机从 `fastboot reboot recovery`（06:23:25.477）到 stage-1（06:23:44.624）用了 **19.1 s**（events.jsonl:4-6）。两条路径量级一致 → 288.2 s 附近发生过一次真正的复位启动流程。
- 复位后 PMIC 记录 `Power-on reason: Triggered from Hard Reset and 'cold' boot` + `Power-off reason: Triggered from PS_HOLD`（reset-pmic.txt；同内容亦见复位后那次开机的 `stage1-cdc.log` 的 PON 段）。这正是"PS_HOLD 被拉低 → PMIC 断电 → 重新上电硬复位"的 PMIC 侧签名，**看门狗 bite 与 PSCI `SYSTEM_RESET` 都会产生同样的记录**，所以它只能证明复位形态，不能单独指认发起方。
- 反过来，"仅 USB 控制器/PHY 掉线"被排除：那样不会有 17.6 s 后完整的重启枚举序列。

### 2.4 停滞的形态：先死的是用户态，不是内核打印

- 最后 3 s 的 kmsg **全部由用户态进程产生**：`servicemanager`（pid 375、8362）、`init`（`ctl.interface_start`）、`audit`（`HwBinder:854_5`）。253.147→253.290 是连续 5 条、间隔 40–45 ms 的正常刷屏，然后 253.708 一条，之后归零（kernel-tail.txt:1-8）。
- 没有任何一条内核自发输出（无 Oops 段、无 RCU stall、无 hung task）。这种"用户态正常刷 → 突然全停"的形态更像**用户态整体阻塞/调度停摆**，而不是单核 panic（panic 会先打 Oops/`Kernel panic` 段）。
- `panic=0` 出现在 bootloader 下发的 cmdline 里（`stage1-cdc.log:449`：`... loglevel=7 panic=0 ...`），意味着**即使发生 panic 也不会自动重启，只会挂住**——然后由看门狗 bite。所以"没有看到重启动作"完全不能排除 panic。

### 2.5 pretimeout / bark 这一层，本轮其实没有观测能力

- `qcom_wdt_start()` 计算 `bark = timeout - pretimeout = 15 s`、`bite = timeout = 30 s`（`drivers/watchdog/qcom-wdt.c:83-96`，6.18.64 源树）。
- 但 bark 中断处理只做一件事：`watchdog_notify_pretimeout(wdd)`（同文件 `:78-83`）。本轮 `.config` 里 `# CONFIG_WATCHDOG_PRETIMEOUT_GOV is not set`、`# CONFIG_WATCHDOG_HRTIMER_PRETIMEOUT is not set`（`kernel-memfd-ashmem-nmi-r1/out/.config` 实测），**没有任何 pretimeout governor**。
- 而该函数的实现在 `drivers/watchdog/watchdog_pretimeout.c:102-113`：

  ```c
  void watchdog_notify_pretimeout(struct watchdog_device *wdd)
  {
  	...
  	if (!wdd->gov) {
  		spin_unlock_irqrestore(&pretimeout_lock, flags);
  		return;                 /* 没有 governor → 直接返回，一个字节都不打印 */
  	}
  	wdd->gov->pretimeout(wdd);
  	...
  }
  ```

  `wdd->gov` 只会由 governor 模块在 `watchdog_set_governor()` 里设置；本轮一个 governor 都没编入，所以 `wdd->gov` 恒为 NULL。**结论：这台机器的 bark 中断即使触发，也不产生任何日志，只有 `/proc/interrupts` 的 132 号计数会动。**（`include/linux/watchdog.h:212-215` 里那条 `pr_alert("watchdog%d: pretimeout event")` 只在 `CONFIG_WATCHDOG_CORE` 关闭时才有，本配置不适用。）
- 唯一硬证据是 `/proc/interrupts` 的 132 号计数，而它最后一次读是在 uptime=92.31（全 0）；`watchdog-bark-trace.txt` 只有一句 `bark_trace_ready irq=132 uptime=118.26` 和一行 `irq == 132`，**没有复位后回读**。
- 结论：**"未观测到 pretimeout IRQ / bark IRQ 132"目前不等于"bark 未发生"。** 上一轮把它当否定证据使用，是本轮要纠正的第二点。要把它变成证据，只能靠"复位后立刻回读 132 号计数"（若 bite 前 bark 真的触发过，计数不会是 0；但注意复位后中断控制器也会复位——见 §7 待确认项）。

---

## 3. 六类假说的证据等级

| 假说 | 等级 | 支持 | 反对 | 缺什么 |
| --- | --- | --- | --- | --- |
| **H1 watchdog 停喂 → 硬件 bite（复位近因）** | **并列待证（与 H4 平级）** | 30 s 硬超时、pretimeout 读回 15 s 成功（watchdog-pretimeout.txt）；PMIC 记录 Hard Reset+PS_HOLD；USB 消失 288.22 与"延迟 ping＋30 s"相差 ≤1 s；test-045/049 两次 30 s 标定 | 最后一帧**被观测到**的 ping 在 250.659，按网格算 bite 应在 280.66（差 7.56 s）；132 号计数没有复位前回读，bark 无正证 | ①253.7→288.2 之间任意一条内核输出；②复位后 132 号计数回读；③APCS WDT 的 `WDT_STS` 复位后状态 |
| **H2 CPU/RCU/IPI 停滞（上游原因）** | **无法判定（最值得查）** | 253.7 s 用户态整体静默、ADB 4.3 s 后才判死（USB 仍枚举）；历史同机多次 RCU stall 点名 CPU 2/3/5/7（test-019/021/023），test-022 在 CPU4 抓到 `csd_lock_wait` 栈 | 末段 kmsg **没有** RCU stall / soft lockup 报告 | RCU stall 报告本身要 21 s 才打印（`rcu_cpu_stall_timeout` 默认值），253.7+21=274.7 落在盲区内 → **"没看到"不构成反对**。需要硬锁死/软锁死/NMI 报告或每核心跳 |
| **H3 PMIC/PS_HOLD 软件路径（谁拉 PS_HOLD）** | **已排除"软件 reboot"** | PON 显示 PS_HOLD 断电 | 日志里没有 `reboot`、sysrq、关机流程；252.99 快照里 `watchdog state=active`；init 脚本该时刻无重启动作 | PMIC PON 只有粗粒度 reason；bootloader 未下发 `androidboot.bootreason=`（stage1-cdc.log:449 的 cmdline 里确实没有该项） |
| **H4 内核 panic（近因）** | **并列待证（与 H1 平级）** | `panic=10` 在 Android 级 cmdline 里生效（readback/cmdline）→ panic 后 10 s 才复位，正好解释"USB 活着但 ADB 已死 34 s"；panic 走 `emergency_restart()`，PMIC 同样留下 Hard Reset+PS_HOLD；反推 panic @ ≈278.2 s 与"253.7 s 起停滞 + 21 s stall 阈值"只差数秒 | 末段无 Oops/panic 段；而且 `panic_on_rcu_stall=1` 这个本该制造 panic 的开关**实际未生效**（§2.0-b），所以 RCU stall 本身不会造成 panic | 盲区内的 panic 文本。panic 会打 `console=ttyMSM0` 与 `console=ttyGS0`，两条本轮都没被采集 |
| **H5 固件复位（xbl/abl/tz、PMIC fault、温度/电池保护）** | **可能性低** | PMIC 记录 Hard Reset + cold boot | 无温控/PMIC fault 记录；复位发生在停滞之后整整约 30 s，与 WDT 时间常数吻合，不像热保护 | 复位后 PMIC fault/PON 详细寄存器、电池与温度日志 |
| **H6 观测中断（盲区）** | **已确认：主机采集缺口**（设备侧持续性待验证） | 主机侧 `stage2-cdc.log` 止于 `[82.078]`，之后一个字都没有，而 ADB 在 83.35 s 接手 → 82 s 之后主机没有在读这块控制台 | 设备侧是否持续输出未知：`/proc/consoles` 只证明 230.53 s 那一刻 ttyGS0 处于 `EC p`，不能证明 253.7 s 之后还有输出 | 把 CDC 端口从开机读到复位（§5-P2'），并在同一轮验证 82 s 之后确实出现新的内核行。这是唯一能一次解开 H1/H4 的动作 |

**关于 H1 与 H4 的简并**：两者在现有证据下**给出同一个复位时刻**，因为都可以用"停滞起点 ≈253.7–258 s"配上各自的时间常数（bite 30 s / panic 10 s＋stall 21 s）得到 288.2 s。而且 `emergency_restart()` 与看门狗 bite 在 PMIC 侧留下完全相同的 Hard Reset+PS_HOLD 记录。**所以"PMIC 记录"不能用来区分它们，本轮不要再用它当结论。** 唯一的区分办法是拿到 253.7→288.2 之间的一条内核输出：panic 会明写 `Kernel panic - not syncing:` 和 32 KB 的 ftrace 转储；看门狗 bite 则只有 bark（且 bark 在本配置下无声，见 §2.5）——两者形态完全不同。

**本轮最确定的新结论是 H6：不是"找不到原因"，而是 253.7→288.2 的 34.5 s 里我们没有任何一条能活着把内核输出带出来的通道。** H1/H2/H4 的判定全部卡在这里。

---

## 4. pseudo-NMI 的检测能力怎么在真机上验证

### 4.1 先分清"编译成功"和"能检测"

6.18.64 的 arm64 硬锁死检测器走 perf/PMU，并且**源码自己写明了这个陷阱**：

```c
bool __init arch_perf_nmi_is_available(void)
{
	/*
	 * hardlockup_detector_perf_init() will success even if Pseudo-NMI turns off,
	 * however, the pmu interrupts will act like a normal interrupt instead of
	 * NMI and the hardlockup detector would be broken.
	 */
	return arm_pmu_irq_is_nmi();
}
```
（`arch/arm64/kernel/watchdog_hld.c:30-40`）

也就是说：**PMU 中断不是 NMI 时，检测器仍然"初始化成功"，但永远不会检测到关中断的核。** test-078 目前只做到"编入 + 计数器在涨"（test-016/019 已见八核 `arm-pmu` 计数非零），那只证明"PMU 溢出中断能到"，**不证明能打断关中断的核**。

可判读的硬指标有两个：

1. 启动日志出现 `hw perfevents: enabled with armv8_pmuv3 PMU driver, 7 counters available, using NMIs`（`drivers/perf/arm_pmu.c:938`，`has_nmi ? ", using NMIs" : ""`）。**076 基线只有前半句**（`stage1-cdc.log:956`，无 `, using NMIs`），因为 076 `.config` 里 `CONFIG_ARM64_PSEUDO_NMI` 未开（`kernel-memfd-ashmem-nmi-r1/config.diff`：`ARM64_PSEUDO_NMI n -> y`）。
2. `/proc/interrupts` 的 `arm-pmu` 行在**每个** CPU 上都在涨，且开关 `/proc/sys/kernel/nmi_watchdog` 能让它停止。

但这两个仍然只覆盖"空闲核上的 PMU NMI"。真正的检测能力必须用**正对照**证明。

### 4.2 三段验证（由弱到强，全部无复位风险）

**T1 能力自检（秒级）** — 已有脚本 `los23-check-nmi.sh`，判据：

- `dmesg | grep 'using NMIs'` 命中；
- `/proc/sys/kernel/nmi_watchdog=1`、`watchdog_thresh=4`、`watchdog_cpumask=0-7`；
- 6 s 窗口内 `arm-pmu` 八个 CPU 计数**全部**增加。

**T2 受控硬锁死正对照（关键一步）** — 用内核自带的 `lib/test_lockup.c`，它有一个 `disable_irq` 参数，会直接 `local_irq_disable()` 后进入等待（`lib/test_lockup.c:201-203`）：

```sh
# 只在 initramfs 阶段执行（Android 未起、CDC 控制台还活着、watchdogd 未接管）
insmod /lib/modules/$(uname -r)/test_lockup.ko \
    test_lockup=1 disable_irq=1 time_secs=12 iterations=1 all_cpus=0
```

判据必须**三条同时**成立：

1. dmesg 出现 `watchdog: BUG: ... hard LOCKUP`（`CONFIG_BOOTPARAM_HARDLOCKUP_PANIC` 未开，只会打印回溯，不会 panic）；
2. 该回溯里被锁核的 **PC/LR 落在 `test_lockup` 的 irq-off 区内**（`test_wait` / `_raw_spin_lock` 附近），且寄存器段 `mode: EL1h`、中断屏蔽位与被禁用状态一致——**这就是"用哪个寄存器证明 NMI 真的从关中断核里打进来了"**；
3. T2 前后各读一次 `/proc/interrupts`，被锁核的 `arm-pmu` 计数增加。

**加强判据（最强，建议同轮做）**：先 `echo 1 > /proc/sys/kernel/hardlockup_all_cpu_backtrace`，再重跑 T2。此时应出现其余各核的 `NMI backtrace for cpu N`。这批回溯只能由 `arch_trigger_cpumask_backtrace() → nmi_trigger_cpumask_backtrace()` 在 pseudo-NMI 下投递（`arch/arm64/kernel/smp.c:928-941`，注释明确写了 `ipi_should_be_nmi()` 为假时退化成普通 IPI）。**普通 IPI 打不进关中断的核，所以"被锁核自己的回溯出现在全核点名里"＝ pseudo-NMI 投递成立的铁证。**

补充说明（避免下一轮白跑）：**arm64 没有 `nmi_handler` 这个 tracepoint**，它只在 x86 用（`arch/x86/kernel/nmi.c:173`；`include/trace/events/nmi.h` 虽在树里，但没有 arm64 emitter）。tracepoint 层面只能用 `ipi/ipi_entry`（可见 `IPI_CPU_BACKTRACE` 名称）做辅证，主证必须是回溯本体 + PMU 计数。

**T3 反向对照（排除假阳性）** — 同一份内核、同一参数，加 `nmi_watchdog=0` 再跑一次 T2。此时**不应**出现 hard LOCKUP 报告（最多是 soft lockup 或什么都没有）。T2 有报告、T3 无报告，才能证明那条报告确实来自 NMI 路径。

### 4.3 为什么"检测能力"再强也解释不了 253.7 s

T2 证明的是"内核硬锁死时 NMI 能出报告"。但 253.7 s 的停滞发生在 Android 运行期，报告走 kmsg/ttyGS0 —— 而 kmsg 通道（adbd）那时已死，ttyGS0 那条通道当时根本没被采集（§2.0-c）。**所以先做 §5-P2'（把 ttyGS0 读到复位），T2 才有意义；否则做出来的报告还是没人接。** 两件事都要做，但顺序是：先接通道，再做正对照。

---

## 5. 候选补丁

### P1（推荐，本轮可上，零内核源码改动）：把"检测能力"变成可判定的

- **改哪里**：`host-work/session-helpers/2026-11-28-codex/los23-local/los23-build-memfd-nmi.sh` 的 `--enable` 列表加 `--enable TEST_LOCKUP`（module，`lib/test_lockup.c`），产物增加 `lib/test_lockup.ko` 并纳入 `android-modules.sha256`；新增 `los23-nmi-positive-control.sh` 实现 T1/T2/T3；在 `los23-pack-cmdline-contrast.sh` 的 `sd-memfd-nmi` 分支把模块和脚本挂进 initramfs（在 Android init 之前跑）。
- **能验证什么**：§4.2 的 T1/T2/T3 —— pseudo-NMI 究竟能不能打断"关中断的核"，以及能不能把该核的 PC/寄存器抓出来。
- **和 test-078 的差别**：test-078 只编入检测器并读计数器（"它能计数"），P1 增加受控硬锁死正对照与反向对照（"它能不能报警"）。这正是 Chief 指出的"只证明编译成功"的缺口。
- **风险**：`disable_irq` 12 s < 30 s 硬超时，且在 Android 未启动阶段执行，不触碰 UFS/SD 数据；`rmmod` 后系统应继续。
- **符号已核对**：本树 `lib/Kconfig.debug:1311` 为 `config TEST_LOCKUP`，`lib/Makefile:101` 为 `obj-$(CONFIG_TEST_LOCKUP) += test_lockup.o`，所以 `scripts/config --enable TEST_LOCKUP`（脚本里用 `--module`）是正确写法，产物为 `lib/test_lockup.ko`。
- **本轮已编译出模块**（不重编 Image，用命令行变量覆盖 `CONFIG_TEST_LOCKUP=m`，不动既有 `.config` 与 Image）：

  ```sh
  export ARCH=arm64 LLVM=/usr/lib/llvm-21/bin/ LOCALVERSION=''
  export KBUILD_BUILD_TIMESTAMP='2026-11-28 00:00:00 UTC'
  export KBUILD_BUILD_USER=tb371fc KBUILD_BUILD_HOST=build
  make -C /var/tmp/tb371fc-los23-local-20261128/kernel-memfd-ashmem-r1/source \
       O=/var/tmp/tb371fc-los23-local-20261128/kernel-memfd-ashmem-nmi-r1/out \
       -j4 CONFIG_TEST_LOCKUP=m lib/test_lockup.ko
  ```

  | 项 | 值 |
  | --- | --- |
  | 产物 | `kernel-memfd-ashmem-nmi-r1/out/lib/test_lockup.ko`，337,680 B |
  | SHA-256 | `e11f3cc201fc7dfa045a45316d7bbf465e110dcdcbefcf504653f310c96b73f6` |
  | vermagic | `6.18.64-tb371fc-android16-firststage SMP preempt mod_unload modversions aarch64`（与 test-078 Image 的 release 一致） |

  注意：命令行覆盖只影响这一次编译，**不带 `CONFIG_TEST_LOCKUP=m` 的构建脚本仍需把该行加进去**（已在 `los23-build-memfd-nmi.sh` 里补）。下一轮正式构建时模块 SHA 会因 `obj-m` 顺序/时间戳变化而不同，以当轮清单为准。

- **脚本已按第二轮审查意见重写（待审，未上机）**：删掉 6.18 不存在的 `test_lockup=1`；修掉两处 `\\` 续行错误；显式处理 `module_init` 正常路径返回 `-EAGAIN`（`lib/test_lockup.c:614`，所以 `insmod` 在**成功**时也返回非零）；改用内核日志的 `test_lockup: START` / `Finish on CPU` / `FINISH in <ns> ns` 判定是否真的执行；耗时取 `FINISH in` 的纳秒值并同时记录 uptime 增量（实测约 12.0 s，不是原先估的 15 s）；按 30 s 硬超时核算两个 12 s 关中断窗口并插入 20 s 间隔；在窗口内计数 `watchdog_ping` 以验证喂狗未受影响；`trap` 在异常退出时恢复 `nmi_watchdog`；并用 `Module.symvers` 逐符号核对 CRC（56/56 一致）。
  配套主机侧模拟 `los23-nmi-positive-control-test.sh`（第三轮复核后 20 个场景 / 62 条断言全部通过），见 §9。

### P2'（最高优先级，纯主机侧，零内核改动）：把 `ttyGS0` 控制台从头读到复位

- **为什么**：§2.0-c 已经证明设备侧控制台到 230 s 还是 `EC p`，是主机在 82.078 s 停止采集。这一条改完，07x 系列的"34.5 s 黑洞"直接消失，H1/H4 当场可分。
- **改哪里**：`los23-capture-android.py` 的采集流程（主机侧）。现在它在 ADB transport 就绪后只读 adbd 的 kmsg/logcat；应改成**从 stage-2 起持续打开 CDC COM 口读到设备消失**，与 ADB 采集并行，两个文件都留。
- **判据**：下一次运行结束后，`stage2-cdc.log` 的最后一行时间戳应 ≥ 复位前最后一条内核消息（即接近 288 s 而不是 82 s）；文件里应出现 `TB371FC_` 标记，以及（若 H4 成立）`Kernel panic - not syncing:` 与 ftrace 转储。
- **反向结果同样有用**：若 82 s 之后仍然没有新的内核行，则说明**设备侧**确实在 82 s 就停止往这块 tty 输出了（gadget 被解绑或数据被丢弃），此时必须转 §5-P2-a/b。两种情况都要写进证据，不能只看"有没有拿到 panic"。
- **风险**：无设备侧风险；只多占一个 COM 口。若 Windows 侧 COM 号在 Android 重绑 UDC 后会变（test-067 记录过 COM5 打不开），需要按 `los23-make-transport-windows-readable.sh` 的方式重新解析端口名并重连。

### P2''（仪器缺陷，必须修）：`panic_on_rcu_stall` 从来没有生效过

- **事实**：`sysctl.kernel.panic_on_rcu_stall=1` 写在 test-078 的 cmdline 里（`readback/cmdline`），但本树没有通用 `sysctl.*` cmdline 解析（全树只有 `lib/alloc_tag.c:766` 一个专门的 early_param），而 initramfs `init` 也没写这个 sysctl。**这条保险从未真正打开。**
- **改法**：在 initramfs 里 `write /proc/sys/kernel/panic_on_rcu_stall 1`，并在同一轮里**读回断言**（像 pretimeout 那样写进证据），否则又是"写了但不确定生效"。
- **它同时是一个判别实验**：真正打开后，若停滞是 RCU stall，会得到 panic＋10 s 复位的**明确指纹**（`Kernel panic - not syncing: RCU Stall` + stall 报告里被卡住 CPU 的栈）；若停滞不是 RCU stall，则不会 panic，复位仍按 30 s 的看门狗节奏出现——两种结果都能定死 H1/H2/H4。
- **注意**：打开它会改变复位路径（从 bite 变成 panic+10 s），所以必须与 P2' 一起上，否则 panic 打出来的东西还是没人接。

### P2（备选）：其它独立观测通道

- **a) UART**：bootloader 已给 `console=ttyMSM0,115200n8`（`stage1-cdc.log:449`），Android 级 cmdline 也保留了它。若测试机有物理 UART 引出，这是比 CDC 更硬的一条（完全不依赖 USB gadget 重绑）。**需要 Chief 确认真机是否有 UART 引出。**
- **b) 让 CDC 在 Android 重绑后依然存在**：仓库已有 `configfs-android-udc-none.patch`、`los23-ncm-detach.sh` 前例，但 test-062 记录过"FFS ready 后 UDC 解绑失败"，不是一次能成的活。P2' 成功的话这条就不必要了。
- **c) pstore/blk 落到外部 microSD**：ramoops 已被证伪（test-041/042：PS_HOLD 冷启动丢 RAM）。不建议本轮做：panic/原子上下文里写 SDHCI 有挂死风险。

### P3（源码级，下轮提交）：bark 无声（已由源码确证）

`qcom_wdt_isr()` 只调 `watchdog_notify_pretimeout()`；该函数在 `wdd->gov == NULL` 时**直接 return，不打印任何东西**（`drivers/watchdog/watchdog_pretimeout.c:102-113`），而本轮 `.config` 没开任何 pretimeout governor（`CONFIG_WATCHDOG_PRETIMEOUT_GOV` 未设），所以 `wdd->gov` 恒为 NULL。**"bark 发生过"在这台机器的内核里根本不可观测。**

修法（最小）：在 `qcom_wdt_isr()` 里于 `watchdog_notify_pretimeout()` 之前加一条无条件 `pr_emerg("qcom_wdt: bark irq\n")`，并把"最后一次 ping 的单调时间戳 / bark 次数"挂到 watchdog sysfs，便于事后回读。
优先级低于 P2：bark 发生在 265–273 s，通道那时已经死了，加了日志也看不到；它的价值是让"bark 是否触发"在**其它**复现场景（通道未死时）可判定。

---

## 6. 真机方案（不由我执行，交设备侧）

### 6.1 前置（任何一步不满足就停）

```sh
# 设备身份/槽位/回退镜像（沿用既有流程）
fastboot getvar product      # spinel
fastboot getvar serialno     # HA1W0JA3
fastboot getvar current-slot # a
```
- 只刷 `recovery_a`；不碰 xbl/abl/tz/hyp/devcfg/aop/qupfw。
- 回退：原厂 TWRP/`recovery_a` 备份哈希与设备侧记录一致后再开始。

### 6.2 本轮建议只做 T1＋T2＋T3（在 initramfs，不启动 Android）

判据、停止条件见 §4.2。额外停止条件：

- 出现 hard LOCKUP 但没有回溯、或回溯 PC 不在 irq-off 区 → 判"报告来源不明"，停止，不要接着跑 Android；
- 20 s 内既无报告也无 `arm-pmu` 计数增长 → 判"pseudo-NMI 投递不成立"，停止；
- 出现任何 reset → 停止，读 `reset-pmic.txt` 与复位后 `132` 号计数后回报。

### 6.3 不要做的事

- 不要为了"看更长"把 30 s 硬超时改成几百秒：盲区不会因此消失（通道已死），只会让停滞现场更难复现；
- 不要关掉看门狗、不要 `nmi_watchdog=0` 长期跑（T3 只跑一次就恢复）；
- 不要在 boot 到 Android 之后再插拔 TF 卡/USB（会污染时序）。

---

## 7. 缺什么数据／下一轮要补的

按"能一次定掉一个假说"排序：

1. **CDC 控制台从开机一路读到复位**（§5-P2'）。若下一轮 `stage2-cdc.log` 能到尾，H1/H4 一次分完，这是唯一必要项。
2. **真正打开 `panic_on_rcu_stall` 并读回断言**（§5-P2''）。同时它本身就是一个判别实验。
3. **复位后立刻回读 `/proc/interrupts` 的 `132: wdt_bark` 计数**，以及 APCS WDT 的 `WDT_STS`。用于回答"bark 到底触发过没有"——本轮没有这个能力（§2.5）。**待确认**：复位/PS_HOLD 断电后 GIC 与 APCS WDT 的 sticky 状态是否还能读到 0 以外的值；若不能，只能靠 P2' 在复位前记录。
4. **PMIC PON 详细寄存器**（不只是两条 reason 字符串）：确认是 WDT reset 还是 panic 重启还是 PMIC fault。目前两种复位机制的 PMIC 签名不可区分。
5. **pseudo-NMI 正对照结果**（§4.2）。决定后续是否值得继续在 NMI 路径上投入。
6. **复位时刻的复现性**：`253.7 → 复位` 的间隔本轮 34.5 s、test-045 约 29.6 s。若下一轮仍在"停滞 + 约 30 s"上重复，H1 升级为确认；若在"停滞 + 约 10 s"上重复，H4 升级为确认。

---

## 8. 本轮离线核验记录

在 Windows 侧直接核对了 test-078 的执行端产物（未编译、未修改，仅校验存在性与哈希）：

| 产物 | 值 | 位置 |
| --- | --- | --- |
| `arch/arm64/boot/Image` | `1f6416f93b1fd733d92cb5ad3c11424abe33a04fafe63f1e795cec4811b04f08`（48,232,456 B） | `kernel-memfd-ashmem-nmi-r1/out/` |
| `.config` | `f29e1778ea67760eac9c3f8e0fdfbd82f1b2e90332831abe6eec835434416cb5` | 同上 |
| `Module.symvers` | `6528567b7d1dc2eaad945d2db3cf33e0d28fe490a9c71db1c4e7e8b76252b397` | 同上 |
| 三份模块 | `sdhci-msm.ko` `ac4b8ab9…`、`tb371fc-ktz8866.ko` `a889f78a…`、`panel-novatek-nt36523.ko` `c252e49d…` | 同上 |
| 关键配置 | `CONFIG_ARM64_PSEUDO_NMI=y`、`CONFIG_HARDLOCKUP_DETECTOR=y`、`CONFIG_HARDLOCKUP_DETECTOR_PERF=y`、`CONFIG_BOOTPARAM_HARDLOCKUP_PANIC` 未开、`CONFIG_WATCHDOG_PRETIMEOUT_GOV` 未开、`CONFIG_WATCHDOG_HRTIMER_PRETIMEOUT` 未开、`CONFIG_MAGIC_SYSRQ=y`（默认启用 0x1）、`CONFIG_FTRACE=y`、`CONFIG_PSTORE_RAM=y`、`CONFIG_IKCONFIG_PROC=y` | `out/.config` |
| 内核 release | `6.18.64-tb371fc-android16-firststage` | `out/include/config/kernel.release` |

结论：**test-078 的内核产物齐全、配置与提交说明一致；但它只具备"能计数"，不具备"能报警"的实测证据**。P1 的补强部分（`lib/test_lockup.ko`）本轮已单独编译并记录哈希，见 §5-P1。

### 修正（本轮末尾补录）

上一段原本写"P1 的模块本轮未编译"，是 WSL 首次调用超时造成的误判；实际已在 16:29 编出并通过 vermagic 校验，见 §5-P1 的表格。**同时本轮末尾才发现 test-078 的 Android 级 cmdline（§2.0），其中 `sysctl.kernel.panic_on_rcu_stall=1` 是无效参数**——这是本轮最有价值的一条：它意味着过去所有"按 RCU stall 就会 panic 来设计"的假设都需要重新核对。

---

## 9. 第二轮离线校验（A-P1 脚本，未上机）

审查意见 10 项 → 落实情况：

| # | 审查项 | 处理 | 依据 |
| --- | --- | --- | --- |
| 1 | 删除 6.18 不存在的 `test_lockup=1` | 已删；模块在 6.18 没有这个参数，加载即执行 | `lib/test_lockup.c` 参数表（`time_secs`/`iterations`/`all_cpus`/`disable_irq`/…） |
| 2 | 两处双反斜杠续行 | 改成单 `\` 并把长行拆成多段，避免续行歧义 | 脚本原第 108/137 行 |
| 3 | 显式处理 `-EAGAIN` | `insmod` 输出分类为 `eagain_expected`，不再当加载失败 | `lib/test_lockup.c:614` 正常路径 `return -EAGAIN` |
| 4 | 用日志判定是否真的执行 | 以 `test_lockup: START pid=` + `Finish on CPU` + `FINISH in <ns> ns` 三者为"已执行"，另出 `TB371FC_NMI_T2_NOT_EXECUTED` | `pr_fmt` 前缀为 `test_lockup: ` |
| 5 | 非零 `insmod` 不等于失败 | 只看 `class` 与日志；`symbol_version_mismatch`/`unknown_symbol` 才中止 | 同上 |
| 6 | 真实耗时 | 取 `FINISH in N ns`（实测 12.02 s）+ uptime 增量双记；原来的 15 s 估算作废；整轮墙钟约 55–65 s | 本次模拟输出 `finish_ms=12020` |
| 7 | 与硬件看门狗的安全关系 | 窗口 12 s ≤ 硬超时 30 s 的 1/2；两阶段之间插 20 s（≥ 两个 10 s 喂狗周期）；超时未知或窗口超半则拒绝执行 | `/sys/class/watchdog/watchdog0/timeout` 实测 30 |
| 8 | 喂狗是否受目标 CPU 关中断影响 | 私有 ftrace 实例里计数落在窗口内的 `watchdog_ping` 事件，输出 `TB371FC_NMI_T2_FEED watchdog_pings_in_window=<n>`；拿不到 tracefs 时明确写 `unverified` | 失败时结论不夸大为"已证明" |
| 9 | 异常退出恢复 `nmi_watchdog` | `trap cleanup 0 1 2 15`，恢复 `nmi_watchdog`、`hardlockup_all_cpu_backtrace`、trace 事件，并 `rmmod` | 模拟场景 C 后读回 `nmi_watchdog=1` |
| 10 | 用 6.18.64 源码与 `Module.symvers` 核对模块 | `modprobe --dump-modversions` 的 56 个符号 CRC 与 `out/Module.symvers` 逐条比对：**56/56 一致，0 不符**；设备侧另比对 vermagic（`6.18.64-tb371fc-android16-firststage`） | 见 §8 的 .ko 哈希 |

离线校验结果（第二轮 7 场景 27 断言 → 第三轮复核扩到 20 场景 62 断言）：

- 语法：`bash -n` → rc=0，`dash -n` → rc=0（对两条脚本各一遍）。Android 的 `/system/bin/sh` 是 mksh，本机没有 mksh，`dash` 作为更严格的 POSIX 代理。
- 主机侧模拟 `los23-nmi-positive-control-test.sh`：**20 个场景 / 62 条断言全部通过**，每个场景都先断言**最终退出码**，再用 marker 解释原因。第三轮新增：T3 正常静默（A）、T3 错误报告（C，退出码 5）、T3 未执行（D，5）、`nmi_watchdog` 无法开启（E，4）、无法关闭（F，5）、watchdog inactive（G，2）、timeout 不可读（H，2）、timeleft 不足（I，2）、`watchdog_ping` 无法验证（J，6 且**未进入 T3**）、测试 CPU 不在 `watchdog_cpumask`（K，4）；另有"只有 NMI backtrace 不得算 hardlockup"（L，3）、符号版本不符（M）、T2 未执行（N）、vermagic（O）、`hardlockup_panic=1`（P）、`hardlockup_panic` 不可读 fail-closed（Q）、timeleft 缺失时改用 ping 测量的余量（R，0）、两者都缺则拒绝（S，2）。
- 判据没有因为"缩短启动时间"而放宽：窗口仍是 12 s，为 `2×watchdog_thresh`（8 s）的 1.5 倍；soft lockup 单独统计，**不**计入 hardlockup 判据。

> **驱动约束（第三轮实测确认）**：`qcom_wdt` 没有注册 `get_timeleft`（`drivers/watchdog/qcom-wdt.c:156-164` 的 ops 表只有 start/stop/ping/set_timeout/set_pretimeout/restart），而 `watchdog_dev` 只在 `ops->get_timeleft` 存在时才暴露 `timeleft` 属性。因此本机 `/sys/class/watchdog/watchdog0/timeleft` **大概率不存在**。脚本仍然优先用 timeleft 判定余量；缺失时改用 `watchdog_ping` tracepoint 实测的"最后一拍年龄 + 窗口 + 余量 ≤ 硬超时"来证明安全，两者都拿不到就拒绝执行。若审查要求"timeleft 缺失必须直接拒绝"，则该脚本在本机永远无法运行——需要先给 `qcom_wdt` 补 `get_timeleft` 或换方案，这一点请审查端裁决。

状态：**待审，未上机。** 本轮未执行任何 ADB / Fastboot / 串口 / 刷写 / 重启 / 属性修改。