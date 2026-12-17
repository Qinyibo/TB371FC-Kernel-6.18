# D-P1 采集器：参数契约、已验证命令与输出

状态：**修订完成，离线回归通过，未上机**（2026-11-30 第二轮，按 ChatGPT 审查意见）。
本文件替代 `docs/PORTING/OFFLINE-ROUND1-REVIEW.md` §5.1 里那条已经过时的命令。

- 采集器：`host-work/session-helpers/2026-11-28-codex/los23-local/los23-evidence-collect.py`
- 回归测试：同目录 `tests/`（`test_evidence_collect.py`、`check-collector.py`、
  `make-transcripts.py`、`transcripts/*.json`、`RESULTS.txt`）
- 真机 076 回放（保留原文件，未改动、未重新生成）：
  `los23-evidence-076-pretimeout-replay.json`

本轮没有执行任何 ADB / Fastboot / 串口 / 刷写 / 重启 / 改属性操作。
下面标注"已执行"的命令都是主机侧离线回放（`--simulate` / `--self-test`）。

---

## 1. 参数名统一

交接文档 §5.1 的旧写法与现行 canonical 名字不一致，已按"两套都接受、文档只写
canonical"处理（`build_parser()` 里用 argparse 多选项串实现）。位置参数只有一个：
输出目录。

| 交接文档 §5.1 旧写法 | 现行 canonical | 备注 |
|---|---|---|
| `--adb <adb.exe>` | `--adb` | 不变 |
| `--serial HA1W0JA3` | `--adb-serial` | 仍接受 `--serial`；留空＝自动取唯一在线设备 |
| `--cdc-com COM<n>` | `--console-port` | 仍接受 `--cdc-com`；留空＝自动发现并跟随 |
| `--usb-poll-ms 300` | `--usb-interval 0.2` | 仍接受 `--usb-poll-ms`（毫秒）；两者同给→报错 |
| `--duration-sec 600` | `--seconds` | 仍接受 `--duration-sec` |
| `--post-loss-seconds 60` | `--post-loss-seconds` | 不变；语义已改为"只延长、不缩短" |
| `--out D:\capture\test-079` | 位置参数 `<OUT>` | 仍接受 `--out`；两者同给且不同→报错 |

新增（本轮为修复审查意见而加）：

| 参数 | 默认 | 用途 |
|---|---|---|
| `--adb-port`（可重复）/ `--adb-ports a,b` | 5037 5038 5039 | 只探测已存在的本地 ADB server，不另起 server |
| `--adb-stall-snapshots N` | 3 | 连续 N 次快照失败即宣告 ADB 通道失效（adbd 卡死但 server 仍列设备的情形） |
| `--console-probe SEC` | 1.0 | 已打开的 COM 口多久复核一次存在性 |
| `--self-test` | — | 回放仓库内 076 时序并断言 |
| `--simulate TRANSCRIPT` | — | 回放任意时序文件，不碰硬件、不需要 pyserial |

`--serial HA1W0JA3` 与 `--adb-serial TB371FC-LINUX618-DIAG` 是两种设备标识
（前者是机器序列号，后者是诊断 gadget 的 USB 串号）。显式给出时按 `adb -s` 精确匹配；
**不确定时请省略**，采集器会在恰好一个在线设备时自动选中，多于一个就报
`adb_device_ambiguous` 并继续只读。

## 2. 已验证的 Windows PowerShell 命令

### 2.1 采集（真机，下一轮执行；本轮只做参数解析验证）

```powershell
$collector = "C:\Users\Administrator\Documents\Codex\2026-11-28\new-chat-4\work\offline\wt-d-evidence\host-work\session-helpers\2026-11-28-codex\los23-local\los23-evidence-collect.py"

python $collector `
  "D:\capture\test-079" `
  --adb "D:\TB371FC\platform-tools\adb.exe" `
  --console-port COM7 `
  --usb-interval 0.2 `
  --seconds 600 `
  --post-loss-seconds 60 `
  --handshake
