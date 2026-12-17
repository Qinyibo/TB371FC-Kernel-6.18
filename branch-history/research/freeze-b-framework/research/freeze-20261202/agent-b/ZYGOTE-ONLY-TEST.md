# ZYGOTE-ONLY-TEST：Zygote 与 SystemServer 可逆分离诊断

面向主执行端少数几轮真机执行。本文件只给可逆方案，**不操作设备**。候选补丁见 `patches/0001-zygote-only-no-start-system-server.candidate.md`，标注未真机验证。

## 0. 目的（路线二）

在不更换内核基线、不扩大 HAL 排除的前提下，把「Zygote 进程本身」和「Zygote 派生并初始化 SystemServer」分开：

- 若 **zygote-only 存活且 ADB 不丢**：故障边界在 SS 初始化（再跑门禁方案缩到阶段/函数）。
- 若 **zygote-only 也丢 ADB**：边界在 Zygote 运行时、或其带来的 cgroup/binder/图形路径，而不是 PMS 等 SS 服务。
- 对照已有 E3：test-125 停掉 zygote 后全程 ADB 仍在；127/128/130/131/132/133 一旦 SS 进入，随后都出现 ADB lost。

## 1. 推荐做法（最小、可逆）

不要改产品 rc 永久文件。用 **data 侧临时包装** 或 **属性切换的一次性 rc overlay**，启动 zygote 时去掉 `--start-system-server`。设备日志里 Zygote 是 `app_process … --zygote --start-system-server` 这一常规形态（由 init 的 starting service 'zygote' 与 `ZygoteInit` 行印证）。

建议属性（名称可改，但必须固定并写入采集清单）：

| 属性 | 含义 |
|---|---|
| `debug.tb371fc.zygote_only=1` | 进入分离模式（init/包装脚本读取） |
| `debug.tb371fc.zygote_only.phase` | 阶段标记：idle/enter/wait/released/timeout/recovered |
| `debug.tb371fc.zygote_only.release=1` | 安全放行：允许重新带 `--start-system-server` 启动 |
| `debug.tb371fc.zygote_only.deadline_s` | 自动恢复超时（建议 90–120s，可配） |

## 2. 进入 / 完成标记（必须打到 console + logcat + kmsg）

进入（在真正 `ctl.start zygote` 之前）：

```
TB371FC_ZO ENTER t_host=… up=$(cat /proc/uptime) boot_id=… prop=1
```

同时 `dmesg -w` / `echo` 到 `/dev/ttyGS0`（若仍在）和 `log -t TB371FC_ZO`。

Zygote 进程起来、确认 **没有** system_server 之后：

```
TB371FC_ZO READY up=… zy_pid=… ss_pid=NONE zygote_svc=$(getprop init.svc.zygote)
TB371FC_ZO WAIT  deadline=…  reason=forensic_window
```

完成（无论放行还是恢复）：

```
TB371FC_ZO DONE result=RELEASED|TIMEOUT_RECOVER|ABORT up=…
```

禁止只改属性不打点。采集侧要在 `events.jsonl` / console 能搜到这些前缀。

## 3. 可逆等待点

**等待点 ZO-W1**（唯一主等待点）：ZygoteInit 完成、socket 已听、`pidof zygote` 非空、`pidof system_server` 为空。

等待期间主执行端应做的断连前取证（缩小到可复现路径 / 抢自然栈）：

1. 记录三套时钟锚点：主机 UTC、`/proc/uptime`、`date`/`logcat -d` 墙钟、`boot_id`。
2. `cat /proc/$ZY_PID/{wchan,stack,syscall}`（若内核允许）、`lsof`/`ls -l /proc/$ZY_PID/fd` 摘要。
3. 轻量 `debuggerd -b $ZY_PID` 或 `kill -3` 仅在已确认不会立刻拖死 USB 时使用；先写 console 心跳。
4. 每 2s 打一行 `TB371FC_ZO HEARTBEAT up=… adb=… usb=… zy=… ss=…` 到 ttyGS0。
5. **不要**在此窗口再启 HAL 排除或换 cmdline。

