# test-132 时间轴与替代假设（独立重建）

- 审计角色：Agent F。对照轮与 test-133 用同一套端点定义，不沿用他人摘要中的 9.77 s / 16.9–17.3 s 作为自己的测量值。
- 时钟：下文墙钟为 **Asia/Shanghai (UTC+8)**，由日志 UTC 换算。间隔优先用 `usb-timeline.jsonl` 的 `host_monotonic_ns`。客体 uptime 来自 snapshots / kmsg / pre185。采样间隔必须写进误差。文件 mtime 不用作事件时刻。
- 主材料：`D:\capture\test-132-clean-cmdline-panic\` 与 `-aux`。对照见第 4 节。test-133 见 `TEST-133-EMPTY-RAMOOPS-HYPOTHESES.md`（主攻在那里，本文件只引用与间隔有关的部分）。

## 1. 采集与 cmdline（test-132）

`run-manifest.json`：`startedLocal=2026-12-02T02:40:59.1630815+08:00`，计划 420 s，`postLossSeconds=90`，adb 端口 5038。firststage.img SHA-256=`c60e648ad56c749f226d2e19e6cf61cbcda6be029b980b715e2506d4227ab1e6`。

`events.jsonl`：`capture_started` 于 02:40:55.413，`usb_interval=0.2`。本审计对 `usb-timeline.jsonl` 2219 个间隔的独立统计：min 110 / p50 203 / p95 234 / max 329 ms，backend=`pnputil`，`sample_failed=false`。辅助 `usb-monitor.jsonl`（`get-pnpdevice`）样本间隔 min 690 / p50 757 / p95 864 / max 941 ms，不得与主时间线混成同一个 9.77 s。

`pre185-verify.txt`（uptime=115.39）cmdline 与 sysctl（摘录已核对）：

- cmdline：`panic=1`，`sysctl.kernel.hardlockup_panic=1`，`sysctl.kernel.softlockup_panic=1`，`sysctl.kernel.panic_on_rcu_stall=1`，`nmi_watchdog=1`，`irqchip.gicv3_pseudo_nmi=1`，`audit=0`，`qcom_wdt.arm_at_probe=1`，`watchdog.open_timeout=1120`，`cpuidle.off=1`，`cpufreq.off=1`，`tb371fc_dsi_delay_ms=180000` 等。
- sysctl：`panic=1`，`hardlockup_panic=1`，`softlockup_panic=1`，`watchdog_thresh=3`，`nmi_watchdog=1`，`soft_watchdog=1`，`panic_on_rcu_stall=1`，`rcu_cpu_stall_timeout=5`。
- watchdog0：`state=active`，`timeout=30`，`pretimeout=8`，`pretimeout_governor=panic`，`bootstatus=0`。预检时 `wdt_bark` 各 CPU 为 0。
- 当时 `/sys/fs/pstore` 为 `total 0`。这是本轮 Android 启动后、自然失联前的状态，不能解释失联之后的内存。

相对已取出完整 cmdline 的 panic=10 轮（test-121b / 123 / 124 / 128），本轮不但改了 panic 与 lockup_panic，还去掉了 `nohz=off`、`csdlock_debug=1`、`trace_event=...`、`trace_buf_size=32K`。这是实验设计问题，不是小节。

`timebase.json` 仅拟合到失联前那次 Android 启动：`boot_id=0556da12-5f88-4b79-8d48-e379d0ac5124`，60 个样本，`slope≈1.00016`，`residual_max_s≈0.029`，`first_uptime=107.1` @ 02:43:43.866，`last_uptime=198.35` @ 02:45:15.085。

## 2. 独立重建的时间轴

### 2.1 计划启动（Fastboot → Stage-1 → 6.18）

| 事件 | 时刻 (CST) | 来源（usb-timeline 除非另标） |
| --- | --- | --- |
| 采集开始，已在 Fastboot（VID_18D1/PID_D00D） | 02:40:55.819（events 开始于 02:40:55.413） | L1；events `usb_present` |
| Fastboot 消失 | 02:41:01.882 | L30 |
| 首次 Stage-1（VID_1D6B/PID_0104 `TB371FC-R108-STAGE1`，COM3） | 02:41:20.069 | L118 |
| Stage-1 控制台出现 4.19.325-perf+-recovery-kexec，PON=Hard Reset+'cold' boot / PS_HOLD | 02:41:23.475 起 | `console-chunks.jsonl` idx1；`console-cdc.txt` |
| Stage-1 离开 | 02:41:57.647 | L298 |
| DIAG PID_0104 `TB371FC-LINUX618-DIAG` 出现（COM7） | 02:41:58.241 | L301 |
| 6.18 注册 ramoops，`TB371FC_PSTORE_BEGIN status=mounted` 且块内无记录文件 | 02:41:58.882 | `console-chunks` idx302，COM7 |
| 小工具切到 PID_0106（中途 reconfigure，不是崩溃） | 02:43:42.350–02:43:42.757 | L797–L799，COM7→COM8 |

Stage-1 控制台中同一组 PON 文案约每 5 s 重复一次，不得计为多次冷启动。

### 2.2 自然失联窗口

| 事件 | 时刻 / uptime | 来源 |
| --- | --- | --- |
| 最后一次成功 snapshot | 02:45:15.085，uptime=198.35，boot_id=0556da12… | `snapshots.jsonl` 第 60 条，exit 0 |
| 首次 snapshot 超时 | 02:45:16.663，exit 124，“command timed out” | 第 61 条；之后连续失败至 02:45:40.850（共 7 次） |
| 最后一条 kmsg | uptime=199.906116，`init: ... started service 'vendor.netmgrd'` | `kernel-kmsg.txt` 最后一行，共 7631 行，起始 uptime 97.025 |
| 控制台最后一块（COM8，181+106 字节级） | 02:45:16.850 | `console-chunks` idx694 |
| 此后控制台间隙 | 41.204 s，直到 02:45:58.054 在 COM3 恢复 | idx695，已是下一轮 Stage-1 日志突发 |

最后一次记录到的 watchdog0 成功 pet 在 kmsg：`pings_ok=[watchdog0@191.011326]`（WDT 诊断行 up=195.71）。之后 kmsg 在 199.91 结束，不能排除 191 之后还有未记录的 pet，也不得把 191 当成咬狗计时的已证实起点。用 timebase 粗略映射：uptime 191.011 约对应 02:45:07.7；若再无 pet 且 timeout=30，理论咬狗约 02:45:37.7，比 USB 最后仍在（02:45:44.335）早约 6.6 s——**只是与 timeout=30 相容的算术，不是 E3 因果**。

kmsg 在 up=191.80 时 `zygote=running bootanim=running`（此前长时间 `zygote=restarting`）。最后 30 行仍是普通 init/servicemanager 活动，没有 panic、hardlockup、softlockup、wdt_bark、NMI backtrace。`console-cdc.txt` 中 `Kernel panic` 计数为 0。由于 CDC 在 02:45:16.850 已停，这些“没有”只覆盖到该时刻。

### 2.3 USB 断开到 Stage-1（本轮主测量）

`usb-timeline.jsonl`：

| 端点 | 行号 | 时刻 (CST) | host_monotonic_ns |
| --- | --- | --- | --- |
| 最后 DIAG 仍在（PID_0106，COM8） | L1382 | 02:45:44.335 | 10183031000000 |
| 接口空、COM8 仍在 | L1383 | 02:45:44.522 | 10183218000000 |
| 完全 absent（无接口无 COM） | L1385 | 02:45:44.944 | 10183640000000 |
| 仍为 absent 的最后一样本 | L1430 | 02:45:54.397 | 10193093000000 |
| 首次 Stage-1（COM3） | L1431 | 02:45:54.632 | 10193328000000 |

单调时钟间隔：

- last present → first Stage-1 = **10.297 s**
- first gone（接口空）→ first Stage-1 = **10.110 s**
- fully absent → first Stage-1 = **9.688 s**
- 掉落窗口（L1382→L1383）= 187 ms；Stage-1 出现窗口（L1430→L1431）= 235 ms

若定义掉落 ∈ (02:45:44.335, 02:45:44.522]，Stage-1 ∈ (02:45:54.397, 02:45:54.632]，则真间隔 ∈ (**9.875 s, 10.297 s**]。若掉落上界改用完全 absent 02:45:44.944，下界可放到约 9.453 s。

辅助监视器：首次 absent 样本 02:45:45.030，首次 Stage-1 样本 02:45:54.780，差 **9.749 s**，采样约 750 ms。历史声称 **9.77 s** 更接近监视器或 fully-absent 点估计，**不是**主时间线 last-present 点估计。本审计报告 10.297 s（last present→S1）并给出窗口，不把 9.77 s 当成自己的测量。

控制台在 02:45:58.054 才于 COM3 恢复（Stage-1 已出现约 3.42 s），先涌出缓冲日志。其后 Stage-1 持续到 02:47:08.944，Fastboot 于 02:47:12.882 出现。第二段 Stage-1 的 PON 文案为 Hard Reset + 'cold' boot / PS_HOLD（内核时间戳 0.607014 一组，与第一段 0.513283 一组可区分），同样不能直接读成 DDR 清零。采集于 02:48:38.960 因 `post_loss_elapsed` 结束。本轮失联后没有再进 6.18，因此没有失联后的 `TB371FC_PSTORE_*` 块。

## 3. USB 枚举误差（必须和间隔一起报）

- 主时间线不是瞬时事件：每个边沿都有一个采样间隔宽的不确定度（p50 203 ms，个别达 329 ms）。
- “仍在”是下界（该时刻小工具还在），“首次空”是上界（已经看不见）。COM 口残存（L1383–L1384）说明主机侧接口与 COM 并不同一瞬变，选用不同端点会差约 0.4 s。
- 辅助监视器更粗，单独使用会把 test-132 读成约 9.75 s，并把对照轮压到接近历史 16.9–17.3 s 的区间——这可能是声称值来源，但与主时间线不是同一尺子。
- Stage-1 的 USB 出现早于主机打开 COM3 约 3.4 s（本轮）。若有人用控制台第一行当 Stage-1 时刻，会系统性加长间隔。
- ADB 断流（02:45:16.6 起）不是 USB 掉落，也不是复位时刻。

## 4. 对照轮（同一把尺子）

只统计“一段 DIAG 之后经过超过数秒的 absent，再出现 Stage-1”的失联循环（忽略启动过程中 PID_0104→0106 那种亚秒级 reconfigure）。

| 轮次 | cmdline 中 panic=（已核到的） | last present→S1 (s) | first gone→S1 | fully absent→S1 | hang→drop 约（成功 snapshot→last present，s） |
| --- | --- | --- | --- | --- | --- |
| test-120 | 本轮小文件未取到 cmdline | 18.094 | 17.875 | 17.485 | 30.156 |
| test-121b | 10 | 17.969 | 17.719 | 17.547 | 29.750 |
| test-123-60hz | 10（pre185 有 thresh=3 等） | 18.234 | 18.016 | 17.391 | 48.094（本轮 hang 窗口更长，须单独看） |
| test-124-nobootanim | 10 | 18.093 | 17.890 | 17.453 | 30.000 |
| test-127-clean-zygote | pre185 未打印完整 cmdline；watchdog0=30/8/panic | 18.110 | 17.907 | 17.453 | 29.750 |
| test-128-maxcpus4 | 10，另有 maxcpus=4 | 18.094 | 17.907 | 17.485 | 17.031（控制台间隙算法在本轮可能不可靠，仅供参考） |
| test-130-live-hal-bisect | pre185 未打印完整 cmdline；WDT 30/8/panic | 18.109 | 17.890 | 17.468 | 27.422 |
| test-131-stop11hals-boot | 同上 | 18.234 | 18.015 | 17.625 | 36.531 |
| **test-132** | **1 + lockup_panic=1，且 clean 掉 trace/nohz** | **10.297** | **10.110** | **9.688** | **29.250** |
| test-133-warm-ramoops | 1 + lockup_panic=1 + reboot=w + log_buf_len=4M | 18.078 | 17.875 | 17.468 | 18.500 |
| test-129-maxcpus1 | 未取到完整 cmdline | 48.328 | 48.109 | 47.719 | （慢启动/单核，不纳入 18 s 簇） |

panic=10 簇（last present→S1）= **17.969–18.234 s**。test-132 明显在簇外。test-133 回到簇内。历史声称 16.9–17.3 s 偏短，不作为本审计的对照中心值。

特别重要：

- test-132 的 **hang→drop 仍是 29.25 s**，与多数 panic=10 轮的 27–30 s 同类，并不像 `panic=1` 在挂死之后 1 s 就复位。
- test-133 的 hang→drop 缩短到 18.5 s，但 drop→S1 却回到 18.08 s。两轮都是 panic=1，两条间隔的行为不一致。这不是单变量已经做完，而是“缩短 9 s 间隔 = panic 超时生效”在现有两轮上对不齐。

## 5. 替代假设（能解释缩短，不必是 panic= 生效）

以下均可部分或全部解释“只在 test-132 看到约 10 s 的 USB→Stage-1”，且目前都未被排除。

**A. 掉落点定义 / 小工具残存不同。** 若某轮 USB 在复位前较早消失，测到的 USB→S1 会变长；若小工具残存到复位当下，测到的间隔会接近纯固件+枚举时间。test-132 若属于后者，10.3 s 可能是“复位到 Stage-1 枚举”，而 18 s 簇可能包含额外的“已死但仍枚举”。本轮没有复位当下的客体证据，A 仍开放。支持线索：各轮都有 10 秒量级以上的“I/O 已死、USB 还在”。反证不足。

**B. Stage-1 或 firststage.img / 固件路径不同。** test-132 与 test-133 的 firststage.img 均为 80 969 728 字节，但 SHA-256 不同。133 的 drop→S1 回到 18 s。镜像差异足以作为混杂。不能在更换镜像的同时把 132 的 10.3 s 归因于 panic=。

**C. 主机枚举、COM 重开、Stage-1 身份出现时机。** 本轮 COM3 晚于 USB 身份约 3.4 s。对照轮若用不同采集脚本或不同 “Stage-1 已出现” 判定，会出系统偏差。本审计已用同一 jsonl 字段重算对照，C 对“10 vs 18”的主差解释力较弱，但仍影响 9.77 vs 10.30 这种小数。

**D. 采样尺子不同。** 用 750 ms 监视器或 fully-absent 端点，可以把 132 写成 9.77/9.69 s，把对照写成更接近 16.9–17.3 s。这能解释**声称值的写法**，不能单独产生约 8 s 的真差——真差在主时间线上也存在（10.30 vs 18.08）。

**E. clean-cmdline 的其他项（trace / nohz / csdlock / audit）。** 与 panic= 同时变化。可能改变挂死形态、锁路径或复位源，从而改变枚举间隔。未做只恢复这些项、保持 panic=1 的对照。

**F. 复位源不同（硬件 WDT、pretimeout panic、完整 panic reboot、其他 PS_HOLD）。** 不同源的固件路径与“到 Stage-1 的时间”可以不同。PON 文案在计划启动与失联后同型，区分力弱。132 的 29 s hang→drop 与 timeout=30 相容但未证实。133 的 18.5 s hang→drop 又对不齐同一套 timeout。F 仍开放。

**G. n=1 的偶然。** 133 已在同一 panic=1 家族给出 18.08 s 的反例，G 与 B、E、F 一起，优先于“panic=1 的稳定主效应”。

**关于“缩短约 8 s 很像 panic 10→1 减了 9 s”。** 这是值得保留的算术线索（E2），不是验证。因为：（1）减数不是 9；（2）132 的 hang→drop 没有缩短；（3）133 同参数下 drop→S1 不短；（4）一次改了多个变量。要接受或拒绝，只能做第 6 节那种单变量实验。

## 6. 对已知声称的判定

- “原先 panic=10 时 USB→Stage-1 约 16.9–17.3 s”：方向对，精确数值不采用；本测量为 17.969–18.234 s（last present）。E3（簇），E2（历史点估计）。
- “test-132 缩短到 9.77 s”：缩短是真的，9.77 s 不是主时间线点估计。E3（缩短与 10.297 s / 窗口），E2（9.77 这一数字）。
- “因为启用 hardlockup_panic=1 并把 panic 改为 1”：作为因果，站不住。E2 假说。
- “因此复位是 panic 重启”：站不住。无 panic 行，且 hang→drop 仍约 29 s。
- “因此 Pseudo-NMI / hardlockup 已在自然故障中工作”：站不住。见 133 专章第 3.2 节。
