# 不依赖 ADB 的诊断能力（test-081 R2 之后）

日期：2026-12-01
性质：**离线设计**。本轮没有碰设备、没有刷写、没有重建 recovery、没有改任何分区。
交付：本方案 + `diag/` 下的最小补丁草案（未应用、未构建）。

---

## 0. 摘要

1. **test-081 R2 的观测缺口不在"采得不够多"，而在"没有一条不经过 adbd 的通道"。**
   两轮都在 PID 0106 枚举后 **72.7–72.8 s** 复位，ADB 全程没上线，所以 kmsg、logcat、
   watchdog `timeleft` 一个都没拿到。诊断必须能在 adbd 死掉、甚至从未启动的情况下出字。
2. **CDC ACM（ttyGS0）可以做到软件路径独立，但不是硬件独立。** 它与 ADB 的
   `ffs.adb` 是同一个 `tb371fc-diag` gadget、同一个 DWC3 控制器（`a600000.usb`）上的
   两个 function。UDC 重绑（`UDC none` → 0106）、DWC3 reset、线缆事件会同时打掉两者。
   方案因此是三条腿：设备侧 beacon + 主机侧 USB 时间线 + pstore（尽力而为）。
3. **低频 beacon 的代价可以忽略。** 默认 5 s 心跳、7 组内容，**实测 53.2 B/s**
   （预算上限约 61 B/s，≈3.2 KB/min、≈190 KB/h），只占 115200 baud 控制台的
   **0.5%**，是 test-080 那轮 logcat 780 KB/s 的 1/14000。它不会制造日志洪峰，
   也不会加重 USB 带宽压力。

## 1. 事实基线

| 事实 | 来源 |
|---|---|
| R2 两轮都在 PID 0106 枚举后 72.7–72.8 s 复位 | 本轮任务说明 / 主机 USB 时间线 |
| ADB 全程未上线，复位前 kmsg/logcat/watchdog timeleft 缺失 | 同上 |
| 076 的 34.5 s 盲区来自"主机不读 CDC"，不是设备不输出 | `EVIDENCE-GAPS.md` F1 |
| 076 已验证的 watchdog trace 方法：私有 tracefs instance + `trace_pipe` → `/dev/ttyGS0` | `los23-watchdog-trace.sh` |
| 诊断 gadget 在 Android 侧保留 ACM 与 NCM，只把 `idProduct` 改成 0106 并加 `ffs.adb` | `los23-tb371fc-adb.rc` 注释与写法 |
| 6.18 交接脚本在 stage-1 上等主机触发串，70 s 超时 | `scripts/tb371fc-r108-source-handoff.sh` |

## 2. 通道与独立性（必须写清楚的部分）

| 通道 | 设备侧依赖 | 主机侧依赖 | 是否经过 DWC3 | 真正独立？ |
|---|---|---|---|---|
| **CDC ACM `ttyGS0`** | 6.18 gadget `acm.usb0` | 无（普通 COM 口） | **是**（`a600000.usb`） | 软件独立，**硬件不独立** |
| NCM | 同 gadget `ncm.usb0` | 网卡驱动 | 是 | 同上 |
| ADB `ffs.adb` | `adbd` + FunctionFS | adb server / 授权 | 是 | 同上 |
| pstore / ramoops | 内核 + DDR 保留区 | 下次 boot 读取 | 否 | 是（但 PS_HOLD 后可能为空） |
| 物理 UART `ttyMSM0` | 内核 console | 串口线/测试点 | 否 | 是（本机未接线、未验证） |

**结论**：把 CDC 与 ADB 同时保留，只是"两条软件路径"，不是"两条硬件通道"。
所以本方案不承诺"USB 掉了还能出字"，只承诺：

- adbd/logd 死掉 → beacon 照常出字（这是 R2 缺的那一段）；
- USB 整体消失 → 最后一条 beacon 距事件 ≤5 s，且主机侧 PnP 时间线独立给出断开时刻；
- 设备复位 → `WDT ... left=` 的斜率把 bite 时刻收敛到 1 s 内。

## 3. 诊断内容与采样设计

七组，全部是"读一个文件、拼一行、写一次"，不做任何遍历式 dump。

