# 路线一：在现有 4.19 → ACK 6.18.65 普通 Kexec 架构上增加崩溃捕获内核的可行性评估

- 文档角色：离线可行性评估与最小捕获内核设计（**只出方案，不上机**）
- 冻结基线：仓库 `Qinyibo/TB371FC-Kernel-Evolution`，分支 `review/offline-round1` @ `4cd07760643fa2b2f81080e48fafc86558267db7`
- 内核源码树（只读）：WSL `/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a`
- 现行构建配置（只读）：WSL `/var/tmp/ack-61865-build/out/.config`（文件头为 `Linux/arm64 6.18.65`，`CONFIG_LOCALVERSION="-tb371fc-android16-firststage"`，与知识库内核版本串 `6.18.65-tb371fc-android16-firststage` 一致）
- 撰写时间：2026-12-02，Asia/Shanghai（UTC+8）
- 本回合**不提交 Git**，不操作真机，不争抢主执行端
- 不把 ramoops / warm reset 当作唯一主攻，不更换内核基线

## 1. 证据等级约定

| 等级 | 含义 | 本回合是否允许宣称 |
| --- | --- | --- |
| E0 | 无依据推测 | 仅可标注为开放问题 |
| E1 | 弱线索，单一间接迹象 | 可记录，不得当结论 |
| E2 | 离线源码 / 配置 / 文档证据 | 允许 |
| E3 | 多份离线材料交叉一致，或日志中可复核的事实 | 允许 |
| E4 | 真机正向验证 | **离线不得宣称** |
| E5 | 真机单变量因果验证 | **离线不得宣称** |

**方案可行性 ≠ 已在真机验证。** 下文凡写“可行”，均指源码与现行配置层面的有条件可行性，不是捕获内核已在 TB371FC 上接管成功。

## 2. 可行性结论（先看这里）

**有条件可行（E2/E3），但运行时前提尚未具备，且不得把普通 kexec 成功等同于 crash kexec 成功。**

支持“有条件可行”的证据：

1. **现行 6.18.65 构建已编入 crash kexec 所需主内核选项**（E2/E3）：`out/.config` 中 `CONFIG_KEXEC=y`、`CONFIG_KEXEC_FILE=y`、`CONFIG_KEXEC_CORE=y`、`CONFIG_CRASH_DUMP=y`、`CONFIG_CRASH_RESERVE=y`、`CONFIG_PROC_VMCORE=y`、`CONFIG_VMCORE_INFO=y`、`CONFIG_RELOCATABLE=y`。ARM64 在 `arch/arm64/Kconfig` 声明 `ARCH_SUPPORTS_KEXEC`、`ARCH_SUPPORTS_KEXEC_FILE`、`ARCH_SUPPORTS_CRASH_DUMP` 且 `ARCH_DEFAULT_CRASH_DUMP` 为 y。
2. **调用链在本树完整存在**（E2）：`vpanic()` 默认在 notifier 之前调用 `__crash_kexec()`；若已装载 `kexec_crash_image`，则保存 vmcoreinfo、`machine_crash_shutdown()`（ARM64 覆盖实现会 `crash_smp_send_stop()` 并 `crash_save_cpu()`），再 `machine_kexec(kexec_crash_image)`。这与普通重启路径 `kernel_kexec()` → `machine_kexec(kexec_image)` 不是同一条路径、也不是同一张镜像。
3. **现有 4.19 recovery → ACK 6.18.65 普通 kexec 架构可复用为“被观测内核的载入方式”**（E3，项目文档与知识库）：不需要更换基线，也不需要让 4.19 去执行 crash kexec。捕获内核应作为 **6.18 的 panic 捕获载荷**，在 6.18 已启动后装入预留区。

当前**不能**宣称“已经可以在自然故障中抓到调用栈”的缺口：

1. **本回合可见的实测命令行没有 `crashkernel=`**（E3）。无该参数时，`parse_crashkernel()` 返回 `-ENOENT`，`arch_reserve_crashkernel()` 直接返回，**不会预留** crash 区；随后 `kexec -p` 也会因段地址不在 `crashk_res` 内失败（`kexec_core.c` 对 `KEXEC_TYPE_CRASH` 返回 `-EADDRNOTAVAIL`）。
2. **未见到 `kexec_crash_image` 被装载的日志证据**（E3：test-132 的 `kernel-kmsg.txt` 对 `crashkernel` / `Starting crashdump` / `Kernel panic` 命中数为 0）。`__crash_kexec()` 在镜像指针为空时会解锁并返回，panic 继续走 `panic_timeout` → `emergency_restart()`。
3. **普通 kexec 成功只证明 `kexec_image` 路径在 4.19→6.18 交接上可用**（E3）。crash 路径使用 `kexec_crash_image`，在已预留内存中原地/重定位启动，且发生在 panic 上下文：不跑 `kernel_restart_prepare()` / `machine_shutdown()` 那套普通关机。**不得假设前者成功等于后者成功。**
4. **自然故障是否真正进入 `panic()` / `__crash_kexec()` 仍未证实**（最多 E2 时序线索）。Pseudo-NMI 已成功初始化只说明相关参数已打上，**不构成自然故障中断投递与 panic 执行的证据**。没有真实内核调用栈之前，捕获内核即使设计正确，也可能在自然故障中根本不被调用。
5. 因此本阶段最高目标仍然是：先在**不启动 Zygote 的稳定环境**用受控 panic 证明捕获内核接管、读到原内核记录并安全回退；之后才能进入自然故障实验。离线不得宣称 E4/E5。

