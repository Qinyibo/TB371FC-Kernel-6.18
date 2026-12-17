# 内存安全与 DMA/MMU 审计（候选，非根因）

冻结：`Qinyibo/TB371FC-Kernel-Evolution` `review/offline-round1` @ `4cd07760643fa2b2f81080e48fafc86558267db7`（本回合核对仍为远端分支头）。  
离线最高证据等级：**E3 仅针对触发条件**（`system_server` 启动后出现静默硬锁死）；**针对具体内存破坏函数最高 E2，未证实根因**。禁止 E4/E5。

本阶段主交付是路线二（见 `TRACE-ROUTE2-DESIGN.md`）。下文记录内存/DMA 候选与明确缺口，避免把候选写成结论。

## 1. 结论摘要

**不能给出根因。** 离线日志没有自然硬锁死的可符号化调用栈，因此不能把 UAF、double free、SMMU 越界或 ashmem/memfd 语义差异指定为故障函数。

已核实的观察（E3，触发条件，不是函数级根因）：

- test-125 停 `zygote` 后，SF + BootAnim + Adreno 全速 60 FPS 可存活（知识库与目录存在可对读）。
- test-126..131 在 `system_server` 启动过程中反复静默硬锁死，已排除存储并发、温控、空闲内存、大核、跨核 IPI/CSD、11 个非核心 vendor HAL、以及 `enc33` 作为充要条件（test-124 无 enc33 仍死）。
- 这些观察把窗口放在 SS 启动，**不能**推出是哪一种内存破坏，也不能排除 SMC/FastRPC/锁路径卡死。

test-132（必须纳入，Asia/Shanghai）：

- 镜像 `recoverySha256=c60e648ad56c749f226d2e19e6cf61cbcda6be029b980b715e2506d4227ab1e6`，cmdline 为 `panic=1` 且 pre185 确认 `hardlockup_panic=1`、`softlockup_panic=1`。相对历史 `panic=10` 是**双变量**，未单变量验证。
- kmsg 末段约 `198.89–199.10s`：`system_server` pid `8519` 查询 `IPowerStats`/`IStats`/`IMemtrack`/`ISystemSuspend`/`IPower`/`ILights`；`199.460s` 仍有 `TB371FC_HB ... fdt=0`；**无** `Kernel panic`、无 hardlockup 检测器文本、无 UAF/KASAN/SMMU fault。
- 仅有的 `Call trace`（约 `105.24s`）是 `gs_close` → `tty_release`，不是锁死栈。
- 主机侧 `console_detached` `2026-12-02 02:45:44.819` 到 `console_attached` `02:45:54.585` 间隔 **9.766 秒**，随后 Stage-1 `TB371FC-R108-STAGE1` 再现。该时序与“约 9.77 秒”线索一致，**只说明断连到 Stage-1 的间隔缩短，不能证实 `panic()` 已执行**。

因此：内存破坏仍是**候选机制**之一（因为延迟 hardlockup 可以来自更早的堆/页/DMA 损坏），但本回合没有把它提升为根因。

## 2. 日志覆盖

已清点 `D:\capture` 中 test-113、test-119..131 以及 **test-132-clean-cmdline-panic**（含 aux/img）。巨型原始日志未写入交付目录；摘录在 `_scratch/`。

注意：`console-cdc.txt` 混有 OEM recovery（`panic=0 maxcpus=1`）与 6.18 段，以及锁死后的 Stage-1 重开（test-132 CDC `reopens=4`）。不能把 CDC 里的 `Call trace`/`SMMU` 计数直接当成 6.18 锁死证据。test-126-live 目录本身缺 `kernel-kmsg.txt`/`console-cdc.txt`（可能只留在知识库描述中）。

