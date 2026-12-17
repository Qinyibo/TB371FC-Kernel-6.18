# KERNEL-CORE-AUDIT：hardlockup / RCU stall / panic / crash kexec 与 test-132 时间差

- 作者角色：离线研究执行者（调用链 + test-132 时间差复核）
- 文档日期：2026-12-02（Asia/Shanghai，UTC+8）
- 仓库冻结基线：`Qinyibo/TB371FC-Kernel-Evolution` 分支 `review/offline-round1` @ `4cd07760643fa2b2f81080e48fafc86558267db7`（该提交只更新到 test-119..131 的知识库，**不含** test-132 记录；内核实现以 WSL 源码树为准）
- 内核源码（只读，ACK 6.18.65）：`/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a`
- 构建配置：`/var/tmp/ack-61865-build/out/.config`
- 日志：用户 Windows 电脑 `D:\capture`（必须纳入 `test-132-clean-cmdline-panic`）
- 约束：只读离线；**不宣称已证实根因**；离线最高证据等级为 **E3**，不得写 E4/E5。

下文路径若无特别说明，均相对于上述内核源码根目录。行号为本次实读行号。

---

## 0. 证据与推测的界限

| 等级 | 含义（本文件使用） |
|------|--------------------|
| E0 | 未见证据 / 未检索到 / 材料缺失 |
| E1 | 间接旁证，多种解释均可成立 |
| E2 | 多份日志或源码互相吻合，但仍有未排除的替代解释 |
| E3 | 源码或日志可直接复核的事实（函数行为、配置值、时间戳差值）；**仍不是整机因果证明** |
| E4/E5 | 本轮离线禁止使用 |

**明确不是证明的事项：**

- 宿主 USB 断开时间 **不等于** `panic()` 被调用的瞬间。
- test-132 把 `panic=` 与 `hardlockup_panic=` **同时**改掉，并且 cmdline 还有其它改动，**不得宣称单变量因果已证实**。
- 主机侧 kmsg/CDC **未见** `Kernel panic` / `Hard LOCKUP` / `RCU Stall` / `TB371FC_WDT_*_BARK` 字串，**不能**据此断言这些路径一定没有走到（控制台可能已先死，或打印被卡在 NMI/atomic 路径里）。
- 编译了 `CONFIG_KEXEC=y` 或普通 `kexec` 能跳转，**不等于** crash kexec / kdump 能在 panic 路径上成功。

---

## 1. 本树实际 CONFIG（来自 `.config`，E3）

相关开关的实测值：

| 配置项 | 本树 `.config` |
|--------|----------------|
| `CONFIG_HZ` | `250` |
| `CONFIG_PREEMPT=y` / `CONFIG_PREEMPT_RCU=y` | 是 |
| `CONFIG_LOCKUP_DETECTOR=y` | 是 |
| `CONFIG_SOFTLOCKUP_DETECTOR=y` | 是 |
| `CONFIG_HARDLOCKUP_DETECTOR=y` | 是 |
| `CONFIG_HARDLOCKUP_DETECTOR_PERF=y` | 是（**不是** buddy，**不是** ARCH） |
| `CONFIG_HARDLOCKUP_DETECTOR_BUDDY` | 未开启 |
| `CONFIG_HARDLOCKUP_DETECTOR_COUNTS_HRTIMER=y` | 是 |
| `CONFIG_BOOTPARAM_HARDLOCKUP_PANIC` | **未开启**（默认 `hardlockup_panic=0`，需 cmdline/sysctl 打开） |
| `CONFIG_HAVE_PERF_EVENTS_NMI=y` / `CONFIG_HAVE_NMI=y` / `CONFIG_ARM64_PSEUDO_NMI=y` | 是 |
| `CONFIG_RCU_STALL_COMMON=y` | 是 |
| `CONFIG_RCU_CPU_STALL_TIMEOUT` | **5**（秒） |
| `CONFIG_PANIC_TIMEOUT` | **0**（须由 `panic=` 覆盖才会自动重启） |
| `CONFIG_KEXEC=y` / `CONFIG_KEXEC_CORE=y` / `CONFIG_KEXEC_FILE=y` | 是 |
| `CONFIG_KEXEC_SIG` / `CONFIG_KEXEC_HANDOVER` | 未开启 |
| `CONFIG_CRASH_DUMP=y` / `CONFIG_CRASH_RESERVE=y` / `CONFIG_VMCORE_INFO=y` | 是 |
| `CONFIG_PROC_VMCORE=y` | 是（`# CONFIG_PROC_VMCORE_DEVICE_DUMP is not set`） |
| `CONFIG_QCOM_WDT=y` / `CONFIG_WATCHDOG_PRETIMEOUT_DEFAULT_GOV_PANIC=y` | 是 |
| `CONFIG_WQ_WATCHDOG` | 未开启 |

**文件事实：** `arch/arm64/kernel/crash_core.c` **不存在**。ARM64 的 crash 相关实现分散在：

- 通用：`kernel/crash_core.c`、`kernel/crash_reserve.c`、`kernel/kexec_core.c`
- ARM64：`arch/arm64/kernel/machine_kexec.c`、`arch/arm64/kernel/crash_dump.c`（仅 `copy_oldmem_page` / `elfcorehdr_read`）、`arch/arm64/kernel/smp.c`（`crash_smp_send_stop`）、`arch/arm64/mm/init.c`（预留）

`CONFIG_PROC_VMCORE` 是给 **已经跑起来的捕获内核** 用来导出旧内核内存（`/proc/vmcore`）的，不是崩溃中的生产内核自己会自动写出 vmcore。

---

## 2. 调用链审查

### 2.1 hardlockup detector（perf + hrtimer 计数）

