from pathlib import Path

def human(n):
    if n >= (1 << 30) and n % (1 << 30) == 0:
        return f"{n // (1 << 30)} GiB"
    if n >= (1 << 20) and n % (1 << 20) == 0:
        return f"{n // (1 << 20)} MiB"
    if n >= (1 << 20):
        return f"{n / (1 << 20):.2f} MiB"
    if n % (1 << 10) == 0:
        return f"{n // (1 << 10)} KiB"
    return f"{n} B"

rows = []

def add(start, end_excl, source, attrs, nomap, trel, ev, counter, notes=""):
    n = end_excl - start
    rows.append([
        f"0x{start:x}",
        f"0x{end_excl-1:x}",
        f"0x{end_excl:x}",
        str(n),
        human(n),
        source,
        attrs,
        nomap,
        trel,
        ev,
        counter,
        notes,
    ])

E3 = "E3"
# hyp
add(0x80000000, 0x80600000,
    "4.19 reserved-memory-audit hyp_region@80000000; test-145 kmsg OF memory@80000000",
    "no-map / hyp; 6.18 OF nomap non-reusable 6144 KiB",
    "yes",
    "不在 Early memory，不会被 tmpfs 清扫",
    E3,
    "无反证表明 6.18 把它纳入 buddy")
add(0x80600000, 0x80700000,
    "memory-audit.json bank1; test-145/140 Early memory",
    "System RAM",
    "no",
    "test-140 保留；test-145 可能分配但无 PFN",
    E3, "无")
add(0x80700000, 0x80860000,
    "4.19 xbl_aop_region@80700000; 6.18 OF memory@80700000",
    "no-map", "yes", "非可用页", E3, "无")
add(0x80860000, 0x80880000,
    "4.19 reserved-memory@80860000; 6.18 OF memory@80860000",
    "no-map", "yes", "非可用页", E3, "无")
add(0x80880000, 0x80894000,
    "4.19 Stage-1 console + audit: res_xbl_uefi_log_region@80880000 removed-dma-pool no-map; 6.18 Early memory 从 0x80894000 恢复 RAM，但 test-145 kmsg OF reserved 列表未打印该节点",
    "4.19 no-map; 6.18 洞仍在、OF 节点缺失",
    "4.19 yes; 6.18 OF 未打印",
    "非 buddy。这是遗漏 OF/no-map 节点，不是把该页当成系统 RAM",
    "E3(4.19 节点与洞边界); E2(6.18 缺 OF 行)",
    "缺 OF 行不等于会分配该物理页")
add(0x80894000, 0x80900000,
    "memory-audit bank2; Early memory", "System RAM", "no",
    "test-140 保留；无 PFN", E3, "无")
add(0x80900000, 0x80b00000,
    "4.19 smem_region@80900000; 6.18 OF memory@80900000",
    "no-map", "yes", "非可用页", E3, "无")
add(0x80b00000, 0x85e00000,
    "4.19 removed_region@80b00000; 6.18 OF memory@80b00000",
    "no-map", "yes", "非可用页", E3, "无")
add(0x85e00000, 0x86200000,
    "memory-audit bank3; Early memory", "System RAM", "no",
    "test-140 保留；无 PFN", E3, "无")
for s, e, name in [
    (0x86200000, 0x86700000, "pil_camera_region@86200000"),
    (0x86700000, 0x86800000, "pil_wlan_fw_region@86700000"),
    (0x86800000, 0x86810000, "pil_ipa_fw_region@86800000"),
    (0x86810000, 0x8681a000, "pil_ipa_gsi_region@86810000"),
    (0x8681a000, 0x8681c000, "pil_gpu_region@8681a000"),
]:
    add(s, e, f"4.19 {name}; 6.18 OF memory@{s:x}", "no-map", "yes", "非可用页", E3, "无")
add(0x8681c000, 0x86900000,
    "memory-audit bank4; Early memory", "System RAM", "no",
    "test-140 保留；无 PFN", E3, "无")
for s, e, name in [
    (0x86900000, 0x86e00000, "pil_npu_region@86900000"),
    (0x86e00000, 0x87300000, "pil_video_region@86e00000"),
    (0x87300000, 0x87800000, "pil_cvp_region@87300000"),
    (0x87800000, 0x88c00000, "pil_cdsp_region@87800000"),
    (0x88c00000, 0x8a100000, "pil_slpi_region@88c00000"),
    (0x8a100000, 0x8be00000, "pil_adsp_region@8a100000"),
    (0x8be00000, 0x8bf00000, "pil_spss_region@8be00000"),
    (0x8bf00000, 0x90500000, "cdsp_secure_heap@8bf00000"),
]:
    add(s, e, f"4.19 {name}; 6.18 OF memory@{s:x}", "no-map", "yes", "非可用页", E3, "无")
