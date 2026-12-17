# ARM64 Kryo 585：勘误、tlbi + dsb ish 级联等待与 NMI 停核机制审计

- 工作分支建议：`research/round2-c-tlbi`
- 冻结基线：`origin/review/offline-round1` @ `940efa9d5d4163015e8dab2f9ab87f1dfbc1ff32`
- ACK 源码树（只读，未改文件、未新 clone）：WSL `/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a`
- 对照二进制：`/var/tmp/ack-61865-build/out/vmlinux`，版本串 **#29 SMP PREEMPT Wed Dec 2 05:35:33 CST 2026**（Asia/Shanghai）
- 日志：只读 `D:\capture\test-135`…`test-145` 既有采集；未碰真机，未触碰正在运行的 test-146
- 证据等级只用 E0–E3。本文是机制可行性说明，**不宣称根因**，也不做物理拓扑推断（方向 1）。

| 等级 | 含义 |
|---|---|
| E0 | 未经核验的转述或与本轮日志/源码矛盾 |
| E1 | 仓库知识库或公开资料，尚未被本轮独立复核 |
| E2 | 本轮用源码或日志独立核对，但仍有缺口 |
| E3 | 本轮源码 + 日志或 #29 反汇编直接对应 |

`ACK-KNOWLEDGE.md` 第 1 节的 `bc9334a` 已过时，忽略。知识库中与 test-138/144/145 相关的描述只作索引，结论以本轮核对为准。

---

## 1. 本轮核对过的运行身份

### 1.1 内核构建

| 实验 | 内核版本串（`kernel-kmsg.txt` 首行） | 与当前 WSL `vmlinux` |
|---|---|---|
| test-138-ftrace-rescue | `#26 SMP PREEMPT Wed Dec 2 04:29:11 CST 2026` | **不一致**（当前是 #29） |
| test-144-sf-tracepipe | `#29 SMP PREEMPT Wed Dec 2 05:35:33 CST 2026` | **一致** |
| test-145-memsweep-tlb | 同上 #29 | **一致** |

三轮 6.18 命令行均含：`cpuidle.off=1 cpufreq.off=1 irqchip.gicv3_pseudo_nmi=1 nmi_watchdog=1`（E3）。

### 1.2 MIDR / 核类型（E3，test-144 `kernel-kmsg.txt`）

| CPU | 启动 MIDR | 解码 | 树内注释 |
|---|---|---|---|
| CPU0–3 | `0x51df805e` | Imp `0x51` Qualcomm，Part `0x805`（`QCOM_CPU_PART_KRYO_4XX_SILVER`），Variant `0xd`，Rev `0xe` | “Qualcomm Kryo 5XX Silver IDs itself as MIDR_QCOM_KRYO_4XX_SILVER” |
| CPU4–7 | `0x411fd0d0` | Imp `0x41` ARM，Part `0xd0d`（Cortex-A77），**r1p0**（Variant=1, Rev=0） | “Qualcomm Kryo 5XX Prime / Gold ID themselves as MIDR_CORTEX_A77” |

这与启动日志 “Hardware dirty bit management on CPU4-7” 一致：DBM 只在 A77 大核上启用（E3）。

---

## 2. 勘误是否适用

判定口径：配置是否编入、MIDR 是否命中、启动日志是否 `detected`、以及内核实际打的补丁是什么。  
**“适用”只表示内核认为该勘误/workaround 在本机生效，不表示它就是这次锁死的原因。**

### 2.1 ARM erratum 1508412 —— **适用（CPU4–7 / A77 r1p0）**，但不是 TLBI 完成类补丁

- 配置：`CONFIG_ARM64_ERRATUM_1508412=y`（Kconfig `default y`）。
- 匹配：`cpu_errata.c` 为 `ERRATA_MIDR_RANGE(MIDR_CORTEX_A77, 0, 0, 1, 0)`，即 A77 r0p0–r1p0。本机大核是 r1p0，命中。
- 小核 MIDR 是 `MIDR_QCOM_KRYO_4XX_SILVER`，**不是** `MIDR_CORTEX_A55` / `MIDR_CORTEX_A77`，此条不适用 CPU0–3。
- 启动日志（test-138/144/145 相同，E3）：

