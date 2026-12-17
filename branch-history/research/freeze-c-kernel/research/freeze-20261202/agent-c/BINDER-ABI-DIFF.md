# BINDER-ABI-DIFF.md

- **任务**：TB371FC ACK Linux 6.18.65 离线对照（Binder 驱动/UAPI、调度、遗留 cmdline）
- **作者角色**：离线研究执行者（Agent C），第一轮独立对照；不读取同事 Agent 交付、不提交 Git
- **日期**：2026-12-02（Asia/Shanghai，UTC+8）
- **冻结仓库**：`Qinyibo/TB371FC-Kernel-Evolution` 分支 `review/offline-round1` @ `4cd07760643fa2b2f81080e48fafc86558267db7`
- **内核源码（只读）**：WSL `Ubuntu-24.04` `/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a`
- **构建配置**：`/var/tmp/ack-61865-build/out/.config`（mtime 2026-12-01 19:39 CST，319578 字节，与仓库 `configs/tb371fc-ack61865-test121b.config` 同尺寸）
- **uname 串（日志）**：`6.18.65-tb371fc-android16-firststage #22 PREEMPT`
- **本文件性质**：离线源码 + 既有抓包对照。禁止宣布 E4/E5。不把 Binder 差异说成硬锁死根因。

---

## 0. 证据等级（本轮口径）

| 等级 | 含义 | 本轮是否允许 |
|---|---|---|
| E0 | 推测/机制猜想，无直接出处 | 允许，必须标明 |
| E1 | 单点弱证据，或路径未闭合 | 允许 |
| E2 | 单一可靠来源（一处源码、一份日志或一份打包脚本） | 允许 |
| E3 | 两处及以上独立来源交叉（源码 + 日志 + 打包脚本/冻结基线） | 允许，本轮上限 |
| E4 | 真机受控实验确认 | **离线禁止宣称** |
| E5 | 根因闭合 | **离线禁止宣称** |

未读到的一律写「未见证据」，不补写未核实的根因。

---

## 1. 结论先行

1. **Binder ABI（驱动侧已核到行号）**：本构建启用的是 **C 实现** `CONFIG_ANDROID_BINDER_IPC=y` + `CONFIG_ANDROID_BINDERFS=y`，设备节点默认 `binder,hwbinder,vndbinder`。协议版本在非 `BINDER_IPC_32BIT` 下为 **8**（64-bit UAPI）。ioctl 集合覆盖到 `BINDER_GET_EXTENDED_ERROR`（含 freeze / oneway-spam / context-mgr-ext）。mmap 缓冲区上限 **4 MiB**。优先级路径支持 CFS/BATCH 与 FIFO/RR，以及 `FLAT_BINDER_FLAG_INHERIT_RT`。本树 **未见** `BINDER_FEATURE_*` UAPI/ioctl；`CONFIG_ANDROID_BINDER_IPC_RUST` 与 `CONFIG_RUST` 未出现在已启用配置中。上述为驱动/UAPI 事实（E3），**不能外推为本次硬锁死根因**。
2. **与用户态可能的偏离（仅列差异，不定根因）**：日志里反复出现「Thread Pool max thread count is 0」以及 `ServiceManagerCppClient` 等待 `activity`（线程池已有 16 个线程）的告警；test-129 在锁死前约 25 秒有 `feature_enabler` 的 Binder 线程 SIGSEGV。这些是用户态行为观察（E2/E3），**未见** 内核 `binder_ioctl` 返回错误行，也未见协议版本协商失败。本轮未读到一份与本内核头文件逐字段对齐的 AOSP 16 `libbinder` 源码树，故「框架侧必现 ABI 破裂」**未见证据**。
3. **调度交叉点**：`.config` 为 `CGROUP_SCHED=y`、`FAIR_GROUP_SCHED=y`、**`# CONFIG_RT_GROUP_SCHED is not set`**、**`# CONFIG_UCLAMP_TASK is not set`**、`CPUSETS_V1=y`。用户态 `libprocessgroup` 在 cgroup v2 下忽略 `SystemMemoryProcess` 的 memory JoinCgroup（E2）。test-123 至 test-132 均保留 `cpuidle.off=1 cpufreq.off=1`（test-132 打包脚本还 **assert 必须保留**）。这些构成锁死发生时的调度环境，但 **不足以单独证明因果关系**（E1）。
4. **遗留 cmdline**：以冻结基线 `configs/tb371fc-ack61865-test123-cmdline.txt` 为预期母本。test-129 实测 = 该母本 **仅追加 `maxcpus=1`**，与 `pack_129_maxcpus1.sh` 一致（E3）。test-132 按 `pack_132_clean_cmdline.sh` 去掉 `nohz=off`、`csdlock_debug=1`、`trace_event=...`、`trace_buf_size=32K`，把 `panic=10` 改为 `panic=1`，并追加 `audit=0`、`sysctl.kernel.hardlockup_panic=1`、`sysctl.kernel.softlockup_panic=1`；**故意保留** `cpuidle.off=1 cpufreq.off=1`。相对冻结文档 Control H2「去掉 cpuidle/cpufreq」的建议，这两项仍在（设计选择，不是打包失误）。`audit=0` 写入后，119 s 仍见 `type=1400 audit` AVC（E3），未达到「关掉审计风暴」的效果。内核 `init/`/`kernel/`/`lib/` 中 **未见** `sysctl.kernel.*` cmdline 解析器；但 test-132 `pre185` 在 115.39 s 已读到对应 `/proc/sys/kernel/*_panic=1`。解析路径未闭合（E1），不能写成「内核已解析这些 sysctl 前缀参数」。
5. **test-129 单核仍锁死（已用日志复核）**：Stage-2 cmdline 确有 `maxcpus=1`；15 条 `TB371FC_HB` **全部 `cpu=0`**；`system_server` pid 4057 只跑到 nativeloader（logcat 末条相关 00:04:04.865），**未见** `SystemServerTiming` / `StartPowerManager`；CDC 最后一条 6.18 输出在 **256.636592 s**，kmsg 末行 **253.339138 s**，全程 **零 `enc33` / `TB371FC_FDT` / `TB371FC_SNAP` / Kernel panic / hardlockup 报告**。这把「纯跨核 SMP/IPI/CSD 死锁」降到低优先级：单核已足够复现同类静默硬锁死，跨核不是必要条件。仍可能存在 CPU0 上的自 IPI/关中断/总线 hang 等假说，但那已不是「多核互等」模型（E3 现象，E0 机制）。
6. **test-132 清理诊断 cmdline + 打开 panic sysctl 后仍静默锁死（八核）**：8 路 CPU 在 pre185 中断表上全部在线；`system_server` 8519 已进入 `StartPackageManagerService`（00:03:19.161）；CDC 最后一条 6.18 输出 **199.876834 s**，kmsg 末行约 **199.906 s**；仍 **零 panic / hardlockup / softlockup / RCU stall / enc33**。因此：去掉 IPI/CSD ftrace 与 `nohz=off`/`csdlock_debug=1` **既没有阻止锁死，也没有换来 panic 转储**（E3）。Binder 差异同样不能因此被抬成根因。