test-113 作为历史参考：当时存在 `enc33`/`frame done timeout` 以及托管分配 Oops（`drmm_kzalloc` 配 `kfree`），已由 113 修复（现树 `dpu_kms_halt_legacy_scanout` 使用 `drmm_kfree`，见 WSL 源码 `dpu_kms.c:1174–1234`）。**不要假设后续锁死与 test-113 同类。**

## 3. 前 5 个可疑函数（按证据，均为候选）

| 序 | 函数 | 路径:行号 | 等级 | 触发条件 | 反证 |
|---|---|---|---|---|---|
| 1 | `qcom_scm_call` / `__scm_smc_do_quirk` | `drivers/firmware/qcom/qcom_scm.c:312` / `qcom_scm-smc.c:41` | E2 | SS 启动查 Power/Memtrack 等 HAL 时可能进入 SMC；若 CPU 停在固件中，则与“无栈、无 NMI 输出”相容 | 无栈证明进入了 SMC；也可能是别的关中断死循环。需路线二成对记录证伪 |
| 2 | `fastrpc_internal_invoke` / `fastrpc_device_ioctl` | `drivers/misc/fastrpc.c:1215` / `:2141` | E2 | SS/HAL 初始化常访问 ADSP/CDSP；卡住时同样无 console | 无 FastRPC 报错或超时日志；test-131 停了部分 HAL 仍死。需成对 ENTRY/EXIT |
| 3 | `binder_transaction` / `binder_thread_read` | `drivers/android/binder.c:3277` / `:4982` | E2 | 窗口内 SS 经 binder 查服务；未完成 txn 可表现为用户态停顿，若再关中断/等锁则像硬锁 | 仅 binder 阻塞通常不会让 `TB371FC_HB` 与 USB 同时死（199.46s 心跳仍在）。更像是随后某条内核路径 |
| 4 | `memfd_ashmem_shim_ioctl` | `mm/memfd-ashmem-shim.c:107` | E1 | test-120 已修 SS 缺 ashmem 的崩溃；shim 与 pin/size 语义差异仍可能造成延迟损坏 | 120 之后无 `Failed to create ashmem`、无 UAF/双释放日志。不能当根因 |
| 5 | `dpu_kms_halt_legacy_scanout` 残留 / splash `framebuffer@9c000000` | `drivers/gpu/drm/msm/disp/dpu1/dpu_kms.c:1174`；保留内存见 `RESERVED-MEMORY-DIFF.md` | E1 | 历史 SMMU fault 的 IOVA 落在 `0x9c000000–0x9c78c000`；错误 `no-map` 或生命周期混用可延迟发作 | 109 后 SMMU fault 为 0；test-125 显示/GPU 全速存活。与当前 SS 窗口不符 |

## 4. 明确缺口

1. **没有自然锁死调用栈**，因此无法用 `vmlinux`/`System.map` 还原故障函数。这是当前最高优先级缺口，由路线二补采集，而不是再猜根因。
2. test-132 的 panic 时序不是单变量结果。
3. ACK 源码树中无 `*tb371fc*.dts*`；设备保留内存以补丁/打包 DTB 及一份 2026-11-28 的 `kexec-memory.dtsi` 为准，可能与当前刷机 DTB 有漂移，对比见保留内存文档。
4. 现用 `.config` 未开 KASAN/KFENCE/`SLUB_DEBUG_ON`/`INIT_ON_ALLOC`。未开这些不能反推“没有堆损坏”。也不建议作为路线二的第一步（时序扰动太大）。

## 5. 源码访问情况

- GitHub `cursor-github` 只读：冻结分支头与 `4cd0776` 一致；知识库、补丁列表、cmdline 已读。
- Windows 机 `PC-20261110AJFF`（`3ac47cff-bd4a-41ca-af50-fe719bf9ae5f`）`D:\capture` 可读；Mac 机未使用。
- WSL `Ubuntu-24.04`：ACK 源码与 `out/`（含 `vmlinux`/`System.map`）存在。本回合只读检索，未改树。启动过已停止的发行版以便只读访问。
