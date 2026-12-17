# test-133 空 ramoops / “cold boot” 六种可能：证据、反证与最小证伪

- 审计角色：Agent F（反向审计 / 独立证伪）
- 工作时间：2026-12-02，时钟域未另标时均为 **Asia/Shanghai (UTC+8)**
- 冻结基线：`review/offline-round1` @ `4cd07760643fa2b2f81080e48fafc86558267db7`（仓库 Qinyibo/TB371FC-Kernel-Evolution）
- 材料：只读核查 `D:\capture\test-132-clean-cmdline-panic`（及 aux）、`D:\capture\test-133-warm-ramoops`（及 aux/img）、`D:\capture\test-133b-pstore-read`（及 aux）
- 证据等级：E0 传闻或无出处；E1 二手摘要；E2 单条/不完整原始记录或混杂实验；E3 由原始日志独立重建、可交叉核对但仍是离线观测。离线审计不得宣称 E4/E5。本文不给出已证实根因。

## 0. 必须先挡住的过度推断

**“test-133 出现 PMIC Hard Reset + 'cold' boot 文案，且 pstore 列表为空，因此 DDR 已被清空。” 这一推断站不住（当前最高优先级证伪点）。**

理由（均来自原始日志，不是为反对而反对）：

1. Qualcomm `qpnp-power-on` 的 *Power-on reason: Triggered from Hard Reset and 'cold' boot* 与 *Power-off reason: Triggered from PS_HOLD (PS_HOLD/MSM Controlled Shutdown)* 只说明 PMIC 记录的上电/掉电路径分类，不能直接翻译成“DRAM 掉电并被硬件清零”。同一对文案在 **计划内从 Fastboot 进入的 Stage-1** 和 **自然失联后的 Stage-1** 上反复出现，见下节时间轴。
2. “空 ramoops”本身是一个**复合观察**：前端 `ls /sys/fs/pstore` 无记录，或 6.18 启动诊断块 `TB371FC_PSTORE_BEGIN status=mounted` 与 `TB371FC_PSTORE_END` 之间只有驱动注册行。它兼容至少六种机制，见第 2 节。空列表不能单方向证明内存被清空。
3. test-133b 专门设计的用户态读回文件 `pstore-adb.txt` **不是一份空目录清单**，而是 PowerShell/adb 引号错误：`/system/bin/sh: no closing quote`（E3：读回实验失败；不得当空 ramoops 的证据）。
4. 自然失联后、6.18 再一次执行 `TB371FC_PSTORE_*` 诊断之前，设备已经先跑过约一分钟的 **4.19 Stage-1（recovery-kexec）**。Stage-1 与 6.18 使用同一段 reserved memory `ramoops@9e400000`（`0x9e400000..0x9e4fffff`，1 MiB）。6.18 侧还打印 `printk: legacy console [ramoops-1] enabled`。若 Stage-1 同样绑定了该区域（兼容或即使用户态未见文件名），则“6.18 上看到空前端”发生在可能的覆盖/消费之后。
5. test-133 在 cmdline 中加了 `reboot=w`，sysfs 也读到 `/sys/kernel/reboot/mode=warm`（`pre185-verify.txt`，uptime=115.37）。即便如此，失联后的 Stage-1 仍打印 Hard Reset + 'cold' boot。这说明：**“cmdline 请求 warm reboot”既不能证明下一次复位走了内核 warm 路径，也不能用 PMIC 'cold' boot 文案反证 DDR 被清空。** 两者都还没被单变量钉死。

因此：cold boot 文案与空 pstore 是需要解释的观察，不是 DDR 清零的结论。下面按六种可能分别给出已有证据、反证与最小实验。

## 1. 独立重建的 test-133 / 133b 时间轴（与读回窗口）

时钟约定：USB 与 collector 事件的 `utc` 字段为 UTC，下文已换算为 Asia/Shanghai。`usb-timeline.jsonl` 主机单调时钟 `host_monotonic_ns`，采样间隔独立统计为 min 171 / p50 203 / p95 234 / max 625 ms（test-133）。客体 uptime 来自 snapshots / pre185 / kmsg。文件 mtime 不用作事件时刻。

### 1.1 本轮与上一轮的关系

