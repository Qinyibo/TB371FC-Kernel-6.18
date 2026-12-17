# 路线二设计说明：断连前成对 ENTRY/EXIT 记录

状态：设计与可执行方案。本 Agent **不操作设备、不换内核基线、不 adb/fastboot/刷机/重启**。  
冻结：`review/offline-round1` @ `4cd07760643fa2b2f81080e48fafc86558267db7`。  
源码行号对照 WSL ACK 树：`/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a`。

## 1. 问题与缺口

多轮对照（test-119..132）把自然硬锁死锁在 `zygote` 拉起 `system_server` 之后的短窗口，但 **CDC/kmsg 在锁死时已经无法打出 hardlockup/NMI/调用栈**。test-121b 甚至在硬件复位前约 28 秒内零检测输出。因此仅靠同步 `printk` 或锁死后的 console 是不够的。

本回合复核 test-132（`D:\capture\test-132-clean-cmdline-panic`，Asia/Shanghai）：

- 命令行与 pre185 确认 `panic=1`、`/proc/sys/kernel/hardlockup_panic=1`、`softlockup_panic=1`（与历史 `panic=10` **同时改了两项，非单变量**）。
- 末段 kmsg（约 `198.89–199.10s`）可见 `system_server (pid=8519)` 查询 `IPowerStats`/`IStats`/`IMemtrack`/`ISystemSuspend`/`IPower`/`ILights`；`199.460s` 仍有 `TB371FC_HB cpu=3 commit=238 fdone=495 fdt=0 gmu=9`；其后没有 `Kernel panic` / `Watchdog bark` / hardlockup 检测器文本。
- kmsg 中仅有的两处 `Call trace`（约 `105.24s`）是 `gs_close+0xf8/0x22c` → `tty_release`，**不是**自然锁死栈。
- 主机事件（UTC+8）：`android_usb` 于 `2026-12-02 02:45:44.538` 消失，`console_detached` 于 `02:45:44.819`，`console_attached` 于 `02:45:54.585`，Stage-1 `TB371FC-R108-STAGE1` 于 `02:45:54.647` 再现。`console_detached` → `console_attached` = **9.766 秒**，与“约 9.77 秒”线索相符。这只说明 USB 控制台侧在约 9.77 秒后回到 Stage-1，**不能单独证明内核执行了 `panic()`**。

最高目标：在 USB/adb 断连之前，把“最后进入且尚未退出”的内核路径记录已经抽到主机上，以便对照 `vmlinux`/`System.map` 还原函数。

## 2. 分阶段（先不换基线）

### 阶段 2A（默认，最小可执行，不重编内核）

在现用 test-123/132 镜像上，只打开**已有** ftrace 事件（`current_tracer=nop`，**禁止 `function_graph` / `function` 全局追踪**），由主机持续读取 `/sys/kernel/tracing/trace_pipe`。事件集合与过滤器见 `scripts/route2-enable-trace.sh`。

优点：不改变内核代码路径与故障基线；开销低于插桩补丁。  
限制：SCM / FastRPC / ashmem shim / `console_unlock` / `rpmh_write` 缺少成对且可过滤的现成事件，2A 只能看到邻近的 binder/syscall/sched/cgroup 上下文。

### 阶段 2B（可选，另编诊断内核，不改冻结分支）

增加一个 **lockless 每 CPU 环形缓冲** + debugfs 快照，只在优先路径的函数入口/出口写 32 字节记录，**禁止每事件 `printk`**。现有 `TB371FC_HB` 最多附带一行水位（`r2_seq`/`r2_lost`/`r2_open=N`），2 秒一次，不做逐条转储。补丁见 `patches/0001-tb371fc-route2-bounded-ring.patch`。主执行端若采用，应在独立工作树构建，不合并冻结分支。

## 3. 为何选这些路径

选择依据是 test-125 排除纯显示/SF/Adreno 根因，以及 test-126..132 锁死都发生在 `system_server` 启动过程（ServiceManager / HAL / 进程与 fd 生命周期），而不是已排除的存储、温控、多核 IPI、单一 Power/Lights HAL 调用。

| 路径 | 选中理由 | 主要风险（若只开事件、不加过滤） |
|---|---|---|
| Binder | SS 启动期几乎所有 HAL/AMS 交互都走 binder；成对 `ioctl`/`command`/`return` 已存在 | 事件量大，必须按 comm/pid 过滤 |
| fork/clone | zygote 派生 SS 与后续进程；`kernel_clone`/`copy_process` 是生命周期边界 | 低频，开销可接受 |
| mmap/memfd/shmem | SS 图形与 ashmem 兼容层；shim 语义差异是内存候选，但未证实 | `mmap` 可能偏多，只跟踪 memfd/ashmem 与 SS |
| cgroup/task profile | Android 启动会迁徙进程到 cpuset/stune；错误迁移可表现为“假死” | 低频 |
| scheduler | 需要知道锁死前谁在跑、谁被唤醒 | **禁止**挂钩 `__schedule`/`try_to_wake_up`；只用已过滤的 `sched_switch`/`sched_waking` |
| SCM/FastRPC | SS/HAL 初始化常进入 SMC/DSP；CPU 卡在固件里时 printk 全无 | 现成 trace 不足，2B 才插成对探针 |
| RPMh/genpd/clock | 电源域与时钟在 HAL 启动时变化；clk 路径极热 | **禁止**挂钩通用 `clk_enable/disable`；2A 不用 clk 事件，2B 只记 `rpmh_write*` 与 genpd power on/off |
| USB DWC3/gadget | 断连本身是取证窗口；需区分“gadget 主动断开/中断风暴”与“CPU 已死、主机看到掉端口” | 只在 disconnect/suspend/irq 摘要上取样，不在每次 ISR 打日志 |
| printk/console | 若锁发生在 `console_unlock`/`console_flush_all`，会解释“无栈输出” | 探针必须可重入、绝不能再调用 printk |