本树是 `CONFIG_HARDLOCKUP_DETECTOR_PERF` + `CONFIG_HARDLOCKUP_DETECTOR_COUNTS_HRTIMER`。Buddy 检测器未编译；`watchdog_hardlockup_kick()` 里对 `watchdog_buddy_check_hardlockup()` 的调用在未启用 buddy 时是空内联（`include/linux/nmi.h`）。

**默认阈值与周期（源码，E3）：**

- `watchdog_thresh` 默认 **3** 秒（`kernel/watchdog.c` L51）。test-132 `pre185-verify.txt` 实测 `/proc/sys/kernel/watchdog_thresh=3`，与源码默认一致。
- softlockup 阈值 = `2 * watchdog_thresh` = **6** 秒（L603–606）。
- hrtimer 采样周期 `sample_period = get_softlockup_thresh() * (NSEC_PER_SEC / NUM_SAMPLE_PERIODS)`，`NUM_SAMPLE_PERIODS=5`（L45, L618–628）→ **1.2 秒**。
- perf/NMI 采样周期：`hw_nmi_get_sample_period(watchdog_thresh)`（`arch/arm64/kernel/watchdog_hld.c` L16–26）= `max_cpu_freq * watchdog_thresh`。若 `cpufreq_get_hw_max_freq()` 为 0，则用 `SAFE_MAX_CPU_FREQ`（5 GHz）。test-132 cmdline 含 **`cpufreq.off=1`**，因此实际 NMI 周期 **可能长于名义 3 秒**（若回退到 5 GHz 假设而 CPU 实际更慢）。此点未经本轮频率对照核实，不得当已测值。

**检测与 panic 路径：**

1. 每 CPU hrtimer `watchdog_timer_fn()`（`kernel/watchdog.c` L746）在硬中断上下文运行：先 `watchdog_hardlockup_kick()` 递增 `hrtimer_interrupts`（L173–179, L763），再喂 softlockup，再 `hrtimer_forward_now(..., sample_period)`。
2. perf overflow 回调 `watchdog_overflow_callback()`（`kernel/watchdog_perf.c` L105–119）调用 `watchdog_hardlockup_check(smp_processor_id(), regs)`。
3. `is_hardlockup()`（`watchdog.c` L156–171）：若自上次检查以来 `hrtimer_interrupts` **没有增加**，则判定 hardlockup（即该 CPU 的 watchdog hrtimer 已卡住）。
4. `watchdog_hardlockup_check()`（L181–252）：打印 `Watchdog detected hard LOCKUP`；若 `hardlockup_panic` 非 0，则 **`nmi_panic(regs, "Hard LOCKUP")`**（L245–246）。
5. `hardlockup_panic` 默认等于 `IS_ENABLED(CONFIG_BOOTPARAM_HARDLOCKUP_PANIC)`，本树为 0（L67–68）。开启方式：
   - 内核参数 `nmi_watchdog=panic`（`hardlockup_panic_setup`，L105–126）；**注意** `nmi_watchdog=1` **只启用检测器，不会置位 panic**；
   - 或 sysctl `/proc/sys/kernel/hardlockup_panic`。test-132 使用 `sysctl.kernel.hardlockup_panic=1`，且 `pre185-verify.txt` 已读到该 sysctl 为 1（E3）。

**ARM64 可用性前提（源码，不得跳过）：**

`arch_perf_nmi_is_available()`（`watchdog_hld.c` L28–36）要求 `arm_pmu_irq_is_nmi()`。注释写明：若 Pseudo-NMI 未真正生效，PMU 中断会退化成普通 IRQ，**hardlockup 检测器会坏掉**。cmdline 有 `irqchip.gicv3_pseudo_nmi=1` 且 `nmi_watchdog=1`，`/proc/sys/kernel/nmi_watchdog=1` 已在 pre185 确认；但 test-132 的 kmsg 从中后段才开始采集，**未见** `NMI watchdog: Enabled` / `TB371FC_WDT_PROBE` 等开机探测行，因此 **不能**在本轮把 “PMU 已作为 NMI 工作” 写成已证实事实（E1–E2）。

`pre185-verify.txt` 中 `/proc/interrupts`：`wdt_bark` 为 `GICv3 32 Edge`（当时计数全 0），`arm-pmu` 为 `GICv3 23 Level` 且已有计数。这只能说明这两条中断已注册，不能单独证明它们处于 NMI 优先级。

### 2.2 softlockup（对照，非 NMI）

- 依赖同一 `watchdog_timer_fn()` hrtimer。若本地定时器中断已死，softlockup **无法**检出。
- 判定：`now > period_ts + get_softlockup_thresh()`（约 6 秒）（L692–721, L811–853）。
- 若 `softlockup_panic`：`panic("softlockup: hung tasks")`（L852–853）。test-132 同时打开了 `sysctl.kernel.softlockup_panic=1`。
- Android 钩子：`trace_android_vh_watchdog_timer_softlockup(...)`（L850）。**未见** smack 相关补丁。

### 2.3 RCU stall

- 默认超时：`rcu_cpu_stall_timeout = CONFIG_RCU_CPU_STALL_TIMEOUT` = **5** 秒（`kernel/rcu/update.c` L624–625）。test-132 实测 `/sys/module/rcupdate/parameters/rcu_cpu_stall_timeout=5`。
- 实际等待：`rcu_jiffies_till_stall_check()`（`kernel/rcu/tree_stall.h` L111–127）将超时夹在 3–300 秒，再加 `RCU_STALL_DELAY_DELTA`，单位为 `HZ`（本树 250）。
- 是否 panic：`panic_on_rcu_stall()`（L162–177）。若 `sysctl_panic_on_rcu_stall` 非 0，则 `panic("RCU Stall\n")`。test-132 cmdline 有 `sysctl.kernel.panic_on_rcu_stall=1`，pre185 已确认该 sysctl 为 1。
- 调用点：`print_*_stall()` 末尾调用 `panic_on_rcu_stall()`（L704, L757）。`check_cpu_stall()`（L773）由 `rcu_pending()`（`kernel/rcu/tree.c` L3662–3671）调用。`rcu_pending()` 走的是 RCU/调度时钟路径，需要 **本地定时器中断 / 调度 tick 仍能在某颗 CPU 上跑**。它 **不是** NMI。
- `rcu_stall_kick_kthreads()`（`tree_stall.h` L227, 在 stall 打印前后被调用）同样依赖可调度的 kthread，硬锁且关中断时不可依赖。

