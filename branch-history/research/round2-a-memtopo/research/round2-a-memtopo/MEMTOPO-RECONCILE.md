# SM8250 物理内存拓扑对账（4.19 Stage-1 vs ACK 6.18.65）

- 冻结基线：`origin/review/offline-round1` 头提交 **`940efa9d5d4163015e8dab2f9ab87f1dfbc1ff32`**（核对于 2026-12-02 09:19 CST，与任务给定 SHA 一致，当时未再前进）。
- 本文件只做离线对账，**不宣称根因**，离线最高证据等级为 **E3**（事实核对），假说不超过 **E2**。
- 对照用 `memory-audit.json` 取自冻结树 `host-work/outputs-raw/tb371fc-linux618-tianma-20261128/memory-audit.json`（与同目录 adreno 副本字节级相同）：`usable_bytes=7702966272`（= **7522428 KiB**），`memory_source=runtime_fdt_and_iomem`，`kexec_mem_min=0xa4000000`，`kexec_mem_max_inclusive=0xae1fffff`。runtime DTB SHA `28d75a33434590abad69ec9a5cf3d627492ade0d07c079f9cc8b230440db26d3`，iomem SHA `df115f7f66491efac1476721e4ba2c350b7f884deb749c349152226b9bf48cf0`。仓库中没有 `r108-iomem.txt` / `r108-runtime.dtb` 原件。

## 1. 原厂 4.19 Stage-1：6075MB 与 mem16–mem19

来源：`D:\capture\test-145-memsweep-tlb\console-cdc.txt` 与 `test-140-mem5g\console-cdc.txt`（Stage-1 段，内核 `4.19.325-perf+-recovery-kexec`）。同一行因 CDC 回放/多次启动会出现重复，下文只引用唯一语义。

> `[    0.000000] Memory limit set/overridden to 6075MB`

> `[    0.000000] Memory: 5365320K/5959360K available (26110K kernel code, 3112K rwdata, 12852K rodata, 6144K init, 9900K bss, 237688K reserved, 356352K cma-reserved)`

> `[    0.472837]`（test-145）/ `[    0.499364]`（test-140）`mem-offline: Added memory blocks ranging from mem16 - mem19`

核对结论：

- **E3**：6075MB 限制与 mem-offline 添加 mem16–mem19 两句均真实存在于本轮 Stage-1 日志，不是知识库转写错误。
- 4.19 `Memory:` 总量是 **5959360K ≈ 5819.7 MiB**，小于 6075 MiB（6220800 KiB），差额 261440 KiB。本轮 CDC **没有** 4.19 `Early memory node ranges`，无法把 6075MB 精确闭合到某一物理截止地址。
- `Memory:` 打印在 `0.000000`，`mem-offline` 在 `~0.47s`。因此 5959360K **很可能尚未计入** 随后登记的 mem16–mem19。本轮未找到 “Added memory blocks” 之后的第二份 4.19 `Memory:` 行。
- 若把 mem16–mem19 按 4×512 MiB = 2097152K 直接加到 5959360K，得到 8056512K，比 6.18 的 7522428K 多 534084K。**不能**把 4.19 初始总量简单写成“6.18 总量减 2 GiB”。
- Stage-1 还打印 `OF: reserved mem: OVERLAP DETECTED!`，以及一批动态 `shared-dma-pool` / `removed-dma-pool` 节点名（见第 3 节）。重叠双方的地址本轮没有成对打印。

## 2. 6.18.65 可用银行与 audit JSON 尾部 4×512 MiB

来源：`D:\capture\test-145-memsweep-tlb\kernel-kmsg.txt`（`Linux version 6.18.65-tb371fc-android16-firststage`）。

> `Memory: 7187852K/7522428K available (..., 294648K reserved, 32768K cma-reserved)`

> `cma: Reserved 32 MiB at 0x00000000e8000000`

> `NUMA: Faking a node at [mem 0x0000000080600000-0x000000027fffffff]`