```

- 输出目录是**位置参数**，必须不存在（采集器自己创建，拒绝覆盖旧证据）。
- `--adb-serial` 仅在多设备或需要锁定某台时加。
- 不加 `--console-port` 也能跑：CDC 线程会自动发现 1D6B:0104..0107 的 COM 口，
  端口消失时重开、COM 号变了跟着换（下一节第 8 项）。
- **`--handshake` 让采集器自己完成 R108 握手**（见 §8）：不再需要第二个进程去抢同一个
  COM 口。它只写一行 `TB371FC-LINUX618\n`，其余时间只读。
- 结束时打印 `log_last_output` / `adb_lost` / `usb_disconnect_detected` 三个时刻，
  并把完整结果写进 `timebase.json`。
- 退出码：0 = 采集完成；2 = 命令行用法错误；3 = 采集完成但 `--handshake` 没送出去
  （超时 / 没等到 0104 端口 / 写失败）。3 不影响证据文件，只是让脚本能一眼看出来。

### 2.2 同一条链路的离线验收（已执行）

```powershell
python $collector `
  "$env:TEMP\test-079-dry" `
  --adb "D:\TB371FC\platform-tools\adb.exe" `
  --adb-serial TB371FC-LINUX618-DIAG `
  --console-port COM7 `
  --usb-interval 0.2 `
  --seconds 600 `
  --post-loss-seconds 60 `
  --simulate "C:\Users\Administrator\Documents\Codex\2026-11-28\new-chat-4\work\offline\wt-d-evidence\host-work\session-helpers\2026-11-28-codex\los23-local\los23-evidence-076-pretimeout-replay.json"
```

实际输出（`tests/RESULTS.txt` §3 原文）：

```
{
  "log_last_output": "2026-11-30T06:28:23.451+00:00",
  "adb_lost": "2026-11-30T06:28:23.451+00:00",
  "usb_disconnect_detected": "2026-11-30T06:28:57.944+00:00"
}
{
  "last_snapshot_uptime_s": 248.54,
  "fit_residual_max_s": 0.0251,
  "last_kmsg_uptime_s": 253.712,
  "adb_lost_uptime_s": 253.712,
  "usb_absence_detected_uptime_s": 288.207,
  "last_evidence_uptime_s": 253.712,
  "unlogged_window_s": 34.495,
  "adb_loss_to_usb_disconnect_s": 34.495
}
simulated capture: ... (transcript_ended)
```

这三个数与第一轮手工拟合的 253.7 s / 288.2 s / 34.5 s 一致，说明换算链路没有偏差。

### 2.3 静态检查与回归

```powershell
cd "C:\Users\Administrator\Documents\Codex\2026-11-28\new-chat-4\work\offline\wt-d-evidence\host-work\session-helpers\2026-11-28-codex\los23-local"
python tests\check-collector.py
python -m unittest discover -s tests -v
python los23-evidence-collect.py --self-test
```

退出码：0 = 通过；1 = 断言失败 / 静态检查失败；2 = 命令行用法错误（argparse）。

## 3. 输出契约

| 文件 | 内容 | 落盘方式 |
|---|---|---|
| `events.jsonl` | 状态跳变（见下） | 每条 flush+fsync |
| `usb-timeline.jsonl` | 每个**有效** USB 样本一行；`sample_failed: true` 表示这次 pnputil 调用无效 | 每样本 flush+fsync |
| `snapshots.jsonl` | 每次 ADB 快照（`/proc/uptime`、boot_id、RTC、printk 级别、watchdog 状态） | 每条 |
| `console-cdc.txt` | CDC 控制台原始字节 | 每 chunk flush+fsync |
| `console-chunks.jsonl` | 每个 chunk 的 `host_monotonic_ns` + **来源 COM 口** | 每 chunk |
| `handshake-writes.txt` | 实际写到 stage-1 控制台的字节（只有 `--handshake` 才会出现，最多 17 B） | 写成功后一次 |
| `kernel-kmsg.txt` / `android-logcat.txt` | ADB 流 | 每 `--fsync-seconds` |
| `timebase.json` | 时间基准与三路关键时刻 | 收工一次 |
| `SHA256SUMS` | 除自身外全部产物的 sha256 | 收工一次 |

`events.jsonl` 主要事件：

| 事件 | 含义 |
|---|---|
| `capture_started` / `capture_finished` | 起止；finished 带 `reason` |
| `usb_changed`、`usb_present`、`usb_absent`、`usb_reappeared` | 复合器件状态 |
| `usb_class_changed` | **分别**记录 `android_usb` / `r108_stage1` / `fastboot` 的出现与消失 |
| `usb_sample_failed`、`usb_sample_recovered` | pnputil 失败；状态保持不变 |
| `adb_not_yet_visible` | 启动阶段还没有设备——**不是失联** |
| `adb_devices_visible`、`adb_devices_gone`、`adb_lost`、`adb_recovered` | ADB 通道；`adb_lost` 带 `cause`（`device_absent` / `server_unreachable` / `snapshot_stall`） |
| `adb_snapshot_stalled` | 连续 `--adb-stall-snapshots`（默认 3）次快照失败但 transport 仍在线——**列在表里 ≠ shell 能用** |
| `adb_device_ambiguous`、`adb_serial_not_found` | 多设备但没给 `--adb-serial`（不猜）；给了却不在任何端口上 |
| `console_attached`、`console_detached`、`console_opened` | COM 口生命周期；detach 带 `reason`，重新绑定带 `rebound_from` |
| `console_enum_failed` | COM 枚举失败——**不是端口消失**，状态保持不变 |
| `handshake_armed` / `handshake_marker_seen` | 握手窗口开始 / 看到哪个标记（`cpu`、`ready`） |
| `handshake_sent` | 触发串已写入（带 `after_arm_s`、`cpu_marker_before_ready`） |
| `handshake_timeout` / `handshake_incomplete` / `handshake_never_armed` | 没送出去：超时 / 采集先结束 / 从没等到 0104 端口 |
| `handshake_write_failed` | 写触发串失败（不重试，只记一次） |
| `post_loss_window_armed`、`post_loss_window_extended` | 失联窗口；`extended` 为假时说明计划时长更长、没有被缩短 |
| `collector_crashed` | 某一路线程异常退出（其余两路继续；正常情况下不应出现） |

`timebase.json` 结构：

```
boots[]          每个 boot_id 一组：samples / slope / intercept / residual_max_s /
                 first_mono_s / last_mono_s / first_uptime / last_uptime / RTC 偏移