---

## 2. Binder 驱动 / UAPI 对照

### 2.1 构建选择（E3：`.config` + `drivers/android/Kconfig` + `Makefile`）

| 项 | 值 | 出处 |
|---|---|---|
| C Binder | `CONFIG_ANDROID_BINDER_IPC=y` | `/var/tmp/ack-61865-build/out/.config` |
| binderfs | `CONFIG_ANDROID_BINDERFS=y` | 同上；依赖 `ANDROID_BINDER_IPC`（`drivers/android/Kconfig` 约 L33–L41） |
| 默认设备 | `CONFIG_ANDROID_BINDER_DEVICES="binder,hwbinder,vndbinder"` | `.config`；Kconfig 默认值同（约 L47–L54） |
| Rust Binder | 已启用配置中 **未见** `CONFIG_ANDROID_BINDER_IPC_RUST`；`CONFIG_RUSTC_VERSION=0` | `.config` |
| Vendor hooks | `# CONFIG_ANDROID_VENDOR_HOOKS is not set` | `.config`。`binder.c:6253` 仍有 `trace_android_vh_binder_ioctl_end(...)` 调用点，在 hooks 关闭时为静态空桩（E2） |
| KABI 填充 | `CONFIG_ANDROID_KABI_RESERVE=y`、`CONFIG_ANDROID_VENDOR_OEM_DATA=y` | `.config`。`binder_work`/`binder_proc`/`binder_thread` 含 `ANDROID_OEM_DATA(1)`（`binder_internal.h` L167、L484、L553） |
| 32-bit IPC | `.config` / Kconfig / Makefile **未见** `BINDER_IPC_32BIT` | 因此走 64-bit 类型与协议 8（E3） |

`drivers/android/Makefile`：`obj-$(CONFIG_ANDROID_BINDER_IPC) += binder.o binder_alloc.o binder_netlink.o binder_pick.o`，另有 `obj-y += binder/`（Rust 子目录源码存在，但本构建未启用 Rust Binder）。本轮对照对象是 **正在使用的 C binder**。

日志印证设备节点：test-129 CDC L19802（uptime 89.019046 s）`servicemanager: Starting sm instance on /dev/binder`。未见本轮日志声称改用 `/dev/binderfs` 失败（E2，仅观察）。

### 2.2 协议版本与对象布局（E3）

源文件：`include/uapi/linux/android/binder.h`（641 行）。

- L102–L108：未定义 `BINDER_IPC_32BIT` 时，`binder_size_t` / `binder_uintptr_t` 为 `__u64`。
- L125–L137：`struct flat_binder_object`（`hdr` + `flags` + `binder/handle` 联合 + `cookie`）。
- L233–L244：`BINDER_VERSION` 使用 `struct binder_version { __s32 protocol_version; }`；`BINDER_CURRENT_PROTOCOL_VERSION` 在 64-bit 下为 **8**（32-bit 为 7）。
- `binder.c` L6106–L6114：`BINDER_VERSION` ioctl 把该宏写回用户态。

`struct binder_node` 内核布局（非 UAPI，但决定优先级/安全上下文语义）见 `drivers/android/binder_internal.h` L238–L276：

- 引用计数与 `ptr`/`cookie`
- bitfield：`sched_policy:2`、`inherit_rt:1`、`accept_fds:1`、`txn_security_ctx:1`、`min_priority`（L268–L272）
- `async_todo` 异步工作队列

与 UAPI flags 对应（`binder.h` L53–L100，`binder.c` L967 写入 `inherit_rt`）：

| UAPI 标志 | 含义 |
|---|---|
| `FLAT_BINDER_FLAG_PRIORITY_MASK` (0xff) | 节点最小优先级；CFS 为 nice [-20,19]，FIFO/RR 为 [1,99] |
| `FLAT_BINDER_FLAG_ACCEPTS_FDS` (0x100) | 是否接受 FD |
| `FLAT_BINDER_FLAG_SCHED_POLICY_MASK` | 最低调度策略：NORMAL/FIFO/RR/BATCH |
| `FLAT_BINDER_FLAG_INHERIT_RT` (0x800) | 同步事务从调用方继承 RT |
| `FLAT_BINDER_FLAG_TXN_SECURITY_CTX` (0x1000) | 要求附带 SELinux 上下文 |

`binder_priority`（`binder_internal.h` L350–L363）：`SCHED_NORMAL`/`SCHED_BATCH` 的 prio 为 [100..139]，FIFO/RR 为 [0..99]。设置路径：`binder_do_set_priority()`（`binder.c` L717 起），经 `sched_setscheduler_nocheck()`（约 L797）。

