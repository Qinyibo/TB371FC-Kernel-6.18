# LOS23 采集缺口清单（test-076 之后）

对象：TB371FC 离线研发组，下一次真机测试（test-079 及以后）。
输入：`host-work/session-helpers/2026-11-28-codex/los23-local/los23-capture-android.py`、
`los23-watch-usb.ps1`、`los23-watch-adb.py`，以及
`evidence/los23/local-test-076-quiet-console/`、
`evidence/los23/local-test-076-watchdog-pretimeout/` 的原始采集目录
（`outputs/tb371fc-linux618-android16/local-test-076-*`）。

每条给出：缺什么 / 会导致什么误判 / 怎么补 / 证据在哪。修补后的采集器见
`los23-evidence-collect.py`（同一目录），时间基准见 `TIMEBASE.md`。

---

## 0. 先纠正一个前提：不是"约 3 秒"，是约 34.5 秒

test-076 的两轮都有同一现象，但此前把"最后一帧内核日志到 USB 消失"当成约 3 秒。
用两次采集里 48 / 155 个 `(host_monotonic, /proc/uptime)` 锚点做最小二乘后，
USB 消失对应的内核 uptime 是可算的：

| 轮次 | 拟合（uptime = slope×host_mono + intercept） | 残差 | 最后一次快照 | 最后一条 kmsg | USB 消失（主机） | USB 消失（折算 uptime） | 未记录窗口 |
|---|---|---|---|---|---|---|---|
| quiet-console | 1.000021592·h − 21629.512 | ≤42 ms | 252.50 s @06:20:55.842 | 253.773 s | 06:21:32.439 | 289.10 s | **35.3 s** |
| watchdog-pretimeout | 1.000049445·h − 22076.543 | ≤33 ms | 252.99 s @06:28:22.716 | 253.708 s | 06:28:57.947 | 288.21 s | **34.5 s** |

两轮独立数据给出同一结论：

- 内核日志止于 253.7 s；ADB 在折算 uptime ≈257 s 起不再响应；USB 器件一直挂到 ≈288 s 才掉。
- 最后一次成功喂狗分别是 249.824 s 和 250.659 s；`+30 s` 硬超时 = 279.82 s / 280.66 s，
  落在 USB 掉线前 7.5–9.3 s。两轮差 1.8 s，和"硬复位 + bootloader + R108 重新枚举"的固定开销一致。
- 也就是说：**复位时刻可以由主机侧时序单独算出来，且与 watchdog 硬超时对齐**；
  缺口不是"3 秒"，而是那 34.5 秒里没有第二通道。

这个换算现在由 `los23-evidence-collect.py` 在收工时写进 `timebase.json` 的 `derived`
（`unlogged_window_s`），不再手算。同一套算法回放真实 076 时序得到
`usb_absence_detected_uptime_s = 288.207`、`unlogged_window_s = 34.495`，与上表一致。

---

## 1. USB 采样被 ADB 阻塞，粒度 5.8 s

- 缺什么：`los23-capture-android.py` 是单线程循环，顺序为
  `adb 设备探测 → Get-PnpDevice(约 406 ms) → adb shell 快照(timeout 4 s) → sleep 2 s`。
  ADB 一挂，每轮固定 ≈5.8 s，`usb_changed` 只能落在这一格上。
- 误判风险：复位时刻误差 ±5.8 s，足以把"bark 后 7–9 s 掉线"和"立即掉线"混为一谈；
  也看不出 R108（0104）窗口是 16 s 还是 2 s。
- 证据：`local-test-076-watchdog-pretimeout/snapshots-tail.jsonl` 六条超时快照间隔
  5.77/5.76/5.77/5.79/5.76 s；`events.jsonl` 中 `usb_changed []` 距首个超时 30 s。
- 补法：USB 采样独立线程，`pnputil /enum-devices /connected` 单次实测 11 ms
  （`Get-PnpDevice -PresentOnly` 406 ms、CIM 198 ms），周期 `--usb-interval 0.2`，
  并且**该线程里绝不调用 adb**，也不自己做 COM 枚举（用 CDC 线程维护的
  `collector.com_ports` 快照）。掉线检测精度 ≤0.21 s。
  `pnputil` 失败/超时/输出里没有 `Instance ID` 一律记 `usb_sample_failed`，
  **USB 状态保持不变**，绝不转成"空设备列表"。

## 2. Android 运行期没有 ADB 之外的第二个通道

- 缺什么：内核 console 是 `ttyGS0`（`los23-pack-local.sh` 的 cmdline 里
  `console=ttyGS0`），Android 诊断 gadget 的 `configs/c.1` 保留 `acm.usb0`
  （`host-work/scripts/test_ack16_diagnostic_init.py` 断言该 symlink），
  `los23-console-reboot.py` 也证明 VID 1D6B PID 0104 端点能读到 Android 的
  `console:/ $` 提示符。但 test-076 全程没有任何进程打开这个 COM 口。
- 误判风险：253.7–288.2 s 全黑，无法区分"内核整体挂死"与"只是 adbd/watchdogd 卡住"；
  bark IRQ、panic、D-state 堆栈都拿不到。