**结论（机制，E3；是否在本次故障中触发，见第 6 节假设）：** RCU stall 在本配置下 *可以* panic，但它依赖软中断/定时器/调度路径。USB 断开之后若中断已死，这条路径多半无法推进。

### 2.4 高通硬件看门狗（bark / bite）——与 panic_timeout 交叉

本树 `drivers/watchdog/qcom-wdt.c` 带有 TB371FC 打印与 NMI 尝试，不是纯上游副本。

test-132 最后一次成功 snapshot（`2026-12-02 02:45:15.085 CST`）内容：

- `watchdog_state=active`
- `watchdog_timeout=30`
- `watchdog_pretimeout=8`
- pre185：`pretimeout_governor=panic`

源码行为（E3）：

- `qcom_wdt_start()`（L103–120）：若 `timeout>=15` 且 `pretimeout<8`，强制 `pretimeout=8`；`bark = timeout - pretimeout`。因此 30/8 配置下 **bark 在最后一次 pet 之后 22 秒，bite 在 30 秒**。
- 探测（L291–309）：先 `request_nmi(..., qcom_wdt_nmi_isr, ..., "wdt_bark")`，失败则回退 `devm_request_irq(..., qcom_wdt_isr)`。
- NMI 路径 `qcom_wdt_nmi_isr()`（L69–83）：打印 `TB371FC_WDT_NMI_BARK`，然后 **`nmi_panic(regs, "qcom_wdt NMI pretimeout bark")`**。
- IRQ 回退 `qcom_wdt_isr()`（L86–100）：打印 `TB371FC_WDT_IRQ_BARK`，然后 `watchdog_notify_pretimeout(wdd)`。在 governor=`panic` 时进入 `pretimeout_panic()`（`drivers/watchdog/pretimeout_panic.c` L18–20）：**`panic("watchdog pretimeout event\n")`**。
- `qcom_wdt_restart()`（L155–171）：把 bark/bite 都改成约 128ms 再使能，供 **软件重启路径**触发咬死复位。这是 `emergency_restart` → 重启处理器链中可能用到的硬件手段，与 “等到 30 秒自然 bite” 不是同一条时序。

**关键交叉：** `vpanic()` 在 `panic_timeout` 等待循环里只调用 `touch_nmi_watchdog()`（软 hardlockup 计时），**不会** pet 高通硬件 WDT。因此：若 bark 成功进入 `panic()`，但 `emergency_restart()` 在 bite 之前没有完成，**30 秒 bite 仍可能打断** `panic_timeout` 等待（例如 `panic=10` 时，22+10=32 秒会晚于 30 秒 bite）。

test-132 捕获的 kmsg/CDC **未见** `TB371FC_WDT_NMI_BARK` / `TB371FC_WDT_IRQ_BARK` / `watchdog pretimeout event`（E3：未见打印；E0：不能证明 ISR 没跑）。

### 2.5 `panic()` → `emergency_restart()` / reboot

`panic()`（`kernel/panic.c` L629–636）转到 `vpanic()`（L436–625）。本函数 **没有** “把用户进程全部杀光” 的逻辑，也 **未见** smack/Android 在 `panic.c` 里插入的额外补丁。Android 相关痕迹在本轮看到的是 softlockup trace hook，以及 `kernel/reboot.c` 的 `trace_android_rvh_hw_protection_shutdown`（硬件保护路径，不是普通 panic 主路径）。

`vpanic()` 实际顺序（E3）：

1. `local_irq_disable()` + `preempt_disable_notrace()`；`panic_try_start()` 抢 `panic_cpu`（L459–481）。
2. 打印 `Kernel panic - not syncing: ...`（L490）；可能 `dump_stack()`。
3. `kgdb_panic()`。
4. 若 **`crash_kexec_post_notifiers` 为假**（默认，test-132 cmdline 未见该参数）：**立刻** `__crash_kexec(NULL)`（L516–517）。
5. `panic_other_cpus_shutdown()`（L410–427）：若走 crash kexec 则 `crash_smp_send_stop()`，否则 `smp_send_stop()`。
6. `atomic_notifier_call_chain(&panic_notifier_list, ...)`；`kmsg_dump_desc(KMSG_DUMP_PANIC, ...)`（L527–531）。
7. 若 `crash_kexec_post_notifiers` 为真，才在通知链之后 `__crash_kexec(NULL)`（L542–543）。
8. 刷控制台。
9. 若 `panic_timeout > 0`：打印 `Rebooting in %d seconds..`，用 **`mdelay` 忙等** `panic_timeout` 秒（L565–579）。这不依赖普通 timer softirq。
10. 若 `panic_timeout != 0`：`emergency_restart()`（L581–589）。若 `panic_timeout==0`（本树 Kconfig 默认），则 **不重启**，原地死循环（L616–624）。

`emergency_restart()`（`kernel/reboot.c` L97–110）：

- `kmsg_dump(KMSG_DUMP_EMERG)`；
- `system_state = SYSTEM_RESTART`；
- `machine_emergency_restart()`。