add(0x90500000, 0x9c000000,
    "memory-audit bank5; Early memory", "System RAM", "no",
    "test-140 保留；无 PFN", E3, "无")
add(0x9c000000, 0x9e400000,
    "4.19 audit: cont_splash@9c000000 mapped 0x9c000000-0x9e300000, disp_rdump 0x9c000000-0x9c800000, dfps 0x9e300000-0x9e400000 (mapped, 非 no-map)。6.18 Early memory 留洞，kmsg OF 未打印这些节点",
    "4.19 mapped reserved; 6.18 洞保留但 OF 未打印",
    "4.19 no (mapped); 6.18 OF 未打印",
    "非 buddy。test-145 停 zygote 且未拉 SF 仍锁死，削弱必须经过 splash 扫描才能触发的说法",
    "E3(洞边界与 4.19 审计); E2(6.18 缺 OF 行)",
    "缺 OF 不等于 6.18 会把该段当系统 RAM")
add(0x9e400000, 0xa2800000,
    "memory-audit bank6; Early memory; 6.18 OF ramoops@9e400000 0x9e400000-0x9e4fffff map non-reusable; test-140 iomem 同段 reserved",
    "System RAM + ACK 新增 1 MiB ramoops (非 no-map)",
    "ramoops: no (map non-reusable)",
    "test-140 仍包含；不能解释 896 MiB 清扫阈值",
    E3, "无")
add(0xa2800000, 0xa2e00000,
    "memory-audit 洞。4.19 动态 OEM 节点(mem_dump/sp/user_contig/qseecom 等)在 audit 中仅标 mapped、本轮无独立地址，不能指定此洞所有者",
    "洞 / 所有者未证实",
    "未知",
    "非 6.18 buddy",
    "E2(洞存在); E0(所有者)",
    "不得写成已证实的 TZ/QSEE 区间")
add(0xa2e00000, 0xaed44000,
    "memory-audit bank7; Early memory; kexec 窗 kexec_mem_min=0xa4000000 .. kexec_mem_max_inclusive=0xae1fffff 落在此银行内。test-140 iomem: Kernel code 0xa4000000-0xa651ffff, Kernel data 0xa67f0000-0xa6faffff, 以及两段 reserved",
    "System RAM。kexec 窗是普通 RAM，不是 no-map 保留区；6.18 内核映像位于此窗",
    "no",
    "test-140 未截到这里。禁止把该窗写成 crashkernel 或遗漏 no-map",
    E3,
    "运行中的 6.18 正在使用该窗，不能假设可作 crash kexec 装载区")
add(0xaed44000, 0xaee32000,
    "memory-audit 洞；本轮 OF/iomem 未点名",
    "洞 / 所有者未知", "未知", "非 buddy",
    "E2(洞存在); E0(所有者)", "无点名日志")
add(0xaee32000, 0xaef45000,
    "memory-audit bank8; Early memory", "System RAM", "no",
    "test-140 保留；无 PFN", E3, "无")
add(0xaef45000, 0xaffff000,
    "memory-audit 洞；所有者未点名", "洞 / 所有者未知", "未知", "非 buddy",
    "E2; E0(所有者)", "无点名")
add(0xaffff000, 0xb0000000,
    "memory-audit bank9; Early memory", "System RAM", "no",
    "test-140 保留", E3, "无")
add(0xb0000000, 0xb0080000,
    "4.19 boot_log_region@0 no-map 0xb0000000-0xb0080000; 6.18 Early memory 留洞，kmsg OF 未打印该节点",
    "4.19 no-map; 6.18 洞保留但 OF 未打印",
    "4.19 yes; 6.18 OF 未打印",
    "非 buddy",
    "E3(4.19+洞); E2(6.18 缺 OF)",
    "缺 OF 不等于会分配")
add(0xb0080000, 0xbbaff000,
    "memory-audit bank10; Early memory", "System RAM", "no",
    "test-140 保留；无 PFN", E3, "无")
add(0xbbaff000, 0xc0000000,
    "memory-audit 洞；所有者未点名（可能与 4.19 动态池有关，地址未独立核实）",
    "洞 / 所有者未知", "未知", "非 buddy",
    "E2; E0(所有者)", "无点名")