### 2.3 ioctl 集合（E3）

`binder.h` L308–L323 与 `binder.c` `binder_ioctl()` L6045–L6250 一致，已实现：

| ioctl | 编号 | 驱动处理 |
|---|---|---|
| `BINDER_WRITE_READ` | `'b',1` | L6065 |
| `BINDER_SET_MAX_THREADS` | `'b',5` | L6070–L6081，写入 `proc->max_threads` |
| `BINDER_SET_CONTEXT_MGR` | `'b',7` | L6095 |
| `BINDER_THREAD_EXIT` | `'b',8` | L6100 |
| `BINDER_VERSION` | `'b',9` | L6106 |
| `BINDER_GET_NODE_DEBUG_INFO` | `'b',11` | L6135 |
| `BINDER_GET_NODE_INFO_FOR_REF` | `'b',12` | L6116 |
| `BINDER_SET_CONTEXT_MGR_EXT` | `'b',13` | L6083 |
| `BINDER_FREEZE` | `'b',14` | L6153 |
| `BINDER_GET_FROZEN_INFO` | `'b',15` | L6213 |
| `BINDER_ENABLE_ONEWAY_SPAM_DETECTION` | `'b',16` | L6231 |
| `BINDER_GET_EXTENDED_ERROR` | `'b',17` | L6243 |
| 其他 | — | `default: ret = -EINVAL`（L6248–L6250）；失败会 `pr_info("%d:%d ioctl %x %lx returned %d\n")`（L6259） |

本轮对 test-129 / test-132 的 `kernel-kmsg.txt` 检索 **未见** 上述 ioctl 失败打印，也未见 `Kernel panic` / binder BUG。

**相对更新用户态可能的缺口（E1，未经 AOSP 16 源码逐行核对）**：本 UAPI **完全没有** `BINDER_FEATURE_*` / feature-query ioctl（对 `drivers/android` 与 `include/uapi/linux/android` 检索 `BINDER_FEATURE` 为零命中）。若某版 `libbinder` 用更高编号 ioctl 探测特性，本驱动会返回 `-EINVAL`。这只是「可能的偏离」，**本轮日志未见该 ioctl 失败行，不得写成已发生的 ABI 崩溃**。

返回/命令协议还包含较新的 `BR_FROZEN_*`、`BR_ONEWAY_SPAM_SUSPECT`、`BR_SPAWN_LOOPER`、`BC_TRANSACTION_SG`、`BC_REQUEST_FREEZE_NOTIFICATION` 等（`binder.h` L416–L638）。线程池协议完整：`BINDER_SET_MAX_THREADS` + `BR_SPAWN_LOOPER` + `BC_REGISTER_LOOPER` / `BC_ENTER_LOOPER`。`binder_proc.max_threads` 定义于 `binder_internal.h` L424、L472。

### 2.4 内存映射（E3）

`binder_mmap()`：`binder.c` L6300–L6324。拒绝非 group_leader（L6304–L6305，`-EINVAL`），拒绝 `FORBIDDEN_MMAP_FLAGS`（`-EPERM`），然后进入 `binder_alloc_mmap_handler()`。

`binder_alloc.c` L929–L930：

```c
alloc->buffer_size = min_t(unsigned long, vma->vm_end - vma->vm_start, SZ_4M);
```

即单进程 Binder 缓冲区上限 **4 MiB**。缺页处理 `binder_vm_fault()`（`binder.c` L6288–L6291）固定返回 `VM_FAULT_SIGBUS`（标准设计，不是异常）。本轮日志未见 `bad vm_flags` 或 mmap 失败打印。

### 2.5 日志中的 Binder / 线程池观察（E2/E3，不定根因）

**test-129**（`D:\capture\test-129-maxcpus1\android-logcat.txt`，41974 行）：

- L882，01-01 00:02:06.996，`mediaserver32`：`Thread Pool max thread count is 0. Cannot cache binder as linkToDeath cannot be implemented. serviceName: media.player`（同文件随后还有 `media.resource_observer`）。这是 32-bit 短生命周期/未 `startThreadPool` 的典型警告，不是协议版本错误。
- L17754，01-01 00:03:46.987，pid 3794 `feature_enabler` tid 3807 `Binder:3794_1`：`Fatal signal 11 (SIGSEGV), code 1 (SEGV_MAPERR), fault addr 0x4`。发生在 logcat 停止（00:04:12.689）前约 26 秒，**设备在此后仍继续输出**，不能当作锁死触发点（E3 观察，E0 若关联锁死）。
- L41212，01-01 00:04:12.038，pid 2721：`ServiceManagerCppClient: Waited one second for activity (is service started? Number of threads started in the threadpool: 16. Are binder threads started and available?)`。出现在日志末尾窗口，说明此时仍有用户态 Binder 等待，但 **不能区分**「对端已死 / 即将全机停摆 / 普通启动超时」（E2）。
- 多条 SELinux `tclass=binder` AVC，`permissive=1`（例如 kmsg 119.743 s `poweropt-servic` → `hwservicemanager`）。permissive 下不应因 AVC 阻断调用。

**test-132**（`android-logcat.txt` 205289+ 行；`kernel-kmsg.txt`）：

- kmsg L119（uptime 97.505160 s）：`vdc: Thread Pool max thread count is 0. ... serviceName: vold`（短命令，通常良性）。
- logcat 00:03:17.783：某 `service` 进程对 `SurfaceFlinger` 报同样的 max thread count 0。
- logcat 00:03:19.762：再次出现 `Waited one second for activity`（线程池 16）。锁死窗口内 **Binder 用户态仍在活动**，但没有驱动报错。