- 证据：`local-test-076-*/stage1-cdc.log`、`stage2-cdc.log`（1.2 MB / 0.39 MB）
  证明这条通道在 stage1/stage2 可用；`stage2-cdc.log` 恰好止于 gadget 切到 0106
  （82.07 s），此后无人接手。`console-level.txt` 的 `ttyGS0 -W- (EC p )` 说明它仍是 console。
- 补法：主机侧 COM 跟随线程，自动认 1D6B:0104/0106 的端口，掉线自动重开；
  输出 `console-cdc.txt` + `console-chunks.jsonl`（每个 chunk 带 host_monotonic）。
  下一轮第一件要验证的事：ADB 死后这条通道是否还在出字。

## 3. watchdog bark 只写在 tracefs，ADB 一死就失明

- 缺什么：`los23-watchdog-trace.sh` 原本把 `trace_pipe` 后台重定向到 `/dev/ttyGS0`，
  但 test-076 的 `--watchdog` 分支改成走 `adb shell` 读 `trace_pipe`；
  ADB 掉线即中断，buffer 随 DDR 一起没。
- 误判风险：无法证明 265.66 s 的 pretimeout IRQ 是否真的触发，
  也无法证明 280.66 s 的 bite 是 watchdog 还是别的 PS_HOLD 来源。
- 证据：`local-test-076-watchdog-pretimeout/watchdog-trace.txt` 只到最后一次成功 ping
  （250.659468），`watchdog-pretimeout.txt` 证明 pretimeout 已从 1 改成 15、
  hard timeout 30、IRQ 132 `wdt_bark` 存在；`kernel-tail.txt` 里没有 bark 行。
- 补法：恢复"设备侧后台进程把 trace_pipe 写 ttyGS0"，由主机 COM 线程收；
  该进程不依赖 adb。buffer 从 16 KB 提到 512 KB，并同时使能
  `events/watchdog`、`events/irq`、`events/sched`。

## 4. pstore/ramoops 注册成功但 PS_HOLD 之后为空，容易被读成"没出事"

- 缺什么：没有把"pstore 为空"和"没有 panic"区分开。
- 误判风险：报告里写"残置 pstore 无记录"，会被下一轮当成"复位前无异常"的证据。
- 证据：`local-test-042-ramoops-report/stage2-excerpts.txt`：
  `ramoops: using 0x100000@0x9e400000`、`printk: legacy console [ramoops-1] enabled`、
  `pstore: Registered ramoops as persistent store backend`；
  `local-test-041-readback/host-result.txt`：`pstore mounted but contained no previous-boot record`。
  `local-test-076-*` 的 `console-level.txt` 里 `ramoops-1 -W- (E p a)` 也说明 console backend 在。
- 补法：把 ramoops 记为"该复位路径下的负结果"。要判定它是否可用，需要一次
  **warm reset**（panic + `panic_timeout=10`、或 `echo c > /proc/sysrq-trigger`）
  与一次 **PS_HOLD 硬复位** 的对照：若 warm reset 有记录而 PS_HOLD 没有，
  说明 bootloader 重新训练 DDR 清掉了保留区，ramoops 对 PS_HOLD 无效。

## 5. 时间基准不完整：只有 host monotonic + UTC

- 缺什么：老采集器不记 boot_id、设备 RTC（`date +%s`）、也没有 dmesg 与主机的锚点。
- 误判风险：logcat `threadtime` 是设备墙钟（设备没有 NTP/GNSS），无法与主机事件对齐；
  设备回到 R108 后是**另一个内核**、另一个 boot_id，日志归属无法判定。
- 证据：`local-test-076-*/events.jsonl` 只有 `utc` 和 `host_monotonic_ns`；
  `watchdog-trace.txt` 首行 `trace_ready uptime=141.07 876.15` 是唯一的设备锚点。
- 补法：每次快照同时取 `/proc/uptime`、`/proc/sys/kernel/random/boot_id`、`date +%s`；
  收工按 boot_id 分组拟合，写 `timebase.json`（slope/intercept/residual/RTC 偏移）。

## 6. "关键日志实时落盘"只对了一半

- 缺什么：`adb logcat` 和 `cat /dev/kmsg` 是子进程直接写文件 fd，主机侧没有 fsync、
  没有"最后写入时刻"心跳。通道死了和"这段时间没输出"看起来一样。
- 误判风险：把流文件的结尾当成设备最后一条日志；本次 USB 掉线前 34.5 s 的沉默
  被误读成"内核停了"，而实际可能是 adb 通道先死。
- 证据：`kernel-kmsg.txt` 58.9 MB、`android-logcat.txt` 184.9 MB，结尾即断，
  没有任何"流已停止"的标记；`events.jsonl` 也没有 `stream_stopped`。
- 补法：改为 PIPE + 写线程，写后 `flush`，每 `--fsync-seconds 0.5` 一次 `fsync`，
  记录 `stream_started/stream_stopped` 与 `chunks/bytes/last_write`。

## 7. console loglevel 在关键轮次被压到 4