| 项目 | 来源 | 值 |
| --- | --- | --- |
| test-132 采集开始 | `events.jsonl` `capture_started` | 2026-12-02 02:40:55.413 |
| test-132 自然失联后首次 Stage-1 | `usb-timeline.jsonl` L1431 | 02:45:54.632 |
| test-132 回到 Fastboot | 同文件 L1805 | 02:47:12.882 |
| test-132 采集结束 | `events.jsonl` `capture_finished` | 02:48:38.960 |
| test-133 开始 | `run-manifest.json` `startedLocal` | 02:54:23.746 +08:00 |
| test-133 使用的 firststage.img SHA-256 | `run-manifest.json` | `060baf5abac75fad0306a83d6739beb1f66748e6c25e5c0268213779b9c57c72` |
| test-132 使用的 firststage.img SHA-256 | test-132 `run-manifest.json` | `c60e648ad56c749f226d2e19e6cf61cbcda6be029b980b715e2506d4227ab1e6` |
| 两份 firststage.img 大小 | 文件系统 | 均为 80 969 728 字节，**哈希不同**（2:40:43 与 2:53:59 两次产物） |

在讨论“test-132 崩溃记录是否应出现在 test-133 启动时的 pstore”时，中间已经过：test-132 的 Stage-1（约 02:45:54–02:47:08）、Fastboot、以及一枚**不同哈希**的 Stage-1 镜像再启动。test-133 的 `pre185` 空 pstore 不能单独用来判断 test-132 当时有没有写过 ramoops。

### 1.2 test-133 计划启动（失联之前）

- 02:54:40.147 起，COM3 上出现 4.19.325 `recovery-kexec` Stage-1 日志。PMIC SID0：Hard Reset + 'cold' boot，掉电原因 PS_HOLD/MSM Controlled Shutdown；SID2/SID4 为 CBL/PON1 + SOFT。该组文案在 Stage-1 控制台中按约 5 s 周期重复刷出，**不是 20 次独立冷启动**（`console-cdc.txt` 与 `console-chunks.jsonl` 对照）。
- 随后 kexec 到 6.18：`TB371FC R108 source handoff: 6.18 diagnostic kexec_loaded=1`（这是**计划路径上的普通 kexec 成功**，见第 3 节）。
- 02:55:15.585 前后 COM7 上 6.18 注册 ramoops，并打出：

```
TB371FC_PSTORE_BEGIN status=mounted
TB371FC_PSTORE_DRIVER_LOG_BEGIN
[    0.000000] OF: reserved mem: 0x000000009e400000..0x000000009e4fffff (1024 KiB) map non-reusable ramoops@9e400000
[    0.045173] pstore: Using crash dump compression: deflate
[    0.045179] printk: legacy console [ramoops-1] enabled
[    0.045688] pstore: Registered ramoops as persistent store backend
[    0.045695] ramoops: using 0x100000@0x9e400000, ecc: 0
TB371FC_PSTORE_DRIVER_LOG_END
TB371FC_PSTORE_END
```

  `BEGIN` 与 `END` 之间**没有** `console-ramoops` / `dmesg-ramoops` / `pmsg-ramoops` 或任何文件名（E3：此次 6.18 启动前端为空；这是 test-133 **自己的第一次** 6.18 启动，主要反映更早周期是否还留下记录，不能解释本轮稍后那次失联）。
- `pre185-verify.txt`（uptime=115.37）：cmdline 含 `panic=1`、`sysctl.kernel.hardlockup_panic=1`、`sysctl.kernel.softlockup_panic=1`、`reboot=w`、`log_buf_len=4M` 等；sysctl `panic=1`、`watchdog_thresh=3`、`nmi_watchdog=1`、`/sys/kernel/reboot/mode=warm`；watchdog0 `timeout=30`、`pretimeout=8`、`pretimeout_governor=panic`、`bootstatus=0`；`PSTORE_AT_PRE185` 为 `total 0`（仅 `.` `..`）。`GICv3: Pseudo-NMIs enabled using forced ICC_PMR_EL1 synchronisation` 仅出现在启动日志中。

### 1.3 test-133 自然失联到再出 Stage-1

定义与 test-132 相同：以 `usb-timeline.jsonl` 中 DIAG 最后一次仍在（last present）、接口首次空、完全无 COM、Stage-1 首次出现为锚点。