```
CPU features: detected: ARM erratum 1508412 (kernel portion)
```

- 内核实际 workaround **不是** 重复 TLBI，而是在 `read_sysreg_par()` 两侧插入 `dmb sy`（`arch/arm64/include/asm/sysreg.h`），KVM 路径也有同类 `dmb sy`。Kconfig 原文：A77 在 “NC/Device load + store exclusive 或读 PAR_EL1” 序列上可能死锁，**“workaround depends on a firmware counterpart”**。
- 与 “Broken broadcast TLBI completion” **不是同一条 cap**。把 1508412 直接当成 TLBI 广播完成勘误，属于证据不足或误读（最多作为可疑假说，不得升格）。

### 2.2 “Broken broadcast TLBI completion” / `ARM64_WORKAROUND_REPEAT_TLBI` —— **适用（由 A77 经 4118414 命中）**

- 配置：`CONFIG_ARM64_WORKAROUND_REPEAT_TLBI=y`。它本身是 hidden bool，由多条勘误 `select`。
- 本树已开启且与 MIDR 相关的选择源：
  - `CONFIG_ARM64_ERRATUM_4118414=y`（default y）。Kconfig 明确包含 **Cortex-A77 erratum 4193798**：“Completion of affected memory accesses might not be guaranteed by completion of a TLBI”。`arm64_repeat_tlbi_list` 含 `MIDR_ALL_VERSIONS(MIDR_CORTEX_A77)`，覆盖本机 CPU4–7。
  - `CONFIG_QCOM_FALKOR_ERRATUM_1009=y` 会匹配 `MIDR_QCOM_FALKOR_V1` 以及 `is_kryo_midr()`（只把 part 号高 4 位与 `MIDR_QCOM_KRYO`/`0x200` 比较）。本机小核 part=`0x805`，掩码后为 `0x800`，**不匹配**；大核是 ARM A77 MIDR，也不匹配。故 Falkor E1009 **不适用** 本机八核。
  - `CONFIG_ARM64_ERRATUM_2441007`（全体 A55 重复 TLBI）、`1286807`（A76）、`2441009`（A510）在 `.config` 中均为 **is not set**。即便 2441007 打开，小核也不报 `MIDR_CORTEX_A55`，仍不会命中。
- 启动日志（E3）：

```
CPU features: detected: Broken broadcast TLBI completion
```

该字符串就是 `cpu_errata.c` 里 `ARM64_WORKAROUND_REPEAT_TLBI` 的 `.desc`。因为类型是 `ARM64_CPUCAP_LOCAL_CPU_ERRATUM`，任一核（这里是 A77 大核）命中后，系统会启用 alternatives；**小核也会执行同一套二次 TLBI 序列**。
- 代码效果见第 3 节：`__tlbi_sync_s1ish()` 在普通 `dsb(ish)` 之后，若 cap 生效则再执行 `tlbi vale1is, #0` + `dsb(ish)`。这与观测到的 `mov w8, wzr; tlbi vale1is, x8; dsb ish` 直接对应。
- 机制上这是 **最贴近 “广播 TLBI 完成不可靠” 的已启用 workaround**。它被启用、且与命中点指令一致，仍然 **不能** 单独证明 “勘误本身正在被触发” 或 “workaround 失败/不足就是根因”。

### 2.3 Hardware dirty bit management（DBM）—— **功能启用，不是勘误**

- 配置：`CONFIG_ARM64_HW_AFDBM=y`。
- cap：`ARM64_HW_DBM`，`WEAK_LOCAL_CPU_FEATURE`，匹配 `ID_AA64MMFR1_EL1.HAFDBS=DBM`。
- 日志：`CPU features: detected: Hardware dirty bit management on CPU4-7`（E3）。
- 意义：A77 可用硬件脏位更新 PTE；写页/缺页时不一定走软件 `set_pte`+TLBI 的同一条路径。这能改变 TLBI 频率和时机，但日志只证明功能在大核上打开，**不能**据此断言 DBM 是锁死原因。

### 2.4 其他相关勘误（摘要）