active_boot      样本已拟合、且最晚的那个 boot
timeline{}       capture_started | kernel_log_last_output | console_last_output |
                 log_last_output | adb_last_seen | adb_lost | usb_last_present |
                 usb_disconnect_detected | usb_reappeared | capture_finished
derived{}        下列数值化结果
batch{}          usb_samples / usb_sample_failures / adb_ok_snapshots /
                 adb_counters{probes, transport_visible_polls,
                 transport_absent_polls, snapshot_ok, snapshot_fail,
                 snapshot_failure_streak, stall_events, lost_count,
                 last_ports_probed} /
                 handshake{enabled, armed, sent, timed_out, write_failed,
                 port, cpu_marker, ready_seen} /
                 console_bytes / console_reopens / deadline{extended,extensions} /
                 collector_crashes
```

`batch.adb_counters` 把 **transport 可见性**和 **shell 成功率**分开计：
`transport_visible_polls` 只说明设备在 `adb devices` 里，`snapshot_ok/fail` 才说明
`adb shell` 能不能用。`snapshot_failure_streak` 只由"成功完成的快照"清零。

**审查要求的三个时刻是分开的三个键**，互不覆盖：

| 键 | 含义 | 076 实测 |
|---|---|---|
| `timeline.log_last_output` | 最后一条日志字节（kmsg 或 CDC，带 `channel`） | 253.712 s（kmsg） |
| `timeline.adb_lost` | 设备被看见过之后的第一次 ADB 失联（带 `cause`） | 253.712 s（`device_absent`） |
| `timeline.usb_disconnect_detected` | 第一个"有效但无匹配接口"的 USB 样本 | 288.207 s |

每个 timeline 条目都带 `source`、`host_monotonic_ns`、`utc`，能拟合时还带
`boot_id`、`kernel_uptime_s`、`extrapolation_s`（越过最后一次快照多远）和
`fit_residual_max_s`。`derived` 里的 uptime 一律用**该事件所属 boot** 的拟合，
不会拿后来的 boot 去外推前一个 boot 的事件。

## 4. 十项审查意见 → 实现 → 回归测试

| # | 审查意见 | 实现位置 | 回归 |
|---|---|---|---|
| 1 | 统一 argparse 与交接文档参数名 | `build_parser()`（多选项串）+ 本文 §1 | `test_cli_accepts_every_documented_name`、`check-collector.py` |
| 2 | 输出目录位置参数 + 实测命令 | `parser.add_argument('output', nargs='?')`；`--out` 仅作别名 | 同上 + 本文 §2（命令逐字执行过） |
| 3 | `--seconds` / `--post-loss-seconds` 真正生效 | `Deadline` + `main()` 主循环 + `replay()` 同一套判断 | `test_planned_duration_is_enforced`、`test_post_loss_extends_but_never_shortens`、`test_deadline_only_extends` |
| 4 | 启动阶段没 ADB ≠ 失联 | `Collector.note_adb()`：`adb_ever_seen` 未置位时只发 `adb_not_yet_visible`，不 arm 窗口 | `test_adb_late_appearance_is_not_a_loss` |
| 5 | ADB 失联后 CDC 继续 | 三线程 + `arm_post_loss` 只延长 | `test_adb_loss_keeps_cdc_running` |
| 6 | 只有有效 USB 转换才算断开；pnputil 失败≠空列表 | `pnputil_inventory()` 失败/无 `Instance ID` 返回 `None`；`note_usb_failure()` 不改状态 | `test_pnputil_failure_is_not_a_disconnect`、`test_pnputil_failure_modes_are_not_an_empty_list` |
| 7 | Android / R108 Stage-1 / Fastboot 分别记录 | `USB_RULES` + `classify_usb()` + `usb_class_changed` | `test_three_usb_classes_are_separate`、`test_usb_classification` |
| 8 | CDC 动态发现、断开、重开 | `CdcState.update()`（live 与回放共用）+ `LiveRun._console_step()` | `test_com_number_change`、`test_cdc_port_vanishes_without_adb_loss` |
| 9 | 优先要求 pyserial，禁止无超时阻塞读 | `pyserial_available()` 在 live 启动前强制检查；`open_console()` 只走 pyserial | `test_pyserial_is_required_for_live_capture` |
| 10 | USB / CDC / ADB 三路独立 | `LiveRun._guarded()` 每路独立异常边界；USB 采样不再调用 COM 枚举（读 `collector.com_ports`） | `Capture.batch['collector_crashes'] == []`（每个用例都断言） |

回放保真：`tests/test_evidence_collect.py::test_real_076_replay_is_preserved...`
先校验原文件（34 步、末步 398.015、末端 R108），再断言
253.712 / 253.712 / 288.207 / 34.495 / 残差 < 50 ms，并断言**没有伪造 console 字节**；
另外用 `--seconds 300` 再跑一次，证明到点就停、不会凭空多出一个断开。

## 5. 替换 `OFFLINE-ROUND1-REVIEW.md` §5.1 的文本

那段 bash 命令（`--serial` / `--cdc-com` / `--usb-poll-ms` / `--duration-sec` /
`--out`）已不是 canonical 写法。建议整段替换为：

````markdown
### 5.1 第一优先：补上 34.5 s 盲区（D-P1）

```powershell
$collector = "<repo>\host-work\session-helpers\2026-11-28-codex\los23-local\los23-evidence-collect.py"
python $collector "D:\capture\test-079" `
  --adb "D:\TB371FC\platform-tools\adb.exe" `
  --console-port COM7 --usb-interval 0.2 `
  --seconds 600 --post-loss-seconds 60
```