## 3. 与现有 4.19 → 6.18 普通 Kexec 架构的关系

项目既有架构（E3，冻结知识库 `ACK-KNOWLEDGE.md` §2；以及 `docs/PORTING/18-2026-11-26-KEXEC-RAM-AND-ENTRY.md` 等交接文档）是：

1. **阶段一（普通 kexec 的源内核）**：OEM `recovery_a`，Android 4.19 内核 `4.19.325-perf+-recovery-kexec`。主机发送 `TB371FC-LINUX618` 触发后，用户态 `kexec` 装载并跳转到 ACK 6.18。
2. **阶段二（普通 kexec 的目标内核，也是本方案中的“被观测内核”）**：`6.18.65-tb371fc-android16-firststage` 及其 initramfs，随后可进入 Android。控制台主路径为 `console=ttyGS0`（USB CDC）。

路线一建议叠加的是**第三阶段，且只在 6.18 panic 路径上触发**：

```text
[4.19 recovery]  --普通 kexec (kexec_image / kexec -e)-->  [ACK 6.18.65 被观测内核]
                                                              |
                                                              | 启动后：解析 crashkernel= 完成预留
                                                              | 用户态：kexec -p 装载最小捕获内核
                                                              |          到 kexec_crash_image
                                                              |
                                                              v  仅当 6.18 执行到 panic()/crash_kexec()
                                                       [最小捕获内核]  读 vmcore-dmesg / CPU notes
                                                              |
                                                              v  有界完成后
                                                       Fastboot / 阶段一回退（硬件 WDT 兜底）
```

这不替换 4.19→6.18 交接，也不把 ramoops 当作唯一取证通道。ramoops 仍可作为并行保险，但本方案主路径是 crash kexec。

## 4. 必须核对的文件是否存在

| 要求路径 | 本树结论 | 说明 |
| --- | --- | --- |
| `kernel/panic.c` | **存在** | `vpanic()` / 弱符号 `crash_smp_send_stop()` / `emergency_restart()` 调用 |
| `kernel/kexec_core.c` | **存在** | 普通 `kernel_kexec()`、`kexec_image` 与 `kexec_crash_image` 分流、crash 段范围检查 |
| `arch/arm64/kernel/machine_kexec.c` | **存在** | `machine_kexec()`、`machine_crash_shutdown()` |
| `arch/arm64/kernel/crash_core.c` | **本树不存在** | 通用实现在 `kernel/crash_core.c`（693 行） |
| ARM64 crashkernel 预留 | **存在** | `arch/arm64/mm/init.c` 的 `arch_reserve_crashkernel()`；`kernel/crash_reserve.c`；`arch/arm64/include/asm/crash_reserve.h` |
| `crash_smp_send_stop` | **存在，且 ARM64 有覆盖实现** | 弱符号在 `kernel/panic.c:282`；ARM64 覆盖在 `arch/arm64/kernel/smp.c:1290` |
| `crash_kexec` / `__crash_kexec` | **存在** | `kernel/crash_core.c:120` / `:145` |
| 相关但不在原清单中、本回合实际读过 | 存在 | `kernel/Kconfig.kexec`、`arch/arm64/configs/crashdump_defconfig`、`arch/arm64/kernel/crash_dump.c`、`include/linux/crash_dump.h`、`include/linux/crash_core.h`、`fs/proc/Kconfig`（`PROC_VMCORE`）、`arch/arm64/Kconfig`、`arch/arm64/include/asm/kexec.h` |

## 5. CONFIG 实际值（必须由主执行端在上机镜像上再核对一次）

### 5.1 以本回合实际打开的 `out/.config` 为准

路径：`/var/tmp/ack-61865-build/out/.config`