| # | 组 | 内容 | 频率 | 每次字节 | 字节/秒 |
|---|---|---|---|---|---|
| 1 | `BEACON` | `seq up boot link`（心跳；**没有这一行本身就是信号**） | 5 s | ~50 | 10 |
| 2 | `WDT` | `state timeout pretimeout timeleft pings delta` | 5 s | ~80 | 16 |
| 3 | `PROC` | `zygote64 zygote system_server surfaceflinger` 的 PID | 10 s | ~130 | 13 |
| 4 | `USB` | `udc state` / `gadget UDC` / `functions` / `sys.usb.ffs.ready` / `sys.usb.state` | 10 s | ~120 | 12 |
| 5 | `GFX` | `allocator` / `composer` / `SurfaceFlinger` 的 binder 服务状态 + `/dev/dri` | 15 s | ~100 | 6.7 |
| 6 | `AUTOCONFIG` | 七项逐项退出码（见 §5） | 首次 + 60 s | ~200 | 3.3 |
| 7 | 076 trace | watchdog 事件流（`trace_pipe` → ttyGS0），事件驱动 | 事件 | ~120/条 | ≤5 平均 |
| — | `DIAG_READY` / `DIAG_STOP` | 起止标记（含 pid、uptime、boot） | 各一次 | ~90 | — |

合计：预算上限 ≈ **61 B/s**；默认节奏实测 **53.2 B/s**（`diag/OFFLINE-CHECK.txt`，
6 个 tick / 25.5 s / 1360 B）。控制台 115200 baud ≈ 11.5 KB/s → 占用 **0.5%**。
对比：test-080 的 logcat 780 KB/s + kmsg 233 KB/s。

**为什么是这些频率**

- 复位发生在 72.7 s 这个量级 → 5 s 网格给出 **≤5 s** 的盲区，比 076 的 34.5 s 小 7 倍；
- watchdog 硬超时 30 s、pretimeout 15 s → 两条 `WDT` 行（间隔 5 s）就能算出 `left` 的
  下降斜率，bite 时刻可外推到 **1 s** 内；
- 进程/图形/USB 是"状态量"而不是"事件量"，10–15 s 足够看出"谁先死"；
- AUTOCONFIG 只在启动阶段变一次，首次 + 每 60 s 足够，且总字节 <1 KB。

**明确不做**：`dmesg` 全量、`logcat`、`events/irq|sched` 全开、每事件 printk、
每秒轮询。这些都是 test-080 洪水的来源，本轮一条都不加。

## 4. 复用 076 已验证的 watchdog trace

076 的方法已经在仓库里（`los23-watchdog-trace.sh`），不改它，直接并列运行：

```sh
trace=/sys/kernel/tracing
instance=$trace/instances/tb371fc-watchdog
printf '16\n' > "$instance/buffer_size_kb"
printf '1\n' > "$instance/events/watchdog/enable"
( while IFS= read -r event; do
      printf 'TB371FC_NATIVE_WATCHDOG_TRACE %s\n' "$event"
  done < "$instance/trace_pipe" ) > /dev/ttyGS0 &
```

- 事件驱动、只在 watchdog 事件发生时出字，天然低频；
- beacon 侧只 `grep -c watchdog_ping` 读同一个 instance 的 `trace` 文件拿累计计数，
  每 5 s 一次、16 KB buffer，代价可忽略；
- 两个写者都往 `/dev/ttyGS0` 写**单次 <128 B 的行**，tty 上一次 write 是原子的，
  不会互相截断；主机侧按行首标记分流即可。

## 5. AUTOCONFIG 结果（七项逐项）

采集侧只读文件，不执行命令。约定（与 A 线对齐，A 线负责写）：

```
# /run/tb371fc/autoconfig.result        （fallback: /data/vendor/tb371fc/autoconfig.result）
allocator=0
mapper=0
mesa=0
composer=0
minigbm=0
audio=1
lights=1
```

beacon 输出：

```
AUTOCONFIG total=7 ok=5 fail=2 items=allocator=0,mapper=0,mesa=0,composer=0,minigbm=0,audio=1,lights=1
```

- 名称不写死在 beacon 里：A 线最终名单变了，beacon 不用改；
- 文件不存在 → `AUTOCONFIG unavailable (no result file)`，**不静默**；
- 只在首次和每 60 s 输出，七项 <1 KB。

## 6. 失败时的降级路径

| 级别 | 触发 | 行为 | 还剩下什么证据 |
|---|---|---|---|
| L0 | 正常 | 每行直接写 `/dev/ttyGS0` | 全部 |
| L1 | 控制台写失败/阻塞 >1 s（主机不读、USB 掉） | 同一行改写 `/dev/kmsg`（`<6>TB371FC_DIAG ...`）+ 本地环形文件；心跳里 `link=lost` 标出第一跳 | 内核 ring + ramoops console |
| L2 | USB 整体消失 | 只剩 kmsg；`ramoops-1` console backend 保留尾部 | 下次 boot 读 pstore（PS_HOLD 后可能为空，076 已记录该负结果） |
| L3 | watchdog bite | 最后一条 `WDT` 距 bite ≤5 s；`left=` 斜率外推 1 s 内 | 主机 USB 断开时刻 + PMIC 复位原因 |
| L4 | beacon 没起来（文件缺失/SELinux 拒绝） | init 打 `TB371FC_DIAG_BEACON_MISSING` 到 kmsg | 主机侧 PnP 时间线仍能给出复位时刻 |