- 缺什么：本轮为"越过 Phase 600"把控制台级别从 8 改回 4
  （`local-test-076-quiet-console/console-level.txt`：`before 8` → `after 4`）。
- 误判风险：即使有 console 通道，info 级（loglevel 6）的挂死线索也会被丢掉；
  一个 `dev_warn` 级 bark 会保留，但驱动自己的诊断行不会。
- 补法：诊断轮保持 `loglevel=7` 或至少 6；同时把 `dmesg -n` 的实际值记进快照。

## 8. 设备丢失后不继续采

- 缺什么：老采集器到 `--seconds` 或 fastboot 就退出，没有"掉线后固定再采 N 秒"，
  而 R108 重新枚举分别在掉线后 16.3 s / 17.6 s 才出现。
- 误判风险：漏掉重新枚举与 R108 侧的自述（`TB371FC R108 source handoff`、
  `boot ID`、PMIC 上电原因），也就丢掉"复位是否真的发生、以什么方式发生"。
- 证据：`local-test-076-quiet-console/events.jsonl` 06:21:32.439 `[]` → 06:21:48.784
  `VID_1D6B&PID_0104`；`local-test-076-watchdog-pretimeout` 同型 17.6 s。
- 补法：`--post-loss-seconds 60`，掉线即延长窗口，USB/console/adb 三条线都继续跑；
  且这个窗口**只延长、不缩短**（`Deadline.extend_for_loss`），计划时长更长时不会被
  一次早发失联截断。

## 9. 复位原因目前只能从"下一次 boot"读到

- 缺什么：采集器不固化 PMIC 复位原因。
- 证据：`local-test-076-*/reset-pmic.txt`：
  `PMIC@SID0 Power-on reason: Triggered from Hard Reset and 'cold' boot`、
  `Power-off reason: Triggered from PS_HOLD`。这是现在唯一可靠的复位后验证据。
- 补法：快照里加 `dmesg | grep -i 'qpnp-power-on'`（或直接读
  `/sys/class/.../power_on_reason` 若存在），并在报告模板里强制引用。

---

## 排除矩阵需要的、本轮还拿不到的结论

1. 253.7–288.2 s 之间内核是否还活着（靠 CDC console 通道，见 2）。
2. 265.66 s 的 pretimeout bark 是否触发（靠 trace 走 ttyGS0，见 3）。
3. 28x s 的复位是 watchdog bite 还是独立 PS_HOLD（PMIC + bark 两条证据合起来判）。
4. 挂死是全 SoC 静默还是仅 printk 子系统（console 通道有字=后者，无字=前者）。
5. CPU 停在何处（需要 pseudo-NMI/hardlockup 在 bite 前打出栈，见 `LOST-ADB.md` §8）。

---

## 10. 第二轮修订状态（2026-11-30，按 ChatGPT 审查意见）

采集器按审查意见改了十项，全部离线回归通过，**未上机**。逐条对照见
`COLLECTOR-CLI.md` §4；参数契约与已验证命令见 `COLLECTOR-CLI.md` §1–§3。

与本文直接相关的行为变化：

1. **USB 采样与 ADB 彻底解耦**（§1）：USB 线程只调 `pnputil`，不调 adb，也不做
   COM 枚举；COM 端口清单由 CDC 线程维护。
2. **pnputil 失败不再等于"设备没了"**（§1）：失败样本只记 `usb_sample_failed`，
   状态保持；只有"有效样本里没有匹配接口"才能判定物理断开。
3. **Android / R108 Stage-1 / Fastboot 分别记录**：`usb_class_changed` 按
   `android_usb`、`r108_stage1`、`fastboot` 三类各发一条，不再只有一个复合列表。
4. **失联窗口只延长不缩短**（§8）：`Deadline.extend_for_loss`，计划时长更长时不会被
   早发失联截断；窗口是否真的推迟了停止时刻写在 `post_loss_window_armed.extended`。
5. **启动阶段没有 ADB 不算失联**：只记 `adb_not_yet_visible`，不 arm 窗口。
6. **CDC 动态跟随**（§2）：自动发现、掉线重开、COM 号变化跟随，
   每个 chunk 记录来源端口，重新绑定时带 `rebound_from`。
7. **pyserial 强制要求**：live 模式启动前检查，缺失直接以退出码 2 结束，
   不再退化成无超时的阻塞读。
8. **三个时刻分开写**：`timebase.json` 的 `timeline.log_last_output` /
   `timeline.adb_lost` / `timeline.usb_disconnect_detected`，各带 `source` 与
   `boot_id`，见 `TIMEBASE.md` §3.1。

回归证据：`los23-local/tests/RESULTS.txt`（18 个用例 + 静态检查 + 一条逐字执行的
PowerShell 命令输出）；合成场景在 `tests/transcripts/`，真实 076 回放仍是
`los23-evidence-076-pretimeout-replay.json`（未改动）。

仍待真机验证：CDC 通道在 ADB 死后是否仍出字（§2），以及 pnputil 输出格式是否与
采集器的解析一致（`batch.usb_sample_failures` 是否为 0）。