| 选项 | 实际值 | 行号（out/.config） |
| --- | --- | --- |
| `CONFIG_KEXEC` | `y` | 296 |
| `CONFIG_KEXEC_FILE` | `y` | 297 |
| `CONFIG_KEXEC_CORE` | `y` | 295 |
| `CONFIG_CRASH_DUMP` | `y` | 300 |
| `CONFIG_CRASH_RESERVE` | `y` | 293 |
| `CONFIG_VMCORE_INFO` | `y` | 294 |
| `CONFIG_PROC_VMCORE` | `y` | 10753 |
| `CONFIG_PROC_VMCORE_DEVICE_DUMP` | is not set | 10754 |
| `CONFIG_RELOCATABLE` | `y` | 584 |
| `CONFIG_ARCH_SUPPORTS_KEXEC` | `y` | 489 |
| `CONFIG_ARCH_SUPPORTS_KEXEC_FILE` | `y` | 490 |
| `CONFIG_ARCH_SELECTS_KEXEC_FILE` | `y` | 491 |
| `CONFIG_ARCH_SUPPORTS_CRASH_DUMP` | `y` | 496 |
| `CONFIG_KEXEC_SIG` | is not set | 298 |
| `CONFIG_KEXEC_HANDOVER` | is not set | 299 |
| `CONFIG_CRASH_HOTPLUG` | **本文件未见该键** | 未见证据；本树 `arch/arm64/Kconfig` 片段（约 1702–1732 行）也未声明 `ARCH_SUPPORTS_CRASH_HOTPLUG` |
| `CONFIG_MAGIC_SYSRQ` | `y`（`DEFAULT_ENABLE=0x1`） | 11532–11533 |
| `CONFIG_QCOM_WDT` | `y` | 5028 |
| `CONFIG_USB_CONFIGFS_ACM` | `y` | 7760 |
| `CONFIG_BOOTPARAM_HARDLOCKUP_PANIC` | is not set | 11619（因此必须靠命令行/sysctl 打开 `hardlockup_panic`，不能假设默认 panic） |
| `CONFIG_HARDLOCKUP_DETECTOR` | `y`（`PERF`） | 11613–11615 |
| `CONFIG_PSTORE` / `CONFIG_PSTORE_RAM` / `CONFIG_PSTORE_CONSOLE` | `y` | 10819 / 10824 / 10822（并行保险，不是本方案主路径） |

`fs/proc/Kconfig:41-45`：`PROC_VMCORE` 依赖于 `PROC_FS && CRASH_DUMP`，默认 y。因此主内核与捕获内核只要打开 `CONFIG_CRASH_DUMP` 且保留 procfs，就会带 `/proc/vmcore`。该接口的**消费者是捕获内核**；被观测内核还需要 `CRASH_RESERVE` + 运行时预留 + 已装载的 crash 镜像，才会在 panic 时跳转。

### 5.2 源码 defconfig / 片段（对照，不是设备运行配置）

- `arch/arm64/configs/defconfig`：`CONFIG_KEXEC=y`、`CONFIG_KEXEC_FILE=y`、`CONFIG_CRASH_DUMP=y`（约第 33–35 行）。
- `arch/arm64/configs/gki_defconfig`：本回合按 `kexec|crash|vmcore` 检索，**无命中**（E2）。设备构建显然在 GKI 基础上另行打开了上述选项；上机前不要拿 gki_defconfig 当现行值。
- `arch/arm64/configs/crashdump_defconfig`：这是上游面向 virtio / 8250 的**通用捕获内核样例**，其中 `CONFIG_KEXEC=y`，但明确 `# CONFIG_USB_SUPPORT is not set`，也没有 Qualcomm 时钟/USB/WDT。**不能原样用于 TB371FC。**
- 冻结仓库 `configs/tb371fc-linux618-kexec-early.config`：只含早期 VA/串口/简单 FB，**不含** `CONFIG_KEXEC` / `CRASH_DUMP`（E2）。
- 冻结仓库 `configs/tb371fc-linux618-diagnostic.config`：USB CDC / configfs ACM、关闭 DRM 与模块、打开 pstore，是最小捕获内核的**较好起点**，但该片段本身同样**没有**写明 `CONFIG_CRASH_DUMP` / `PROC_VMCORE`。
- 冻结仓库存在 `configs/tb371fc-ack61865-test121b.config`（约 319578 字节）。本回合通过 GitHub 工具未能完整取回全文，**不能对其中 KEXEC 各项作逐行断言**。主执行端上机前必须对该文件以及**实际刷入镜像内嵌配置**再 grep 一次，确认与 `out/.config` 一致。

### 5.3 运行时必须再读的 proc/sys 值（方案门槛，本回合日志未提供这些节点）

被观测的 6.18 启动后、装载捕获内核前后，主执行端应记录：

- `/proc/cmdline` 是否含 `crashkernel=`
- `dmesg` 是否出现 `crashkernel reserved: ...`（见 `reserve_crashkernel_generic()` 的 `pr_info`）
- `/proc/iomem` 中的 `Crash kernel` 区间
- `/sys/kernel/kexec_crash_size`、`/sys/kernel/kexec_crash_loaded`
- `/proc/sys/kernel/panic`、`hardlockup_panic`、`sysrq`
- watchdog 节点（test-132 曾见到 `watchdog0=active/30/?`，具体超时以上机当时值为准）

## 6. 关键调用链（路径 + 函数 + 行号）