主机侧另有一条**完全不依赖设备配合**的腿：`los23-usb-monitor.ps1`（上一轮已交付）
独立轮询 PnP，给出 USB 消失/重枚举时刻，与 beacon 互为校验。

## 7. 要改哪些文件（详见 `diag/PATCH-PLAN.md`）

| # | 文件 | 改动 | 新增行 |
|---|---|---|---|
| 1 | `scripts/tb371fc-linux618-diagnostic-init.sh` | UDC 绑定后拉起 beacon | +7 |
| 2 | `host-work/session-helpers/2026-11-28-codex/los23-local/los23-pack-local.sh` | 拷 beacon 进 initramfs + 文件表 | +2 |
| 3 | `host-work/session-helpers/2026-11-28-codex/los23-local/diag/tb371fc-diag-beacon.rc` | 新增（Android 服务定义） | 新文件 |
| 4 | C 线 vendor 打包 | `/vendor/bin/` + `/vendor/etc/init/` 各一条拷贝 | +2 |
| 5 | A 线 autoconfig | 写 `/run/tb371fc/autoconfig.result` | 接口 |

**不改**：gadget function 列表、cmdline、内核、recovery 布局、UFS/固件分区、
Fastboot 回退、stage-1 握手协议。

## 8. 风险与未验证项

1. **SELinux**：当前诊断轮是 permissive，`u:r:shell:s0` 能写 `ttyGS0`；改 enforcing
   后需要专门的域或策略，否则走 L1（kmsg 降级）。本轮不写策略，只标注。
2. **`/dev/ttyGS0` 在无主机时会阻塞**：已用 `timeout -s KILL 1` 包住写入，超时即降级，
   不会把 beacon 卡死。
3. **initramfs 进程在 `/init` exec 成 Android init 后是否存活**：按 Linux 语义子进程被
   PID 1 收养、不会被杀；但 Android init 的 `on init` 阶段可能有别的清理。因此 Android
   侧 `.rc` 服务是必须的备份，两者用 pid 文件互斥，不会双写。
4. **ACM 在 0104→0106 重配后是否仍可用**：`los23-tb371fc-adb.rc` 明确保留 ACM，
   test-067 也观察到 COM 口重建；但"同一个 beacon 进程跨过重配继续写"没有真机验证，
   这是下一轮要看的第一个点。
5. **`pidof`/`service`/`getprop` 在极早期可能不存在**：beacon 输出空值或 `n/a`，
   不影响心跳，不会阻塞。
6. **AUTOCONFIG 文件位置**：取决于 A 线实现；`/run` 与 `/data/vendor` 两处都接受。

## 9. 验收判据（下一轮上机时）

设备侧（从 CDC 抓取）：

- UDC configured 后 2 s 内出现 `DIAG_READY` 与 `BEACON seq=1`；
- 复位前最后 10 行里必须有 `WDT`，且 `left=` 单调下降到接近 0；
- `USB` 行的 `udc=` 从 `configured` 变成别的值（或 `gadget_udc=none`）出现在复位前。

主机侧：

```powershell
python los23-diag-verify.py D:\capture\test-082\console-cdc.txt
```

- 六个 section 全部存在；
- 每个 section 的 `max_gap` ≤ 2× 它的周期（BEACON/WDT 10 s、PROC/USB 20 s、
  GFX 30 s、AUTOCONFIG 120 s）；`--expect-gap` 可整体覆盖；
- 最后一条 `WDT` 行含 `left=`；
- `AUTOCONFIG total=7`；
- 字节率 <200 B/s（证明没有退化成洪水）。

## 10. 本轮产物

```
docs/EVIDENCE/NO-ADB-DIAGNOSTICS.md                    本方案
host-work/session-helpers/2026-11-28-codex/los23-local/diag/
├── los23-diag-beacon.sh        设备侧低频 beacon（草案，POSIX sh）
├── tb371fc-diag-beacon.rc      Android init 服务定义（草案）
├── PATCH-PLAN.md               最小补丁：改哪些文件、插在哪、片段
├── los23-diag-verify.py        主机侧校验工具（含 --self-test）
└── OFFLINE-CHECK.txt           本轮离线实跑证据（bash -n、6 tick、校验输出）
```

离线已验证：`bash -n` 通过；WSL 实跑 6 个 tick（默认 5 s 节奏）输出
`DIAG_READY`/`BEACON`/`WDT`/`PROC`/`USB`/`GFX`/`AUTOCONFIG`/`DIAG_STOP`，
实测 53.2 B/s；`los23-diag-verify.py --self-test` 通过，并能对实跑输出给出
section 统计、逐节缺口告警与最后一行内容。
