# 首选 5 个故障边界（Agent B 第一轮，路线二）

冻结基线：`review/offline-round1` @ `4cd07760643fa2b2f81080e48fafc86558267db7`。离线最高 **E3**。不编造根因。候选补丁仅用于可逆诊断，未真机验证。

证据等级：E0 传闻；E1 单源；E2 单轮多源交叉；E3 本套多轮复现。不宣称 E4/E5。

---

## 边界 1 — Zygote/SystemServer 启动 vs 保持无 SS（首选对照）

**观察：** test-125 在 pre185 停掉 zygote 后不再拉起，全量 logcat 无 `Entered the Android system server` / `SystemServerTiming`，采集因 `duration_elapsed` 结束，timebase `adb_lost=null`（主机 2026-12-01 21:01:27 CST(UTC+8) 仍可见 ADB，uptime≈299.64）。test-127/128/130/131/132/133 在放行 zygote 后均出现 SS 进入，随后 `adb_lost`（cause 多为 `snapshot_stall`）。test-131 **保留** vendor.power 与 light-qti 仍失败，说明「停 11 个 HAL」不是充分保护。

**等级：E3**（125 vs 多轮放行 SS）。

**最小复现（主执行端）：** 同一镜像/内核，先重复 125（停 zygote，等满窗）；再跑 `ZYGOTE-ONLY-TEST.md`；通过后再跑 `SYSTEMSERVER-GATE-PLAN.md`。

**候选补丁：** `patches/0001-zygote-only-no-start-system-server.candidate.md`（去掉 `--start-system-server` 的可逆包装）。**不是根因修复。**

**缺口：** 125 是「无 zygote」不是「仅 zygote」；尚未做 zygote-only。test-126 无 timebase，只能用设备 uptime。

---

## 边界 2 — startBootstrapServices 内、StartPackageManagerService 入口（公共日志终点）

**观察：** 原 logcat 补抽后，127/131/132/133 的路径一致：`Entered` → StartWatchdog → StartActivityManager → StartPowerManager（完成）→ StartDisplayManager / WaitForDisplay / OnBootPhase_100（完成）→ StartDomainVerificationService（2–3ms 完成）→ **`StartPackageManagerService` 只有 D 行、没有 took to complete**，之后该文件中不再有新的 Timing。test-128 更早停在 StartDisplayManager（可能是日志提前断，单轮 E2）。test-126/130 停在 StartPowerManager，但这两轮实验停了 vendor.power，servicemanager 循环找不到 `IPower/default`，属混淆（126 的 ss 仍被 poll 到约 70s）。

**等级：E3** 表示「未停 power HAL 的轮次，证据结束于 PMS 入口」；**E2 以下** 表示「PMS 内部就是死锁点」——**尚未证实**，因为没有调用栈，且 ADB lost 发生在最后 Timing 之后一段时间。

**最小复现 / 门禁：** 按 SYSTEMSERVER-GATE 的 G2/G3 二分。候选补丁 `patches/0002-systemserver-phase-gates.candidate.md`。

**缺口：** 无 system_server Java/JNI/kernel 栈；logcat 截断 ≠ 函数内死锁。本机无设备 Framework 源码树，补丁按日志中的 Timing 名对齐，可能与树内行号有出入。

---

## 边界 3 — ADB 丢失后，android_usb 断开到 R108 Stage-1 重现的间隔

**独立按 `events.jsonl` 测量（约 0.2s USB 抽样，含检测延迟），不是转述数字。**

| 测试 | 当轮 cmdline（pre185，若有） | android_usb 断开 → Stage-1 | adb_lost → USB 断开 | 采集结束时 USB |
|---|---|---|---|---|
| 127 | pre185 无 cmdline 段 | **17.906s** | 17.312s | 后到 fastboot |
| 128 | **panic=10 maxcpus=4** | **17.906s** | 4.375s | fastboot |
| 130 | 无 cmdline 段 | **17.890s** | 15.031s | fastboot |
| 131 | 无 cmdline 段 | **18.000s** | 24.109s | fastboot |
| 132 | **panic=1 + hardlockup_panic=1**（sysctl 已核） | **10.109s** | 16.781s | fastboot |
| 133 | **同样 panic=1 + hardlockup_panic=1**，另加 `reboot=w log_buf_len=4M` | **17.859s** | 6.094s | 停在 Stage-1（duration_elapsed，postLoss=20s） |
| 125 | 无 | 无故障后断开 | 无 adb_lost | 保持 android_usb |
| 129 | 未采到 pre185 | 最后一段 48.109s（USB 频繁抖动，不宜与上面并列） | 不可比 | Stage-1 |

受控开机（采集开始快退断开 → 首次 Stage-1）在 125/127/128/129/130/131/132 约为 **18.03–18.20s**；test-133 因 **不同 firststage 镜像**（sha `060baf5a…`）该段为 **10.250s**。这不是故障间隔。

**对转述线索的核验（不得当既成事实）：**