| 锚点 | 时刻 (CST) | 来源 |
| --- | --- | --- |
| 最后一次成功 snapshot | 02:58:27.194，uptime=193.8 | `snapshots.jsonl` |
| 首次 snapshot 超时 (exit 124) | 02:58:28.741 | 同上 |
| 控制台最后一块（失联前） | 02:58:29.163 | `console-chunks.jsonl` 最大间隙前一块；随后间隙 38.031 s |
| DIAG 最后仍在 | 02:58:45.694 | `usb-timeline.jsonl` |
| 接口首次空 | 02:58:45.897 | 同上 |
| 完全 absent | 02:58:46.304 | 同上 |
| Stage-1 首次出现 | 02:59:03.772 | 同上 |

间隔（主机单调时钟）：

- last present → first Stage-1 = **18.078 s**
- first gone → first Stage-1 = **17.875 s**
- fully absent → first Stage-1 = **17.468 s**
- 失联前 I/O 停顿到 USB 仍在：snapshot 成功 → last present = **18.500 s**；最后控制台块 → last present = **16.531 s**

本轮 `console-cdc.txt` 中 **`Kernel panic` 出现次数 = 0**。与 test-132 一样，控制台在 USB 消失之前就已经停写。因此“没有 panic 打印”不能单独等于“panic 未执行”——只说明在采集到的 CDC 流里没有这句话。

test-133 的 drop→Stage-1 落在 panic=10 对照轮的 17.97–18.23 s 簇内（见 `TEST-132-TIMELINE-AND-ALTERNATIVES.md`），与 test-132 的 10.30 s 不同。两轮 cmdline 都是 `panic=1` + lockup_panic=1，test-133 额外有 `reboot=w` 与 `log_buf_len=4M`，且 firststage.img 哈希不同。这本身就已经否定“只要 panic=1 就会把 USB→Stage-1 缩短到约 10 s”的单因素说法。

### 1.4 test-133b：失联之后的 6.18 读回窗口

- `run-manifest.json`：02:59:44.769 开始，无 recovery 镜像字段（`recovery` 为空字符串）。
- 02:59:43.270 COM3 上的 PMIC 文案与 test-133 失联后 Stage-1 为同一组时间戳（SID0 `0.486272` Hard Reset + 'cold' boot / PS_HOLD）。这是 **test-133 失联后那次复位的 Stage-1 日志**，被 133b 采集到（或同一轮控制台的延续），不是又一次独立的“证明 DDR 被清空的冷启动”。
- 03:00:13.567 COM7：6.18 再次注册 ramoops，并再次打出 `TB371FC_PSTORE_BEGIN status=mounted` … `TB371FC_PSTORE_END`，中间同样**只有驱动注册行、没有记录文件名**（E3：在 Stage-1 已运行约 70 s 之后，6.18 前端为空）。
- `pstore-adb.txt`（03:01:54）：脚本错误，不是目录列表。
- 仅有一条成功 snapshot：03:01:53.520，uptime=102.11，`boot_id=71e0b0c7-bc85-4029-837f-0aa91f68bb77`，其中**没有** pstore 列表字段。
- 133b 的 `kernel-kmsg.txt` 同样只有 reserved-mem / Pseudo-NMI enabled / ramoops 注册，没有 Power-on 文案（PON 在 Stage-1 控制台），也没有 panic 记录。另有 `SELinux: Permission kexec_image_load / kexec_initramfs_load in class system not defined in policy`——这是 6.18 Android 侧策略缺口，不能用来证明或否定 Stage-1→6.18 的计划 kexec 已经发生。

## 2. 六种可能（每一种：已有证据 / 反证 / 最小证伪实验）

下列六种**全部仍为开放假说**。没有任何一种达到 E3 以上的“已证实”或“已排除”。有的有正向线索，有的有反向线索，都写清楚。

### H1. panic 未执行

**含义：** 自然失联时内核没有进入 `panic()`（或没有走到会调用 pstore 的 panic 路径）。复位来自别的路径（例如硬件 watchdog bite、PMIC、未完成的 lockup 检测、外部复位）。

**已有证据（支持，E2）：**