| 项 | 配置 | 对本机 | 说明 |
|---|---|---|---|
| `ARM64_WORKAROUND_SPECULATIVE_AT`（1165522/1319367/1530923 等） | =y | A77 可能命中部分 AT 推测项；A55 专属 1530923 **因小核 MIDR 不是 Cortex-A55，多半不命中** | 主要影响 KVM/AT 指令，与本轮用户态 mprotect/unmap/writev 路径关系弱，保持可疑/证据不足 |
| `ARM64_ERRATUM_1542419` | 未开启 | 不适用 | Neoverse-N1 方向 |
| `ARM64_ERRATUM_4193714`（SME DVMSync IPI） | =y | 启动日志未见对应 detected；反汇编里 `sme_do_dvmsync` 在 unlikely 冷路径 | 本机无 SME 的证据；不是主路径 |
| `ARM64_ERRATUM_1418040` 等 | 多项 =y | 需逐条 MIDR；本轮未把它们升格为命中点解释 | 仅在与 TLBI/DVM/cache maintenance 强相关时才继续追 |
| A55 2441007 重复 TLBI | 未开启，且 MIDR 不匹配 | **不适用** | 不能用 “小核是 A55 所以有 2441007” 来解释 |

---

## 3. 指令级对应

### 3.1 `tlbflush.h` 模板与第 223 行

广播失效的模板（文件头注释，E3）：

```
DSB ISHST    // 保证先前页表更新可见
TLBI ...     // 失效 TLB（…IS = Inner Shareable 广播）
DSB ISH      // 等待该失效在共享域内完成
```

本树把 “完成广播” 收口到 `__tlbi_sync_s1ish()`，**第 223 行就是这里的 `dsb(ish)`**：

```c
/* arch/arm64/include/asm/tlbflush.h */

#define __repeat_tlbi_sync(op, arg...)						\
do {										\
	if (!alternative_has_cap_unlikely(ARM64_WORKAROUND_REPEAT_TLBI))	\
		break;								\
	__tlbi(op, ##arg);							\
	dsb(ish);								\
} while (0)

static inline void __tlbi_sync_s1ish(struct mm_struct *mm)  /* :221 */
{
	dsb(ish);                         /* :223  —— 知识库所说的那一行 */
	__repeat_tlbi_sync(vale1is, 0);   /* :224  cap 开启时二次 TLBI */
	sme_dvmsync(mm);
}
```

`__tlbi(vale1is, 0)` 经 `__TLBI_1` 展开为 `tlbi vale1is, %x0`，约束 `"rZ" (0)`，编译后就是 `mov w8, wzr; tlbi vale1is, x8`。  
**为什么是 `vale1is` 而不是 `vae1is`：** 这里的第二次操作不是按 VA 失效某一页，而是 workaround 要求的“再做一次 TLBI + DSB”。操作数固定为 0，`vale1is`（按 VA+Last-level、EL1、Inner Shareable）在 addr=0 时被用作重复同步，而不是主路径上带 ASID/VA 的 `vae1is`/`vale1is`。主路径仍按 `last_level` 选择 `vale1is` 或 `vae1is`（`__flush_tlb_range_nosync()` :514–518），然后再进入 `__tlbi_sync_s1ish()`。

调用链（E3，源码）：

- `change_protection()`（`mm/mprotect.c`，mprotect 改权限）最终会 `flush_tlb` / 走 `mmu_gather`，进入 `__flush_tlb_range()` → `__flush_tlb_range_nosync()`（`tlbi vae1is/vale1is …IS`）→ `__tlbi_sync_s1ish()`。
- `unmap_page_range()` 收集 TLB 后调用 `tlb_flush_mmu()` / `tlb_flush_mmu_tlbonly()`（`include/asm-generic/tlb.h:495`，内联 `tlb_flush(tlb)`），ARM64 同样落到上述 `__flush_tlb_range*()` + `__tlbi_sync_s1ish()`。
- 全 ASID 失效则走 `tlbi aside1is` + 同一套 `__tlbi_sync_s1ish()`。

### 3.2 test-144：`tlb_flush_mmu_tlbonly+0x418/0x49c`（E3，#29 vmlinux）

#29 中该符号有三个大小均为 `0x49c` 的 clone，布局相同。以 `0xffff8000803801a4` 为例：