add(0xc0000000, 0xea000000,
    "memory-audit bank11; Early memory 0xc0000000-0xe9ffffff。6.18 kmsg: cma Reserved 32 MiB at 0xe8000000。test-140 iomem: 0xe4000000-0xe9ffffff reserved (96 MiB)。4.19 Memory 行 356352K cma-reserved (348 MiB)，CDC 无 4.19 CMA 基址",
    "System RAM + 6.18 CMA 32MiB@0xe8000000；iomem 另见 96MiB reserved。4.19 CMA 体量大得多且基址未知",
    "CMA/reserved 非 no-map",
    "test-140 仍包含该银行。CMA 体量差异是已证实的属性差，但不能证明 test-145 第 8 块写到了该区间",
    "E3(6.18 CMA 基址/大小、iomem 96MiB、4.19 CMA 大小); E0(4.19 CMA 基址)",
    "4.19 动态 shared-dma-pool 地址未还原，不能关闭“6.18 是否把原池页当普通 RAM”")
add(0xea000000, 0xffc00000,
    "memory-audit 洞；所有者未点名", "洞 / 所有者未知", "未知", "非 buddy",
    "E2; E0(所有者)", "无点名")
add(0xffc00000, 0xffc20000,
    "4.19 audit: mailbox_region no-map 实测 0xffc00000-0xffc20000; 6.18 Early memory 从 0xffc20000 开始，kmsg OF 未打印 mailbox 节点",
    "4.19 no-map; 6.18 洞保留但 OF 未打印",
    "4.19 yes; 6.18 OF 未打印",
    "非 buddy",
    "E3(4.19+洞); E2(6.18 缺 OF)",
    "缺 OF 不等于会分配")
add(0xffc20000, 0x1f8c00000,
    "memory-audit bank12; test-145 Early memory 0xffc20000-0x1f8bfffff。test-140 被 mem=5120M 截成 0xffc20000-0x1edbf8fff。test-140 iomem 在截断末尾有多段未点名 reserved（0x1e5940000 起至 0x1edbf8fff）",
    "System RAM，高端含未点名 reserved",
    "银行本身 no；内部 reserved 未点名",
    "test-140 切掉 0x1edbf9000-0x1f8c00000 约 176 MiB 以及其后全部。test-145 拥有完整银行。第 8 块是否落入：无 PFN，不得猜",
    E3,
    "test-140 仍锁死，排除‘只是 0x1f8c00000 以上越界’；但 0x1edbf9000-0x1f8c00000 在 test-140 也被切掉，不能用 test-140 排除这 176 MiB 尾巴")
add(0x1f8c00000, 0x1f9a00000,
    "memory-audit 洞。test-140 mem=5120M 整段不可见。本轮仓库无 r108-iomem 原件，所有者未点名",
    "洞（生成 audit 时已从 usable 扣除，4.19 iomem 侧应为 reserved 或非 RAM）",
    "未知",
    "test-140 已避开；6.18 Early memory 未包含，不会被 buddy 分配",
    "E2(洞存在); E0(所有者)",
    "不得写成已证实 TZ/XPU 区")
add(0x1f9a00000, 0x1f9bf0000,
    "memory-audit bank13; test-145 Early memory", "System RAM 高端碎片", "no",
    "test-140 已避开（>0x1edbf8fff）。test-145 可能分配，无 PFN",
    E3, "test-140 排除‘必须碰到此段才锁死’")
add(0x1f9bf0000, 0x1ffa00000,
    "memory-audit 洞；所有者未点名", "洞 / 所有者未知", "未知",
    "test-140 已避开；非 buddy", "E2; E0(所有者)", "无点名")
add(0x1ffa00000, 0x1ffa26000,
    "memory-audit bank14; test-145 Early memory", "System RAM 高端碎片", "no",
    "test-140 已避开；无 PFN", E3, "test-140 排除必须碰到此段")
add(0x1ffa26000, 0x1ffbef000,
    "memory-audit 洞；所有者未点名", "洞 / 所有者未知", "未知",
    "test-140 已避开；非 buddy", "E2; E0(所有者)", "无点名")
add(0x1ffbef000, 0x1ffbf1000,
    "memory-audit bank15; test-145 Early memory", "System RAM 高端碎片", "no",
    "test-140 已避开；无 PFN", E3, "test-140 排除必须碰到此段")
add(0x1ffbf1000, 0x200000000,
    "memory-audit 洞（至 4x512MiB 银行之前）；所有者未点名",
    "洞 / 所有者未知", "未知",
    "test-140 已避开；非 buddy", "E2; E0(所有者)", "无点名")