冻结仓库 `evidence/los23/test-079-forensics/78-libbinder-deps.txt` 是更早的 libbinder NEEDED / `thread_store_get` 取证，与本次 6.18.65 协议对照无直接增量，不引用为当前结论。

**结论（本节）**：驱动 UAPI 与当代 Android Binder（协议 8、binderfs、freeze/oneway-spam/extended-error、4 MiB mmap、优先级继承）总体对齐；可能的缺口是缺失 `BINDER_FEATURE_*` 以及用户态线程池使用方式。**没有证据表明这些差异是 test-129/132 静默硬锁死的根因。**

---

## 3. 调度相关：cgroup / 优先级 / RT-CFS / 与锁死的交叉

### 3.1 内核配置（E3，`.config`）

| 项 | 值 | 对 Android 的含义（机制说明，非根因） |
|---|---|---|
| `CONFIG_CGROUPS=y` / `CONFIG_CGROUP_SCHED=y` / `CONFIG_FAIR_GROUP_SCHED=y` | 开 | 支持 cpu 控制器公平组 |
| `CONFIG_RT_GROUP_SCHED` | **未开** | 通常有利于 RT Binder 继承，避免 RT 组配额把 FIFO 线程卡住（E0 机制） |
| `CONFIG_UCLAMP_TASK` | **未开** | Android 16 `libprocessgroup` 常用 `cpu.uclamp.min/max`；无此选项时 uclamp 接口不存在（本轮 logcat **未见** 明确 uclamp 报错字符串，E1） |
| `CONFIG_CPUSETS=y`、`CONFIG_CPUSETS_V1=y` | 开 | 仍提供 v1 cpuset |
| `CONFIG_MEMCG=y`，`# CONFIG_MEMCG_V1 is not set` | 默认 v2 memory | 与下面 JoinCgroup 警告一致 |
| `CONFIG_SCHED_AUTOGROUP=y` | 开 | 桌面/会话自动分组，对 system_server 影响未见实测 |
| `CONFIG_PSI=y` | 开 | Stage-1 4.19 cmdline 含 `cgroup_disable=pressure`，那是 recovery 内核，不是 6.18 Stage-2 |

### 3.2 Binder 线程优先级（E3，源码）

见 §2.2。同步事务可按节点 `min_priority`/`sched_policy` 提升被调线程，`inherit_rt` 为真时可把调用方 FIFO/RR 继承到被调方（`binder.c` L838–L850 附近有「非 inherit_rt 则不把目标提成 RT」以及 FIFO 优先于 RR 的逻辑）。这与「全核同时停摆且 NMI/心跳也消失」没有直接对应关系：**优先级继承本身不会关掉所有 CPU 的中断**（E0）。

### 3.3 用户态 cgroup 观察（E2）

- test-129 logcat L7461，00:02:37.327：`libprocessgroup: A JoinCgroup action in the SystemMemoryProcess profile is used for controller memory in the cgroup v2 hierarchy and will be ignored`
- test-132 logcat 00:03:14.839：同类警告。
- test-129 kmsg 末行之前：`libprocessgroup: Removed cgroup /sys/fs/cgroup/system/uid_1000/pid_4325`（253.338516 s），只是 init 回收 `flags_health_check` 的 cgroup，不是锁死前兆的充分条件。

### 3.4 与锁死/「咖啡」（静默冻机）的交叉点（分级）

| 观察 | 等级 | 说明 |
|---|---|---|
| 129/132 均保留 `cpuidle.off=1 cpufreq.off=1` | E3 | 关闭 CPU idle 与 cpufreq 动态调频；可能改变锁死检测（perf hardlockup / 空闲进入）与功耗热路径，但是否触发锁死 **未证实** |
| test-132 去掉 `nohz=off` 与 IPI/CSD ftrace 后仍锁死 | E3 | 这组高侵入诊断参数 **不是** 锁死的充分条件 |
| 单核（129）与八核（132）均锁死 | E3 | 降低纯跨核 IPI 死锁优先级，见 §5 |
| 无 UCLAMP / JoinCgroup 被忽略 | E2 配置 + E2 日志 | 调度控制可能与 AOSP 预期不完全一致；**未见** 因此导致全机停摆的证据 |
| Binder RT 继承 + 单核 | E0 | 理论上单核上 RT 忙循环可饿死 CFS，但硬锁死同时让 `TB371FC_HB`（2 s）和 CDC 停掉，更像关中断/总线 hang，而不是单纯 CFS 饥饿（饥饿通常仍能跑硬中断/心跳）。**未见** RT 线程占用 CPU0 的栈 |

不要把调度配置偏差写成根因。

---

## 4. 遗留 cmdline 对照

### 4.1 预期母本（冻结仓库）

`configs/tb371fc-ack61865-test123-cmdline.txt`（test-123 实测 `D:\capture\test-123-60hz\pre185-verify.txt` L3 与之一致，E3）：

```text
console=ttyMSM0,115200n8 rdinit=/init loglevel=7 raid=noautodetect clk_ignore_unused panic=10 console=ttyGS0 androidboot.verifiedbootstate=orange lsm=landlock,lockdown,yama,loadpin,safesetid,selinux,ipe,bpf tb371fc.pon-bootloader=1 androidboot.hardware=tb371fc androidboot.fstab_suffix=tb371fc androidboot.slot_suffix=_a qcom_wdt.arm_at_probe=1 watchdog.open_timeout=1120 androidboot.selinux=permissive androidboot.tb371fc_usb_adb=1 printk.devkmsg=on loglevel=8 cpuidle.off=1 cpufreq.off=1 nohz=off csdlock_debug=1 trace_event=ipi:ipi_raise,ipi:ipi_entry,csd:csd_queue_cpu,csd:csd_function_entry,csd:csd_function_exit trace_buf_size=32K sysctl.kernel.panic_on_rcu_stall=1 tb371fc_dsi_delay_ms=180000 irqchip.gicv3_pseudo_nmi=1 nmi_watchdog=1
```