- test-132 与 test-133 的 `console-cdc.txt` 均无 `Kernel panic` 字符串（精确计数为 0）。
- 失联前 I/O 已停：test-132 从最后成功 snapshot（02:45:15.085，uptime 198.35）到 USB 仍在（02:45:44.335）约 29.25 s；kmsg 最后一行 uptime 199.906，内容仍是 `init` 拉起 `vendor.netmgrd`，没有 lockup/panic/bark。test-133 同类窗口约 16.5–18.5 s。
- 若 `hardlockup_panic=1` + `watchdog_thresh=3` 在自然故障时已经成功投递并 panic，再加 `panic=1`，USB 不应再保持约 17–29 s 的“死而不断”。该时间尺度更接近“先挂死、稍后再被别的超时复位”，而不是“检测到 lockup 后 1 s 重启”。
- 失联后 Stage-1 的 PMIC 文案是 PS_HOLD / Hard Reset / 'cold' boot，与计划性从 Fastboot 进 Stage-1 的文案同型；这**不能**单独证明是 panic 重启，但也与“某种 MSM 控制的 PS_HOLD 复位”兼容，来源未定。

**反证 / 缺口：**

- 控制台与 kmsg 在 USB 消失前就已经停写，因此“没看到 panic 行”可能是输出通路先死，而不是 panic 没走。这是 H1 与 H2/H3 的共同盲区。
- `pretimeout_governor=panic` 且 timeout=30、pretimeout=8。若最后一次成功 pet 之后 22 s 触发 pretimeout panic，理论上可以在 CDC 已死后才 panic，日志里就不会有字。
- test-132 的 USB→Stage-1 缩短到约 10 s，有人会用“panic=1 已生效”来解释；但 test-133 同样 `panic=1` 却是 18.08 s，该解释已被同一参数下的第二轮削弱（见时间轴文档）。不能把 132 的间隔差当作 H1 的反证。

**最小证伪实验：**

- 不更换 6.18 内核基线，不改硬件 watchdog `timeout=30`。
- 在与 test-133 **相同**的 cmdline 下，于仍能输出的窗口执行一次**已知 panic**（例如 `echo c > /proc/sysrq-trigger`），`panic=` 先设为足够大或 0，以便（a）确认控制台出现 `Kernel panic`；（b）在复位前观察 pstore 前端；（c）再允许复位，比较 USB 消失时刻、PMIC 文案、raw ramoops。
- 若已知 panic 能留下记录和/或明显不同的 PON 文案，而自然失联仍是“无打印 + 空前端 + 相同 PON”，则自然路径更像 H1（或复位路径不同），而不是“DDR 总是被清”。
- 止损：sysrq 后 60 s 仍无任何复位且无法恢复采集，则按既有 recovery/firststage 拉回，不改 WDT 超时、不改内核。

### H2. panic 已执行，但 pstore 未写入

**含义：** 进入了 `panic()`，但 ramoops/pstore 后端没有把 console/dmesg/pmsg 记成有效记录（后端未就绪、分区大小为 0、写路径被锁死、压缩/ECC 配置导致放弃等）。

**已有证据（支持，E2，弱）：**

- 6.18 启动时 `pstore: Registered ramoops as persistent store backend` 与 `legacy console [ramoops-1] enabled` 只证明**正常启动路径**上驱动注册成功，不证明 panic 上下文里 `pstore_dump`/`kmsg_dump` 会成功。
- 诊断块只有驱动行，没有“found existing dump”之类提示。这既符合“没写”，也符合“写了但启动时已经不见/无法识别”。
- `ecc: 0`、`compression: deflate`：配置存在，但不构成“已写入”的证据。

**反证 / 缺口：**

- 没有一份在 panic 进行中（复位前）采集到的 `/sys/fs/pstore` 或 raw 内存快照，故无法区分 H2 与 H3/H4/H5/H6。
- 若自然路径其实没有 panic（H1），H2 不必为真。

**最小证伪实验：**

- 在 H1 的已知 panic 实验中设 `panic=0` 或很大的 `panic=`，使机器停在 panic 状态。
- 若此时控制台已打印 panic，但 `/sys/fs/pstore` 仍空且 raw `0x9e400000` 无 ramoops 头，则支持 H2（或 H3 若只是未回写缓存——需在同一停机状态下做 cache 维护后再读）。
- 同步核对 DT/cmdline 的 `record_size` / `console_size` / `ftrace_size` / `pmsg_size`。若 console_size 实际为 0，则“开了 ramoops 却不存 console”可被直接证实。
- 不改内核基线；只读现有 sysfs/DT。止损同 H1。

### H3. pstore 已写入，但缓存未落到实际 RAM

**含义：** 记录留在 CPU 缓存或未 drain 的写缓冲里，复位或后续核看到的是旧/空内容。DDR 未必被清空。

