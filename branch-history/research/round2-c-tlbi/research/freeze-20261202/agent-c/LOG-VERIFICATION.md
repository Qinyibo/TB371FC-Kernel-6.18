# 离线核对笔记：test-138/144/145 与 135–137（方向 2，日志/反汇编）

- 作者：离线研究 Agent C
- 写成时间：2026-12-02 09:29 CST（Asia/Shanghai, UTC+8）
- 冻结：`origin/review/offline-round1` @ `940efa9d5d4163015e8dab2f9ab87f1dfbc1ff32`
- 对照知识库：同冻结点 `ACK-KNOWLEDGE.md`（第 1 节 `bc9334a` 已按要求忽略）
- 性质：**只读离线核对**。不宣称根因。证据等级只用 E0–E3，不用 E4/E5。
- 主机：`PC-20261110AJFF`（machineId `3ac47cff-bd4a-41ca-af50-fe719bf9ae5f`），已连接。未使用 ADB/Fastboot，未进入 `D:\capture\test-146-pfn-probe`，未在用户电脑写入文件。

## 0. 方法与材料

### 0.1 日志目录（主机只读）

| 测试 | 目录 |
|---|---|
| test-135 | `D:\capture\test-135-tracepipe-precrash\` |
| test-136 | `D:\capture\test-136-fullscreen-kdiag\` |
| test-137 | `D:\capture\test-137-selfheal-ttygs0\` |
| test-138 | `D:\capture\test-138-ftrace-rescue\` |
| test-144 | `D:\capture\test-144-sf-tracepipe\` |
| test-145 | `D:\capture\test-145-memsweep-tlb\` |

主要文件：`console-cdc.txt`、`kernel-kmsg.txt`、`events.jsonl`、`timebase.json`、`pre185-verify.txt`；test-145 另有 `phase1a-memsweep.txt`；test-144 另有 `stage-poll.txt`。

### 0.2 反汇编材料

- 现成 `vmlinux` / `System.map` 仅在 WSL 发现一处：`/var/tmp/ack-61865-build/out/{vmlinux,System.map}`，mtime **2026-12-02 05:35 CST**，与 `test-142-crumb-direct-img` 打包时间一致。
- test-145 `run-manifest.json` 明确复用 `D:\capture\test-142-crumb-direct-img\tb371fc-android16-firststage.img`，`recoverySha256=90c06b2fb8b8c60b28ddf7fa656a91441768e80d75c5c34b6d0999398505ddf4`。知识库称 test-144 也复用该 142 镜像，本笔记按此把该 `vmlinux` 用于 test-144/145 的偏移核对。
- test-138 镜像更早（目录 `test-138-ftrace-img`，04:29 CST）。**没有找到 138 当时的 vmlinux 备份**。当前 `change_protection` 函数大小仍为 `0x1358`，与 138 日志 `%pS` 的 `/0x1358` 一致，故用同一偏移做对照，但绝对地址不能当作 138 当时的 PC。
- 源码（只读）：`/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a/arch/arm64/include/asm/tlbflush.h`
- 反汇编工具：`/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin/llvm-objdump`（只把结果打到 stdout，未在用户盘落盘）。

### 0.3 证据等级（本笔记用法）

- **E3**：该次测试的原始日志里有直接引文，路径与时间戳完整。
- **E2**：多源交叉或强间接证据，但有明确缺口（例如用较晚 vmlinux 对较早测试的偏移；主机侧间隔而非内核 panic 原文）。
- **E1**：单点或易被过度解读的线索。
- **E0**：在指定材料中找不到。

结论标签：一致 / 部分一致 / 不一致 / 证据不足。

---

## 1. 反汇编是否命中 `mov w8, wzr; tlbi vale1is, x8; dsb ish`

**结论：部分一致（test-144 近邻命中，E2；test-138 不是停在该三指令上，E2）。**

日志本身**从不打印**助记符或绝对指令地址。test-138/144 只给出符号偏移：

- test-138 `kernel-kmsg.txt`：`pc=change_protection+0x1170/0x1358`（无 `0xffff800080381358`）
- test-144 `console-cdc.txt` / `kernel-kmsg.txt`：`pc=tlb_flush_mmu_tlbonly+0x418/0x49c`

当前 `System.map` 中对应函数大小与日志完全一致：

- `change_protection` `0xffff800080380b68` → 下一符号 `mprotect_fixup` `0xffff800080381ec0`，大小 `0x1358`
- `tlb_flush_mmu_tlbonly`（`tlb_flush_mmu` 之后那份）`0xffff8000803801a4` → `tlb_gather_mmu` `0xffff800080380640`，大小 `0x49c`

因此 `+0x1170` / `+0x418` 可以在这份 `vmlinux` 上定位。但知识库给出的绝对地址 `0xffff800080381358` **对不上** `change_protection+0x1170`：

- 当前树：`0xffff800080380b68 + 0x1170 = 0xffff800080381cd8`（指令为 `nop`）
- `0xffff800080381358` 在当前树是 `change_protection+0x7f0`，指令为 `ldur x8, [x29, #-0x88]`，与 TLBI/DSB 无关

### 1.1 test-144：`tlb_flush_mmu_tlbonly+0x418`

当前 vmlinux（与 142/144/145 镜像时间线一致）：

```
ffff8000803805b0:  mov   w8, wzr                 ; +0x40c
ffff8000803805b4:  tlbi  vale1is, x8             ; +0x410
ffff8000803805b8:  dsb   ish                     ; +0x414
ffff8000803805bc:  b     0xffff800080380460      ; +0x418  ← 日志 PC
```

该三指令序列**确实存在**，且紧挨着报告的 PC。PC 本身是三指令之后的 `b`，不是 `tlbi` 或 `dsb ish` 自身。同函数内还有两处完全相同的三指令（`+0x438`、`+0x470`）。

这与 `tlbflush.h` 中 `__tlbi_sync_s1ish()` 在检测到 “Broken broadcast TLBI completion” 后展开 `__repeat_tlbi_sync(vale1is, 0)` 的形态一致（见 1.3）。**不能**把 “PC 停在三指令之后 4 字节” 说成 “CPU 正在执行 `tlbi vale1is`”。

### 1.2 test-138：`change_protection+0x1170`

当前 vmlinux 在 `+0x1170` 附近：

```
ffff800080381c94:  tlbi  aside1is, x8
ffff800080381c9c:  dsb   ish
... 可选 bl __mmu_notifier_arch_invalidate_secondary_tlbs ...
ffff800080381cd4:  dsb   ish                     ; +0x116c
ffff800080381cd8:  nop                           ; +0x1170  ← 与日志偏移对应
ffff800080381cdc:  nop                           ; +0x1174
```

同一函数里，`mov w8, wzr; tlbi vale1is, x8; dsb ish` **存在**，但不在 `+0x1170`，而在后续 out-of-line 路径：

```
ffff800080381e4c:  mov   w8, wzr                 ; +0x12e4
ffff800080381e50:  tlbi  vale1is, x8
ffff800080381e54:  dsb   ish
ffff800080381e58:  b     0xffff800080381cdc      ; 跳到 +0x1174
```

函数前部还有 `tlbi vae1is` / `aside1is`。这更接近知识库对 138 的表述（“紧邻 `tlbflush.h:223` 的 `dsb ish`，在 `tlbi vae1is`/`aside1is` 与可选二次 TLB 失效之后”），而**不是**任务表述中“两处都命中 `mov w8, wzr; tlbi vale1is, x8; dsb ish`”。

注意：`alternative_has_cap_unlikely(ARM64_WORKAROUND_REPEAT_TLBI)` 可能在启动时打补丁。静态 `vmlinux` 上 `+0x1170` 是 `nop`，运行时有可能被改写成进入上述 vale1is 路径的跳转。启动日志确实检测到了 Broken broadcast TLBI completion（见第 2 节）。**没有运行时指令内存转储，不能断言 138 当时 PC 上的真实字节。**

### 1.3 源码对应：`tlbflush.h:223`

`/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a/arch/arm64/include/asm/tlbflush.h`：

```
210:#define __repeat_tlbi_sync(op, arg...) \
211:do { \
212:	if (!alternative_has_cap_unlikely(ARM64_WORKAROUND_REPEAT_TLBI)) \
213:		break; \
214:	__tlbi(op, ##arg); \
215:	dsb(ish); \
216:} while (0)
...
221:static inline void __tlbi_sync_s1ish(struct mm_struct *mm)
222:{
223:	dsb(ish);
224:	__repeat_tlbi_sync(vale1is, 0);
225:	sme_dvmsync(mm);
226:}
```

知识库写的 “`tlbflush.h:223` 的 `dsb ish`” 与当前源码行号一致。`mov w8, wzr; tlbi vale1is, x8; dsb ish` 对应的是第 224 行在 workaround 生效时的展开，不是第 223 行本身。

**缺口：** 没有 test-138 当时的 vmlinux；没有运行时补丁后的指令字节；日志没有绝对 PC（除知识库自行给出的、且与当前树 `+0x1170` 不符的 `0xffff800080381358`）。

---

## 2. 启动日志中的勘误/特性行

**结论：一致，E3。** 三条都在多次测试的 `kernel-kmsg.txt` 中出现，格式完整。不在 `pre185-verify.txt`（该文件的 dmesg 片段是过滤后的 KDIAG/WDT，不含 CPU features）。

test-138 同时在 `console-cdc.txt` 早期日志里有带内核时间戳的同样三行。test-144/145/135/136/137 的 `console-cdc.txt` 用同样字符串检索为空（早期 CPU features 主要留在 kmsg）。

### 2.1 原始引文（test-138 `kernel-kmsg.txt`，kmsg 第三字段为微秒）

路径：`D:\capture\test-138-ftrace-rescue\kernel-kmsg.txt`

```
6,140,13094,-;CPU features: detected: ARM erratum 1508412 (kernel portion)
6,141,13105,-;CPU features: detected: Broken broadcast TLBI completion
...
6,168,18574,-;alternatives: applying system-wide alternatives
6,169,23047,-;CPU features: detected: Hardware dirty bit management on CPU4-7
```

对应内核时间：`0.013094s`、`0.013105s`、`0.023047s`。同文件稍后可见 CPU 启动 MIDR：CPU0–3 为 `0x51df805e`（小核），CPU4–7 为 `0x411fd0d0`（大核），与 “dirty bit management on CPU4-7” 的范围一致。这只是日志核对，不是拓扑结论。

同内容也出现在：

| 测试 | kmsg 中三行的时间戳（µs / 秒） |
|---|---|
| test-138 | 13094 / 13105 / 23047（0.013094 / 0.013105 / 0.023047） |
| test-144 | 13199 / 13210 / 23127 |
| test-145 | 13141 / 13153 / 23065 |
| test-135 | 13210 / 13221 / 23187 |
| test-136 | 13255 / 13266 / 23219 |
| test-137 | 13241 / 13252 / 23328 |

test-138 `console-cdc.txt`：

```
[    0.013094] CPU features: detected: ARM erratum 1508412 (kernel portion)
[    0.013105] CPU features: detected: Broken broadcast TLBI completion
[    0.023047] CPU features: detected: Hardware dirty bit management on CPU4-7
```

这些行只证明内核**检测到**了这些特性/勘误并打印了出来，**不证明**它们就是后面级联锁死的原因。

---

## 3. test-138 知识库要点

**结论：大部分一致（E3），有两处需要收窄（E2/出入）。**

### 3.1 已证实

路径：`D:\capture\test-138-ftrace-rescue\kernel-kmsg.txt`（救援块为文件末尾）、`console-cdc.txt`。

`stall_ms=600`（kmsg 行 624，约 `0.707148s`）：

```
6,555,707148,-;TB371FC_KDIAG: init cpuhp=205 stall_ms=600 grace_ms=190000 timer_ms=20 selfheal=1 ftrace_dump=1 allfb=6
```

救援头（kmsg 与 cdc 一致；cdc 在这一行之后即进入 4.19 recovery stage1，没有后续 CPU 行）：

```
0,9508,223864230,-;TB371FC_RESCUE: reporter=cpu2 work_cpu=2 usb_irq=164 aff_rc=0 now_ms=223802
```

cdc：`[  223.864230] TB371FC_RESCUE: reporter=cpu2 work_cpu=2 usb_irq=164 aff_rc=0 now_ms=223802`

CPU1（与知识库一致）：

```
0,9511,223864335,-;TB371FC_CPU1: on=1 st=1 age_ms=600 pid=10018 comm=printf pre=0x10000 daif=0x0 pc=change_protection+0x1170/0x1358 lr=change_protection+0x3e0/0x1358
0,9512,223864357,-;TB371FC_BT1: mprotect_fixup+0x248/0x2d8 <- do_mprotect_pkey+0x398/0x44c <- __arm64_sys_mprotect+0x20/0x30 <- invoke_syscall+0x40/0xb8 <- el0_svc_common+0x80/0xd4 <- do_el0_svc+0x1c/0x28
```

按 `now_ms=223802` 与 `age_ms` 反推失响应先后（与知识库 “+40ms / +221ms / +581ms” 一致）：

| CPU | age_ms | comm | 推定失响应（ms） | 相对 CPU1 |
|---|---|---|---|---|
| 1 | 600 | printf | 223202 | 0 |
| 3 | 599 | timeout（用户态 PC） | 223203 | +1ms |
| 5 | 599 | swapper/5 | 223203 | +1ms |
| 0 | 560 | swapper/0 | 223242 | +40ms |
| 7 | 379 | swapper/7 | 223423 | +221ms |
| 4 | 19 | swapper/4 | 223783 | +581ms |
| 6 | 19 | swapper/6 | 223783 | +581ms |
| 2 | 0 | swapper/2（reporter） | 仍存活 | — |

RPMH：`irq_sts=0x00000000 tcs_in_use=0x0 num_tcs=8`。

`FTRACE_DUMP`：kmsg 最后一行是 `0,9526,223864670,-;TB371FC_FTRACE_DUMP_BEGIN`。在 kmsg 与 cdc 中检索 `FTRACE_DUMP_DONE` 均为空。cdc 在 RESCUE 行之后直接出现 `TB371FC-R108-STAGE1` / `kernel: 4.19.325-perf+-recovery-kexec`。

`timebase.json`：`adb_lost.kernel_uptime_s = 233.829`（`cause=snapshot_stall`，相对最后一份 snapshot 外推 `12.687s`）。与知识库 `adb_lost=233.829s` 一致。对应主机时间 `2026-12-01T20:34:46.145Z` = **2026-12-02 04:34:46.145 CST**。这是外推的内核 uptime，不是 kmsg 里的 223.864s。

### 3.2 出入 / 需收窄

1. 日志**没有**绝对 PC `0xffff800080381358`。该地址与当前 vmlinux 的 `+0x1170` 不符（见第 1 节）。
2. 指令级结论不能写成 “PC 落在 `tlbi vale1is` 上”。更准确的是：偏移落在 `dsb ish` 之后的 `nop`（静态反汇编），且同函数另有 vale1is 重复路径。
3. `console-cdc.txt` 并未完整收到 CPU0–7 / RPMH / FTRACE_DUMP_BEGIN；这些在 `kernel-kmsg.txt`。知识库说 “kernel-kmsg.txt 完整收到了” 是对的。

---

## 4. test-144 知识库要点

**结论：部分一致（核心 PC 与时序窗口 E3；“停在 FLT_IN” 和 CPU3 pid 有出入）。**

路径：`D:\capture\test-144-sf-tracepipe\console-cdc.txt` 与 `kernel-kmsg.txt`（内容一致），`stage-poll.txt`。

救援头：

```
[  261.112175] TB371FC_RESCUE: reporter=cpu6 work_cpu=6 usb_irq=164 aff_rc=0 now_ms=261053
```

CPU4（与知识库完全一致）：

```
[  261.112478] TB371FC_CPU4: on=1 st=1 age_ms=560 pid=1161 comm=adsprpcd pre=0x10000 daif=0x0 pc=tlb_flush_mmu_tlbonly+0x418/0x49c lr=unmap_page_range+0x1058/0x109c
[  261.112505] TB371FC_BT4: unmap_page_range+0x1058/0x109c <- unmap_vmas+0x110/0x1b8 <- vms_clear_ptes+0xd0/0x138 <- vms_complete_munmap_vmas+0x98/0x184 <- do_vmi_align_munmap+0x17c/0x1c0 <- __vm_munmap+0x144/0x1fc
```

末面包屑时间戳（知识库 260.47–260.51s 窗口）：

```
TB371FC_CRUMB c=2 ... t_ms=260471.341 tag=FLT_IN pid=12331
TB371FC_CRUMB c=5 ... t_ms=260478.883 tag=FLT_IN pid=12040
TB371FC_CRUMB c=3 ... t_ms=260497.825 tag=FLT_IN pid=1162
```

`CRUMB_DONE` 在 `[  261.113110]`。RPMH `irq_sts=0x0, tcs_in_use=0x0`。

CPU0/1 age_ms=0（idle）；CPU6 age_ms=0，正在 `kallsyms_lookup_buildid`（救援打印自身）；CPU7 age_ms=19，`adbd`。存活核与知识库一致。

`stage-poll.txt` 最后一行：`up=262.97 1527.91 zy=8689 ss=9270 hwc=12342 sf=12032 bc=`，ADB 仍给出进程表，与知识库 “stage-poll 响应至 262.97s” 一致（E3）。

### 4.1 出入

1. **CPU 快照并不等于 “停在 FLT_IN 里”。**
   - CPU2：age_ms=600，**comm=swapper/2**，`pc=arch_local_irq_enable`（idle）。末面包屑才是 `260471.341 FLT_IN pid=12331`。
   - CPU5：age_ms=580，comm=RenderEngine，**用户态 PC** `0xe42efe328ad4`，不是内核 FLT 处理函数。末面包屑是 `260478.883 FLT_IN pid=12040`。
   - CPU3：快照是 **pid=1159** comm=adsprpcd、用户态 PC；末面包屑是 **pid=1162** FLT_IN。知识库写成 “CPU3 adsprpcd FLT_IN” 合并了两个不同 pid。
2. 指令级：PC 是三指令之后的 `b`，不是三指令本身（见第 1 节）。

---

## 5. test-145 知识库要点

**结论：大部分一致（E3），“无 zygote 的 118.5s 停进程命令” 在已有文件中证据不足（E1/E2）；“第 8 块期间触发” 是强推断（E2）。**

路径：`D:\capture\test-145-memsweep-tlb\phase1a-memsweep.txt`、`console-cdc.txt`、`pre185-verify.txt`、`run-manifest.json`。`kernel-kmsg.txt` **没有**救援块，最后内核时间约 `207.659s`（早于级联），救援只出现在 CDC。

### 5.1 内存清扫与块大小

`phase1a-memsweep.txt`：

```
=== PHASE 1A MEMSWEEP START uptime=205.82 1259.71 ===
MemTotal:        7234680 kB
MemFree:         4454780 kB
MemAvailable:    5211392 kB
...
134217728 bytes (128 M) copied, ... 753 / 776 / 731 / 740 / 795 / 771 / 805 M/s
CHUNK 1 OK up=206.15 ...
...
CHUNK 7 OK up=207.63 1268.85 avail=4546972
```

文件在 CHUNK 7 之后结束，**没有** `CHUNK 8 OK`。七块合计 896 MiB。速度范围 731–805 M/s，与知识库一致。初始 `MemFree=4454780`、`MemAvailable=5211392`、第 7 块完结 `207.63s` / `avail=4546972` 均一致。

### 5.2 救援与级联

```
[  208.352017] TB371FC_RESCUE: reporter=cpu0 work_cpu=0 usb_irq=164 aff_rc=0 now_ms=208292
[  208.352670] TB371FC_CPU7: on=1 st=1 age_ms=619 pid=8502 comm=dd pre=0x10000 daif=0x0 pc=0xe615da9213c8 lr=0xe615da921380
[  208.353792] TB371FC_CRUMB c=7 seq=6077972 t_ms=207686.529 tag=SYS_IN pid=8502 a0=66 a1=__arm64_sys_writev+0x0/0x2c
[  208.353860] TB371FC_CRUMB_DONE
[  208.806786] init: Control message: Could not find 'aidl/activity' ...
```

其后 cdc 进入 `TB371FC-R108-STAGE1` / `kernel: 4.19.325-perf+-recovery-kexec`。最后一条 6.18 行是 `208.806786`，与知识库 “CPU0/1/3 存活至 208.806s 后 WDT 复位” 一致（E3）。

按 `now_ms=208292`：

| CPU | age_ms | 快照 comm / pc | 末面包屑 |
|---|---|---|---|
| 7 | 619 | dd，用户态 PC（syscall 的 pt_regs 用户地址，属预期） | `207686.529 SYS_IN writev pid=8502` |
| 2 | 579 | swapper/2 idle | `207717.833 FLT_IN pid=8507` |
| 5 | 579 | swapper/5 idle | `207727.707 FLT_IN pid=1036` |
| 6 | 579 | swapper/6 idle | `207726.583 FLT_IN pid=8508` |
| 4 | 499 | swapper/4 idle | `207793.531 FLT_IN pid=384` |
| 1 | 19 | adsprpcd，`__mem_cgroup_charge` ← `do_anonymous_page` | 救援时仍有心跳 |
| 3 | 19 | swapper/3 idle | 仍有心跳 |
| 0 | 0 | swapper/0，reporter | 仍有心跳 |

“先死的是 CPU7 上的 dd，末面包屑 `SYS_IN __arm64_sys_writev`” 成立（E3）。“随后多核 FLT_IN” 对**末面包屑**成立，但对**救援时 PC** 不成立：CPU2/4/5/6 快照已在 idle，不是停在缺页处理函数里。

CHUNK 7 完于 `207.63s`，CPU7 末次活动约 `207.686s`，救援 `208.353s`。与 “刚过 896 MiB 的第 8 个 128 MiB 块期间锁死” **时序吻合**，但脚本没有写下 “CHUNK 8 START”。这是强推断（E2），不是脚本明文。

### 5.3 “无 zygote”

- `pre185-verify.txt` 的 `BACKLIGHT_AND_PIDS_PRE`：`pids: sf= ba= hwc= ss=` 均为空。
- 救援快照中没有 zygote / system_server / RenderEngine / surfaceflinger；先死进程是 `dd`。
- `events.jsonl`、`pre185-verify.txt`、`phase1a-memsweep.txt` 中**没有** “118.5s 停 zygote” 的命令记录或事件。该精确时刻在现有材料中 **证据不足（E0/E1）**。
- 镜像确为 142 的 `90c06b2f...`（run-manifest，E3）。cmdline 含 `cpuidle.off=1`、`panic=10`（pre185）。

---

## 6. test-135/136/137：NMI 停核与 panic= 时间差

### 6.1 “SMP: failed to stop secondary CPUs” / panic 原文

**结论：在指定采集文件中证据不足（E0）。**

对 test-135/136 的 `kernel-kmsg.txt` 与 `console-cdc.txt` 检索 `failed to stop secondary`、`Kernel panic`、`TB371FC_PANIC`、`FAST_STALL`、`TB371FC_FAST`，均无命中（test-135 kmsg 里只有启动期 `Pseudo-NMIs enabled`、`NMI watchdog: Enabled`，以及显示心跳 `TB371FC_HB`）。

test-135 最后一条 kmsg 约 `238.467845s`（仍是 servicemanager / init 常规输出），与知识库所称冻结时刻 `238.457s` 非常接近，之后采集中断。没有 NMI 回溯或 panic 横幅文本。这些内容若只出现在屏幕上，则不在本批日志里，离线无法核到 E3。

test-136 最后 kmsg 约 `239.401s`（仍在 `starting service 'vendor.ims_rtp_daemon'`）。cdc 在此之后还有：

```
[  239.480372] [drm:dpu_encoder_frame_done_timeout:2730] TB371FC_FDT cpu=5 enc=33 busy=0x1 cnt=0
[  239.480402] [drm:dpu_encoder_frame_done_timeout:2732] [dpu error]enc33 frame done timeout
[  239.480431] [drm:msm_disp_snapshot_capture_state:154] TB371FC_SNAP step=dsi idx=0
```

随后即 `TB371FC-R108-STAGE1`。知识库 “CPU5 在 239.480s 仍存活并报 enc33 … -> TB371FC_SNAP” **一致（E3）**。同样没有 panic 原文。

test-137 有完整救援（E3），无 `SMP: failed to stop` 字样。CPU0 打印了 `TB371FC_RESCUE_DONE`。快照（`now_ms=223775`）：

```
CPU4 age=1219 comm=system_server 用户态 PC
CPU6 age=1219 comm=adbd 用户态 PC
CPU5 age=1179 swapper/5
CPU3 age=1139 swapper/3
CPU2 age=1039 swapper/2
CPU7 age=419  swapper/7
CPU1 age=79   swapper/1
CPU0 age=0    reporter
```

相对 CPU4/6，C5 约 +40ms、C3 约 +80ms、C2 约 +180ms、C7 约 +800ms、C1 约 +1140ms，与知识库阶梯一致（E3）。`aff_rc=0`、RPMH 清零也在日志中（先前已用 findstr 取到救援块）。

### 6.2 panic=15 vs panic=30 的 fail→usbF 重测

**结论：间隔数值一致（E3）；“这 100% 证明当时执行了 panic()” 证据不足（最多 E2）。**

cmdline：test-135 为 `panic=15`，test-136 为 `panic=30`，test-137 为 `panic=10`（均在各自 `kernel-kmsg.txt` 的 Kernel command line 行，E3）。

主机事件定义（由 test-136/137 反推，再用 test-135 验证，三者闭合）：

- **fail** = 第一次 `snapshot_failing`（adb shell exit 124）
- **usbF** = 6.18 gadget（`android_usb` / `TB371FC-LINUX618-DIAG`）变为 `usb_absent`
- **st1** = `r108_stage1`（`TB371FC-R108-STAGE1`）重新枚举

| 测试 | panic= | fail（UTC） | usbF（UTC） | st1（UTC） | fail→usbF | usbF→st1 | fail→st1 | 对应 CST（UTC+8） |
|---|---|---|---|---|---|---|---|---|
| 135 | 15 | 19:34:12.722 | 19:34:30.301 | 19:34:48.144 | **17.579s** | 17.843s | 35.422s | fail 03:34:12.722 / usbF 03:34:30.301 / st1 03:34:48.144 |
| 136 | 30 | 19:51:21.039 | 19:51:52.305 | 19:52:10.195 | **31.266s** | 17.890s | 49.156s | fail 03:51:21.039 / usbF 03:51:52.305 / st1 03:52:10.195 |
| 137 | 10 | 20:16:59.991 | 20:17:34.100 | 20:17:51.882 | **34.109s** | 17.782s | 51.891s | fail 04:16:59.991 / usbF 04:17:34.100 / st1 04:17:51.882 |

知识库：test-136 把 fail→usbF 从 17.58s（panic=15）拉到 **31.27s**，fail→st1=49.16s。与上表 17.579 / 31.266 / 49.156 **一致**。test-137 的 34.11s / 17.78s 同样一致。

这些是**主机 USB/ADB 事件间隔**，不是内核日志里的 `panic()` 或 `SMP: failed to stop`。间隔随 `panic=` 从 15 拉长到 30，与 “复位路径经过 `panic_timeout`” **相容**，但本批 135/136 日志没有 panic 原文，不能把证据升到 “100% 证实每轮确已执行 panic()”。test-137 的 34.11s 明显长于 `panic=10`，说明该间隔还受其他因素影响（例如救援后仍运行了一段时间、或 WDT 窗口），不宜把 fail→usbF 单点等同于 `panic=` 秒数。

test-135 在 st1 之后还于 `19:36:02.285Z`（03:36:02.285 CST）丢掉 stage1，并于 `19:36:06.316Z`（03:36:06.316 CST）枚举 `HA1W0JA3 fastboot`。若误把这次更晚的 USB 掉线当作 usbF，会得到完全不同的间隔。知识库的 17.58s 用的是**第一次** 6.18 gadget 消失，不是这次 fastboot 切换。

---

## 7. 与知识库的出入清单

1. **绝对地址 `0xffff800080381358`：** 日志中没有；在当前 vmlinux 上不是 `change_protection+0x1170`，而是 `+0x7f0` 的 `ldur`。
2. **“两处都命中 `mov w8, wzr; tlbi vale1is, x8; dsb ish`”：** test-144 的 PC 是该序列之后 4 字节的 `b`；test-138 的 `+0x1170` 静态反汇编是 `dsb ish` 后的 `nop`，该三指令在同函数更后面的路径上。知识库对 138 写的 “紧邻 dsb ish / vae1is / aside1is / 二次失效” 比 “vale1is 三指令命中” 更准确。
3. **test-144 “CPU2/3/5 停在 FLT_IN”：** 只对末面包屑成立。CPU2 快照是 idle；CPU5 是用户态 PC；CPU3 快照 pid=1159，面包屑 pid=1162。
4. **test-145 “CPU2/5/6/4 停在 FLT_IN”：** 同样只对末面包屑成立，快照多为 swapper idle。
5. **test-145 “118.5s 停 zygote”：** 现有 events/pre185/phase1a 无该命令记录。救援现场没有 zygote/SF，但 118.5s 这一刻本身未在材料中出现。
6. **test-145 “第 8 块期间”：** 脚本只写到 CHUNK 7 OK，第 8 块开始是时序推断。
7. **test-138 cdc 完整收到 CPU 块与 FTRACE_DUMP_BEGIN：** 实际只有 RESCUE 一行；完整块在 kmsg。
8. **“SMP: failed to stop secondary CPUs” 与 panic 原文：** 在 135/136/137 指定日志中找不到。屏幕横幅或未采集通道不在本材料内。
9. **“100% 证实 panic() 已执行”：** fail→usbF 随 panic=15→30 从 17.579s 变为 31.266s 可以独立重现，但这是主机侧 USB 间隔；135/136 无 panic 文本。不宜上修知识库的证据等级。
10. **test-137 fail→usbF=34.11s（panic=10）** 长于 panic 秒数，说明该间隔不能单独当作 panic_timeout 的读数。

---

## 8. 证据不足与阻塞

- 缺少 test-138 当时的 vmlinux/System.map/objdump 存档；当前 vmlinux 是 05:35 CST 的 142 树。
- 没有运行时 alternative 补丁后的指令字节，138 的 `+0x1170` 在实机上是否已变成跳转到 vale1is 路径，无法关闭。
- 没有进入 `D:\capture\test-146-pfn-probe`，也没有对物理页/LLCC 拓扑做结论（留给方向 1）。
- test-145 停 zygote 的操作记录不在已列出的采集文件中。
- test-135/136 的 NMI 停核失败字句与 panic 横幅不在 cdc/kmsg；若存在，应在未入库的拍屏或其他通道。
- `pre185-verify.txt` 不能当作早期 CPU features 的来源。

本笔记不给出根因，只固定上述可核对事实与出入。