`configs/tb371fc-ack61865-test128-cmdline.txt` / test-128 `pre185-verify.txt`：上述母本 **仅尾部追加 `maxcpus=4`**。

冻结文档 `docs/PORTING/44-2026-12-01-TEST-119-TO-128-FREEZE-ISOLATION.md` §5 将「去掉 `cpuidle.off=1 cpufreq.off=1 nohz=off csdlock_debug=1 trace_event=...` 并测试 `audit=0`」列为 Control H2 建议。这是建议，不是 test-132 最终打包定义。

### 4.2 test-129 实测 Stage-2 cmdline（E3）

来源（勿与 Stage-1 4.19 混淆）：

- CDC L18757 / L18763（uptime 3.542130 s，`TB371FC_NATIVE_CPUFREQ before-transfer` 回放的 6.18 早期 dmesg）
- CDC L20779（100.304707 s，`TB371FC_AUTOCONFIG: START mode=apply`）
- CDC L21164（111.625312 s，`mode=verify`）
- 打包脚本 `pack_129_maxcpus1.sh`：把 test-123 cmdline 原文追加 ` maxcpus=1`，Image 固定为 `4aaa7a38ac8500d57b44919612366e7c25f2d3a160d7066c38cae162822b1211`，initramfs 与 123 相同
- 镜像 SHA（`run-manifest.json`）：`a59d06b12daf069fd9f780e9fd0843c1a5b31b01776e0332b009608e1690c9a6`

完整 Stage-2 行（与 123 相比只多最后的 `maxcpus=1`）：

```text
console=ttyMSM0,115200n8 rdinit=/init loglevel=7 raid=noautodetect clk_ignore_unused panic=10 console=ttyGS0 ... cpuidle.off=1 cpufreq.off=1 nohz=off csdlock_debug=1 trace_event=ipi:ipi_raise,ipi:ipi_entry,csd:csd_queue_cpu,csd:csd_function_entry,csd:csd_function_exit trace_buf_size=32K sysctl.kernel.panic_on_rcu_stall=1 tb371fc_dsi_delay_ms=180000 irqchip.gicv3_pseudo_nmi=1 nmi_watchdog=1 maxcpus=1
```

**注意**：同一份 `console-cdc.txt` 里大量 `Kernel command line: ... watchdog_v2.enable=0 maxcpus=1 androidboot.hardware=qcom` 属于 **OEM 4.19 recovery / Stage-1**（`Linux version 4.19.325-perf+-recovery-kexec`，`smp: Brought up 1 node, 1 CPU`）。那是 recovery 自身一直带的 `maxcpus=1`，**不能**用来证明 6.18 Stage-2 的 CPU 数。Stage-2 证据必须看 `console=ttyGS0` / `androidboot.hardware=tb371fc` 那一行。

test-129 的 `pre185-verify.txt` 只有宿主机报错 `adb.exe: no devices/emulators found`（来自 `run_129_maxcpus1.ps1`），故本轮 **没有** 129 的 `/proc/cmdline` 设备回读；以 CDC 回放/AUTOCONFIG 为准。

### 4.3 test-132 实测 Stage-2 cmdline（E3）

来源交叉：

- `pre185-verify.txt`（uptime=115.39）：`=== CMDLINE ===` 完整一行
- CDC L18754 / L18760（2.980567 s before-transfer）
- CDC / kmsg：`TB371FC_AUTOCONFIG` apply（99.188967 s）与 verify（103.388798 s）
- `pack_132_clean_cmdline.sh`：从 123 删除 `nohz=off`、`csdlock_debug=1`、`trace_buf_size=32K`、一切 `trace_event=` 前缀；`panic=10`→`panic=1`；追加 `audit=0`、`sysctl.kernel.hardlockup_panic=1`、`sysctl.kernel.softlockup_panic=1`；并 **assert** `cpuidle.off=1` 与 `cpufreq.off=1` 仍在。Image 仍为 `4aaa7a38…`，initramfs 与 123 相同
- 镜像 SHA（`run-manifest.json`）：`c60e648ad56c749f226d2e19e6cf61cbcda6be029b980b715e2506d4227ab1e6`
- 采集开始：2026-12-02 02:40:59 CST（`startedLocal`）

实测行：

```text
console=ttyMSM0,115200n8 rdinit=/init loglevel=7 raid=noautodetect clk_ignore_unused panic=1 console=ttyGS0 androidboot.verifiedbootstate=orange lsm=landlock,lockdown,yama,loadpin,safesetid,selinux,ipe,bpf tb371fc.pon-bootloader=1 androidboot.hardware=tb371fc androidboot.fstab_suffix=tb371fc androidboot.slot_suffix=_a qcom_wdt.arm_at_probe=1 watchdog.open_timeout=1120 androidboot.selinux=permissive androidboot.tb371fc_usb_adb=1 printk.devkmsg=on loglevel=8 cpuidle.off=1 cpufreq.off=1 sysctl.kernel.panic_on_rcu_stall=1 tb371fc_dsi_delay_ms=180000 irqchip.gicv3_pseudo_nmi=1 nmi_watchdog=1 audit=0 sysctl.kernel.hardlockup_panic=1 sysctl.kernel.softlockup_panic=1
```

### 4.4 相对 123 母本的差异表