验收：
- `timebase.json` 的 `timeline.log_last_output` / `timeline.adb_lost` /
  `timeline.usb_disconnect_detected` 三个键都出现，且 `unlogged_window_s` < 1 s
- `usb-timeline.jsonl` 有 Android→[]→R108 三条记录，`usb_class_changed` 分开记
- `console-cdc.txt` 覆盖到复位时刻；`console-chunks.jsonl` 的 chunk 时间连续
- `batch.collector_crashes` 为空、`batch.usb_sample_failures` 与 `usb_sample_failed`
  事件能对上
````

## 6. 仍然存在的问题（下一轮才知道）

1. **真机一条命令都没跑过**。本轮只做了参数解析 + 离线回放；live 路径（pnputil、
   pyserial、ADB socket）未在任何设备上验证。第一次上机请先 `--seconds 60` 短跑一遍，
   确认三个文件都在长，再做正式轮次。
2. **CDC 端口在 adbd 起来时的短暂消失**（gadget `UDC none` → 重配 → 重新 attach）
   会触发一次 `console_detached` + `console_attached`。这是真实行为，不是误判；
   报告里要按 `attached_for_s` 区分"短暂重配"和"真掉线"。
3. **pnputil 输出格式**只在 Windows 10/11 上验证过。若某版本把 `Instance ID` 改成
   本地化标签，采集器会把它判为"无效样本"（而不是空设备列表），表现为
   `usb_sample_failed` 一直涨——这是安全的失败方向，但下一轮要检查这个计数。