add(0x200000000, 0x220000000,
    "memory-audit bank16; test-145 Early memory 合并记录为 0x200000000-0x27fffffff。4.19 Stage-1: mem-offline Added memory blocks ranging from mem16 - mem19。尺寸 512 MiB 与惯例 512MiB/块一致，对应关系为强对照但日志未打印每块物理基址",
    "6.18: 普通 System RAM，位于 ZONE_NORMAL。4.19: mem-offline 可下线块（是否已下线/自刷新：本轮无后续 mem-offline 日志）",
    "no",
    "test-140 mem=5120M 整段不可见，但仍锁死，故不能把本段当成该类硬锁死的必要物理范围。test-145 若 zonelist 偏好 Normal，第 8 块有可能来自高端（含本段），但无 PFN，不得当成已对齐",
    "E3(6.18 银行存在与 2GiB 合并范围); E2(与 mem16-19 的块号/512MiB 对应)",
    "test-140 反证‘必须碰到 mem16-19 才锁死’；本轮无 4.19 块基址打印，也无 6.18 下线/自刷新状态")
add(0x220000000, 0x240000000,
    "memory-audit bank17; 同 mem16-19 对照", "同上", "no",
    "同上", "E3/E2 同上", "同上（test-140 反证必要性）")
add(0x240000000, 0x260000000,
    "memory-audit bank18; 同 mem16-19 对照", "同上", "no",
    "同上", "E3/E2 同上", "同上")
add(0x260000000, 0x280000000,
    "memory-audit bank19; 同 mem16-19 对照。6.18 NUMA fake node 结束于 0x27fffffff",
    "同上", "no", "同上", "E3/E2 同上", "同上")

# LLCC MMIO (not DRAM)
add(0x09200000, 0x09650000,
    "test-140 pre185 iomem: 0x09200000-0x0964ffff system-cache-controller llcc*_base / llcc_broadcast_base（寄存器窗，非 DRAM bank）",
    "MMIO / LLCC 控制器，不是可用物理内存属性",
    "n/a",
    "与 test-145 清扫的物理页无直接包含关系",
    "E3(6.18 iomem)",
    "未比较 4.19 vs 6.18 的 LLCC DRAM carve-out，因为本轮未见 LLCC 作为内存节点出现")

header = [
    "start_incl", "end_incl", "end_excl", "size_bytes", "size_human",
    "source_4.19_6.18_log", "attributes", "no_map",
    "test140_cutoff_or_test145_sweep", "evidence_level", "counterevidence", "notes",
]
out = Path("/workspace/research/round2-a-memtopo/RESERVED-HOLE-MAP.tsv")
lines = ["\t".join(header)]
for r in rows:
    lines.append("\t".join(r))
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"rows={len(rows)} path={out}")
# sanity: usable banks sum
usable = 0
for r in rows:
    if r[6].startswith("System RAM") or r[6].startswith("System RAM") or "System RAM" in r[6] and "洞" not in r[5]:
        # count by attribute starting
        pass
# better: known banks only
banks = [
    (0x80600000, 0x80700000), (0x80894000, 0x80900000), (0x85e00000, 0x86200000),
    (0x8681c000, 0x86900000), (0x90500000, 0x9c000000), (0x9e400000, 0xa2800000),
    (0xa2e00000, 0xaed44000), (0xaee32000, 0xaef45000), (0xaffff000, 0xb0000000),
    (0xb0080000, 0xbbaff000), (0xc0000000, 0xea000000), (0xffc20000, 0x1f8c00000),
    (0x1f9a00000, 0x1f9bf0000), (0x1ffa00000, 0x1ffa26000), (0x1ffbef000, 0x1ffbf1000),
    (0x200000000, 0x220000000), (0x220000000, 0x240000000), (0x240000000, 0x260000000),
    (0x260000000, 0x280000000),
]
s = sum(e-st for st,e in banks)
print("usable_bytes", s, "expected", 7702966272, "match", s == 7702966272)
# test-140 last bank size
cut = 0x1edbf9000 - 0xffc20000
full12 = 0x1f8c00000 - 0xffc20000
print("bank12 full", human(full12), "test140 truncated bank12", human(cut), "removed tail", human(full12-cut))
print("removed from 0x1edbf9000 to 0x280000000", human(0x280000000-0x1edbf9000))
# 5120M vs 6.18
print("6.18 total KiB", 7702966272//1024, "minus 5120MiB KiB", 7702966272//1024 - 5120*1024)