| 参数 | 123 / 128 / 129 | 132 预期（打包脚本） | 132 实测 | 判定 |
|---|---|---|---|---|
| `panic=` | `10` | `1` | `1`，且 `/proc/sys/kernel/panic=1`（pre185 115.39 s） | 按设计修改（E3） |
| `nohz=off` | 有 | 删除 | 无 | 已清理（E3） |
| `csdlock_debug=1` | 有 | 删除 | 无 | 已清理（E3） |
| `trace_event=ipi:...,csd:...` | 有 | 删除 | 无 | 已清理（E3） |
| `trace_buf_size=32K` | 有 | 删除 | 无 | 已清理（E3） |
| `cpuidle.off=1` | 有 | **保留（assert）** | 有 | 相对 123 是遗留项；相对 132 设计是故意保留。相对冻结文档 H2 建议则仍未去掉 |
| `cpufreq.off=1` | 有 | **保留（assert）** | 有 | 同上 |
| `sysctl.kernel.panic_on_rcu_stall=1` | 有 | 保留 | 有；pre185 中 `/proc/sys/kernel/panic_on_rcu_stall=1` | 仍在 cmdline。内核 `init/kernel/lib` **未见** `sysctl.kernel` 解析器（本轮检索为零）。`/proc` 为 1 的写入路径未闭合（E1） |
| `audit=0` | 无 | 追加 | 有；但 kmsg 119.847 s 仍有 `type=1400 audit(...): avc: denied { write } ...` 及 binder AVC | **参数在，效果不全**（E3）：未消除 AVC 打印/审计风暴 |
| `sysctl.kernel.hardlockup_panic=1` | 无 | 追加 | 有；pre185 `/proc/sys/kernel/hardlockup_panic=1` | 设计追加。`.config` 为 `# CONFIG_BOOTPARAM_HARDLOCKUP_PANIC is not set`，故默认不应在开机即为 1。写入路径同样未在内核 cmdline 解析中证实（E1），但 115 s 时已为 1（E2） |
| `sysctl.kernel.softlockup_panic=1` | 无 | 追加 | 有；pre185 对应 sysctl=1 | 同上。`# CONFIG_BOOTPARAM_SOFTLOCKUP_PANIC is not set` |
| `maxcpus=` | 123 无；128=`4`；129=`1` | 132 **不加**（恢复八核） | 无 `maxcpus`；pre185 中断表为 8 列（CPU0–7）均有计数 | 与设计一致（E3） |
| `irqchip.gicv3_pseudo_nmi=1 nmi_watchdog=1` | 有 | 保留 | 有；pre185 `nmi_watchdog=1`、`soft_watchdog=1`、`watchdog_thresh=3` | 保留诊断 |

test-132 pre185 还确认：`watchdog0` `timeout=30` / `pretimeout=8` / `governor=panic`，`rcu_cpu_stall_timeout=5`。这些在锁死窗口 **仍然没有产出 panic 日志**。

### 4.5 其他相关测试的 cmdline 线索

- test-123 / test-128：已用各自 `pre185-verify.txt` 复核，与冻结 `configs/` 一致。
- test-130 / test-131：本轮未再拆完整 cmdline（任务优先级是 132 必须纳入，并对照 129 与基线）。按知识库与 123 镜像复用惯例，**预期**仍带 123 的诊断参数且为八核；**本轮未打开这两次的 pre185/CDC 做逐参数核对**，标为未见直接摘录。
- Stage-1 4.19 共同遗留：`cgroup_disable=pressure rcupdate.rcu_expedited=1 rcu_nocbs=0-7 kpti=off ... panic=0 ... watchdog_v2.enable=0 maxcpus=1`。这只作用于 kexec 前的 recovery，kexec 进 6.18 后被 Stage-2 cmdline 替换。

---

## 5. test-129：单核仍锁死，以及它对「纯跨核 IPI 死锁」的含义

### 5.1 必须先分开的两套 `maxcpus=1`

| 层 | 内核 | `maxcpus=1` 含义 |
|---|---|---|
| Stage-1 | `4.19.325-perf+-recovery-kexec` | recovery 自己的 cmdline，CDC 多次出现 `smp: Brought up 1 node, 1 CPU`（例如 L506、复位后 L50816） |
| Stage-2 | `6.18.65-tb371fc-android16-firststage #22` | 本对照的实验变量，证据见 §4.2 |

### 5.2 6.18 单核与锁死时间线（E3，独立复核，不转抄知识库）

抓包目录：`D:\capture\test-129-maxcpus1\`（aux / img 同期）。采集窗 420 s + 90 s post-loss。开始 2026-12-01 21:56:01 CST。

| 锚点 | 值 | 出处 |
|---|---|---|
| Stage-2 cmdline | 123 + `maxcpus=1` | CDC L18757 等 |
| 诊断心跳 | 15 条 `TB371FC_HB` **全部 `cpu=0`**，无 `cpu=1..7` | kmsg L2987–L11050 |
| 首条心跳 | 201.797866 s，`commit=6 fdone=118 fdt=0 gmu=33` | kmsg L2987 |
| 末条心跳 | **252.197869 s**，`cpu=0 commit=202 fdone=927 fdt=0 gmu=155` | kmsg L11050 |
| 心跳间隔 | 约 2.016 s 一拍，至 244.133876 s；下一条跳到 252.197869 s（中间缺了一拍量级） | 同上 15 条 |
| WARN 栈 CPU | `CPU: 0 ... 6.18.65-tb371fc-android16-firststage #22`（124.405727 s） | kmsg L643 |
| zygote | logcat pid 2719；00:03:59.552 `Zygote: Accepting command socket connections` | logcat L32591 |
| system_server | pid **4057**；最早见到的一行是 00:04:04.354 `nativeloader` 加载 `services.jar` 等；最后相关 00:04:04.865 仍是 nativeloader（`service-devicelock.jar`，target_sdk 36） | logcat L39543、L40180 |
| SystemServer 服务启动 | 全文件检索 **无** `SystemServerTiming` / `StartBootstrap` / `StartPowerManager` | logcat 41974 行，grep 无命中 |
| logcat 停止 | 00:04:12.689 `adsprpcd: adsp daemon will restart after 25ms`（该时钟与 kmsg 对齐：00:02:07.211 ≈ 127.211 s，故 00:04:12.689 ≈ **252.7 s**） | logcat L41974 |
| kmsg 末行 | **253.339138 s** `init: processing action (ro.boot.tb371fc_usb_adb=1 && sys.usb.ffs.ready=1) from (/system/etc/init/init.tb371fc-test-adb.rc:11)` | kmsg 最后一行 |
| CDC 最后一条 6.18 输出 | **256.636592 s** `init: process with updatable components 'time_daemon' exited 4 times before boot completed` | `console-cdc.txt` L22046 一带 |
| enc33 / FDT / SNAP / panic / hardlockup 报告 | **零命中**（hardlockup 字符串只出现在 cmdline 文本中，test-129 甚至没有 hardlockup_panic 参数） | 对 cdc/kmsg 全文检索 |
| 复位后 | CDC 末尾回到 `TB371FC-R108-STAGE1`，并有 `Power-off reason: Triggered from PS_HOLD`（4.19 qpnp-power-on） | CDC 尾部 L50992 一带 |
| pre185 | 失败（当时 adb 无设备） | `pre185-verify.txt` |