### 6.1 两条绝不能混用的路径

**普通 kexec（运行中切换，即现有 4.19→6.18，以及 6.18 上再 `kexec -e`）：**

```text
用户态 kexec -l / -e
  → sys_kexec_load 将镜像放到 kexec_image   (kernel/kexec_core.c:1048)
  → kernel_kexec()                          (kernel/kexec_core.c:1153)
       要求 kexec_image 非空，否则 -EINVAL   (1159-1162)
       kernel_restart_prepare("kexec reboot")
       machine_shutdown()
       kmsg_dump(KMSG_DUMP_SHUTDOWN)
       machine_kexec(kexec_image)           (1217 行)
  → arch/arm64/kernel/machine_kexec.c:163 machine_kexec()
       in_kexec_crash = (kimage == kexec_crash_image)  → 此时为假
       若还有 stuck CPU 或多核在线：BUG_ON   (171 行)
```

**crash kexec（panic/crash 路径，本方案要打通的路径）：**

```text
panic()/vpanic()                            (kernel/panic.c:629 panic(); 436 vpanic())
  打印 "Kernel panic - not syncing: ..."    (487 行)
  默认 crash_kexec_post_notifiers == false
  → __crash_kexec(NULL)                     (kernel/panic.c:516-517)
       （若命令行打开 crash_kexec_post_notifiers，则改到 notifier/kmsg_dump 之后，542-543 行）
  → kernel/crash_core.c:120 __crash_kexec()
       仅当 kexec_trylock() 成功且 kexec_crash_image 非空：
         crash_setup_regs()
         crash_save_vmcoreinfo()
         machine_crash_shutdown(&fixed_regs)  (136 行)
         crash_cma_clear_pending_dma()
         machine_kexec(kexec_crash_image)     (138 行)
  → arch/arm64/kernel/machine_kexec.c:211 machine_crash_shutdown()
         local_irq_disable()
         crash_smp_send_stop()                (216 行)  → ARM64 覆盖：smp.c:1290
         crash_save_cpu(regs, smp_processor_id())
         machine_kexec_mask_interrupts()
         pr_info("Starting crashdump kernel...")
  → machine_kexec(kexec_crash_image)        (machine_kexec.c:163)
         in_kexec_crash == true
         不因 stuck CPU 直接 BUG，只 WARN
           "Some CPUs may be stale, kdump will be unreliable."  (171-173 行)
         关 DAIF，按 kimage 做 soft restart / reloc
  若 __crash_kexec() 因无镜像而返回：
  → panic_timeout 倒计时（会 touch_nmi_watchdog）  (panic.c:565-580)
  → panic_timeout != 0 则 emergency_restart()      (581-590 行)
```

补充：`crash_kexec()`（`crash_core.c:145`）会先 `panic_try_start()`，供 oops/die 等路径直接进入；`kexec_should_crash()`（86-99 行）在 `crash_kexec_post_notifiers` 开启时返回 0，把实际跳转推迟到 `vpanic()`。

### 6.2 crashkernel 预留链

```text
arch_mm 初始化末期
  → arch_reserve_crashkernel()              (arch/arm64/mm/init.c:103，调用点 :353)
       若 !IS_ENABLED(CONFIG_CRASH_RESERVE) 则返回   (110-111)
       parse_crashkernel(boot_command_line, ...)     (113-115)
         get_last_crashkernel() 找不到 "crashkernel="
           → __parse_crashkernel() 返回 -ENOENT      (kernel/crash_reserve.c:270-273)
         于是 arch_reserve_crashkernel() 若 ret != 0 直接 return (117-118)
       仅解析成功才：
         reserve_crashkernel_generic(...)            (init.c:119; crash_reserve.c:392)
           按 CRASH_ALIGN=2MiB 在
             CRASH_ADDR_LOW_MAX=arm64_dma_phys_limit
             CRASH_ADDR_HIGH_MAX=(PHYS_MASK+1)
           范围内 memblock 分配
           成功则 pr_info("crashkernel reserved: ...")  (crash_reserve.c:456)
           写入 crashk_res
```

`arch/arm64/include/asm/crash_reserve.h:6-9` 规定 2MiB 对齐，且优先落在 DMA 物理上限以下。捕获内核若要可靠初始化 USB，**应优先把预留区放在 DMA 可达的 low 区**；具体基址必须按真机 `/proc/iomem` 与运行时 memblock 选择，离线不能指定一个未验证的绝对地址。

装载阶段：`kernel/kexec_core.c:207-218`（`CONFIG_CRASH_DUMP` 下）要求 `KEXEC_TYPE_CRASH` 的每个段都落在 `crashk_res` 内，否则 `-EADDRNOTAVAIL`。没有预留就不可能合法装载捕获内核。

### 6.3 捕获内核如何识别自己并读出旧内核记录