**已有证据（支持，E1–E2，间接）：**

- 这是 panic 与突然复位场景的已知通用失败模式；本仓库冻结文档与本轮日志都**没有** cache flush / `pstore` fsync / 非缓存映射的直接观测，故不能当成已发生，只能列为与“空前端”相容的机制。
- test-132/133 都是“先失去 I/O，数十秒后 USB 才掉”。若最终复位是硬件 bite 而非 `emergency_restart()`，则内核可能根本没有走到会做 pstore 刷回的收尾代码。这与 H1 部分重叠。

**反证 / 缺口：**

- 零直接证据。不能用空列表证明“写过但没刷回”。
- `reboot=w` 是否改变刷回或内存保持，本轮没有对照。

**最小证伪实验：**

- 已知 panic + `panic=0` 停机后：先读 pstore/raw；再执行明确的 cache maintenance（或依赖 `echo c` 后内核已做的 flush）并再次读同一地址。
- 对比三条复位路径（保持 WDT timeout=30 不变）：（i）`reboot -f` / `reboot=w` 计划重启；（ii）sysrq panic 后允许 `panic=1` 重启；（iii）自然失联。每条路径都要在 **Stage-1 绑定 ramoops 之前** 做 raw 转储（见 H5）。
- 若（i）（ii）raw 中有记录而（iii）没有，问题转到写入/路径差异，而不是“凡是 cold boot 就清 DDR”。
- 止损：不做会改变 6.18 基线的补丁；若必须验证 flush，只允许一次性、可回退的诊断，不当成新基线。

### H4. Bootloader 清理内存

**含义：** PBL/XBL/ABL 或等价固件在复位后、Stage-1 之前把包含 `0x9e400000` 的区域清零或重新初始化。PMIC 'cold' boot 文案可能与这条路径相关，但不是证明。

**已有证据（支持，E1，弱）：**

- 失联后的第一份可用内核日志来自 Stage-1，已是复位后数百毫秒。当前材料中**没有** bootloader 阶段对 `9e400000` 的转储，也没有 XBL 的 memset 日志。
- 计划内 Fastboot→Stage-1 与自然失联→Stage-1 的 SID0 PON 文案同型，说明固件走了看起来相似的 Hard Reset 入口；这只说明“入口看起来像 hard/cold”，不说明是否清 DRAM。

**反证 / 缺口：**

- 若 DDR 真的在每次 Hard Reset 入口被清，则已知 panic + 保留 ramoops 的实验也应得到空 raw。这正好是可证伪点，但还没做。
- `reboot=w` 的意图可能是避免冷启动清内存；本轮失联后 PON 仍是 'cold' boot，说明要么没走该路径（H1），要么该平台上 warm 请求并不改变 PON 文案（文案与内存保持解耦）。二者都还没分离。

**最小证伪实验：**

- 在 Stage-1 最早入口（BSS 清零与驱动 init 之前）hexdump `0x9e400000` 的 1 MiB，或在 bootloader 能打印/USB 转储的位置做同样的事。
- 正控：先用 sysrq panic 写入可识别魔数/字符串，再复位，看 bootloader 转储里魔数是否还在。
- 不改 6.18 基线。若必须改 Stage-1，只做“提前 raw 转储、暂不绑定 ramoops”的最小变体，并记录镜像 SHA。
- 止损：得不到 bootloader 输出则不要把 H4 标成已排除或已证实。

### H5. Stage-1 覆盖

**含义：** 崩溃记录曾经存在于 `0x9e400000`，但 4.19 `recovery-kexec` Stage-1 绑定同一 ramoops 区（尤其 `legacy console [ramoops-1]` 一类会持续写入的控制台后端）后覆盖或消费了记录。之后 6.18 再挂载，前端为空。

**已有证据（支持，E2，当前相对最强的“空前端替代解释”之一）：**

