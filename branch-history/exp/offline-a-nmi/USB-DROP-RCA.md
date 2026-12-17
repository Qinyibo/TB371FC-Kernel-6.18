# USB-DROP-RCA · test-080 掉线根因调查（第一版，离线）

数据：`D:\capture\test-080\`（logcat 378 MB / kmsg 123 MB / CDC 1.6 MB / usb-timeline 1456 条 / events 81 条 / snapshots 229 条）。
本轮未接触真机，未改动任何设备侧配置。

---

## 0. 一句话结论

**可以确认的只有一件事：Android 侧内核在 uptime 443.55 s 仍然健康（最后一行是普通 init 消息），完成过一次成功快照后 1.5 s，ADB 传输在 uptime ≈444.4 s 消失，此后 6.5 分钟没有再出现。**
**但这批数据无法证明"USB 设备消失"——主机侧 USB 采样 1456/1456 全部失败（`valid_samples=0`），整个运行期间主机对 USB 拓扑没有任何一条有效观测。因此"USB 掉线"目前是一个未经观测的推断；设备是否仍在总线上、是否换了总线位置，都不知道。**

---

## 1. 时间基准（两个独立锚点，互相吻合）

| 锚点 | 内容 | 来源 |
| --- | --- | --- |
| A | 12:08:16.532Z 快照正文首行 `442.98 2468.70` → Android 内核 uptime = 442.98 s | `snapshots.jsonl` 末条 |
| B | CDC 控制台最后一行的内核时间戳 `[92.146512]`，该 chunk 写于 12:02:25.751 → 起机时刻一致 | `console-chunks.jsonl` 末条 + `console-cdc.txt` 末行 |

解出 **t0 = 12:00:53.55Z**（A: 12:08:16.532 − 442.98 s；B: 12:02:25.751 − 92.15 s，两者相差 <0.1 s）。
校验：kmsg 首行 uptime 90.985 s ↔ 12:02:24.5，而 kmsg 流在 12:02:27.03 打开（环形缓冲最旧记录），自洽。

换算后（UTC，北京时间 +8）：

| uptime (s) | host UTC | 事件 |
| --- | --- | --- |
| 92.15 | 12:02:25.751 | CDC 控制台最后一个 chunk（此后 Android 接管 USB，COM4 消失） |
| 93.5 | 12:02:27.032 | ADB 上线，kmsg / logcat 流开始 |
| ~177–443 | 12:03:50–12:08:16 | zygote 与服务多次「exited 4 times before boot completed」，框架重启循环 |
| **442.98** | **12:08:16.532** | **最后一次成功快照**（watchdog state=active, timeout=30） |
| **443.55** | **≈12:08:16.85** | **最后一条内核消息**（普通 init 消息，见 §3） |
| **≈444.4** | **12:08:17.985** | **ADB 判定丢失**（last_seen 12:08:16.532，检测延迟 1.45 s） |
| — | 12:14:57 | 采集仍在继续（post-loss 窗口），期间无 ADB、无新 COM 口 |

---

## 2. 五件事必须分开：哪些是观测到的，哪些不是

| 事件 | 本批数据是否观测到 | 证据 |
| --- | --- | --- |
| ① **日志停止** | **是**，443.55 s | kmsg 末行 `443552532`；两个流都因 `no_adb_target` 在 12:08:17.641 停止写 |
| ② **ADB 失联** | **是**，upfront ≈444.4 s | `events.jsonl`: `adb_devices_gone` / `adb_lost`，`last_seen_utc=12:08:16.532`，`snapshot_ok=229, snapshot_fail=0`（没有超时过程，是突然消失） |
| ③ **USB 设备消失** | **未观测** | `usb-timeline.jsonl` 1456 条**全部** `sample_failed:true`（`pnputil sample invalid` → 切 `pnp` 后仍 invalid），`valid_samples=0`、`present=false`、`last_present_utc=null`。主机从未成功枚举过任何 USB 状态 |
| ④ **内核卡死** | **未观测**（无法排除） | 443.55 s 之前无 RCU stall / hardlockup / SError / panic（§3 计数）；443.55 s 之后没有通道 |
| ⑤ **实际复位** | **未观测** | 采集继续 6.5 min，无 ADB、无新 COM 口（R108 stage-1 的 CDC 会作为新串口被发现，之前 COM3→COM4 的发现逻辑有效）；没有任何下一次启动的 kmsg/PON |

**结论：真正被证明的只有 ① 和 ②。** ③④⑤ 都缺观测手段。上一轮"USB 掉线"的说法应当降级为"ADB 传输消失"。

---

## 3. 故障前最后 60 秒（uptime 380–444 s）关键片段

该窗口内 kmsg 共 4534 条非 audit 记录。按关键词统计：

| 关键词 | 命中 |
| --- | --- |
| `usb` / `gadget` / `udc` / `dwc3` / `ffs` / `adbd` | **0 / 0 / 0 / 0 / 0 / 0** |
| `watchdog` / `rcu` / `SError` / `smmu` / `panic` / `BUG` / `WARNING` | **全部 0** |
| `starting service` / `started service` | 511 / 511 |
| `received signal 6`（SIGABRT） | 64 |
| `exited 4 times before boot completed` | 166 |

即：**最后 60 秒内核里没有任何 USB、看门狗、RCU、内存错误或崩溃输出**，全部是 Android init 的服务崩溃循环。

末尾 8 行（`kernel-kmsg.txt` 行号 / uptime）：

```
L437365  442.818193  init: Service 'qvrd_vndr' (pid 17502) received signal 6
L437368  442.819429  init: process with updatable components 'qvrd_vndr' exited 4 times before boot completed
L437788  442.914631  init: Service 'sxrd' (pid 17504) received signal 6
L437813  442.916500  init: process with updatable components 'sxrd' exited 4 times before boot completed
L438421  443.550760  init: Service 'vendor.graphics.allocator' (pid 17565) exited with status 1 oneshot service took 0.047000 seconds in background
L438422  443.550819  init: Sending signal 9 to service 'vendor.graphics.allocator' (pid 17565) process group...
L438424  443.552532  init: Control message: Could not find 'vendor.qti.hardware.soter@1.0::ISoter/default' for ctl.interface_start from pid: 381
```

紧邻快照（442.98 s）的状态：`sys.boot_completed` 空、`Service activity/window: not found`、`audioserver` 在 running/restarting 之间抖动、`watchdog_state=active`、`watchdog_timeout=30`。
logcat 末行（444.04 s）显示 **system_server 又是新 PID 17567**（`Using CollectorTypeCMC GC`），证明框架此时仍在反复重启。

**"最后成功喂狗时间"在本批数据里无法得到**：这台机器的 kmsg 里没有 `watchdog_ping` tracepoint 记录（kmsg 不是 ftrace 通道），能证明的只有 442.98 s 时 `state=active`。要精确到秒，必须在下一轮把 `watchdog` ftrace 事件挂上（见 §6）。

---

## 4. 全程 USB 相关内核证据（都在 92 s 附近，之后 350 s 静默）

全程 `dwc3` 仅 3 条、`usb_gadget` 8 条、`UDC` 4 条、`usb.ffs` 11 条，全部集中在 92.18–96 s：

```
L517   92.179346  dwc3 a600000.usb: request ... was not queued to ep1in
L521   92.179680  WARNING: CPU: 5 PID: 383 at drivers/usb/gadget/function/u_serial.c:703 gs_close+0xf8/0x22c
L744   92.280250  init: Command 'write /config/usb_gadget/tb371fc-diag/UDC ${sys.usb.controller}' ... took 57ms and succeeded
L754   92.324656  dwc3 a600000.usb: request ... was not queued to ep0out
L763   92.385926  dwc3 a600000.usb: request ... was not queued to ep0out
L772   92.387647  init: Command 'write /config/usb_gadget/tb371fc-diag/UDC none' ... failed: No such device
L777   92.452256  init: Command 'write .../UDC ${sys.usb.controller}' ... took 62ms and succeeded
L792   92.894799  servicemanager: Caller(pid=865,...,u:r:usbd:s0) Could not find android.hardware.usb.gadget.IUsbGadget/default
```

读法：

- gadget 名 `tb371fc-diag`，由 `/system/etc/init/init.tb371fc-test-adb.rc` 在 `ro.boot.tb371fc_usb_adb=1 && sys.usb.ffs.ready=1` 时通过 configfs 写入 UDC 来绑定；这是本项目自建的诊断 gadget，不是 Android 标准 USB HAL。
- 92 s 那一段显示它**被连续重配两次**，其中一次 `write UDC none` 失败（`No such device` = 当时已经解绑）；随后重新绑定成功。也就是说这条通路**在开机阶段就是脆的**，但在 92 s 之后到 443 s 之间再没有任何重配记录。
- `u_serial.c:703 gs_close` 的 WARNING 与 `request was not queued to ep1in` 说明 CDC 串口 function 被关闭时端点仍在排队——这是 CDC（不是 adb）function 的清理路径，与最后的掉线没有直接时间关系，但说明 gadget 的 function 生命周期有已知的竞态。
- `IUsbGadget/default` 在 VINTF 里不存在，意味着 Android 的 `usbd` 无法用标准 HAL 管理这个 gadget，只能靠上面那条 rc 写 configfs。

---

## 5. 内核源码位置

| 主题 | 位置 |
| --- | --- |
| dwc3 控制器 / gadget | `drivers/usb/dwc3/core.c`、`drivers/usb/dwc3/gadget.c`（`was not queued to ep*` 出自 `__dwc3_gadget_kick_transfer`/`dwc3_gadget_ep_queue`） |
| configfs gadget 绑定 | `drivers/usb/gadget/configfs.c`（`UDC` 属性写 `No such device` 对应 `-ENODEV`；绑定/解绑在 `gadget_dev_*` + `usb_gadget_probe_driver`） |
| FunctionFS / adb | `drivers/usb/gadget/function/f_fs.c`（ep0 事件、`ffs_ep0_*`） |
| CDC 串口 function 清理 | `drivers/usb/gadget/function/u_serial.c:703`（本次 WARNING 点） |
| Android 侧 gadget 动作 | `/system/etc/init/init.tb371fc-test-adb.rc:12,16,18,19`（`write UDC none` / symlink / `write UDC`） |
| 看门狗 / 硬锁死 | `drivers/watchdog/qcom-wdt.c`、`kernel/watchdog.c:221`（`Watchdog detected hard LOCKUP`）、`arch/arm64/kernel/watchdog_hld.c` |
| 硬件看门狗 bite | `qcom_wdt_start()`（bark = timeout−pretimeout，bite = timeout） |

---

## 6. 最可能故障点排序（每条给支持/反对/缺什么）

### H1 · 主机侧 USB 链路/端口丢失（**当前无法排除，且观测缺位最严重**）
- 支持：主机 USB 采样在**整个运行期间**无一条有效（1456/1456 失败），说明主机侧 USB 查询本身异常（`pnputil` 与 `Get-CimInstance` 两条后端都 invalid）；Windows 侧端口掉电/选择性挂起/枚举失败都会表现为"设备消失"，而设备侧完全不需要有任何内核日志。
- 反对：12:08:16.5 快照仍正常，1.5 s 后消失；主机 USB 栈若整体故障，ADB 通常会更早出问题。
- 缺什么：Windows 事件日志（`Microsoft-Windows-USB-USBHUB3`、Kernel-PnP 事件）、一次有效的 `usb-timeline` 采样、换一台主机/换一根线/换一个口复现。

### H2 · 设备侧 dwc3/PHY 突发失效（**次可能**）
- 支持：若控制器挂死或 PHY 失去 VBUS，内核**不会**打出任何 USB 日志，和"最后 60 秒 USB 关键词命中 0"完全一致；92 s 已有 dwc3 端点排队异常与 u_serial WARNING，说明这条通路此前就不干净。
- 反对：92.9 s 之后连续 350 s 完全正常，没有任何劣化趋势；真机此前也出现过"USB 突然全没"的模式（076 系列）。
- 缺什么：dwc3 寄存器快照与中断计数（掉线前 5 s 抓 `/sys/kernel/debug/usb/*`、`/proc/interrupts` 的 dwc3 行）、`/sys/bus/platform/drivers/dwc3/*/mode`、PHY 的 VBUS 状态。

### H3 · gadget 重配置 / UDC unbind（**证据偏反对**）
- 支持：`init.tb371fc-test-adb.rc` 会在 `sys.usb.ffs.ready` 变化时重写 UDC，且 92 s 实测出现过 `write UDC none` 失败与重复绑定；如果最后一次 unbind 后没有 rebind，ADB 就永远不回来。
- 反对：最后 60 秒 `ffs`/`udc`/`adbd` 在内核日志里命中 **0**；`adbd` 不在被 init 杀掉的名单里（384 s 与 442 s 的 mass-kill 都是 zygote/audioserver/cameraserver/media/netd 等），说明 `sys.usb.ffs.ready` 没翻转、rc 没重跑。
- 缺什么：logcat 里 `adbd`/`usbd` 自身在最后 60 s 的输出（本轮 grep 只捞到 `flags_health_ch` 读 adbd 属性被 SELinux 拒的噪音，没有 adbd 服务事件）；`sys.usb.ffs.ready` 与 `sys.usb.controller` 的最后取值。

### H4 · 内核卡死 / SoC 复位（**不能排除，但缺证据**）
- 支持：全通道在同一秒内消失、无干净收尾，和"卡死或复位"形态一致；本机历史上确实存在启动后期 ~30 s 喂狗后硬复位的模式。
- 反对：若发生复位，硬超时 30 s 后 bite → R108 stage-1 会在约 20 s 内以 CDC 重新枚举并被主机发现（12:00:54 的 COM4 就是这样发现的）；但掉线后 6.5 分钟内没有任何新串口。
- 缺什么：复位后的 PON/`bootreason`、下一次启动的 kmsg（本轮采集没有覆盖到设备重启后的通道）；掉线瞬间的 `watchdog0/timeleft`、`/proc/interrupts` 的 wdt_bark 计数。

### H5 · 用户态崩溃循环拖垮 adbd（**可能性最低**）
- 支持：最后 60 秒是极端崩溃循环（511 次服务启动、166 次「4 连崩」、zygote 反复被杀、system_server 换新 PID），系统资源与 init 压力极大。
- 反对：adbd 是独立 init service，不在被杀名单；且崩溃循环已持续 260 s 而 ADB 一直正常。
- 缺什么：adbd 进程自身的最后日志与其父进程状态。

### 排序（当前证据强度）
**H1 ≈ H2 > H4 > H3 > H5**，并且 H1/H2/H4 的区分**全部依赖同一份缺失数据**：一个不经过 adbd、也不经过主机 pnp 查询的独立通道。

---

## 7. 缺什么数据（下一轮的最小实验）

1. **`usb-timeline` 必须先修好**：本轮 1456 条全废，等于 USB 维度完全没数据。至少要能记录 `VID_1D6B` 设备存在/消失的**有效**样本（`pnputil /enum-devices` 失败时不得转换成"设备不存在"，这一点已在 D 线任务里）。
2. **Windows 事件日志**：`Get-WinEvent -LogName 'Microsoft-Windows-Kernel-PnP/Configuration'` 与 USB hub 日志，覆盖 12:08:00–12:09:00。这是区分 H1 的唯一办法。
3. **不依赖 adbd 的内核通道**：`console=ttyGS0` 在 92 s 就被 Android 接管（CDC 消失），所以掉线瞬间没有第二条内核通道。要么保住 CDC 到全程，要么上 UART。
4. **看门狗节奏**：下一轮把 `watchdog` ftrace 事件挂上并落盘，才能给出"最后成功喂狗时间"（本轮只能给 `state=active`）。
5. **掉线前的 USB 内部状态**：定时抓 `/proc/interrupts`（dwc3/wdt_bark）、`/sys/kernel/debug/usb/dwc3/*`、`/sys/class/udc/*/state`。
6. **复位证据**：设备重启后立刻读 PMIC PON 与 `qcom_wdt` 的 `WDT_STS`；本轮完全没有覆盖到重启之后的任何通道。

---

## 8. 本轮明确排除的说法

- **"USB 设备在 12:08:17 消失"** —— 未观测。主机从未成功枚举过 USB 状态。
- **"fastboot 也没有了"** —— 设备当时跑的是 Android，本来就不会出现在 fastboot；这条不构成证据。
- **"gadget 故障"** —— 最后 60 秒没有任何 gadget/UDC/ffs/adbd 内核消息，反而是反证。
- **"内核崩溃"** —— 443.55 s 前无任何 panic/RCU/SError/看门狗输出；443.55 s 之后无通道，属于"未知"而不是"确认"。
- **"复位了"** —— 6.5 分钟内没有 R108 stage-1 重新枚举的迹象；但不能排除设备卡死或断电。

---

## 9. 与 076/080 已知模式的关系

test-076 系列的复位（uptime ≈250 s、USB 消失、PMIC Hard Reset+PS_HOLD）与本轮（uptime ≈444 s、ADB 消失、无 PMIC 数据）**不能直接算同一故障**：本轮连"是否复位"都没有证据，且掉线前 60 秒内核完全健康、只是用户态在崩溃循环。把两者强行归因会掩盖真正的差异。