| 偏移 | 地址 | 指令 |
|---|---|---|
| +0x40c | `…805b0` | `mov w8, wzr` |
| +0x410 | `…805b4` | `tlbi vale1is, x8` |
| +0x414 | `…805b8` | `dsb ish` |
| **+0x418** | `…805bc` | `b …+0x2bc` |

日志（test-144 `kernel-kmsg.txt`，E3）：

```
TB371FC_CPU4: ... age_ms=560 pid=1161 comm=adsprpcd
  pc=tlb_flush_mmu_tlbonly+0x418/0x49c lr=unmap_page_range+0x1058/0x109c
```

即 PC 落在 **二次 `tlbi vale1is, #0` 之后那条 `dsb ish` 的下一条指令**。  
精确含义应留有 4 字节不确定性：可能仍在等 `dsb ish` 完成（部分转储会看到下一条），也可能 DSB 已退休、停在后续分支。无论哪一种，它都紧贴 `__repeat_tlbi_sync(vale1is, 0)` 的完成屏障，而不是主循环里带真实 VA 的 `tlbi vae1is/vale1is, xN`。LR 指向 `unmap_page_range`，与 “unmap 路径上的 TLB-only flush” 一致。

同一函数前部还能看到主路径 `dsb ishst` + `tlbi vae1is` / `rvae1is` / `vale1is` / `aside1is`，然后才进入上述同步块，与源码模板一致。

### 3.3 test-138：`change_protection+0x1170/0x1358`（E2，#26 无对应 vmlinux）

日志（E3）：

```
TB371FC_CPU1: ... age_ms=600 pid=10018 comm=printf
  pc=change_protection+0x1170/0x1358 lr=change_protection+0x3e0/0x1358
```

#29 中 `change_protection` **大小仍是 `0x1358`**，`+0x1170` 处是：

| 偏移 | 指令 | 对应 |
|---|---|---|
| +0x116c | `dsb ish` | `__tlbi_sync_s1ish()` 第 223 行的完成屏障 |
| **+0x1170** | `nop` | 紧邻上述 DSB |
| +0x12e4…+0x12ec | `mov w8, wzr; tlbi vale1is, x8; dsb ish` 后 `b +0x1174` | 二次 TLBI 冷/alternatives 块 |

这与知识库 “紧邻 `tlbflush.h:223` 的 `dsb ish`（主 TLBI 与可选二次失效之后）” 在 #29 上对得上。  
**阻塞：** test-138 跑的是 #26，本轮没有 #26 `vmlinux`。知识库给出的绝对地址 `0xffff800080381358` 按 +0x1170 反推，#26 的函数入口会是 `0xffff8000803801e8`，与 #29 的 `0xffff800080380b68` 不同；LTO/BOLT 可能改布局。因此 test-138 的指令级对应是 **“#29 上可复现、#26 因函数长度相同而高置信，但仍是假说，未用 #26 反汇编落实”**（E2）。

知识库写 “`tlbi vae1is/aside1is` 与可选二次 TLB 失效之后” 大体正确；二次操作在本树明确是 **`vale1is, #0`**，不是再发一条带 VA 的 `vae1is`。

### 3.4 test-145 没有内核 TLBI PC（E3，也是关键反证）

`kernel-kmsg.txt` 在复位前没有收到 RESCUE 段（采集在 USB/kmsg 侧中断）。`console-cdc.txt` 有完整转储：

- 先失响应：CPU7 `pid=8502 comm=dd`，`age=619ms`，**PC/LR 均在用户态**；末面包屑 `SYS_IN __arm64_sys_writev`（207.686s）。
- 随后 CPU2/5/6（`age=579ms`）与 CPU4（`age=499ms`）末面包屑为 `FLT_IN`；这些核在 RESCUE 瞬间采样的 PC 却是 `arch_local_irq_enable+0x14`（见第 5 节）。
- CPU0/1/3 仍存活；CPU1 当时在 `__mem_cgroup_charge`。