- Stage-1 标识为 `Linux version 4.19.325-perf+-recovery-kexec`，并成功打印 `kexec_loaded=1` 后把 6.18 带起来。6.18 明确使用 `ramoops@9e400000` 1 MiB，且启用 ramoops 控制台。
- 从 USB 上 Stage-1 出现到 6.18 打出 `TB371FC_PSTORE_*`：test-133b 窗口约为 02:59:03.772 → 03:00:13.567（约 70 s）。足够完成一次完整的 Stage-1 启动与 kexec，也足够把 1 MiB 环形区写满。
- 要讨论的“空 pstore”观察，全部发生在这段 Stage-1 运行**之后**（test-133 第一次 6.18 启动之前也已经历 test-132 的 Stage-1 + Fastboot + 另一枚 Stage-1 镜像）。
- test-132 与 test-133 的 firststage.img **大小相同、SHA-256 不同**。即使两者 `uname` 字符串相同，也不能假定 Stage-1 对 ramoops 的行为一致。这是实验混杂，不是 H5 的证明，但禁止把两轮空列表直接对比成“同一 Stage-1 下的可重复现象”。

**反证 / 缺口：**

- 本轮 `console-cdc.txt` 里 4.19 段**没有**检索到与 6.18 相同的 `ramoops: using 0x100000@0x9e400000` 行（三轮控制台 `ramoops/pstore` 命中都是 5 次，对应 6.18 那组注册行）。因此：**尚未在原始控制台中直接看到 Stage-1 绑定了同一地址。** 这是 H5 的重要缺口。H5 仍然可能（驱动未打印、打印被重复刷屏淹没、或 Stage-1 用别的方式碰这块内存），但不能把“6.18 用了这块区域”直接说成“Stage-1 一定覆盖了它”。
- 没有 Stage-1 绑定前的 raw 转储。

**最小证伪实验：**

- **这是六种里最值得先做的工程实验之一。** 使用一枚明确**不注册 ramoops、不启用 ramoops console** 的 Stage-1（或在绑定前先 raw 转储再退出驱动），其余保持 6.18 基线与 WDT timeout=30。
- 正控：sysrq panic 写入独特字符串 → 复位 → Stage-1 先 dump 1 MiB → 再决定是否 kexec。
- 若未绑定的 raw 里已有记录，而现行会绑定的 Stage-1 之后 6.18 前端为空，则 H5 成立，且直接推翻“空列表 = DDR 已清”。
- 若未绑定的 raw 已为空，则 H5 作为“本轮空列表的主因”被削弱，注意力转到 H1–H4/H6。
- 止损：只换 Stage-1 变体，不换 6.18 基线；记录镜像 SHA；若 dump 失败不要改硬件 WDT。

### H6. 后续读取或记录格式不匹配

**含义：** 内存里可能仍有字节，但（a）读回命令失败或读错目录；（b）4.19 与 6.18 头/压缩/ecc 不兼容，前端不展示；（c）某次挂载已把记录 unlink（pstore 常见读后删除）；（d）把脚本错误当成空列表。

**已有证据（支持，E3 针对 133b 用户态读回；E2 针对格式/消费）：**

- `D:\capture\test-133b-pstore-read\pstore-adb.txt` 全文是：

  `adb.exe : /system/bin/sh: no closing quote`

  出处为 `run_133_warm_ramoops.ps1` 第 75 行附近的 `adb -P 5038 shell 'echo "=== PSTORE_LIST ==="; ls -la ...` 引号嵌套失败。**这份文件不能用于“pstore 为空”的声称。**
- 真正比较可用的“空前端”证据是 6.18 早期的 `TB371FC_PSTORE_BEGIN/END` 块与 test-133 `pre185` 的 `ls`（后者还不是失联后那次启动）。即使这些块为空，也只说明**该前端接口**没有可展示记录。
- `deflate` 压缩、`ecc: 0`、以及 Stage-1 4.19 与诊断内核 6.18 的跨版本组合，使“有字节但头不被识别”成为真实可能。当前没有 hexdump。
- 若 Stage-1 曾成功挂载并读/删记录，6.18 再 `ls` 也会是空（与 H5 交叠）。

**反证 / 缺口：**

- 133b 的 `TB371FC_PSTORE_*` 块是内核侧诊断，不是那条失败的 adb 命令。若该诊断确实会列出前端文件，则“仅仅是 133b 脚本写错”不能解释这一块为空。H6 仍可能以“格式不被 6.18 识别 / 已被 Stage-1 消费”的形式成立。
- 诊断块的完整列出规则未在冻结树里被本审计逐行核对（离线未宣称它一定 `ls` 了所有类型）。这是方法缺口，应在实验里用 raw 转储补上。

**最小证伪实验：**