`7522428K` 与 `memory-audit.json` 的 `usable_bytes=7702966272` **精确相等（E3）**。test-145 Early memory（inclusive）与 audit 的 end-exclusive 19 段一一对应：

| # | 起始 | 结束（含） | 尺寸 | 备注 |
|---|---|---|---|---|
| 1 | 0x80600000 | 0x806fffff | 1 MiB | |
| 2 | 0x80894000 | 0x808fffff | 432 KiB | |
| 3 | 0x85e00000 | 0x861fffff | 4 MiB | |
| 4 | 0x8681c000 | 0x868fffff | 912 KiB | |
| 5 | 0x90500000 | 0x9bffffff | 187 MiB | |
| 6 | 0x9e400000 | 0xa27fffff | 68 MiB | 内含 ramoops 1 MiB |
| 7 | 0xa2e00000 | 0xaed43fff | 191.27 MiB | 含 kexec 窗与 6.18 内核映像 |
| 8 | 0xaee32000 | 0xaef44fff | 1.07 MiB | |
| 9 | 0xaffff000 | 0xafffffff | 4 KiB | |
| 10 | 0xb0080000 | 0xbbafefff | 186.99 MiB | |
| 11 | 0xc0000000 | 0xe9ffffff | 672 MiB | 含 CMA 32 MiB @0xe8000000 |
| 12 | 0xffc20000 | 0x1f8bfffff | 3983.88 MiB | test-140 截到 0x1edbf8fff |
| 13 | 0x1f9a00000 | 0x1f9beffff | 1984 KiB | 高端碎片 |
| 14 | 0x1ffa00000 | 0x1ffa25fff | 152 KiB | 高端碎片 |
| 15 | 0x1ffbef000 | 0x1ffbf0fff | 8 KiB | 高端碎片 |
| 16–19 | 0x200000000 | 0x27fffffff | 4×512 MiB = 2 GiB | Early memory 合并打印为一段；audit 拆成四段 |

6.18 分区：

> `DMA [mem 0x80600000-0xffffffff]`；`DMA32 empty`；`Normal [mem 0x100000000-0x27fffffff]`（test-145）

test-140（`mem=5120M`）相同 DMA/DMA32，Normal 截为 `[mem 0x100000000-0x1edbf8fff]`（E3）。

## 3. 洞区与 no-map：对齐和遗漏

完整逐段表见 `RESERVED-HOLE-MAP.tsv`。这里只列对迭代最有用的点。

### 3.1 固定 no-map：多数地址在 6.18 仍被挖洞，且多数有 OF 行

`evidence/los23/local-test-017-l3/reserved-memory-audit.txt` 给出的 4.19 固定 no-map（hyp / xbl_aop / reserved@80860000 / smem / removed_region / 全部 pil_* / cdsp_secure_heap）在 test-145 6.18 `OF: reserved mem: ... nomap ... memory@<addr>` 中都能对上，且都不在 Early memory 内（E3）。6.18 节点名被扁平化为 `memory@addr`，没有保留 OEM 名。

### 3.2 6.18 OF 未打印、但内存节点仍留洞的区域（“遗漏 no-map 节点”，不是把该页变成系统 RAM）

| 区间 | 4.19 | 6.18 Early memory | 6.18 OF reserved 行 |
|---|---|---|---|
| 0x80880000–0x80893fff（80 KiB） | `res_xbl_uefi_log_region@80880000` removed-dma-pool / no-map | 洞（下一银行 0x80894000） | **未打印** |
| 0x9c000000–0x9e3fffff（8 MiB） | splash / rdump / dfps，**mapped** 而非 no-map | 洞 | **未打印** |
| 0xb0000000–0xb007ffff（512 KiB） | `boot_log_region` no-map | 洞 | **未打印** |
| 0xffc00000–0xffc1ffff（128 KiB） | `mailbox_region` no-map（audit 实测） | 洞 | **未打印** |

判断（E2/E3）：这些物理页 **不会** 进入 6.18 buddy（Early memory 未包含）。风险是“内核/调试映射或设备树语义不完整”，而不是 test-145 的 `dd` 会直接写到这些洞里。splash 在 4.19 本就不是 no-map。