因此：**不能把 “第一次卡死一定在 `tlbi + dsb ish` 指令上” 写成通例。** test-138/144 提供了内核 TLB 同步边界的命中点；test-145 把触发条件扩到 “无 zygote 的 tmpfs 写 + 缺页”，首个失响应核并未给出内核 TLBI PC。

---

## 4. 广播 TLBI 完成需要什么，级联如何形成（机制，非根因）

`TLBI …IS` 向 Inner Shareable 域发 DVM（Distributed Virtual Memory）失效请求。随后的 `DSB ISH` 必须等到：

1. 本核已发出的 TLBI 对所有 Inner Shareable 观察者变得可见；
2. 其他核（及本 cluster/互联上的观察者）完成相应 TLB 失效，并把完成应答走完 DVM 通路；
3. 若启用了 `ARM64_WORKAROUND_REPEAT_TLBI`，还要再做一次 `tlbi vale1is, #0` + `dsb ish`，同样等待广播完成。

若某一核已经：

- 卡在另一次 `TLBI + DSB ISH` 上；或
- 卡在缺页/写页路径里的页表走步、PTE 更新、或另一次 cache/TLB 维护；或
- 在硬件上无法对 DVM 给出完成应答（这正是 “Broken broadcast TLBI completion” / 4118414 所描述的那类风险）；

则其他核的 `DSB ISH` 不能退休。随后进入 `mprotect` / `unmap` / 缺页（`FLT_IN`）/ 写页的核会再次发起 TLBI 或做需一致性的访存，形成 **级联等待**。这与 test-144 在约 40ms 窗口内多核 `FLT_IN` + 一核停在 `tlb_flush_mmu_tlbonly` 同步块、以及 test-145 在 writev 之后多核 `FLT_IN` 的时间形态相容，但 **相容不等于证实**（E2）。

RPMh 在 RESCUE 时均为 `irq_sts=0 tcs_in_use=0`（test-138/144/145，E3），不支持 “卡在 RPMh/TCS” 作为本阶段主解释。

---

## 5. 为何 NMI 可能停不住部分核，为何仍有核能跑完 rescue（E2–E3）

### 5.1 停核代码路径（E3，源码）

`panic()` 会调用 `crash_smp_send_stop()`（`kernel/panic.c`）；ARM64 覆盖为：

```c
/* arch/arm64/kernel/smp.c */
void crash_smp_send_stop(void)
{
	if (crash_stop)
		return;
	crash_stop = 1;
	smp_send_stop();
	sdei_handler_abort();
}

void smp_send_stop(void)
{
	/* IPI_CPU_STOP，最多等 1s */
	smp_cross_call(&mask, IPI_CPU_STOP);
	/* 若仍 online 且 ipi_should_be_nmi(IPI_CPU_STOP_NMI)：再发 NMI，只再等 10ms */
	smp_cross_call(&mask, IPI_CPU_STOP_NMI);
	/* 仍失败则： */
	pr_warn("SMP: failed to stop secondary CPUs %*pbl\n", ...);
}
```

`ipi_should_be_nmi()` 在 `system_uses_irq_prio_masking()` 为真时，对 `IPI_CPU_STOP_NMI` / `IPI_CPU_BACKTRACE` / `IPI_KGDB_ROUNDUP` 返回 true。本机日志：

```
GICv3: Pseudo-NMIs enabled using forced ICC_PMR_EL1 synchronisation
```

故 panic 路径上 **应该会** 先普通 IPI、再 Pseudo-NMI 停核（E3：源码 + 启动日志）。收到 IPI/NMI 后，`local_cpu_stop()` 会 `set_cpu_online(false)`、`local_daif_mask()`、`cpu_park_loop()`。核如果根本进不了 IPI 处理函数，就会一直留在 `cpu_online_mask` 里，最终打出 `SMP: failed to stop secondary CPUs`。

### 5.2 为何 DSB / 空闲路径上的核可能收不到 NMI（机制）

1. **卡在 `DSB ISH` 或 `DSB SY` 时，指令本身不可拆分完成。** 若完成条件依赖于已经卡住的 DVM/互联，该核不能退休 DSB，也就不能进入 IPI/NMI 向量。这是 “连 NMI 都停不住” 最直接的机制解释（E2，源码行为 + 命中点在 DSB 近旁）。
2. **Pseudo-NMI 打开后，`arch_local_irq_enable()` 不再只是 `msr DAIFClr`。** #29 反汇编（E3）：

