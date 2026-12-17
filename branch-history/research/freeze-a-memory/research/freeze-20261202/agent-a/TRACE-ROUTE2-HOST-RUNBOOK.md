# 主执行端操作说明（路线二）

本文件给主执行端。离线研究 Agent **不执行**这些步骤，不争抢设备，不 adb / fastboot / 刷机 / 重启。

冻结镜像与命令行基线保持与当前自然锁死实验一致（test-123/132 一类）。阶段 2A **不要更换内核 Image**。不要把本说明里的可选 2B 补丁合进 `review/offline-round1`。

时区：汇报一律用 Asia/Shanghai（UTC+8）。

## 0. 成功标准

主机在 USB `android_usb`（`TB371FC-LINUX618-DIAG`）消失之前，已经把有限范围 ftrace（及可选 route2 环）写到 `D:\capture\<tag>\`。事后能根据最后未配对 ENTRY 指出函数，再用该次 Image 的 `System.map`/`vmlinux` 符号化。若仍然没有断连前记录，视为采集失败，而不是“没有内核路径”。

## 1. 阶段 2A（默认，最小可执行，不换内核）

### 1.1 准备（可与现有采集并行）

1. 复用当前 recovery/Image（例如 test-132 的 `recoverySha256=c60e648ad56c749f226d2e19e6cf61cbcda6be029b980b715e2506d4227ab1e6`，或主执行端正在用的同等基线）。**不要**顺手再改 `panic=` / `hardlockup_panic`（test-132 已是双变量，不能再混）。
2. 把本目录的 `scripts/route2-enable-trace.sh` 和 `scripts/route2-host-drain.ps1` 放到主机可访问处（例如 `D:\capture\route2\`）。
3. 继续使用现有 `run-test-082.ps1` 采集 CDC、events、usb-timeline、adb snapshots。路线二是**增加**一路持续读取，不是替换。

### 1.2 开机后、拉起 zygote 之前启用追踪

在已有 pre185 / 停 zygote 稳态窗口（约 `115s` 之后、`ctl.start zygote` 之前）用 adb（端口 **5038**）执行：

```text
adb -P 5038 wait-for-device
adb -P 5038 push route2-enable-trace.sh /data/local/tmp/route2-enable-trace.sh
adb -P 5038 shell sh /data/local/tmp/route2-enable-trace.sh enable
adb -P 5038 shell sh /data/local/tmp/route2-enable-trace.sh status
```

脚本必须确认：`current_tracer` 为 `nop`，未启用 `function`/`function_graph`，`buffer_size_kb=64`，`overwrite` 为 1，已打开的事件仅为白名单。

### 1.3 扰动对照（必须先做一次）

在 **test-125 类**条件（停 `zygote`/`zygote_secondary`，SF+BootAnim 存活场景）下启用 2A，观察至少 60–90 秒：

- `TB371FC_HB` 继续跳动，`fdt` 不增加；
- 主机 `route2-trace.pipe` 持续增长但 `lost` 可接受（见脚本打印的 `tracing/trace_stat` 或 header lost 字段）；
- 设备不掉 CDC、不提前复位。

若对照中出现新的死锁或心跳停止：立即 `route2-enable-trace.sh disable`，收紧或去掉 `sched_switch`，不要进入自然锁死实验。

### 1.4 主机持续抽空（zygote 启动前就启动）

在 Windows 主机上启动：

```text
powershell -NoProfile -File D:\capture\route2\route2-host-drain.ps1 -Tag test-NNN -AdbPort 5038
```

然后才 `ctl.start zygote`（或走与 test-127 相同的干净启动）。抽空进程必须一直跑到 USB 断开之后数秒，再自行退出。

输出应包括：

- `D:\capture\<tag>\route2-trace.pipe`（或 `.bin/.txt`）
- `D:\capture\<tag>\route2-drain.log`（开始/结束 UTC+8 时间戳、adb 退出原因、字节数）

### 1.5 自然锁死一次之后的只读分析（仍不刷机）

1. 记录 USB `android_usb` 消失时间、Stage-1 再现时间、CDC 最后一行、kmsg 最后一行（UTC+8）。
2. 在 `route2-trace.pipe` 末尾查找最后 200 条事件；标出未配对的 binder ioctl/txn、未完成的 clone/memfd、最后的 `sched_switch`。
3. 若有未配对项，用**该次运行的** `System.map`/`vmlinux` 符号化（2A 事件名已是函数/事件名；2B 用 `ev_id` 表）。
4. 没有 pipe 或 pipe 在断连前 1 秒就停了：先修采集，不要据此写根因。

## 2. 阶段 2B（可选，另编，不改冻结分支）

仅当 2A 在存活对照下无扰动、但自然锁死窗口仍看不清 SCM/FastRPC/ashmem/console 时使用。

1. 在独立工作树对 ACK 源码打上 `patches/0001-tb371fc-route2-bounded-ring.patch`，并按 `TRACE-ROUTE2-PROBES.tsv` 的 2B 行在对应函数 ENTRY/EXIT 调用 `tb371fc_r2_enter`/`tb371fc_r2_exit`（补丁内含环、debugfs、Kconfig 与示例挂钩说明）。
2. 使用 `kconfig-diag-route2.fragment`（只加 `CONFIG_TB371FC_ROUTE2=y` 一类开关），不要顺手打开 KASAN/KFENCE（会严重改变时序）。
3. 打包为独立 tag（例如 `test-13x-route2`），保留与 2A 相同的 cmdline（除必要的 debugfs 挂载）。
4. 主机抽空增加 `snap` 通道：每 50–100 ms 读 `/sys/kernel/debug/tb371fc_route2/snap`。
5. 禁止把该补丁推到 `review/offline-round1` / `main` / `exp/linux618-source-rebuild`。

## 3. 明确不要做的事

- 不要开 `function_graph`、`function`、无过滤的 `raw_syscalls:sys_enter`、`preemptirq`、`timer`、`sched_stat_*`。
- 不要为每个 ENTRY 打 `pr_info`/`trace_printk`。
- 不要在同一轮同时改 panic 参数、maxcpus、HAL 集合和 trace 集合。
- 不要在本实验里刷 UFS 或改 SID/IOMMU 策略。
- 不要假设 test-132 的 9.77 秒已经证明 `panic()`；那是未单变量验证的时序线索。

## 4. 最小可执行方案摘要

**现在就能做的最小闭环：** 不换内核 → 在停 zygote 的稳态用 `route2-enable-trace.sh enable` → 先做 60s 存活对照 → 主机启动 `route2-host-drain.ps1` → 再干净启动 zygote → 用现有采集等自然锁死 → 从 `route2-trace.pipe` 末尾还原最后未完成路径。