4. **ADB 快照的 `-s` 选择器**：`--adb-serial` 用设备序列号还是 USB 串号取决于
   adb server 的报告方式。首次上机请先跑 `adb devices -l` 核对，或干脆省略该参数。
5. **`timeline.adb_lost` 与 `timeline.log_last_output` 可能同刻**：076 里两者都在
   最后一次成功轮询上（最后一条 kmsg 与"设备消失"在同一次采样里被看到）。这是数据
   性质，不是字段合并——`source` / `channel` 仍然分开记录。

---

## 7. Round 3 修订（第二轮审查发现的缺陷）

只改采集器与测试，未上机。原 18 项测试全部保留，新增 8 项，共 26 项通过。

| # | 审查意见 | 实现 | 回归 |
|---|---|---|---|
| 1 | 多 ADB 端口必须全部检查 | `probe_adb_ports()` 对每个端口都发 `host:devices`，函数内没有 `break`；5037 返回空列表不再提前结束 | `test_multi_port_empty_server_does_not_hide_the_device` |
| 2 | 精确匹配 serial；未指定时正确处理唯一/多个在线设备 | `select_adb_target()`：给了 serial 就跨端口精确匹配；没给时只有"全端口合计恰好一个在线设备"才选，多个一律不选并记 `adb_device_ambiguous`，给了却找不到记 `adb_serial_not_found` | `test_exact_serial_wins_over_a_device_on_an_earlier_port`（含"5037 有别的设备、5038 有目标"与"多设备不给 serial"两个子场景） |
| 3 | server 列表在线 ≠ shell 正常 | 快照结果独立判定；连续失败进 `adb_snapshot_stalled` | `test_three_shell_timeouts_trigger_a_stall` |
| 4 | 修复 `note_adb` 错误清零失败计数 | 删掉 `note_adb()` 里的 `adb_consecutive_failures = 0`；静态检查守住"只允许 `__init__` 与 `note_snapshot()` 成功分支出现该赋值" | 同上 + `check-collector.py` |
| 5 | 分离 transport 可见性与快照成功率 | `batch.adb_counters`：`probes` / `transport_visible_polls` / `transport_absent_polls` / `snapshot_ok` / `snapshot_fail` / `snapshot_failure_streak` / `stall_events` | `test_snapshot_recovery_clears_the_failure_streak` |
| 6 | 只有成功完成快照才清零失败计数 | `note_snapshot()` 的 `ok` 分支是唯一清零处 | 同上（断言 streak 序列 `[1,2,0,0]`） |
| 7 | 连续三次快照失败必须触发 `adb_snapshot_stalled` | `--adb-stall-snapshots`（默认 3）+ `adb_snapshot_stalled` 事件 + `adb_lost(cause=snapshot_stall)` | `test_three_shell_timeouts_trigger_a_stall`（断言 consecutive=3、只触发一次） |
| 8 | `serial_ports` 三态返回 | 返回 `list` / `[]` / `None`；pyserial 抛错才落到注册表，注册表不可读返回 `None`，键不存在返回 `[]` | `test_com_enumeration_failure_is_not_a_disconnect` |
| 9 | COM 枚举失败不得制造 `console_detached` | `CdcState.update(None)` 直接返回、保留端口并记 `console_enum_failed`；`_console_step` 的存活探测遇到 `None` 也不计 miss | 同上 + `test_com_number_change_after_an_enumeration_blip` |
| 10 | 保留自动发现、COM 号跟随、独立采集 | `CdcState` 与 `_console_step` 的既有逻辑未改；只把"失败"从"空列表"里拆出来 | `test_real_disconnect_then_reenumeration`、`test_cdc_keeps_writing_while_the_adb_shell_is_stalled` |