```
arch_local_irq_enable:          /* 备选路径，大小 0x1c */
  nop
  msr DAIFClr, #0x3             /* 未走 PMR 的副本 */
  ret
  mov w8, #0xe0
  msr ICC_PMR_EL1, x8
  dsb sy                        /* +0x14 */
  ret
```

test-138/144/145 里大量 “空闲” 核的采样为 `pc=arch_local_irq_enable+0x14/0x1c lr=default_idle_call+0x44/0x54`。`default_idle_call+0x40` 正是 `bl arch_local_irq_enable`，`+0x44` 是返回地址。因此这些 PC **不是 WFI 本身，而是开中断时的 `dsb sy`**（forced PMR 同步）。若系统已无法完成系统域屏障，空闲核也会钉在这条 DSB 上，同样吃不进 NMI。

3. **`cpuidle.off=1` 并不能取消 WFI。** `CONFIG_CPU_IDLE=y`，但日志有 `failed to register cpuidle driver`，且命令行 `cpuidle.off=1`，不会进更深的 C-state。空闲仍走 `default_idle_call` → `arch_cpu_idle` → `cpu_do_idle()`（`arch/arm64/kernel/idle.c`，E3）：

```c
void __cpuidle cpu_do_idle(void)
{
	arm_cpuidle_save_irq_context(&context); /* Pseudo-NMI 时先改 DAIF/PMR，保证 WFI 能被唤醒 */
	dsb(sy);
	wfi();
	arm_cpuidle_restore_irq_context(&context);
}
```

即：关闭 cpuidle 后核 **仍会** `DSB SY` + `WFI`。WFI 本身通常可被中断唤醒；但若卡在 WFI 前的 `dsb(sy)`，或唤醒后卡在 `arch_local_irq_enable` 的 `dsb sy`，效果与第 2 点相同。更深的电源状态不是本轮的必要假设。

4. **心跳/救援采样有污染。** test-144 的 CPU2 `age=600`、末面包屑是 `FLT_IN pid=12331`，但 RESCUE 打印的 `comm=swapper/2`、PC 却是 `arch_local_irq_enable`。这说明部分 “空闲 PC” 可能是上次成功心跳的快照，而不是冻结瞬间的真实 PC。解释空闲核时必须留口子（E2）。

### 5.3 为何仍有核能跑 rescue / panic

`DSB ISH` 只阻塞 **正在等这次广播完成** 的核。没有进入该屏障、也不依赖已卡住观察者的核，仍可取指令、跑 HRTIMER、打 RESCUE、甚至响应 ADB。这与观察一致（E3）：

- test-138：CPU2 为 reporter，完整打出 RESCUE / CPU0–7 / RPMH / `FTRACE_DUMP_BEGIN`；其后 `ftrace_dump()` 关中断打印，未等到 `FTRACE_DUMP_DONE`。
- test-144：CPU0/1/6/7 在 261.113s 仍输出 `CRUMB_DONE`；CPU6 当时在 `kallsyms_lookup_buildid`（reporter）。
- test-145：CPU0/1/3 存活至 `CRUMB_DONE`；CPU1 还在 `__mem_cgroup_charge`。

知识库称 test-135 有 `SMP: failed to stop secondary CPUs 1-3,5-7`，且 CPU0/4 仍能完成 FAST_STALL / `panic()`。本轮在 test-135/136/137 的 `console-cdc.txt` 与 `kernel-kmsg.txt` **没有找到** 该字符串（E2：未独立复核）。test-135 当时 USB IRQ 绑在已冻结的 CPU7 上，ttyGS0 会断流，屏幕横幅内容可能从未进入这两份日志。因此 “NMI 停核失败” 作为机制由源码支持，作为 test-135 的日志原句则仍是 E1。  
test-136 `panic=30` 对比更早的 `panic=15` 拉长 fail→复位窗口，与 “当时已进入 `panic()`、在等 `panic_timeout`” 相容，但本轮未重新测量主机时间戳，不把旧结论升格为 E3。

---