退出等待的唯一合法路径见下一节，禁止静默继续派生 SS。

## 4. 安全放行条件

全部满足才允许 `debug.tb371fc.zygote_only.release=1` 并 **重启 zygote（带 `--start-system-server`）**（不能在运行中的 zygote 上“补打”该参数冒充成功）：

1. 已写入 `TB371FC_ZO READY`，且连续 ≥3 次心跳显示 `ss_pid=NONE`、zygote 仍为 `running`。
2. 主机侧 ADB 仍可见、USB 仍为 android_usb（或本轮约定的诊断复合设备），采集器未进入 snapshot_stall。
3. 取证包已落盘（至少：心跳日志、zygote 状态、uptime、boot_id）。
4. 操作人/脚本明确给出放行指令，或到达「仅当本轮目标就是放行进入 SS 门禁」的预定计划。

放行后立即打：

```
TB371FC_ZO RELEASE up=… next=SYSTEMSERVER_GATE
```

然后按 `SYSTEMSERVER-GATE-PLAN.md` 从 G0 开始，而不是让 SS 自由跑完。

## 5. 自动恢复

超时（`deadline_s`，建议 90s）或心跳失败（连续 3 次打点失败 / ADB 连续失败但 USB 仍在）时：

1. 先打 `TB371FC_ZO TIMEOUT` 或 `TB371FC_ZO ABORT`，再试图 `stop zygote`（回到 test-125 已验证可存活的「无 zygote/无 SS」状态）。
2. 恢复原始 zygote 启动参数备份（从 `/data/local/tmp/tb371fc-zo.bak` 拷回，或清属性使包装脚本走默认路径）。
3. **不要**在超时后自动带 `--start-system-server` 拉起 SS——那会把分离实验污染成又一次自然故障。若本轮计划就是「超时则进入门禁」，必须在计划里写明，并仍然经过安全放行检查。
4. 自动恢复成功后打 `TB371FC_ZO RECOVERED zygote=stopped ss=none`，采集继续至少到 post_loss 窗口结束，避免丢断连后 Stage-1 间隔。

失败回滚若 ADB 已丢：禁止再盲打 adb；只保留 console/USB 监控。这与当前采集器行为一致。

## 6. 建议的一轮脚本结构（主执行端执行，本仓库不改主工作树）

1. pre185 与既有轮一致：先停 zygote，打基线（中断、watchdog sysfs、cmdline、pstore 列表）。
2. 推包装脚本到 `/data/local/tmp/`，设 `debug.tb371fc.zygote_only=1`。
3. start zygote（无 `--start-system-server`），进入 ZO-W1，取证 60–90s。
4. 默认自动恢复为 stop zygote；只有明确计划才放行到 SS 门禁。
5. 同一镜像、同一内核基线，不要顺手改 panic/maxcpus（那是另一变量）。

## 7. 通过 / 失败判据

| 结果 | 判据 | 下一步 |
|---|---|---|
| ZO 通过 | 等待窗口内 ADB 不丢，ss 始终不存在，heartbeat 连续 | 放行进入 SYSTEMSERVER-GATE |
| ZO 失败 | 窗口内 ADB lost / USB 断 / zygote 自己被 init SIGKILL | 边界回到 Zygote 或更底层；暂停 SS 门禁，改为对 zygote 做断连前栈 |
| 无效 | zygote 没起来，或意外带上了 `--start-system-server` | 重做，不记入二分结论 |

## 8. 与已有轮次的关系（不得当成本方案已执行）

- test-125 是「无 zygote」而非「仅 zygote」，不能代替本实验。
- test-126/130 在 live 会话启动了完整 zygote（会派 SS），不是 zygote-only。