`include/linux/crash_dump.h:69-72`：`is_kdump_kernel()` 当且仅当 `elfcorehdr_addr != ELFCORE_ADDR_MAX`。这不是“编了 `CONFIG_CRASH_DUMP` 就为真”，而是**上一个内核经 crash kexec 传入了 elfcorehdr**。捕获内核通过 `fs/proc/vmcore.c` 导出 ELF vmcore；优先从中提取：

- `vmcore-dmesg`（原内核日志，含 panic 字符串）
- CPU notes（`crash_save_cpu()` 写入的 per-CPU 寄存器）
- panic 原因与调用栈（通常已在 dmesg / notes 中）

完整 RAM 镜像可以后置，不作为第一轮成功标准。

## 7. 与 test-132 / 现行命令行的对照（运行时缺口）

冻结仓库 `configs/tb371fc-ack61865-test123-cmdline.txt` 与 test-132 `pre185-verify.txt` 的命令行均**不含** `crashkernel=`。test-132 相对 test-123 的已知改动（`excerpts/pack_132_clean_cmdline.sh`）只把 `panic=10` 改为 `panic=1`，并增加 `audit=0`、`sysctl.kernel.hardlockup_panic=1`、`sysctl.kernel.softlockup_panic=1`，**未加入 crash 预留或 crash 装载**。

test-132 日志要点（时间已换算为 Asia/Shanghai UTC+8）：

- 命令行确认（`pre185-verify.txt`）：`panic=1`，`irqchip.gicv3_pseudo_nmi=1`，`nmi_watchdog=1`，`/proc/sys/kernel/hardlockup_panic=1`。
- `kernel-kmsg.txt` 从约内核 97s 的 apex 挂载开始，不是完整早期 dmesg；对 `Kernel panic`、`crashkernel`、`Starting crashdump` 的检索命中为 **0**。文件末行仍是 Android init（约 199.9s），没有 panic 文本。
- `events.jsonl`：6.18 接口 `usb_absent` 于 **2026-12-02 02:45:44.538 CST**；Stage-1 `TB371FC-R108-STAGE1` `usb_reappeared` 于 **2026-12-02 02:45:54.647 CST**。本回合按这两个事件计算间隔为 **10.109 秒**。任务已知线索为 9.77 秒，差异可能来自“最后一字节 CDC / 精确 usb 采样点”不同，二者同属约 10 秒量级的重启时序，**都不是 panic 调用栈**。
- 其后 Stage-1 再次于 **02:47:08.944 CST** 断开，**02:47:12.882 CST** 枚举为 Fastboot。这是后一次回退，不要与上述冻结间隔混为一次事件。
- `console-cdc.txt` 末尾可见 `TB371FC-R108-STAGE1 END`，属于阶段一重新出现后的日志，不是 6.18 panic 输出。

先前 `panic=10` 时 USB 断开到 Stage-1 约 16.9–17.3 秒、改为 `panic=1` 后缩短到约 9.8–10.1 秒，与 `vpanic()` 在 `__crash_kexec()` 返回后执行 `panic_timeout` 再 `emergency_restart()` 的结构**方向一致**（E2），但：

- 间隔缩短量并非精确的 9 秒；
- 日志中没有 `"Kernel panic - not syncing:"` 或 `"Rebooting in %d seconds.."`；
- 同时改了 hardlockup/softlockup panic，不是单变量。

因此这只能作为“6.18 可能执行到了 `panic()` 计时回退”的较强时序线索，**不得写成已证实的 panic 路径，更不得写成 crash kexec 已发生。**

Pseudo-NMI（`irqchip.gicv3_pseudo_nmi=1`）在本阶段保持为**待验证线索**：它可能改善 `smp_send_stop()` 在 ARM64 上对停核 IPI 的投递（`smp.c` 中存在 `IPI_CPU_STOP_NMI` 重试），但自然故障时的实际投递、hardlockup 探测器是否进入 `panic()`、以及 `__crash_kexec()` 是否被调用，本回合均无日志证明。

## 8. 最小捕获内核设计要点

约束全部视为硬条件。设计对象是 **6.18 的 crash 载荷**，不是再做一次 4.19→完整 Android 的普通 kexec。

### 8.1 保留与明确砍掉的功能

必须保留：

- CPU / 中断 / 内存管理（足以跑到用户态 init）
- Qualcomm 上 USB 设备控制器所需的最小时钟、互联、PHY、PDC/SMMU 依赖（参考冻结 `configs/tb371fc-linux618-diagnostic.config` 的 USB 闭集：`QCOM_COMMAND_DB`、`RPMH`、`SM_GCC_8250`、`INTERCONNECT_QCOM_SM8250`、`QCOM_PDC`、`ARM_SMMU`、`PINCTRL_SM8250`、`PHY_QCOM_USB_SNPS_FEMTO_V2`、`USB_DWC3` / `USB_DWC3_QCOM`、`USB_GADGET`、`USB_CONFIGFS_ACM`）
- `CONFIG_CRASH_DUMP=y`、`CONFIG_PROC_VMCORE=y`、`CONFIG_RELOCATABLE=y`、`CONFIG_KALLSYMS=y`
- `CONFIG_QCOM_WDT=y` 以及用户态在 init 最早阶段 pet watchdog
- 有界 Fastboot / 阶段一回退（可继续使用已有 `tb371fc.pon-bootloader` 一类机制，具体命令由主执行端按现行回收流程执行）