不把显示/DPU 作为路线二主探针：test-125 已在全速 60 FPS 下存活。它们仍留在内存候选文档里。

## 4. 有界与成对规则

1. **成对**：同一路径使用偶数 `ev_id` 表示 ENTRY、`ev_id+1` 表示 EXIT。记录含 `ktime_ns`、`cpu`、`pid`、`tgid`、`a0/a1`（ioctl cmd、scm fn、fd、size 等）。断连后在主机侧扫描“有 ENTER 无 EXIT”的序列，得到未返回函数。
2. **有界缓冲**：
   - 2A：`buffer_size_kb=64`（每 CPU，8 核合计约 512 KiB），`overwrite=1`（主机落后时丢旧事件并靠 `lost` 计数发现，而不是卡住被追踪路径）。
   - 2B：每 CPU 256 条 × 32 字节 = 8 KiB，8 核共 64 KiB；另提供只读 snapshot（不消费）供低速 poll。
3. **过滤**：默认只跟踪 `zygote`、`system_server`、`Binder:*`、`servicemanager`、`hwservicemanager`、`adsprpcd`、`cdsprpcd`。不启用 `raw_syscalls` 的泛 `ioctl`/`futex`。
4. **禁止**：`function` / `function_graph` 全局追踪；每事件同步 `printk`/`trace_printk` 刷屏；`overwrite=0`（可能反压到业务路径）；在 `__schedule`、`try_to_wake_up`、`clk_enable`、`vprintk_emit` 热路径上加自定义钩子。

## 5. 主机如何在断连前读到记录

核心原则：记录必须在 gadget/adb 死亡前已经到达主机内存或主机文件。锁死后再读设备无效。

推荐并行三通道（均只读）：

1. **主通道（2A）**：主机在 zygote 启动前就开始 `adb exec-out 'cat /sys/kernel/tracing/trace_pipe'`，写入 `D:\capture\<tag>\route2-trace.pipe`。这是已验证采集栈上最容易加的一路。adb 可能比 USB 端口稍早或稍后失效（test-132 中 `adb_lost` 在 `02:45:27.757`，USB 断开在 `02:45:44.538`），因此不能只靠 adb。
2. **并通道**：现有 CDC 采集继续跑，但**不要**把 per-event 记录打到 console。2B 若启用，`TB371FC_HB` 仅附加水位，避免时序扰动。
3. **2B debugfs**：主机以 50–100 ms 周期 `adb exec-out 'cat /sys/kernel/debug/tb371fc_route2/snap'`（十六进制快照，约 1 KiB 量级）。即使最后一次 poll 距断连几十毫秒，环形缓冲里仍留有最后若干条 ENTRY；理想情况是主通道已经抽走了更完整的序列。

`scripts/route2-host-drain.ps1` 按上述方式写好，供主执行端挂入现有 `run-test-082.ps1` 采集流程，而不是另起一套刷机步骤。

## 6. 如何避免扰动时序

- 默认 2A，不换 Image、不改 cmdline 里与故障相关的变量（除 trace 开关以外）。不要同时再改 `panic=` / `hardlockup_panic`（避免重蹈 test-132 双变量）。
- 事件子集小、有 comm 过滤、缓冲有上限、overwrite=1。
- 自定义记录只用 `local_clock()`/`ktime_get()` + 每 CPU 无锁写入；关抢占或用 `cmpxchg` 写头指针，不取自旋锁。
- 不在探针里做分配、不唤醒、不访问用户页、不打印。
- 先在“停 zygote 的稳态”（test-125 类，已知可存活）跑一遍 2A，确认开销与丢失率，再进入自然锁死窗口。这是**证伪扰动**的步骤。

## 7. 成功标准与证伪

成功（仍不是根因结论）：断连前主机文件中最后 N 条记录能指出 1–2 个未配对 ENTRY，并用 `System.map`/`vmlinux` 还原到具体函数。  
证伪路线二本身：同一套 2A 在 test-125 类存活场景下引起新的锁死或明显掉帧/心跳中断 → 收紧过滤或放弃该事件。  
证伪某条路径：该路径在锁死前总是成对退出，而未配对项稳定落在另一条路径。