- 先修复读回脚本（禁止在未验证的 shell 引号里做结论），同时保留：raw hexdump、`ls -la /sys/fs/pstore`、`mount | grep pstore`、dmesg 中 ramoops 扫描结果。
- 任何内核（Stage-1 或 6.18）在挂载 pstore **之前**先 raw dump，避免读后删除造成假空。
- 用已知字符串的正控记录，分别让 4.19 与 6.18 去识别对方写下的头。
- 止损：读失败只记失败，不得再把 stderr 当作空目录。

## 3. 两个必须拆开的等同声称

### 3.1 “普通 kexec 成功”不等于“crash kexec 成功”

已观察到的（E3）是计划启动路径：

- Stage-1 打印 `TB371FC R108 source handoff: 6.18 diagnostic kexec_loaded=1`，随后 6.18 正常起来，USB 从 `TB371FC-R108-STAGE1` 切到 `TB371FC-LINUX618-DIAG`。
- 冻结树中存在 `patches/recovery/0001-r108-arm64-separate-kexec-reset-helper.patch`，从文件名即可看出 kexec 与 reset 在工程上被分开处理；本审计未把该补丁宣称为已在自然故障路径验证。
- 6.18 Android 侧 SELinux 出现 `kexec_image_load` / `kexec_initramfs_load` 未在策略中定义——这与“Stage-1 已经 kexec 进 6.18”不矛盾（那次 kexec 发生在 Stage-1 内核里），更不能反过来说 6.18 已具备 kexec-on-panic 能力。

未观察到的：自然失联时 6.18 已经 `kexec_load` 了 crash kernel、并在 panic 时切到 crash kernel。自然失联后的第一份 USB 身份是 Stage-1，而不是 crash kernel 的新枚举。把“日常能 kexec 进诊断内核”写成“崩溃时 kexec/pstore 路径可用”，等级不超过 E0/E1，应视为错误等同。

最小证伪：在不改 6.18 基线的前提下，若要验证 crash kexec，必须单独证明（1）崩溃前 crash kernel 已加载；（2）自然故障或 sysrq panic 时切到的是该 kernel 而不是 PBL→Stage-1。当前轮次没有做，也不应从 test-133 空 ramoops 反推它失败或成功。

### 3.2 “Pseudo-NMI 已初始化”不等于“自然故障时已投递 / 已 panic”

已观察到的（E3）：6.18 启动打印 `GICv3: Pseudo-NMIs enabled using forced ICC_PMR_EL1 synchronisation`；cmdline 有 `irqchip.gicv3_pseudo_nmi=1`、`nmi_watchdog=1`；`pre185` 确认 `nmi_watchdog=1`、`hardlockup_panic=1`、`watchdog_thresh=3`。

未观察到的：自然失联窗口内的 NMI 入账、hardlockup 检测日志、NMI backtrace、由 NMI 调用的 `panic()`。test-132 最后一段 kmsg（至 uptime 199.906）与两轮控制台都没有这些行。

因此，初始化成功只是能力宣告。它不能缩短“从挂死到复位”的因果链，也不能解释空 ramoops。最小证伪见 H1：用可观测的 lockup/NMI 注入（仍不改 WDT timeout、不换基线）核对自然故障时是否出现同类日志。

## 4. 当前最稳妥的陈述（承认能站住的部分）

能站住（E3，观察层）：

- test-133 在失联前已把 `panic=1`、lockup_panic、`reboot=w`（sysfs `mode=warm`）生效到用户可见的 sysfs。
- 失联后 Stage-1 与 6.18 都出现了；6.18 再次挂载了 `0x9e400000` 的 ramoops，其 `TB371FC_PSTORE_*` 块没有列出记录文件。
- PMIC SID0 文案为 Hard Reset + 'cold' boot 与 PS_HOLD。该文案也出现在计划启动的 Stage-1 上。
- test-133b 用户态 pstore 读回失败，不能当证据。
- 全程未见 `Kernel panic` 字符串。

不能站住：

- 由此得出 DDR 被清空。
- 由此排除或证实 H1–H6 中的任何单独一项。
- 由普通 kexec 或 Pseudo-NMI 初始化推出崩溃路径已经工作。

下一步实验优先级建议：先做 **H5 的“不绑定 ramoops 的 Stage-1 raw 转储”** 与 **H6 的 raw+修复读回**（二者都不换 6.18 基线、不改硬件 WDT），并行用 **sysrq 正控** 分离 H1/H2/H3。详细步骤见 `MINIMAL-FALSIFICATION-EXPERIMENTS.md`。