必须去掉或保持关闭：

- 不启动 Android、Zygote、SurfaceFlinger、厂商 HAL
- 不初始化非必要 GPU / 显示 / 音频 / WLAN / 相机 / VIDEO_CC 等外设（捕获内核 DTB 应对这些节点 `disabled`）
- **不写实体 UFS**（捕获内核不要启用可写 UFS 挂载；不要把 vmcore 落到板载 UFS。UFS 驱动能禁则禁；若必须探测，也只读且默认不挂载）
- 不要套用上游 `crashdump_defconfig` 的 `# CONFIG_USB_SUPPORT is not set` 与 virtio 控制台

### 8.2 镜像、预留与装载

- 捕获内核与被观测内核同为 ACK 6.18.65 树、同一工具链，避免 ABI/页表假设漂移；配置与 DTB 另行裁剪。
- 预留大小离线只能给**待上机实测的起点**，不能当成已验证值。被观测内核 Image 曾按约数十 MiB 计，再加上 initramfs、elfcorehdr、对齐，第一轮建议从 `crashkernel=256M`（2MiB 对齐、优先 DMA low 区）起步，在无 Zygote 稳定启动后看 `crashkernel reserved` 与 `/proc/iomem` 再收敛。切勿与当年普通 kexec 的装载窗口 `[0xa4000000,0xae200000)` 混为一谈：那是 4.19 装 6.18 的窗口，不是 6.18 给捕获内核的预留。
- `crashkernel=` 必须写进 **6.18 的 bootargs**（即 4.19 侧 kexec 传给阶段二的命令行），否则 6.18 启动时不会预留。
- 捕获内核 Image + 最小 initramfs + 专用 DTB 应放在 **6.18 自己的 initramfs（内存）** 中，由 6.18 用户态在进入稳定期后执行 `kexec -p`（或 `kexec --load-panic` / `kexec_file_load` + `KEXEC_ON_CRASH`）。不要为装载去写 UFS。
- 捕获内核命令行建议只保留：`console=ttyGS0`（及必要时 `ttyMSM0`）、`rdinit=` 指向取证 init、`elfcorehdr` 由 kexec-tools 填充、`clk_ignore_unused`、短 `panic=` / 回退策略、WDT 相关参数。不要启动 Android 的 `androidboot.*` 业务路径。
- 6.18 用户态必须带可用的 `kexec` 工具。现行 Android 根文件系统是否已有该二进制，本回合**未见证据**，列为门槛。

### 8.3 取证优先级与输出通道

第一轮成功标准（按优先级）：

1. 捕获内核明确跑起来（CDC 重新枚举，打印可识别横幅，且 `is_kdump_kernel()` 为真）
2. 导出 `vmcore-dmesg`，其中含原内核 panic 字符串与调用栈
3. 导出 CPU notes（至少崩溃 CPU，最好全部成功停下来的 CPU）
4. 在有界时间内通过 USB CDC 把上述小对象传到主机
5. 主动、有界地回到 Fastboot 或阶段一；硬件 WDT 始终保持武装

完整 `/proc/vmcore` RAM 转储放到后续轮次。不要让第一轮成功取决于数 GiB 传输。

### 8.4 看门狗与 USB 风险（设计必须正视）

- panic 上下文不会走普通 `machine_shutdown()`，USB 控制器很可能处于不干净状态。捕获内核必须**完整重新初始化** DWC3 gadget，而不能假设 6.18 的 CDC 会话还在。现有普通 kexec 最终能出 6.18 CDC，只能说明硬件和驱动闭集曾经工作过，**不能**证明 crash 路径下同样成功。
- test-132 在 6.18 上见过 `watchdog0=active/30/?`（kmsg 约 100.92s）。捕获内核 init 必须立刻 pet / 重新武装，并把取证+回退限制在明显短于硬件超时的窗口内。若 crash kexec 挂死，应依赖现有硬件 WDT 回到 Fastboot，而不是关掉它。
- ARM64 `machine_kexec()` 在 crash 路径上若停核失败只 WARN。多核自然死锁时，notes 可能不完整，但只要崩溃 CPU 的栈和 dmesg 出来，第一轮仍算达成“最小路径”目标。受控验证可先在 `maxcpus=1` 下做，降低停核变量；这只是验证策略，不是对自然故障根因的断言。

## 9. 受控 panic 正向验证方案（只出方案，由主执行端上机）

全部步骤在**不启动 Zygote 的稳定 6.18 环境**进行。不要一上来就复现自然冻结。