新增 8 个测试（`tests/test_evidence_collect.py`）：

| 测试 | 覆盖 |
|---|---|
| `test_multi_port_empty_server_does_not_hide_the_device` | 5037 空、5038 有目标；断言每轮两个端口都被探测 |
| `test_exact_serial_wins_over_a_device_on_an_earlier_port` | 5037 有别的设备 + 5038 有目标；有/无 `--adb-serial` 两种行为 |
| `test_three_shell_timeouts_trigger_a_stall` | server 正常但 `adb shell` 连续三次超时 |
| `test_snapshot_recovery_clears_the_failure_streak` | 快照恢复后计数正确清零、未误报 stall |
| `test_com_enumeration_failure_is_not_a_disconnect` | COM 枚举短暂失败但端口仍在线；`serial_ports` 三态 |
| `test_com_number_change_after_an_enumeration_blip` | 枚举抖动 + COM7→COM9，只 detach 一次 |
| `test_real_disconnect_then_reenumeration` | 真断开 → R108 → 新 boot 回到 COM9（新增 `t11` 时序） |
| `test_cdc_keeps_writing_while_the_adb_shell_is_stalled` | ADB shell 卡死期间 CDC 继续写 |

保留项复核（未改动、未放宽）：原始 076 回放文件、253.712 s、288.207 s、34.495 s
四个数仍由 `test_real_076_replay_is_preserved_and_reproduces_the_gap` 逐字断言，
原 18 项测试一条没删、断言标准没降。

语义取舍（供审查确认）：**多个在线设备且未给 `--adb-serial` 时，采集器不猜**：
记 `adb_device_ambiguous` + `adb_channel_unusable(cause=target_ambiguous)`，
保持只读不连接，并按失联窗口延长采集——但**不写 `adb_lost`**，因为设备并没有消失
（`timeline.adb_lost` 只表示"设备从列表里没了"）。给了 `--adb-serial` 却不在任何
端口上时记 `adb_serial_not_found`；若此前从没见过目标设备，也不判失联。理由是猜错
设备比少采一轮更糟；真机单台时不受影响。

---

## 8. `--handshake`：采集器自己完成 R108 交接（Round 3.5）

**要解决的问题**：R108 交接需要主机往 stage-1 控制台写一行，而采集器要读同一个 COM 口。
两个进程抢一个口必然有一方拿不到（Windows 上是独占打开），于是要么丢日志、要么握手失败。
现在由**读口的那一个进程**顺手把触发串写出去，端口全程只打开一次。

### 8.1 协议（以设备侧脚本为准）

| 项 | 值 | 来源 |
|---|---|---|
| 标记 1 | `online CPUs: 0` | 本轮审查指定 |
| 标记 2 | `6.18 handoff ready: waiting for one host trigger` | `scripts/tb371fc-r108-source-handoff.sh` L67 |
| 触发串 | `TB371FC-LINUX618\n`（17 B，LF 结尾） | 同脚本 L68–L70 |
| 设备侧窗口 | 70 s，超时回 bootloader | 同脚本 L68 |
| 主机侧窗口 | 60 s（`--handshake-timeout`） | 本采集器 |

