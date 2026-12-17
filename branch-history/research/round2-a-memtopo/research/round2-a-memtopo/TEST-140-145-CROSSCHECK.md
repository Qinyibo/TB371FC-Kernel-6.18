# 知识库陈述独立核对：test-140 与 test-145

对照文本取自冻结提交 `940efa9d` 的 `ACK-KNOWLEDGE.md` 轮次记录（test-140-mem5g、test-145-memsweep-tlb）。原始材料：`D:\capture\test-140-mem5g\`、`D:\capture\test-145-memsweep-tlb\` 及其 `-aux`。镜像 SHA 来自 `run-manifest.json`。内核时间均为设备 uptime（秒/毫秒），不是墙钟。主机本地时区 Asia/Shanghai（CST, UTC+8）。

本文件把知识库当待核陈述，不用它当 E5。

## 1. test-140（对照 S / mem=5120M）

### 1.1 知识库陈述（摘录）

cmdline 单变量追加 `mem=5120M`，物理 RAM 截在 `0x1edbf8fff` 以下，避开 `0x1f8c00000..0x280000000` 顶部约 2.1 GiB；Early memory 最高段截止于 `0x00000001edbf8fff`，`Memory: 4949632K/5242880K available`；`116.04s` 停 zygote，`208.30s` 拉起 zygote（recovery `ff35cd69...`）；已排除“高位物理内存越界”；即使砍掉 `0x1f8c00000` 以上仍在约 +20s 冻结；`228.371s` 整体失响应，未吐出 `TB371FC_RESCUE`。

### 1.2 原始核对

| 条目 | 原始记录 | 判定 |
|---|---|---|
| 镜像 SHA | `test-140-mem5g-aux\run-manifest.json`：`recoverySha256=ff35cd69be8bb96a4094353876108390c9eb7fef68e279ace06a4702bf7c7e25`，开始于 2026-12-02 05:04:40 CST | **相符（E3）** |
| cmdline `mem=5120M` | `pre185-verify.txt` CMDLINE 与 `Kernel command line` 末尾均有 `mem=5120M`，且是相对 142/145 的单变量追加 | **相符（E3）** |
| Early memory 最高段 | `pre185-verify.txt`：`node 0: [mem 0x00000000ffc20000-0x00000001edbf8fff]`，其后无 0x1f9a00000 / 0x200000000 段 | **相符（E3）** |
| Memory 行 | `[    0.023518] Memory: 4949632K/5242880K available (..., 253320K reserved, 32768K cma-reserved)` | **相符（E3）** |
| 停 zygote | kmsg：`116.197076s` `Processed ctl.stop for 'zygote' from pid: 2585 (stop zygote)`；另有 `116.236s` `setprop ctl.stop zygote` | **基本相符，差约 0.16s**（知识库 116.04s）。以 kmsg 116.197s 为准 |
| 拉起 zygote | kmsg：`208.579452s` `starting service 'zygote'`；`208.610033s` `Processed ctl.start for 'zygote' from pid: 8890 (start zygote)` | **基本相符，差约 0.28–0.31s**（知识库 208.30s） |
| 228.371s 失响应 | CDC 最后一条 6.18 行：`[  228.371111] init: Control message: Could not find 'aidl/activity' for ctl.interface_start from pid: 382 (servicemanager)` | **时间戳相符（E3）**。这是 userspace init 行，不是调用栈 |
| 无 RESCUE | 在 228s 窗口未见到 `TB371FC_RESCUE` | **相符（E3）** |
| “避开 0x1f8c00000..0x280000000 顶部约 2.1 GiB” | 0x1f8c00000–0x280000000 = 0x87400000 ≈ 2.113 GiB，这部分确实不可见。但 **同时** 截掉了银行 12 的尾巴 **0x1edbf9000–0x1f8c00000 = 176.03 MiB**，以及其间洞/碎片。从 0x1edbf9000 到 0x280000000 共约 2340 MiB | **部分相符**：截止地址对；“只避开顶部 2.1 GiB”不完整 |

Zone（kmsg，pre185 未收录分区明细）：

> DMA `0x80600000–0xffffffff`；DMA32 empty；Normal `0x100000000–0x1edbf8fff`

### 1.3 “已排除只是高位物理内存越界”是否成立？

- **对 ≥0x1edbf9000 的页（含全部 0x1f8c00000 以上与 mem16–19 候选银行）：排除成立（E3 事实 + E2 作为对该假说的否证）。** 这些物理页在 test-140 根本不在 Early memory 里，设备仍在拉起 zygote 后于 228.371s 失响应。
- **反证/边界**：
  1. test-140 触发路径是 zygote + PackageManager，不是 test-145 的纯 tmpfs 清扫，不能自动证明两次锁死是同一条内核路径。
  2. test-140 没有 RESCUE/CRUMB，不能与 test-145 做函数级对照。
  3. 0x1edbf9000–0x1f8c00000（176 MiB）在 test-140 也被切掉，**不能**用 test-140 排除“问题页落在这段尾巴里”。
  4. 排除的是“根因只存在于被截掉的高位”；不排除根因在仍保留的 ≤0x1edbf8fff 页、或与物理地址无关的分配/TLB/总线路径。

## 2. test-145（对照 X / 纯 tmpfs memsweep）

### 2.1 知识库陈述（摘录）

复用 142 镜像 `90c06b2f...`；`118.5s` 停 zygote 且全程保持关闭；`205.8s` 在 tmpfs 下用 `dd if=/dev/zero` 按 128 MiB 一块清扫；CHUNK 1..7 累计 896 MiB 通过（约 731–805 MB/s），第 7 块完结于 `207.63s`；第 8 块期间约 `207.7s` 级联硬锁死。`TB371FC_RESCUE`（cpu0, aff_rc=0, now_ms=208292）至 `CRUMB_DONE`（208.353s）：CPU7（pid=8502 comm=dd, age=619ms, 末面包屑 `SYS_IN __arm64_sys_writev`）先失响应，随后 CPU2/5/6（age=579ms, 均 FLT_IN）、CPU4（age=499ms, FLT_IN）冻结，CPU0/1/3 存活至 208.806s 后 WDT 复位。知识库进一步写成：先前 zygote+SF 互斥只是跨过总内存水位的间接效应，**真因**在于内核分配/写入特定物理页范围或相关内存/总线/MMU 状态。

### 2.2 时间戳与命令记录

| 条目 | 原始记录 | 判定 |
|---|---|---|
| 镜像 | `run-manifest.json`：`recoverySha256=90c06b2fb8b8c60b28ddf7fa656a91441768e80d75c5c34b6d0999398505ddf4`（142 目录镜像），开始 2026-12-02 08:54:14 CST | **相符（E3）** |
| 停 zygote | kmsg：`118.718381s` `Processed ctl.stop for 'zygote' from pid: 2351 (stop zygote)`；`118.751699s` 再次 `setprop ctl.stop zygote`。此前 101.6s / 109.98s / 114.99s 有启动（早期崩溃重启）。**118.718s 之后再无 `starting service 'zygote'`**，直至锁死 | **基本相符（118.5s vs 118.718s）**；“全程保持关闭”对 118.718s 之后为 **E3** |
| memsweep 开始 | `phase1a-memsweep.txt`：`PHASE 1A MEMSWEEP START uptime=205.82`；`MemFree=4454780 kB, MemAvailable=5211392 kB` | **相符（E3）**（知识库 205.8s） |
| CHUNK 1–7 | 七块均 `128+0 records`，速度 753,776,731,740,795,771,805 MB/s（知识库 731–805 覆盖该范围）；`CHUNK 7 OK up=207.63 ... avail=4546972`。文件在第 7 块后结束，无 CHUNK 8 完成行 | **相符（E3）** |
| 第 8 块约 207.7s | 无“CHUNK 8 开始”行。CPU7 最后面包屑 `SYS_IN writev` 在 **207686.529 ms ≈ 207.687s**；CPU2 最后 FLT_IN 在 207717.833 ms；rescue `now_ms=208292`。知识库 “第 8 块期间 ~207.7s”与面包屑窗口相容，但是推断 | **相容（E2/E3）**：7 块已完成、8 未完成、故障窗在 207.69–208.35s；不是日志里写明的 “CHUNK 8 start=207.7” |
| RESCUE | CDC `[  208.352017] TB371FC_RESCUE: reporter=cpu0 work_cpu=0 usb_irq=164 aff_rc=0 now_ms=208292` | **相符（E3）** |
| CRUMB_DONE | `[  208.353860] TB371FC_CRUMB_DONE` | **相符（E3）** |
| 208.806s 后复位 | `[  208.806786] init: Control message: Could not find 'aidl/activity' ... pid: 377 (servicemanager)`，下一非空行已是 `TB371FC-R108-STAGE1`（`online CPUs: 0`，新 boot ID） | **时间戳相符（E3）**。该行不能单独证明 CPU1/3 仍在跑；只能证明 rescue 后再有 init/servicemanager 输出，随后进入 Stage-1（硬件复位的强证据，日志未直接打印 `WDT`/`BITE` 字样） |

`kernel-kmsg.txt` 止于约 207.66s（ADB 侧），**不含** RESCUE/CRUMB。现场以 CDC 为准。

### 2.3 各核：知识库“停在 FLT_IN”与 rescue 快照不完全是同一层信息

CDC 快照（rescue 时刻）：

- CPU7：`age_ms=619 pid=8502 comm=dd pc=0xe615da9213c8`（**用户态地址**），`pre=0x10000`
- CPU2/5/6：`age_ms=579`，`comm=swapper/*`，`pc=arch_local_irq_enable`（idle）
- CPU4：`age_ms=499`，同样 swapper + `arch_local_irq_enable`
- CPU0：`age_ms=0` swapper；CPU1：`age_ms=19 pid=1149 adsprpcd pc=__mem_cgroup_charge`；CPU3：`age_ms=19` swapper

末面包屑（与知识库更接近）：

- CPU7 最后：`t_ms=207686.529 tag=SYS_IN pid=8502 a1=__arm64_sys_writev+0x0/0x2c`（E3，与“末面包屑 SYS_IN writev”相符）
- CPU2 最后：`207717.833 FLT_IN pid=8507 a1=0xe830e57f4000`
- CPU5 最后：`207727.707 FLT_IN pid=1036 a1=0xe5b0f6a24000`
- CPU6 最后：`207726.583 FLT_IN pid=8508 a1=0xeb71a0c0f000`
- CPU4 最后：`207793.531 FLT_IN pid=384 a1=0xb400e77a88123f40`（时间与 age=499ms 对齐：208292−499=207793）

`FLT` 的 `a0=2449473607`（=0x9203c0c7 量级）配合 `a1` 用户地址，像数据 abort/页故障，**都是用户 VA，不是物理地址或 PFN**。

差异（必须保留）：

1. “停在 FLT_IN”描述的是 **最后一条面包屑**，rescue 当时 CPU2/4/5/6 的 PC 却是 idle。可能是崩溃后回到 WFI、或无法 IPI 时快照不可靠，本轮不能选边。
2. CPU7 最后面包屑在 `writev` 入口，rescue PC 却是用户态，二者未在同一符号上闭合。
3. FLT 线程是 pid 8507/8508/1036/384，不一定是 `dd`（8502）。存在并发故障活动。
4. “CPU0/1/3 存活至 208.806s”是合理推断（rescue 时 age 小 + 208.806s 仍有 init 输出），但 208.806 行没有 CPU 号。

### 2.4 第 8 块物理页范围：明确缺口

以下材料 **都不存在** 于 test-145 日志：

- 任何 PFN、`/proc/pagetypeinfo`、buddy 扩展、页物理地址；
- CHUNK 8 所在 tmpfs 文件对应的物理页列表；
- `dd`/`writev` 路径上的 `bio`/`folio` 物理地址。

因此 **不能** 估算第 8 块与哪些保留区、洞、mem-offline bank、kexec/TZ/no-map 相交。若硬猜：

- 已写入约 896 MiB，再加第 8 块未完成部分（可能远小于 128 MiB）；
- MemAvailable 从 5211392 kB 降到第 7 块后的 4546972 kB（下降 664420 kB ≈ 649 MiB），与 896 MiB 不完全相等（缓存/其它分配/记账差）；
- 6.18 zonelist 若从 Normal 开始，新页可能来自 ≥0x100000000，甚至 0x200000000+（E1）。test-140 已证明没有这些高端银行也可以锁死（不同触发）。

**缺口结论：第 8 块物理范围 = 未知。留给 test-146 pfn-probe，本目录不猜测。**

## 3. 对“zygote+SF 只是水位间接效应 / 真因是特定物理页”的支持与反证

这是 **待证假说**，不是已完成根因。本轮评级不超过 **E2**。

**支持（为何值得继续查内存拓扑/页分配）：**

- 无 zygote / 无 SF 时，仅 tmpfs `dd` 写新页即可在第 8 块窗口复现级联硬锁死与同款 RESCUE/CRUMB（E3 现象）。zygote+SF **不是必要触发条件**。
- 故障窗与大量页故障/writev 同时出现，CPU1 快照甚至在 `__mem_cgroup_charge`（E2，相关但非定位）。
- 4.19 vs 6.18 确实存在 CMA 体量、部分 OF 节点、mem-offline 语义等内存属性差（见对账文）。

**反证与过度表述：**

- “真因在于特定物理页范围”在本轮 **没有 PFN 证据**，不能成立为结论。
- test-140 在砍掉 ≥0x1edbf9000 后仍锁死，反证“只是顶部 2.1 GiB / mem16–19 越界”。若两次是同一缺陷，缺陷页必须也能落在截断后的空间，或缺陷根本不是“某一固定物理区间”。
- test-140 与 test-145 触发器不同（zygote 扫包 vs tmpfs 清扫），把前者的“水位”直接等同于后者的 896 MiB，是外推。
- 知识库“彻底证明……”一句 **过强**，应降为假说。更稳的表述是：zygote+SF 不是必要条件；纯内存写入压力足以触发同类硬锁死；物理页范围仍待测。

## 4. 其它日志覆盖说明

本轮为核对 140/145 与拓扑，还定向查看了目录清单中的 test-132…145 名称（确认带后缀，且存在正在写的 `test-146-pfn-probe`，**未读取**）。未把 test-132–139、141–144 的大日志纳入本文件逐行核对。4.19 6075MB / mem-offline 句在 140 与 145 的 CDC 中独立见到。