### 9.1 准备（仍属 4.19 → 6.18 普通 kexec）

1. 保持现行 4.19 recovery 交接不变，不换内核基线。
2. 阶段二命令行在现行诊断参数基础上**只增加**经 `/proc/iomem` 评估后的 `crashkernel=`（建议起点 `256M`）。不要同时引入其它无关变量。
3. 6.18 initramfs 增加：捕获内核 Image / DTB / initramfs、`kexec` 工具、取证脚本（导出 dmesg/notes、经 CDC 发送、有界 reboot）。
4. 启动到无 Zygote 稳态（显示链路若为了稳定可继续推迟，但不要求 Android 框架）。确认 CDC 与（如需要）ADB 可用。
5. 记录 §5.3 全部节点，确认出现 `crashkernel reserved` 且 `kexec_crash_size` 非 0。

### 9.2 装载捕获内核（仍未制造故障）

1. `kexec -p` 装载捕获内核到预留区。
2. 确认 `/sys/kernel/kexec_crash_loaded` 为 `1`。失败则停止，不得进入 panic 触发。
3. 再次确认硬件 watchdog 仍在运行。

### 9.3 受控触发

在已确认 sysrq 允许 crash 的前提下（必要时显式设置 `/proc/sys/kernel/sysrq`），使用：

```text
echo c > /proc/sysrq-trigger
```

这是正向验证，不是自然故障。不要用会破坏预留区或关闭 WDT 的操作。触发前主机应已开始抓 CDC / USB 时间线。

### 9.4 成功 / 失败判定

**成功（仍只是受控路径的 E4 候选，需主执行端记录后才能升级证据等级）：**

- 主机在有界时间内看到捕获内核 CDC（新的枚举或可识别横幅）
- 收到 `vmcore-dmesg`，内含本次 sysrq/panic 消息与调用栈
- 有至少崩溃 CPU 的 notes
- 捕获内核在窗口内主动回到 Fastboot 或阶段一
- 核验 UFS 未被写入（无写挂载、无烧写分区）

**失败但有信息：**

- 仍回到 Stage-1 / Fastboot，间隔接近 `panic=` + 重启（说明可能仍走 `emergency_restart`，`kexec_crash_image` 未跳转或 `machine_kexec` 失败）
- 设备挂死直到 WDT：记录超时，检查是否停在 `__crash_kexec` / USB 重初始化
- 捕获内核起来但 `is_kdump_kernel()` 为假或 `/proc/vmcore` 不可用：elfcorehdr / 预留 / 装载问题

在受控路径**稳定复现**（建议连续多次成功，具体次数由主执行端定，但必须大于 1）之前，禁止转入自然故障实验。

### 9.5 之后才允许的自然故障实验

仅当 §9.4 成功后：

1. 保持同一套 crashkernel 预留与 `kexec -p` 装载。
2. 再引入原先会触发静默冻结的用户态（例如启动 Zygote / SystemServer）。
3. 成功标准升级为：至少一次自然故障得到**真实内核调用栈**，或可稳定复现的最小内核函数路径。
4. 若自然故障时捕获内核从未出现、只有 WDT/Fastboot，则应记为：故障可能没有进入 `panic()` / `__crash_kexec()`（与 Pseudo-NMI 实际投递是否成立直接相关），而不是捕获内核设计已被否定。那时候再评估 hardlockup/NMI 能否把故障收敛到 panic，而不是先换基线。

## 10. 主执行端上机前必须满足的门槛

1. 复核即将刷入的 Image 内嵌配置，确认 §5.1 五项核心选项（`KEXEC`、`KEXEC_FILE`、`CRASH_DUMP`、`CRASH_RESERVE`、`PROC_VMCORE`）均为 y，并与冻结 `configs/tb371fc-ack61865-test121b.config` 全文比对。
2. 阶段二命令行已加入有效 `crashkernel=`；无 Zygote 启动后能看到预留成功日志与 `/proc/iomem`。
3. 6.18 initramfs 内已有捕获内核载荷与 `kexec` 工具；`kexec -p` 后 `kexec_crash_loaded=1`。
4. 捕获内核 DTB/配置满足 §8 的裁剪：无 Android、无非必要外设初始化、不写 UFS、USB CDC 闭集完整、WDT 保留。
5. 主机采集已覆盖 CDC、USB 枚举时间线、（如可用）ADB；准备接收小对象而不是完整 RAM。
6. 硬件 watchdog 保持武装，并写明超时与回退动作；禁止为了“多等一会”而关掉 WDT。
7. 第一轮只做受控 sysrq panic，不启动 Zygote；未达成 §9.4 不得做自然故障。
8. 不把普通 kexec 回归测试当成 crash kexec 验收。
9. 本方案由主执行端上机；离线研究侧不操作真机、不争抢执行端。

## 11. 明确的未见证据 / 开放问题