### 8.2 行为

1. 只在 stage-1 端口（`1D6B:0104`）上 arm；同时存在 0104 与 0106 时优先 0104。
2. 读与写用**同一个已打开的句柄**；写触发串不关闭、不重开端口，日志没有断档。
3. 缓冲区里**两个标记都在**才写；跨 chunk 拆开的标记也能拼上（保留 64 KB 滚动窗口）。
4. 只写一次。写成功记 `handshake_sent`，并把 17 B 落到 `handshake-writes.txt`。
5. 60 s 内没凑齐 → `handshake_timeout`（带 `missing`），**不写**，按原逻辑继续采集，
   退出码 **3**。
6. 从没等到 0104 端口 → `handshake_never_armed`，同样不写、退出码 3。
7. 写失败 → `handshake_write_failed`，不重试（避免变成重试风暴），退出码 3。
8. 不加 `--handshake` 时行为与之前**完全一致**：不写、不产生任何 handshake 事件，
   回归测试逐字节比较了加与不加两次运行的 `console-cdc.txt`。

### 8.3 用法

```powershell
python $collector "D:\capture\test-079" `
  --adb "D:\TB371FC\platform-tools\adb.exe" `
  --console-port COM7 --usb-interval 0.2 `
  --seconds 600 --post-loss-seconds 60 `
  --handshake
```

操作面上这意味着：**test-079 不再需要单独跑触发脚本**，采集器是唯一的 COM 口持有者。
（旧流程里 `los23-console-reboot.py` / 手工发送触发串的步骤可以整段去掉。）

### 8.4 需要在上机前确认的一点

`online CPUs: 0` 这条字面量**不在当前设备侧脚本里**：`tb371fc-r108-source-handoff.sh`
L27 只是静默执行 `[ "$online" = 0 ]`，而 L91 的 `online=$online` 是在**接受触发串之后**
才打印的。也就是说：

- 如果 6.18 交接内核确实会打印 `online CPUs: 0`，默认配置直接可用；
- 如果实际打印的是别的字面量（例如 `online=0` 或 `cpus: 0`），默认配置会等到 60 s 超时、
  不写触发串，设备 70 s 后自己回 bootloader——**不会挂死，但这一轮白跑**。

现场兜底：`--handshake-cpu-marker "实际字面量"`（只覆盖 CPU 标记，其余逻辑不变）。
建议 ChatGPT 在批准 test-079 前核对这条设备侧输出；`handshake_timeout.missing` 会直接
指出是哪个标记没等到。

### 8.5 回归

| 测试 | 内容 |
|---|---|
| `test_handshake_writes_the_trigger_exactly_once` | `t12`：CPU 标记 → ready 标记（跨两个 chunk）→ 恰好写一次 17 B、`handshake_sent` 存在、写后继续收到日志、端口未重开；同一 transcript 不加 `--handshake` 时零写入、零 handshake 事件、console 字节完全相同 |
| `test_handshake_timeout_writes_nothing` | `t13`：只有 CPU 标记 → 无写入、`handshake_timeout(missing=['ready'])`、退出码 3、超时后仍继续采集 |

`check-collector.py` 另外把 `HANDSHAKE_TRIGGER` / `HANDSHAKE_READY` 与
`scripts/tb371fc-r108-source-handoff.sh` 里的字符串做交叉核对，防止两边漂移。

---

## 9. Round 3.6 / test-080 修复

### 9.1 ADB 端口自动查找（不再假定 5038）

- 默认 `--adb-serial` **锁定** `TB371FC-LINUX618-DIAG`（`--adb-serial-auto` 才回到
  "唯一在线设备"模式，多设备时不猜）。
- 每轮依次探测 `--adb-port`/`--adb-ports`（默认 5037 5038 5039）；**任何一个端口返回
  空列表都不会让探测提前结束**，只要别的端口上有目标 serial 就用那个端口。
- 一旦选中，该端口在后续轮次里排在探测顺序最前面并被固定使用；每次切换都写
  `adb_attached`，首次锁定写 `adb_port_locked{adb_port, serials, ports_probed}`。