## 6. LLCC / System Cache（只谈机制）

- 配置：`CONFIG_QCOM_LLCC=y`。驱动：`drivers/soc/qcom/llcc-qcom.c`。
- 日志可见 `qcom-llcc-pmu` 注册，以及 cpu/llcc/ddr 的 bwmon、memlat 客户端（E3）。这只说明 System Cache 驱动起来了。
- 机制上，LLCC 是 CPU 与 DDR 之间的系统级缓存，cacheable 访存的可观察性可能经过它；`TLBI …IS` + `DSB ISH` 的完成也可能与集群/系统互连上的观察者有关。**本轮没有日志把卡住点定位到 LLCC 寄存器或特定 slice。** 物理地址/互连拓扑留给方向 1，这里不推断。

---

## 7. memcg / 页分配器（仅与缺页、写页相关时）

- test-145 存活的 CPU1 在救援时位于 `__mem_cgroup_charge`（E3），说明 tmpfs 写入/缺页会走 memcg 记账，但不能说明记账函数就是卡点。
- 公开资料中，主线 **6.19-rc1** 的 `7e44d00a13ca`（“memcg: use mod_node_page_state to update stats”）被追踪为 ARM64 上 **munmap 性能回退**（约 23.74%），讨论集中在 `this_cpu_*` 的 LL/SC 与 `preempt_disable` 成本，**不是死锁/停核**。本树是 ACK **6.18.65**，不能默认已包含该 6.19 变更。本轮 **证据不足** 把它连到这次级联锁死。

---

## 8. 关键反证与阻塞

1. **未宣称根因。** 已启用的 REPEAT_TLBI workaround、1508412 检测、以及 PC 落在 `dsb ish` 附近，都只支持 “广播 TLBI 完成 / DSB 等待” 这一机制假说。
2. **test-145 首个失响应核没有内核 TLBI PC**（用户态 PC + `writev` 面包屑）。若把根因写成 “一定先卡在 `change_protection`/`tlb_flush_mmu_tlbonly` 的 dsb”，会被本轮日志反对。
3. **test-138 指令偏移不能用 #29 vmlinux 单独落锤**（构建号不同，缺 #26 反汇编）。
4. **1508412 ≠ Broken broadcast TLBI completion。** 前者是 PAR/排他监控序列 + 固件配对，内核只加 `dmb sy`。
5. **A55 专属勘误多数不适用小核**，因为小核 MIDR 是 Kryo 4XX/5XX Silver，不是 `MIDR_CORTEX_A55`。
6. **救援 PC 与面包屑可能不一致**（test-144 CPU2），不能把所有 `arch_local_irq_enable+0x14` 都当成当时真实 PC。
7. **`SMP: failed to stop secondary CPUs` 未在 135–137 的 USB/kmsg 中独立找到**；NMI 停不住的机制靠源码，不靠这句未复核的转述。
8. **缺 #26 vmlinux、缺 test-138 完整 ftrace 落盘、test-145 无 kmsg RESCUE。** 自然故障的完整调用栈仍不完整；本阶段最高目标（至少一次自然故障的真实内核调用栈）在 test-144 的 `unmap_page_range → tlb_flush_mmu_tlbonly` 上部分达到，但 test-145 的第一核仍缺内核栈。

---

## 9. 材料路径

- 本文件：`/workspace/research/round2-c-tlbi/TLBI-ERRATA-NMI-AUDIT.md`
- 源码摘录：`/workspace/research/round2-c-tlbi/src-excerpts/tlbflush.h.numbered.txt`
- #29 反汇编（clone 1 全文）：`/workspace/research/round2-c-tlbi/src-excerpts/tlb_flush_mmu_tlbonly.clone1.objdump.txt`

只读源码位置（用户 WSL，未复制整树）：

- `arch/arm64/include/asm/tlbflush.h`
- `arch/arm64/kernel/cpu_errata.c`、`arch/arm64/Kconfig`
- `arch/arm64/kernel/smp.c`、`arch/arm64/kernel/idle.c`
- `include/asm-generic/tlb.h`、`mm/mmu_gather.c`
- `/var/tmp/ack-61865-build/out/.config`、`out/vmlinux`（#29）