- 未见 6.18 在本设备上成功执行 `machine_kexec(kexec_crash_image)` 的日志或画面证据。
- 未见现行打包脚本把 `crashkernel=` 或 `kexec -p` 纳入阶段二（本回合检索冻结 `scripts/*kexec*` 均为 4.19→6.18 普通交接工具，如 `repack-tb371fc-kexec-ram.py`、`tb371fc-r108-kexec-load-check.sh`）。
- 未见 6.18 用户态已包含 `kexec` 二进制的直接证据。
- 未见自然故障的真实 panic 文本或调用栈（test-132 亦无）。
- 未见 Pseudo-NMI 在自然故障中实际打断死核并进入 `panic()` 的证据。
- 捕获内核 USB 在“未干净关机”后能否枚举，离线无法证明。
- `configs/tb371fc-ack61865-test121b.config` 全文未在本回合完整打开，其中 CONFIG 不得当作已核对。

## 12. 本回合实际读过的材料

### 12.1 内核源码（WSL 源码树，只读）

- `kernel/panic.c`（含 `crash_smp_send_stop` 弱符号、`vpanic`、`__crash_kexec` 调用点、`emergency_restart`）
- `kernel/kexec_core.c`（`kexec_image` / `kexec_crash_image`、`KEXEC_TYPE_CRASH` 段检查、`kernel_kexec`）
- `kernel/crash_core.c`（`__crash_kexec`、`crash_kexec`、`kexec_crash_loaded`、`kexec_should_crash`）
- `kernel/crash_reserve.c`（`parse_crashkernel`、`reserve_crashkernel_generic`）
- `kernel/Kconfig.kexec`
- `arch/arm64/kernel/machine_kexec.c`
- `arch/arm64/kernel/smp.c`（`crash_smp_send_stop`、`smp_crash_stop_failed`）
- `arch/arm64/kernel/crash_dump.c`（确认存在，49 行；本树无 `arch/arm64/kernel/crash_core.c`）
- `arch/arm64/mm/init.c`（`arch_reserve_crashkernel` 及其调用点）
- `arch/arm64/include/asm/crash_reserve.h`
- `arch/arm64/include/asm/kexec.h`（`crash_setup_regs`）
- `arch/arm64/Kconfig`（Kexec/crash dump 支持符号，约 1702–1732 行）
- `arch/arm64/configs/defconfig`、`gki_defconfig`、`crashdump_defconfig`
- `include/linux/crash_dump.h`、`include/linux/crash_core.h`、`include/linux/kexec.h`（声明与空实现桩）
- `fs/proc/Kconfig`（`PROC_VMCORE`）
- `fs/proc/vmcore.c`（检索 `elfcorehdr` 使用点）
- `/var/tmp/ack-61865-build/out/.config`

### 12.2 冻结仓库（GitHub，`4cd07760643fa2b2f81080e48fafc86558267db7`）

- `ACK-KNOWLEDGE.md`（启动架构：4.19 recovery kexec → 6.18）
- `docs/PORTING/18-2026-11-26-KEXEC-RAM-AND-ENTRY.md`
- `docs/PORTING/19-2026-11-27-UPSTREAM-KEXEC-REFERENCES.md`
- `docs/PORTING/20-2026-11-27-KEXEC-FRAMEBUFFER-CHECKPOINTS.md`（普通 kexec 入口史；不用作 crash kexec 已成功的证据）
- `docs/PORTING/` 目录清单（确认还有 USB 交接等文档；本回合未把其它 Agent 的离线评审交付当作依据）
- `configs/tb371fc-linux618-kexec-early.config`
- `configs/tb371fc-linux618-diagnostic.config`
- `configs/tb371fc-ack61865-test123-cmdline.txt`
- `configs/` 目录清单（含 `tb371fc-ack61865-test121b.config`，全文未完整读取）
- `scripts/` 目录清单中与 kexec 相关的文件名

### 12.3 日志与脚本（只读检索 / 摘录，未整包拷贝巨型日志）

- `D:\capture\test-132-clean-cmdline-panic\pre185-verify.txt`
- `D:\capture\test-132-clean-cmdline-panic\events.jsonl`
- `D:\capture\test-132-clean-cmdline-panic\timebase.json`（摘要）
- `D:\capture\test-132-clean-cmdline-panic\kernel-kmsg.txt`（模式检索与首尾）
- `D:\capture\test-132-clean-cmdline-panic\console-cdc.txt`（尾部）
- `/workspace/research/freeze-20261202/agent-c/excerpts/pack_132_clean_cmdline.sh`

---

**一句话给主执行端：** 源码和现行 6.18.65 构建已经具备 crash kexec 能力，路线一值得做；但要先把 `crashkernel=` 预留、`kexec -p` 装载和“无 Zygote 受控 panic”打通，才能谈自然故障的真实调用栈。普通 kexec 已经能把 6.18 跑起来，这件事本身不能当作捕获内核已经可用。