### 3.3 高端洞（0x1f8c00000 以上，不含 4×512 MiB 银行）

0x1f8c00000–0x1f9a00000（14 MiB）、0x1f9bf0000–0x1ffa00000（约 96 MiB）、0x1ffa26000–0x1ffbef000、0x1ffbf1000–0x200000000：6.18 与 audit 均列为洞。本轮没有 iomem 原件点名所有者（E0）。test-140 因 `mem=5120M` 整段不可见。

### 3.4 kexec 窗 0xa4000000–0xae1fffff **不是** 遗漏 no-map

它落在可用银行 7 内部。test-140 `/proc/iomem` 显示此处为 Kernel code / Kernel data。这是普通 kexec 装载范围，运行中的 6.18 正在使用它。

### 3.5 ZONE_DMA / CMA / LLCC 属性差

- **ZONE**：6.18 `ZONE_DMA` = 全部 &lt;4 GiB 可用 RAM；`ZONE_DMA32` 空；`ZONE_NORMAL` = 0x100000000 以上（含 mem16–19 候选的 2 GiB）。4.19 本轮无 Zone 行，不能对 4.19 分区做 E3 对照。
- **CMA**：4.19 **356352K = 348 MiB** cma-reserved，基址未知（E0）。6.18 **32768K = 32 MiB @ 0xe8000000**（E3）。test-140 iomem 在同一银行内还有 `0xe4000000–0xe9ffffff reserved`（96 MiB），大于 32 MiB CMA，说明另有 reserved，所有者未点名。
- **4.19 动态 shared-dma-pool**（`linux,cma`、`qseecom_region`、`secure_display_region`、`cnss_wlan_region`、`adsp/cdsp/sdsp_region` 等）在 Stage-1 有节点名，**没有地址**。若其中某些页在 6.18 被算进 Early memory，就会变成普通 RAM；本轮无法关闭该缺口。
- **LLCC**：只在 6.18 iomem 看到控制器 MMIO（0x09200000 一带），不是 DRAM bank。未见 LLCC 作为内存节点/carve-out 的对账材料。

## 4. 与 test-140 / test-145 的对齐（摘要）

细节与引文见 `TEST-140-145-CROSSCHECK.md`。

- test-140 `mem=5120M` 把 Early memory 最高段截在 **0x00000001edbf8fff**，`Memory: 4949632K/5242880K`，Normal 区截在同一地址。切掉的不只是知识库所说的 `0x1f8c00000–0x280000000`（约 2.1 GiB），还包括银行 12 的尾巴 **0x1edbf9000–0x1f8c00000（176.03 MiB）** 以及中间洞/碎片。可用总量减少 2279548K，与 7522428K−5242880K 一致（E3）。
- 因此：“已排除只是高位物理内存越界”这一排除，对 **≥0x1edbf9000**（含全部 mem16–19 候选银行）成立；对 **0x1edbf9000 以下** 的页不成立。
- test-145 在完整 19 银行（含 0x200000000–0x27fffffff）下，无 zygote 时写到第 8 个 128 MiB 块期间锁死。日志 **没有 PFN/物理地址**，不能把第 8 块对齐到某一洞、kexec 窗或 mem16–19。
- 6.18 的 zonelist 通常从 Normal 落到 DMA。存在“新页优先来自 ≥0x100000000，甚至来自 0x200000000+”的机制假说（E1），必须由带 PFN 的实验（如正在进行的 test-146）检验，不得当成已证实。

## 5. 不能写成根因的事项

- 未证实 6.18 漏挖了某一块 **会进入 buddy** 的 no-map 区。
- 未证实 mem16–19 在 4.19/kexec 时处于掉电或自刷新，也未证实 6.18 因缺少 mem-offline 而踩了掉电银行；且 test-140 已反证该 2 GiB 不是必要触发范围。
- 4.19 vs 6.18 的 CMA 体量差、部分 OF 节点缺失、4.19 动态池地址未知，是真实差异，但还不是根因。