本树 `arch/arm64/include/asm/` **没有** 自己的 `emergency-restart.h`。`include/linux/reboot.h` L219 包含 `<asm/emergency-restart.h>`；通用实现 `include/asm-generic/emergency-restart.h` L5–8：

```c
static inline void machine_emergency_restart(void)
{
    machine_restart(NULL);
}
```

ARM64 `machine_restart()`（`arch/arm64/kernel/process.c` L131–152）：`local_irq_disable()`；`smp_send_stop()`；若 EFI runtime 则 `efi_reboot()`；然后 **`do_kernel_restart(cmd)`**（重启 handler 调用链，可能落到 QCOM 重启驱动或 `qcom_wdt_restart()` 这类 128ms bite）。失败则打印 `Reboot failed -- System halted` 并死循环。

**注意：** 普通 `kernel_restart()`（`reboot.c` L300+）会跑 `kernel_restart_prepare()` 等相对完整的关机准备；`emergency_restart()` **明确不关硬件、不取锁**，是 “已经出事时的尽力重启”。

### 2.6 crash kexec 路径（与普通 kexec 必须分开写）

#### 2.6.1 预留（boot 时，不是 load 时）

`arch/arm64/mm/init.c` `arch_reserve_crashkernel()`（L103–120），在 `zone_sizes_init()` 之后被调用（L353）：

- 若未启用 `CONFIG_CRASH_RESERVE` 则直接返回（本树已启用）。
- `parse_crashkernel(boot_command_line, ...)`；**若解析失败（典型：cmdline 没有 `crashkernel=`）则直接 return，不预留**。
- 成功才 `reserve_crashkernel_generic(...)`（`kernel/crash_reserve.c` L392+）。

test-132 与所复核的 panic=10 对照 cmdline **均无 `crashkernel=`**（E3）。因此按源码，这些启动 **不会** 预留 crashkernel 区域。未见 iomem/kmsg 中的 `crashkernel reserved:` 行被采集到（kmsg 采集偏晚，属 E1 补充，不是反证）。

没有预留，用户态就无法把 crash 内核装进保留区；`kexec_crash_image` 会保持为空。

#### 2.6.2 panic 中的 crash kexec（生产内核侧）

- `kexec_crash_loaded()` = `!!kexec_crash_image`（`kernel/crash_core.c` L101–104）。
- `__crash_kexec(regs)`（L120–142）：`kexec_trylock()` 成功后，**仅当 `kexec_crash_image` 非空** 才：
  1. `crash_setup_regs` / `crash_save_vmcoreinfo`
  2. `machine_crash_shutdown(&fixed_regs)`
  3. `crash_cma_clear_pending_dma()`（若有 CMA crash 区，可能 `mdelay` 数秒）
  4. `machine_kexec(kexec_crash_image)`
- 若镜像为空，该函数 **静默返回**（no-op）。随后 `vpanic()` 继续走 `panic_timeout` + `emergency_restart()`。
- `crash_kexec()`（L145–157）先 `panic_try_start()` 再 `__crash_kexec()`，并在返回后 `panic_reset()`。

`machine_crash_shutdown()`（`arch/arm64/kernel/machine_kexec.c` L211–223）：

- `local_irq_disable()`
- `crash_smp_send_stop()`
- `crash_save_cpu(regs, smp_processor_id())`
- `machine_kexec_mask_interrupts()`
- 打印 `Starting crashdump kernel...`

ARM64 **覆盖**了 generic 弱符号：`crash_smp_send_stop()` 在 `arch/arm64/kernel/smp.c` L1290–1306（`#ifdef CONFIG_KEXEC_CORE`）：置 `crash_stop`，调用 `smp_send_stop()`，再 `sdei_handler_abort()`。`smp_crash_stop_failed()`（L1308–1311）= 仍有其它 online CPU。

`kernel/panic.c` L282–300 的 `__weak crash_smp_send_stop()` 在本 ARM64 + `CONFIG_KEXEC_CORE` 构建中 **不会被使用**。弱符号实现只是 `smp_send_stop()`，注释已承认它 “未必针对 panic 场景加固”。

#### 2.6.3 普通 kexec ≠ crash kexec（源码级差异，E3）

| 项目 | 普通 kexec（`kernel_kexec()`） | crash kexec（`__crash_kexec()`） |
|------|--------------------------------|----------------------------------|
| 镜像 | 全局 `kexec_image` | 全局 `kexec_crash_image` |
| 入口 | `kernel/kexec_core.c` L1153–1217 | `kernel/crash_core.c` L120–138 |
| 准备 | `kernel_restart_prepare`、`syscore_shutdown`、**`machine_shutdown()`**（`process.c` L92–95：`smp_shutdown_nonboot_cpus()`，要求能热拔 CPU） | **`machine_crash_shutdown()`**（IPI/NMI 停核 + 存寄存器），不走完整设备关机 |
| `machine_kexec_prepare()` | 若 CPU “stuck in kernel” 则拒绝加载（L55–60，`type != KEXEC_TYPE_CRASH`） | crash 类型不受该加载拒绝约束 |
| `machine_kexec()` 内检查 | `BUG_ON(!in_kexec_crash && (stuck_cpus \|\| num_online_cpus()>1))`（L171） | 仅 `WARN`：`stuck` 或 `smp_crash_stop_failed()` 时 **kdump 不可靠**（L172–173），仍尝试跳转 |
| 失败模式 | 二次核未停干净会直接 BUG | 二次核未停干净可能跳进捕获核，但转储不可靠 |

因此：**即便将来在正常运行时普通 kexec 跳转成功，也不能推断 panic 路径上的 crash kexec 会成功。** 后者额外依赖：boot 时 `crashkernel=` 预留、崩溃前已加载 crash 镜像、硬锁/关中断条件下 `crash_smp_send_stop()` 真能停核、以及跳进捕获核后的 `copy_oldmem_page`/`/proc/vmcore` 路径。

