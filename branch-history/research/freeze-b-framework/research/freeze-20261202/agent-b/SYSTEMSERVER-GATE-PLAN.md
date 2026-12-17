# SYSTEMSERVER-GATE-PLAN：SystemServer 初始化阶段可逆门禁

面向主执行端少数几轮。禁止无条件跳过服务并伪造成功。不换内核基线，不扩大 HAL 排除。候选补丁：`patches/0002-systemserver-phase-gates.candidate.md`（未真机验证，非本机源码树摘录）。

## 0. 目的

把触发路径缩到具体初始化阶段（必要时再缩到 Java/JNI/系统调用），并在每个等待点留下断连前取证（心跳、wchan/stack、binder、console）。日志依据见 `SYSTEMSERVER-CALLGRAPH.md`。

公共观测（E3）：在未停 power HAL 的 127/131/132/133，SS 走完 `WaitForDisplay` 与 `OnBootPhase_100`，`StartDomainVerificationService` 已完成，**最后一条 Timing 是 `StartPackageManagerService`（无 took to complete）**，随后 ADB 在一段时间后丢失。126/130 因实验停了 `vendor.power`，日志停在 `StartPowerManager`，这是混淆因素。

## 1. 门禁点（只设少数几道，不列 100 个服务）

| 门 | 插入位置（以本机已出现的 Timing 名为准） | 为什么在这里 |
|---|---|---|
| G0 | `Entered the Android system server!` 之后、`StartWatchdog` 完成之后 | 确认 SS 进程与 watchdog 线程已建立，尚未碰 Power/Display/PMS |
| G1 | `StartActivityManager` 完成之后、`StartPowerManager` **之前** | 把 126/130 的 IPower 混淆挡在门外；检验 AMS 启动是否已足以触发故障 |
| G2 | `WaitForDisplay` 与 `OnBootPhase_100` 完成之后、`StartPackageManagerService` **之前** | 对准 127/131/132/133 最后公共观测点 |
| G3 | `StartPackageManagerService` **返回之后**、`startCoreServices` 入口之前 | 判断 PMS 是否为充分条件；PMS 内部再细分成下一轮，本轮不要拆 100 个 PMS 子步骤 |

一轮只主动停在 **一道** 门（其它门记录但不阻塞），用二分：先 G2，失败则退到 G1/G0，通过则进 G3。四轮以内应能定位阶段。

## 2. 进入 / 完成标记

属性：

- `debug.tb371fc.ss_gate=G0|G1|G2|G3`
- `debug.tb371fc.ss_gate.phase=enter|wait|released|timeout|dumped`
- `debug.tb371fc.ss_gate.go=G0|…`（放行指定门）
- `debug.tb371fc.ss_gate.deadline_s`（建议 60–90s）

日志前缀必须同时进 logcat、kmsg（`pr_info` 或 `Log.i` + 写 ttyGS0）：

```
TB371FC_SSG ENTER gate=G2 up=… wall=… pid=… boot_id=…
TB371FC_SSG WAIT  gate=G2 next=StartPackageManagerService
TB371FC_SSG HEARTBEAT gate=G2 n=… up=… wchan=… adb_hint=…
TB371FC_SSG LEAVE gate=G2 reason=RELEASED|TIMEOUT|ABORT
```

进入门时 **禁止** 把后续服务的 Timing 打成 took to complete。没跑的服务就不要写完成。

## 3. 可逆等待点

每道门的等待实现必须是 **阻塞等待属性/文件**（例如轮询 `debug.tb371fc.ss_gate.go` 或 `/data/local/tmp/ss_gate_go`），而不是 `return` 掉后面的 `startXxxLocked()`。

等待循环建议 200–500ms 一次，每次：

1. 写 `TB371FC_SSG HEARTBEAT` 到 ttyGS0（断连后还能在 console 看到最后一门）。
2. 若 `/proc/self/wchan` 或主线程栈可写，则每 5s 追加到 `/data/local/tmp/ss_gate_stack.txt`，并 `echo` 摘要到 console。
3. 可选：`dumpsys` 太重，默认不做；优先 `cat /proc/self/stack`、`/proc/self/wchan`、binder 状态。
4. 到达 deadline 走自动恢复，不继续偷偷初始化。

可逆：属性清零或 `stop zygote` 即可离开；不得留下永久 skip 标志。

## 4. 安全放行条件

对当前门，下列全部满足才允许 `ss_gate.go=<本门>`：

1. 已有对应 `ENTER`+`WAIT` 标记，且心跳在主机侧仍持续（或 console 仍在刷）。
2. 本轮取证文件已同步（至少心跳 + wchan/stack 摘要 + 三套时钟锚点）。
3. 不是用「跳过本服务并返回成功」的方式离开。放行后必须 **真正调用** 下一个初始化函数，并给它打正常的 `SystemServerTiming`。
4. 若目标是「本轮只观察到此门、不放行」，则不要设 `go`，让自动恢复停 Zygote/SS，回到 no-SS 稳态（test-125 已表明无 SS 时可保 ADB）。

## 5. 自动恢复

deadline 到，或心跳写 tty 失败且 ADB 已 stall：

1. 打 `TB371FC_SSG TIMEOUT gate=… dumping=1`。
2. **先转储再退出**：`ActivityThread`/`Debug.dumpHprofData` 非必须；优先 tombstone 友好的 `Debug.dumpJavaBacktraceToFile`（若存在）或向本进程发送诊断信号，把 Java/JNI/kernel stack 尽量写到 pstore/console。失败也要打点。
3. 然后 `Process.setArgV0` 无要求；用 `SystemProperties.set("ctl.stop","zygote")` 或由主机 adb `stop zygote` 结束 SS（SS 是 zygote 子进程，停 zygote 是已验证的可逆路径）。
4. 不得在超时后「跳过 PMS 并继续 startCoreServices」——那是伪造成功。
5. 恢复后属性复位：`ss_gate.phase=dumped`，避免下一轮误放行。

## 6. 推荐执行顺序（主执行端）

在 **ZYGOTE-ONLY 已通过** 的同一镜像/同一内核基线上：

| 轮 | 门 | 预期 |
|---|---|---|
| R1 | 只跑到 G2 等待满窗 | 若 ADB 仍在：故障不在 G2 之前；若丢失：故障在进入 SS 后、PMS 前（含 AMS/Power/Display） |
| R2 | 按 R1 结果二分到 G1 或 G3 | 缩到 Power 前或 PMS 后 |
| R3 | 只打开失败那一侧的相邻门 | 确认可复现 |
| R4 | 在触发门内打开预断开栈（更密的 HEARTBEAT + debuggerd） | 争取自然故障栈；成功则以此函数为中心交叉审计 |

每轮保留 timebase、usb-timeline、console。测量 USB 断开到 Stage-1 间隔（见 FAULT-BOUNDARIES 第 3 条），但不要把间隔差当成已验证的 hardlockup 根因。

## 7. 明确禁止

- 禁止 `if (DEBUG_SKIP_PMS) return;` 然后继续 `startCoreServices` 并宣称开机成功。
- 禁止本轮再叠一套停 11 个 HAL 的实验。
- 禁止把「logcat 最后一行是 StartPackageManagerService」写成「PMS 已确认死锁」。