- 「panic=10 时 USB 断开至 Stage-1 约 16.9–17.3s」：本套唯一确认 panic=10 的是 test-128，测得 **17.906s**，与 16.9–17.3 **不完全相符**（可能含抽样差，但本日志不能复述为 16.9–17.3）。127/130/131 也是 ~17.9–18.0s，但其当轮 cmdline 未在 pre185 落盘，不能归因为 panic=10。
- 「hardlockup_panic=1 且 panic=1 后缩短至约 9.77s」：test-132 为 10.109s（接近但不是 9.77）；**test-133 在几乎相同的 panic/hardlockup 参数下为 17.859s，并未缩短**。两轮 firststage 镜像不同，133 多 `reboot=w`。 **不是单变量验证，不能当作已证实的缩短证据。**
- 本套 events/console/timebase **没有出现精确的 16.9–17.3 或 9.77 这两个数字**。

**等级：E3** 为「本套测得的间隔表」；**E0/缺口** 为上述转述值与「由 panic 参数单变量决定间隔」的因果。

**候选补丁：** 无内核补丁。路线二不靠改 panic 来「修复」。主执行端应在每轮报告中继续用同一方法测间隔，并把当轮 `/proc/cmdline` 写入 pre185。

**缺口：** 未见 Hard LOCKUP / Kernel panic 正文，故不能把间隔解释成 panic 倒计时。kmsg 的 ADB 流在断连后不可用；console 有多段启动残留。test-133b-pstore-read 在 `D:\capture` 但不在本套 extracts，未分析。

---

## 边界 4 — Early-boot zygote SIGKILL 循环与 vendor SIGABRT 风暴

**观察：** test-132 kmsg/search 摘录显示，在 pre185 停 zygote 之前，init 多次 `Sending signal 9` 给 zygote / zygote_secondary，FRAME 为 `zygote=restarting`；logcat 同期大量 `Fatal signal 6 (SIGABRT)`（qspm、ims_rtp_daemon、qvrservice、sxrservice、dspservice、surfaceflinger）以及偶发 `feature_enabler` SIGSEGV。128/133 的 ZygoteInit 次数也明显多于「只在 post205 启动一次」的 127/131（补抽 hits：128/132/133 的 ZygoteInit 约 29–30 次 vs 127/131 的 2 次）。

**等级：E2/E3** 为「早期不稳定存在且可在多轮 log 中见到」；**不是** post205 之后 ADB 丢失的充分原因——125 在经历早期阶段后把 zygote 停住即保持稳定。

**最小复现：** 不必作为路线二首轮；若 zygote-only 失败，再回头抓 early SIGKILL 的 init 原因（onrestart / 属性 / 崩溃环）。

**候选补丁：** 无。不要在未取栈前「修」随机 vendor SIGABRT。

**缺口：** extracts 的 tombstone/backtrace 被 SIGABRT 洪水淹没，未逐条还原每个 abort 的 Abort message；未认定具体 JNI 符号。

---

## 边界 5 — 断连前无自然故障调用栈；133 的 pstore 在故障前为空

**观察：** 本套（含 133 kmsg/console/logcat 及原文件关键字检索）没有 `Hard LOCKUP`、`Kernel panic`、`console-ramoops`、`dmesg-ramoops` 正文。133 pre185 明确 `PSTORE_AT_PRE185` 目录为空（ramoops 保留内存已在开机日志里出现，只说明设备树有该区）。133 结束在 Stage-1，结束原因 `duration_elapsed`（计划 320s，postLossSeconds=20），没有在本 extracts 里留下重启后的 pstore 转储。因此离线无法以某个内核函数为中心做交叉审计。

**等级：E2** 为「本套日志缺失这些正文」；对「从未产生过 panic」为缺口。

**最小复现 / 配合路线二：** 门禁等待点必须把栈打到 console/pstore（见 GATE 方案第 5 节）。若主执行端要读重启后的 ramoops，需单独一轮（capture 上存在 `test-133b-pstore-read`，本 Agent 未纳入分析）。

**候选补丁：** 门禁补丁内的 heartbeat + stack dump，不是「修复 panic」。

---

## 间隔线索与 cmdline 勘误（写给后续轮次）

- 不要用 console 开头的 `Kernel command line: … panic=0 … maxcpus=1` 当 128/132/133 的当轮配置。
- test-132 名称含 panic，当轮实为 **panic=1 + hardlockup_panic=1**，不是 panic=0。
- test-128 当轮为 **panic=10 maxcpus=4**（4 列 arch_timer 与 cmdline 一致）。
- test-133 与 test-132 的 panic 相关参数几乎相同，但故障后 Stage-1 间隔差约 7.7s，且 firststage sha 不同。

## 候选补丁索引

| 文件 | 用途 | 状态 |
|---|---|---|
| `patches/0001-zygote-only-no-start-system-server.candidate.md` | 可逆 zygote-only | 候选，未真机验证 |
| `patches/0002-systemserver-phase-gates.candidate.md` | G0–G3 阻塞门禁 | 候选，未真机验证 |

没有针对「已证实根因」的功能修复补丁，因为根因尚未证实。