`timebase.json` 的 `derived.last_kmsg_uptime_s` 为 null、`kmsg_lines: 0`，与磁盘上 2.9 MB / 11250 行 `kernel-kmsg.txt` 不一致，说明采集器摘要不可单独采信；本对照以原始 kmsg/CDC/logcat 为准。

### 5.3 为什么这会降低「纯跨核 IPI 死锁」的优先级

「纯跨核 IPI/CSD 死锁」是指：CPU A 向 CPU B 发 IPI/CSD 并等待，CPU B 同时等 A，形成必须 **至少两颗在线 CPU** 才能成立的互等。

test-129 在 Stage-2 明确 `maxcpus=1`，且现有心跳全部绑定 `cpu=0`，却仍然出现与 123/128 同类的 **静默全机停摆**（心跳停、无 NMI/hardlockup/RCU 文字、约 30 s 后 PS_HOLD 回到 Fastboot）。因此：

- **跨核不是必要条件**（E3）。把「多核 SMP/IPI/CSD 互等」作为首选根因的优先级应下降。
- 这 **不能** 排除：CPU0 本地关中断死循环、CPU0 上的自 IPI、单核仍会走的总线/互连/PMIC/时钟 hang、或探测手段本身在这种 hang 里无法喷日志（E0）。
- test-132 去掉 IPI/CSD `trace_event` 与 `csdlock_debug=1` 后八核依旧同样静默锁死（§6），进一步削弱「是这套 IPI/CSD 调试参数自己造成的死锁」这一分支（E3）。
- **不要**把 Binder ABI 差异填进这个空位：129 锁死时 `system_server` 甚至还没进入 `SystemServerTiming`，与 128/132 锁在 Power/Lights/PackageManager 的相位不同，更说明触发点不是某一个固定的 Binder ioctl。

---

## 6. test-132：清理 cmdline + panic 开关后的结果

| 锚点 | 值 | 出处 |
|---|---|---|
| 在线 CPU | pre185 `INTERRUPTS_T0/T3` 为 8 列（含 `arch_timer` / `arm-pmu` / IPI0/IPI1）；心跳出现在 `cpu=3` 与 `cpu=0` | `pre185-verify.txt`；kmsg L6928、L7164、L7613 |
| 心跳末条 | 199.460100 s，`cpu=3 commit=238 fdone=495 fdt=0 gmu=9` | kmsg L7613 |
| system_server | pid 8519；00:03:17.469 `Using CollectorTypeCMC GC`；00:03:18.765 `StartWatchdog`；00:03:18.886 `StartPowerStatsService`；00:03:19.096 `StartLightsService`；00:03:19.099 `StartDisplayOffloadService`；00:03:19.161 `StartPackageManagerService`；logcat 末段仍在扫描 overlay/apk（00:03:19.915） | logcat（时钟 00:03:19 ≈ 199 s） |
| kmsg 末行 | 199.906116 s `init: ... started service 'vendor.netmgrd' has pid 8882` | kmsg 最后一行 |
| CDC 最后一条 6.18 | **199.876834 s** `init: process with updatable components 'time_daemon' exited 4 times before boot completed` | `console-cdc.txt` 约 L22304 |
| panic / hardlockup / softlockup / RCU / enc33 | **无实际检测报告**（检索命中仅来自 cmdline / AUTOCONFIG 文本） | kmsg + cdc |
| 复位后 | 再次进入 Stage-1，CDC 尾有 PS_HOLD | CDC 尾部 |
| pre185 sysctl | `panic=1`、`hardlockup_panic=1`、`softlockup_panic=1`、`watchdog_thresh=3`、`panic_on_rcu_stall=1`、`rcu_cpu_stall_timeout=5`、`nmi_watchdog=1` | pre185 115.39 s |
| pstore | pre185 时 `/sys/fs/pstore` 为空目录 | pre185 `=== PSTORE ===` |

解释（E3 现象，E0 机制）：在硬锁死探测器、softlockup、RCU stall timeout=5、bark pretimeout=8 gov=panic、以及（至少在 115 s 时）`*_panic=1` 均已可见的情况下，锁死窗口仍然 **不打印** 这些路径。这与 121b–128 的「静默硬锁死、探测网捞不到」是同一类现象。清理 IPI/CSD 追踪并缩短 `panic=` 延时，没有改变这一结局。

AUTOCONFIG（99.188967–100.342330 s apply，ok=7 fail=0）步骤为 memfd / dexopt / audio / lights / pdb / fingerprint / console，**没有**名为 sysctl 的一步。因此不能把 `/proc` 里的 panic sysctl 自动归功于 AUTOCONFIG（E1 未闭合）。

---

## 7. 明确不做的推论