- 每一次快照记录 `adb_port`，`batch.adb_counters.last_ports_probed` 和
  `adb_port_locked.ports_probed` 能直接回答"实际用了哪个端口"。
- 实测口径（离线）：5037 有设备 → 锁 5037；5038 有设备 → 锁 5038；两个都有 →
  锁第一个探到的端口且不再重锁；5037 是别的设备、5038 是目标 → 锁 5038。

### 9.2 Windows USB 枚举（pnputil → PnP 回退）

test-080 实测 `pnputil /enum-devices /connected` 的解析**全部失败**（2230 条
`sample_failed`），所以采集器不再把 pnputil 当成唯一来源：

| 后端 | 命令 | 用途 |
|---|---|---|
| `pnputil` | `pnputil /enum-devices /connected`（~11 ms） | 首选，默认周期 `--usb-interval 0.2` |
| `pnp` | `powershell -NoProfile -NonInteractive -Command "Get-CimInstance Win32_PnPEntity -Filter \"Present = TRUE\" \| %{ $_.PNPDeviceID }; '__PSE_END__'"`（~198 ms） | 回退，周期 `--usb-pnp-interval 0.5` |

- `--usb-backend auto`（默认）：连续 `--usb-backend-switch 3` 次无效 pnputil 样本后
  切到 `pnp`，并写 `usb_backend_switched{from,to,failed_samples}`；之后一直用 pnp。
- `--usb-backend pnp` 直接从 PnP 开始（推荐给 test-080，避免先丢 3 个样本）。
- 有效性判据：pnputil 必须至少出现一行 `Instance ID`；pnp 必须出现 `__PSE_END__`
  哨兵。两者不满足都是"无效样本"，**保留上一条有效状态并标 `stale`**，
  `usb-timeline.jsonl` 里写 `sample_failed: true`，绝不写 null 覆盖。
- 每条有效样本都带 `backend` 字段，`batch.channels.usb.backend` 给出最终来源。

### 9.3 时长与接续

| 参数 | 默认 | 说明 |
|---|---|---|
| `--seconds` | **3600** | 计划采集时长 |
| `--post-loss-seconds` | **120** | 失联后继续采（覆盖 R108 重新枚举 + Fastboot） |
| `--extend-seconds` | 0 | 到点时设备仍在运行 → 每 `SEC` 自动接续一次；0 = 到点就停 |

- "设备仍在运行"= USB 有匹配接口 / ADB 在线 / 最近 10 s 内有 console、kmsg、
  快照或 USB 样本。到点满足 → 写 `capture_extended{extension_s, new_stop_utc}` 并继续，
  可重复。
- test-080 建议：`--seconds 3600 --extend-seconds 600 --post-loss-seconds 120`。
- **不会**因为 USB 重配置、CDC 静默、ADB 掉线而结束：唯一的停止条件是
  截止时刻（含接续）或 Ctrl-C。

### 9.4 证明"真的收到数据"

- `events.jsonl` 每 `--progress-seconds`（默认 30）写一条 `progress`，内容是
  `channel_counters()`：USB 的 samples/valid/failed/changes/backend/present，
  ADB 的 snapshot_ok/fail/kmsg_bytes/kmsg_lines/logcat_bytes/streams，
  CDC 的 bytes/chunks/port/reopens，以及各通道最后一个数据时刻。
- `timebase.json` 的 `batch.channels` 是同一份计数器的收工快照；两个 `progress`
  之间计数器不动 = 通道真的没数据，而不是线程还活着。
- `timebase.json` 仍然分别给出 `timeline.log_last_output` / `timeline.adb_lost` /
  `timeline.usb_disconnect_detected` / `timeline.usb_reappeared` 四个时刻。

### 9.5 回归

新增 5 项：`test_port_5037_locks_the_target`、`test_port_5038_locks_the_target`、
`test_both_ports_lock_the_serial_not_the_number`、
`test_pnputil_failure_falls_back_to_pnp`、
`test_deadline_extends_while_the_device_is_running`。原有 28 项全部保留，共 **33 项通过**。