`arch/arm64/kernel/crash_dump.c` 只实现捕获核读取旧内存：`copy_oldmem_page()`（L15–32，`memremap`）和 `elfcorehdr_read()`（L43–49）。这是 kdump **捕获核**侧，不是崩溃核侧。

test-132 日志侧：cmdline 无 `crashkernel=`，未见 `Starting crashdump kernel...`，未见 crash 镜像已加载的证据。对本轮实测开机而言，`__crash_kexec()` 按源码应为 no-op（E3 预留逻辑 + E2 运行时镜像未加载）。

---

## 3. USB 断开之后哪些机制还可能跑

“主机看到 USB 断开”只说明 gadget/总线不再响应，**不是**内核时间轴上的 `panic()` 点。

test-132 实测（见第 4 节）：最后一次 CDC 输出比 USB 断开早 **27.485 秒**。在这 27 秒里，主机已经看不到新的控制台，但 USB 设备描述仍保持 present。因此：

仍 **可能** 在 USB 断开前后运行的（若相应中断未死）：

- **NMI / pseudo-NMI**：perf hardlockup 回调、`qcom_wdt_nmi_isr` bark。不依赖 softirq。
- **`vpanic()` 的 `mdelay` 忙等**：一旦已经进入 `panic()`，`panic_timeout` 等待不需要定时器 softirq。
- **硬件 WDT bite（30 秒）**：纯硬件，不依赖 Linux 中断；到点复位 SoC。这很可能直接表现为 USB 掉端点。
- **`emergency_restart()` / `qcom_wdt_restart()`（128ms bite）**：若软件路径已进入重启。

在硬锁且本地 IRQ 已死时 **很难/不能** 依赖的：

- softlockup（hrtimer）
- RCU stall（`rcu_pending` ← 调度时钟）
- 普通内核线程、`watchdogd` pet、USB gadget 再发送 CDC
- 若 bark 只注册成普通 IRQ 而不是 NMI：`qcom_wdt_isr` 也可能递送不到

所以：用 “USB 断开 → Stage-1 出现” 去对齐 `panic_timeout` 的 9 秒差，在机制上就不是同一个区间（见下一节）。

---

## 4. test-132 时间差：日志实测（必须用实测，不沿用未核实数字）

### 4.1 计时定义（本文件统一）

USB 采样周期在 events 中为 **0.2 秒**（`usb_interval: 0.2`）。

- **USB last present**：`usb-timeline.jsonl` 中最后一次仍含 `VID_1D6B&PID_0106`（ANDROID DIAG 复合设备）的样本。
- **Stage-1 first present**：上述断开之后，第一次出现 `TB371FC-R108-STAGE1` 的样本。
- **USB absent**：events 里 `usb_absent`（valid sample without matching interface），通常比 last present 晚约 0.19–0.22 秒。
- 差值同时用 UTC 与 `host_monotonic_ns` 复核，二者一致。

先前口头数字（panic=10 为 16.9–17.3 秒，test-132 为 9.77 秒）**在 `D:\capture` 文本中未检索到出处**，本轮 **不能**当作已核实值。按上述可复核定义，得到的是下面这一组。

时间一律换算为 **Asia/Shanghai (UTC+8)**。原始日志为 UTC。

### 4.2 test-132 关键时间戳