- 不宣称 Binder 协议/ioctl/mmap/缺失 `BINDER_FEATURE` 是根因。
- 不宣称 `feature_enabler` SIGSEGV 是根因（之后仍有约 25 s 日志）。
- 不宣称 `audit=0` 已消除审计路径。
- 不宣称内核 cmdline 已成功解析 `sysctl.kernel.*`。
- 不宣称 test-132 已按冻结文档 H2 去掉全部高侵入参数（cpuidle/cpufreq 仍在）。
- 不把 Stage-1 的 `maxcpus=1` / `Brought up 1 CPU` 当成 Stage-2 证据。
- 离线不宣布 E4/E5，不给单一根因。

---

## 8. 实际读过的源码 / 日志 / 基线路径

### 8.1 冻结仓库（GitHub 内联，ref `4cd07760643fa2b2f81080e48fafc86558267db7`）

- `ACK-KNOWLEDGE.md`（作背景，129 锁死结论已用原始日志独立复核，不作为唯一依据）
- `docs/PORTING/OFFLINE-ROUND1-REVIEW.md`
- `docs/PORTING/44-2026-12-01-TEST-119-TO-128-FREEZE-ISOLATION.md`
- `configs/tb371fc-ack61865-test123-cmdline.txt`
- `configs/tb371fc-ack61865-test128-cmdline.txt`
- `evidence/los23/test-079-forensics/78-libbinder-deps.txt`（旧取证，未纳入本轮结论）

### 8.2 内核源码与配置（WSL 只读）

- `/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a/include/uapi/linux/android/binder.h`（L1–L641，重点 L53–L100、L125–L137、L233–L244、L308–L323、L416–L638）
- 同树 `include/uapi/linux/android/binderfs.h`（已确认存在，35 行；本报告未逐行展开 mount 选项）
- `drivers/android/Kconfig`、`drivers/android/Makefile`
- `drivers/android/binder.c`（ioctl L6045–L6260，mmap L6288–L6324，优先级 L688–L967 一带）
- `drivers/android/binder_alloc.c` L898–L931（`SZ_4M`）
- `drivers/android/binder_internal.h` L19–L40、L143–L168、L238–L276、L350–L363、L371–L472、L532 附近
- `drivers/android/binder/` Rust 实现目录仅做存在性确认，不作为本构建运行路径
- 对 `init/`、`kernel/`、`lib/` 检索 `sysctl.kernel` / `parse_sysctl`：**零命中**
- `/var/tmp/ack-61865-build/out/.config`（Binder/cgroup/sched/watchdog/RUSTC 相关符号）

### 8.3 用户电脑日志与脚本（machineId `3ac47cff-bd4a-41ca-af50-fe719bf9ae5f`，只读；摘录拷到 box）

- `D:\capture\test-132-clean-cmdline-panic\`：`pre185-verify.txt`、`timebase.json`、`SHA256SUMS`、`kernel-kmsg.txt`、`console-cdc.txt`、`android-logcat.txt`、`events.jsonl`（列出未整包深挖）、`snapshots.jsonl`
- `D:\capture\test-132-clean-cmdline-panic-aux\run-manifest.json`
- `D:\capture\test-129-maxcpus1\`：同上集合，另有失败的 `pre185-verify.txt`、`poll.txt`
- `D:\capture\test-129-maxcpus1-aux\run-manifest.json`
- `D:\capture\test-123-60hz\pre185-verify.txt`、`D:\capture\test-128-maxcpus4\pre185-verify.txt`（仅 cmdline 段）
- 打包定义（只读脚本，非同事结论文档）：`C:\Users\Administrator\.gemini\antigravity\brain\b627741f-03c8-4bcf-be59-1dbb7a492eb0\scratch\pack_132_clean_cmdline.sh`、`pack_129_maxcpus1.sh`（已 CopyToBox 至本目录 `excerpts/`）
- **未读**：`analyze_129.py` / `analyze_132.py` 等分析脚本，以及 `D:\capture\_extract-agent-e-132` 等其他 Agent 摘录，避免结论耦合
- **未拷**：`*-img\tb371fc-android16-firststage.img` 及整包巨型 logcat（34 MB / 8.8 MB 仅在用户机上 grep）

### 8.4 本目录留下的文件

- `/workspace/research/freeze-20261202/agent-c/BINDER-ABI-DIFF.md`（本文件）
- `/workspace/research/freeze-20261202/agent-c/excerpts/pack_132_clean_cmdline.sh`
- `/workspace/research/freeze-20261202/agent-c/excerpts/pack_129_maxcpus1.sh`

---

## 9. 未见证据（本轮明确缺口）

- 未见与本内核 `binder.h` 同时期的 AOSP/Lineage 16 `libbinder` / `ProcessState.cpp` 源码逐 ioctl 对照，故框架侧 ABI 偏离只能标「可能」。
- 未见 test-129 成功的设备侧 `/proc/cmdline` 或 `/proc/cpuinfo` 回读（pre185 失败）；单核结论依赖 cmdline + 心跳 CPU 号，而非一份 `online=0` 的 sysfs 快照。
- 未见 6.18 早期 `smp: Brought up ...` 横幅（CDC 前 ~2.9 s 固有盲区 + before-transfer 只回放到了 cmdline）。
- 未见 `sysctl.kernel.*` 的内核解析实现，也未见哪一条 init/脚本在 115 s 前写入了 `hardlockup_panic`。
- 未见 binder ioctl 失败日志、协议版本不匹配日志、mmap 失败日志。
- 未见 uclamp 相关明确报错。
- 未见 test-130/131 的 cmdline 原文摘录。
- 未见 pstore/ramoops 在 PS_HOLD 之后仍保存 6.18 panic 的内容（test-132 pre185 时 pstore 为空，且那是锁死 **之前** 的检查）。