来源：`D:\capture\test-132-clean-cmdline-panic\` 的 `events.jsonl`、`usb-timeline.jsonl`、`console-chunks.jsonl`、`snapshots.jsonl`、`timebase.json`、`kernel-kmsg.txt`、`pre185-verify.txt`；辅助 `...\-aux\run-manifest.json`。

| 事件 | UTC | Asia/Shanghai (UTC+8) | 备注 |
|------|-----|------------------------|------|
| 采集开始 | 2026-12-01 18:40:55.413Z | 2026-12-02 02:40:55.413 CST | manifest local=`2026-12-02T02:40:59.163+08:00` |
| 最后成功 snapshot | 18:45:15.085Z | **02:45:15.085 CST** | uptime **198.35 s**；WDT `active/30/8` |
| 最后 CDC（断开前） | 18:45:16.850Z | **02:45:16.850 CST** | 此后至 USB 断开之间 **0** 条 mid-chunk |
| 首次 snapshot 超时 | 18:45:16.663Z | 02:45:16.663 CST | `exit=124` |
| `adb_lost` | 18:45:27.757Z | 02:45:27.757 CST | cause=`snapshot_stall` |
| USB last present (0106) | 18:45:44.335Z | **02:45:44.335 CST** | `host_monotonic_ns=10183031000000` |
| USB first absent 样本 | 18:45:44.522Z | 02:45:44.522 CST | events `usb_absent` 为 18:45:44.538Z |
| Stage-1 first present | 18:45:54.632Z | **02:45:54.632 CST** | `host_monotonic_ns=10193328000000` |
| Stage-1 后首条 CDC | 18:45:58.054Z | 02:45:58.054 CST | 控制台附着略晚于 USB 枚举 |

kmsg 最后一行内核时间戳约 **199.906 s**（`199906116` µs），与最后 snapshot/CDC 一致量级。其后无 panic/hardlockup/RCU/WDT bark 字串。

派生间隔：

| 区间 | test-132 |
|------|----------|
| 最后 CDC → USB last present | **27.485 s** |
| 最后成功 snapshot → USB last present | **29.250 s** |
| USB last present → Stage-1 | **10.297 s**（ns 差同样 10.297 s） |
| USB absent → Stage-1 | **10.110 s** |
| 最后 CDC → Stage-1 | 37.782 s |

### 4.3 对照：panic=10 及 test-133 / test-129

这些对照的 cmdline 均含 `panic=10`，**没有** `hardlockup_panic=1`（除非另注）。`watchdog_thresh=3`、`nmi_watchdog=1`、`sysctl.kernel.panic_on_rcu_stall=1` 在能读到 pre185 的测试中与 test-132 相同。

| 测试 | USB last present → Stage-1 | USB absent → Stage-1 | 最后 CDC → USB | snapshot → USB | 备注 |
|------|----------------------------|----------------------|----------------|----------------|------|
| test-123-60hz | 18.234 s | 18.016 s | 45.844 s | 48.094 s | panic=10 |
| test-124-nobootanim | 18.093 s | 17.890 s | 28.485 s | **30.000 s** | panic=10 |
| test-127-clean-zygote | 18.110 s | 17.907 s | 27.625 s | 29.750 s | panic=10 |
| test-128-maxcpus4 | 18.094 s | 17.907 s | 15.234 s | 17.031 s | panic=10 + `maxcpus=4` |
| test-130-live-hal-bisect | 18.109 s | 17.890 s | （本表未单列 CDC） | — | panic=10 |
| test-131-stop11hals-boot | 18.234 s | 18.015 s | 35.594 s | 36.531 s | panic=10 |
| **panic=10 簇（上列，不含 129）** | **18.093–18.234 s** | **17.890–18.016 s** | 变化大（15–46 s） | 变化大 | |
| **test-132** | **10.297 s** | **10.110 s** | 27.485 s | 29.250 s | `panic=1` + `hardlockup_panic=1` 等 |
| test-133-warm-ramoops | **18.078 s** | 17.875 s | 16.531 s | 18.500 s | **同样** `panic=1` + `hardlockup_panic=1`，另加 `reboot=w log_buf_len=4M` |
| test-129-maxcpus1 | 48.328 s | 48.109 s | 0.109 s | 无成功 snap（断开前） | 单核仍锁死；间隔明显不同，不可与 18 s 簇混并 |

test-129 单核仍然锁死：降低 “纯跨核 IPI/CSD 死锁是充分根因” 的优先级（与冻结说明一致）。它的 48 s USB→Stage-1 **不能**当作 panic=10 的典型值。

### 4.4 cmdline 实际改了不止两个变量（E3）

以 test-123/124/127/128/131 一类 panic=10 命令行为对照，test-132 **同时**出现：

- `panic=10` → **`panic=1`**
- 新增 **`sysctl.kernel.hardlockup_panic=1`**
- 新增 **`sysctl.kernel.softlockup_panic=1`**
- 新增 **`audit=0`**
- **删除** `nohz=off`、`csdlock_debug=1`、`trace_event=...`、`trace_buf_size=32K`

pre185 已核实 sysctl：`panic=1`、`hardlockup_panic=1`、`softlockup_panic=1`、`watchdog_thresh=3`、`nmi_watchdog=1`、`soft_watchdog=1`、`panic_on_rcu_stall=1`。

因此，即使用 USB→Stage-1 缩短是真的，也 **不能**把原因单记在 `panic=1` 或单记在 `hardlockup_panic=1` 上。test-133 在同样的 panic/hardlockup_panic 组合下间隔回到 ~18 s，进一步反对简单单因果（test-133 还多了 `reboot=w`，不是干净对照，只能作削弱项，不能当反证实验）。

### 4.5 为什么不是整齐的 9 秒，以及不要去捉合

按本轮定义：

- panic=10 簇 USB last present→Stage-1：**18.093–18.234 s**
- test-132：**10.297 s**
- 差值：**7.796–7.937 s**，不是 9 s。

若改用 USB absent→Stage-1：17.890–18.016 对 10.110，差值约 **7.78–7.91 s**，同样不是 9。

即使沿用未核实的 16.9–17.3 减 9.77，差值也是 **7.13–7.53 s**，同样不是 9。可见 “对不齐 9 秒” 不是因为换了计时定义才出现的。

**不捉合的机制解释（推断标为推断）：**

1. **区间对错了（源码 + 时间线，E3 事实 + E2 解释）。** 若 USB 断开接近 SoC 复位/掉总线的瞬间，则 `panic_timeout` 的 10 s 或 1 s 忙等发生在 **USB 断开之前**（静默窗口里）。USB→Stage-1 主要是 **复位之后** 的 ROM/bootloader/Stage-1 枚举时间，本来就不该等于 `panic=10` 与 `panic=1` 的差。
2. **检测延迟与 USB 掉线延迟是变量。** 最后 CDC/snapshot 到 USB 断开，在各测试中从 ~15 s 到 ~46 s 不等；USB 断开不是 hang 起点。把两个含有不同 “hang 后延迟 + 复位启动时间” 的端到端数字相减，得不出干净的 9。
3. **硬件 bite 与软件 restart 可能抢同一条终点。** bark 在 pet+22 s，bite 在 pet+30 s。`panic=10` 的等待（22+10）会被 30 s bite 截断；`panic=1` 若软件重启成功，应更早复位。但 test-132 的 snapshot→USB = **29.250 s**，与 30 s bite 很接近（test-124 恰好 30.000 s，test-127 为 29.750 s）。这更像 “USB 掉线贴近 bite/复位”，而不是 “panic_timeout=1 在 pet+23 s 重启”。若如此，10.3 s 对 18.1 s 更可能是 **两种复位路径到 Stage-1 的启动耗时差（约 8 s）**，不是 9 s 的 timeout 差。此为假设，见 H3。
4. **采样 0.2 s** 只能解释亚秒误差，解释不了缺失的约 1.1–1.2 s（相对 9 s）。
5. **多变量同时改动 + test-133 仍为 ~18 s**，禁止把 7.8 s 或 9 s 写成已证实的 `panic_timeout` 效应。

先前 9.77 / 16.9–17.3 与本轮 10.297 / 18.093–18.234 大约差 0.3–1.2 s。可能来自不同端点（例如 console 附着、其它 USB 后端、去掉半个采样周期）。本轮 **不以** 9.77 为实测值；并以 10.297 / 18.093–18.234 为准。二者在 “缩短了，但不是 9 秒” 这一点上是一致的。

---

## 5. 高优先级假设（最多 5 条）

### H1 — test-132 的 USB→Stage-1 缩短，是内核曾执行 `panic()` / `emergency_restart()`（或等价软件复位）的较强间接证据，但不是证明

- **证据等级：E2**
- **依据：** 在相近的 Stage-1 启动路径下，panic=10 簇稳定在 ~18.1–18.2 s，test-132 缩短到 10.297 s；方向与 “多了一条能更早或更干净发起的软件复位” 相容。源码上 `panic_timeout!=0` 才会 `emergency_restart()`。
- **反例/限制：** 宿主未捕获任何 panic 字串；cmdline 同时改了多个变量；test-133 在同样 `panic=1`+`hardlockup_panic=1` 下仍为 18.078 s；未做单变量实验。**不得宣称已证实。**

### H2 — USB 断开不是 `panic()` 调用瞬间；因此 18 s−10 s 对不齐 9 s 是预期，不是要把数字凑回去

- **证据等级：E3（“断开≠panic 瞬间”为机制与时间线事实）；对 “对不齐的具体成因” 为 E2**
- **依据：** test-132 在 USB 断开前已有 27.485 s 无 CDC；`vpanic()` 的 timeout 忙等若发生，应落在静默窗口内。USB→Stage-1 更像复位后枚举。源码与实测区间对不上 `panic=10→1` 的 9 s。
- **限制：** 无法在离线日志里标出 `panic()` 的精确时刻。

### H3 — 高通 WDT bark(22 s)/bite(30 s) 与不同复位路径，足以解释 “缩短但不是 9 秒”，且可能与 H1 同时成立或互相竞争

- **证据等级：E2**
- **依据：** 源码与 snapshot 一致（timeout=30，pretimeout=8，governor=panic）。`touch_nmi_watchdog()` 不 pet 硬件 WDT。若干测试的 snapshot→USB 靠近 30 s。若 bark/NMI 在硬锁中递送失败，则只有 bite，USB→Stage-1 会反映 bite 复位启动时间（~18 s 簇）；若软件 `emergency_restart`/`qcom_wdt_restart` 成功，启动路径可能更短（~10 s）。差值约 8 s 不必等于 9 s。
- **限制：** 未见 bark 打印；未知 test-132 上 `request_nmi` 是否成功；test-133 的 18 s 也符合 “这一次仍走了 bite 路径” 的说法，但同样未经证明。

### H4 — 本次静默锁死的 *触发源* 不太可能是已跑完的 RCU stall 或 softlockup；它们在中断已死时无法推进

- **证据等级：E2**
- **依据：** 两条路径都依赖 hrtimer/调度 tick/可运行上下文（第 2.2、2.3 节）。主机 kmsg/CDC 未见 `soft lockup` / `RCU Stall` / `detected stalls`。test-129 单核仍锁死，降低纯跨核 IPI 死锁作为充分条件的优先级，但并不自动抬高 RCU/softlockup。
- **限制：** “未见打印” 不是 “未发生”。若在控制台已死之后才 stall-panic，主机也会漏记。hardlockup（NMI/perf）或 WDT NMI bark 仍相对更有资格在硬锁后触发 panic，但是否真正触发 **未见日志**。

### H5 — 当前实测开机不具备可用的 crash kexec；编译开关与普通 kexec 成功都不能外推

- **证据等级：E3**（预留逻辑 + cmdline 无 `crashkernel=` + CONFIG）；运行时 “镜像未加载” 为 **E2**（强推论，但未读到 `/sys/kernel/kexec_crash_loaded` 或等价 sysfs）
- **依据：** 第 2.6 节。无预留则 `__crash_kexec()` 在 `kexec_crash_image==NULL` 时直接返回，panic 继续 `emergency_restart`。`/proc/vmcore` 只在 *捕获核* 上有意义。ARM64 `machine_kexec()` 对普通 kexec 与 crash kexec 的停核失败处理不同（BUG vs WARN）。
- **限制：** 这不是 hang 根因假设，而是对 “路线一（在现有 4.19→ACK kexec 架构上加崩溃捕获核）” 的源码/日志事实约束。本轮 **没有** 评估 4.19 侧实现，也 **没有** 做可行性结论。

---

## 6. 关键结论要点（供汇总，不是根因宣判）

1. 本树 hardlockup 是 **perf + hrtimer 计数**，阈值默认 3 s；只有 `hardlockup_panic` 才会从 `watchdog_hardlockup_check` 走到 `nmi_panic()`。`nmi_watchdog=1` 本身不会 panic。
2. RCU stall 默认 5 s，且本实验打开了 `panic_on_rcu_stall=1`，但检测走 `rcu_pending()` / 调度时钟，**不是 NMI**。
3. `vpanic()` →（可选 `__crash_kexec`）→ `panic_timeout` 忙等 → `emergency_restart()` → `machine_emergency_restart()` → `machine_restart(NULL)` → `do_kernel_restart()`。`panic.c` 里未见杀光进程或 smack 补丁。
4. crash kexec 与普通 kexec 镜像、停核、失败模式都不同。本树 CONFIG 已打开 KEXEC/CRASH_DUMP/CRASH_RESERVE/PROC_VMCORE，但 **没有** `arch/arm64/kernel/crash_core.c`；预留完全取决于 cmdline `crashkernel=`。test-132 无此项，panic 路径上的 crash kexec 按源码应为 no-op。
5. test-132 USB last present→Stage-1 实测 **10.297 s**；panic=10 簇为 **18.093–18.234 s**；差约 **7.8 s**，不是 9 s。静默窗口（最后 CDC→USB）长达 27.5 s。这是 “曾经可能执行过 panic/软件复位” 的间接证据，**不是** 单变量因果证明，也 **不是** 对 `panic_timeout` 差值的直接测量。

---

## 7. 本轮实际读过的源码与日志路径

### 源码（WSL 只读树）

- `kernel/watchdog.c`（含 L1–260, L590–870：阈值、`is_hardlockup`、`watchdog_hardlockup_check`、`watchdog_timer_fn`）
- `kernel/watchdog_perf.c`（overflow 回调、perf 使能）
- `kernel/watchdog_buddy.c`（存在；本配置未启用，仅确认文件）
- `include/linux/nmi.h`（buddy 空桩、`hw_nmi_get_sample_period` 声明）
- `arch/arm64/kernel/watchdog_hld.c`（采样周期、`arch_perf_nmi_is_available`）
- `kernel/panic.c`（`nmi_panic`、弱符号 `crash_smp_send_stop`、`vpanic`/`panic`、`core_param(panic, panic_timeout)`）
- `kernel/reboot.c`（`emergency_restart`、`kernel_restart*`、hw protection hook）
- `include/asm-generic/emergency-restart.h`
- `include/linux/reboot.h`（L219 包含 asm emergency-restart）
- `arch/arm64/kernel/process.c`（`machine_shutdown` / `machine_restart`）
- `arch/arm64/kernel/smp.c`（`crash_smp_send_stop`、`smp_crash_stop_failed`、`cpus_are_stuck_in_kernel`）
- `kernel/kexec_core.c`（`kernel_kexec`、`kexec_image` / `kexec_crash_image` 声明区）
- `kernel/crash_core.c`（`kexec_should_crash`、`__crash_kexec`、`crash_kexec`）
- `kernel/crash_reserve.c`（`parse_crashkernel*`、`reserve_crashkernel_generic` 符号与路径）
- `arch/arm64/mm/init.c`（`arch_reserve_crashkernel` 及其调用点）
- `arch/arm64/kernel/machine_kexec.c`（`machine_kexec_prepare` / `machine_kexec` / `machine_crash_shutdown`）
- `arch/arm64/kernel/crash_dump.c`（全文）
- `arch/arm64/include/asm/Kbuild`（确认无本地 `emergency-restart.h` 条目）
- `include/linux/kexec.h`、`include/linux/crash_core.h`（相关声明）
- `kernel/rcu/tree_stall.h`、`kernel/rcu/update.c`、`kernel/rcu/tree.c`（`rcu_pending` → `check_cpu_stall`）
- `drivers/watchdog/qcom-wdt.c`、`drivers/watchdog/pretimeout_panic.c`
- `/var/tmp/ack-61865-build/out/.config`（相关 CONFIG 行）
- 确认 **不存在**：`arch/arm64/kernel/crash_core.c`、`arch/arm64/kernel/reboot.c`、`arch/arm64/include/asm/crash_core.h`、`arch/arm64/include/asm/emergency-restart.h`

未在本轮逐行深读、因而 **不假装读过** 的部分：`do_kernel_restart` 实际注册的 QCOM 重启 handler 全文、`arm_pmu_irq_is_nmi()` 实现、4.19 侧 kexec 栈、捕获核 rootfs。`fs/proc/vmcore.c` 仅确认存在与体积，未逐函数审查。

### 日志（`D:\capture`，只读；未改用户电脑文件）

因 `CopyToBox` 无法访问家目录以外的 `D:\capture`，未整包拷贝。通过主机 Shell 只读抽取。

- `D:\capture\test-132-clean-cmdline-panic\`：`events.jsonl`、`timebase.json`、`usb-timeline.jsonl`、`console-chunks.jsonl`、`snapshots.jsonl`、`kernel-kmsg.txt`、`pre185-verify.txt`、`SHA256SUMS`、`console-cdc.txt`（检索 + 末段，非逐行通读 4.4 MiB）
- `D:\capture\test-132-clean-cmdline-panic-aux\run-manifest.json`
- 对照同样抽取了 events / usb-timeline /（可用时）chunks 与 snapshots：`test-123-60hz`、`test-124-nobootanim`、`test-127-clean-zygote`、`test-128-maxcpus4`、`test-129-maxcpus1`、`test-130-live-hal-bisect`、`test-131-stop11hals-boot`、`test-133-warm-ramoops`
- 部分对照的 `pre185-verify.txt` / `kernel-kmsg.txt` / `console-cdc.txt` 用于 cmdline 与 panic 字串检索
- **未**拷贝或通读：`test-132-clean-cmdline-panic-img\` 镜像、`android-logcat.txt`（34 MiB）

### 仓库（cursor-github，冻结提交）

- 验证提交 `4cd07760643fa2b2f81080e48fafc86558267db7` 存在，消息为更新 test-119..131 知识库；根目录列表已读。未把知识库里的 test-119..131 叙述当作本轮 test-132 结论。

---

## 8. 建议的下一步（仅记录，本文件不执行）

- 单变量实验：只改 `panic=`，或只改 `hardlockup_panic=`，其它 cmdline 保持不变。
- 若要验证 bark/NMI：确认开机行 `TB371FC_WDT_PROBE mode=NMI` 与 `/proc/interrupts` 在挂死前的计数；挂死后若有 pstore/ramoops，优先找 `Kernel panic` / `TB371FC_WDT_*_BARK` / `Hard LOCKUP`。
- 若推进崩溃捕获核：先解决 `crashkernel=` 预留与 crash 镜像加载，再谈 panic 路径；不要用普通 kexec 成功代替该项验证。
