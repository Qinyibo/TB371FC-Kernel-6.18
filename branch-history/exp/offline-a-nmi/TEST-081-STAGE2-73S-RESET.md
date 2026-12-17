> **本文已被 `TEST-081-STAGE2-WINDOW-REVISED.md` 取代。** 第三轮（run5）实测窗口为 62.711 s，与本文假设的「固定 73 秒」不符；「固定超时」框架作废，仅保留其中已证伪的定时器清单与 file:line 供追溯。

# TEST-081 · stage2 起来后约 73 秒固定复位的机制调查（第一版）

数据：`evidence/los23/test-081-r2-reset/`（run1/run2 的 events 与 usb-timeline，来自 `6d21afd`）、`D:\capture\test-081-run1/`、以及本轮实际使用的 stage-2 initramfs `/init`（`local-test-081-autoconfig-r2/init`）与仓库脚本。
本轮未接触设备、未改任何超时、未关看门狗。

---

## 0. 结论先行

1. **"73 秒"这个数值在项目自己控制的定时器里没有对应项。** 仓库里最接近的是 70 s（stage-1 等待主机触发的读超时，`scripts/tb371fc-r108-source-handoff.sh:68`）和 120 s（initramfs 自动回退 deadline，`scripts/tb371fc-linux618-autoreturn.sh:19`）。**按任务约束，不能凭"接近"就把它们当根因**；本文把它们列为候选并给出证伪理由。
2. **两轮差 0.188 s 不能当成"两种机制"的证据**：采集的 USB 采样间隔是 0.2 s（`capture_started.usb_interval = 0.2`），两个端点各自带 ±0.2 s 量化误差，差值不确定度约 ±0.4 s。**0.188 s 落在量化噪声内**，两轮应视为同一固定间隔（约 72.6–72.9 s）。
3. 目前证据最强的是**PMIC watchdog**：恢复期 `/proc/interrupts` 里确认存在 `wdog-snarl`（IRQ 487）与 `wdog-bark`（IRQ 488）两个 PMIC 中断（`console-cdc.txt:351-352`）。它的 bark/bite 超时由 XBL 配置，**不在本仓库内**，必须从设备读。
4. **本批数据无法在"PMIC watchdog / APCS watchdog / Android 用户态 reboot"三者之间定论**——三者都能产生"固定间隔 + PMIC 记 Hard Reset + PS_HOLD"的同一签名。缺的那份数据在 §6。

---

## 1. 锚点复核（从原始 events 重新计算）

| | Run 1 | Run 2 |
| --- | --- | --- |
| PID 0106 出现（`usb_changed`，`VID_1D6B&PID_0106`） | 15:49:48.392 | 15:56:05.503 |
| USB 消失（`usb_absent`） | 15:51:01.236 | 15:57:18.159 |
| **间隔** | **72.844 s** | **72.656 s** |
| 差值 | **0.188 s** | |
| 采集采样间隔 | 0.2 s | 0.2 s |
| 复位后 R108 重新枚举 | +10.875 s | +17.937 s |

PID 0106 的语义已确认：`host-work/session-helpers/2026-11-28-codex/los23-local/los23-tb371fc-adb.rc:13` 写着
`write /config/usb_gadget/tb371fc-diag/idProduct 0x0106`，该 rc 在 `sys.usb.ffs.ready=1` 时执行。
**所以 0106 出现 = adbd 的 FFS 就绪、Android init 把同一个 `tb371fc-diag` gadget 解绑（`UDC none`）→ 改 idProduct → 重新绑定 UDC。**
它是一个"事件锚点"，不是某个定时器的起点；把 73 s 从它算起只是因为它是复位前最后一个主机可见事件。

补充（同一批数据里的一致现象）：

| | Run 1 | Run 2 |
| --- | --- | --- |
| CDC 控制台最后一块数据 | 15:49:46.674 | 15:56:02.878 |
| 距 0106 出现 | −1.718 s | −2.625 s |

即"CDC 控制台先死 1.7–2.6 s，然后 gadget 以 0106 重新枚举"——这正是 rc 里 `UDC none` → 改 idProduct → 重新绑定的顺序，**说明 0106 事件本身是正常的 USB 重配置，不是故障**。

---

## 2. 为什么两轮只差 0.188 s（必须能解释）

- 两个端点都来自 `usb-timeline.jsonl` 的采样，间隔 0.2 s；`usb_absent` 事件由"有效样本里没有匹配接口"触发（`events.jsonl`: `reason=valid_sample_without_matching_interface`）。
- 因此每个端点的真实时刻落在 `[t_observed − 0.2, t_observed]`；间隔的真实值落在 `72.66 ± 0.4 s`。
- **0.188 s 小于该不确定度，属于采样量化，不需要第二套机制解释。**
- 反过来说：如果两轮差到 1 s 以上，才需要怀疑"两个不同定时器"。目前的证据支持"同一固定间隔"。

> 顺带纠正一个口径：之前用 `android_usb(PID 0104)` 出现作为起点得到 161.5/165.7 s，差 4.2 s——那个差**大于**量化误差，说明 0104→0106 这一段的时长本身在两轮之间不稳定（88.66 s vs 93.03 s），**不能**用它当固定锚点。以 0106 为锚点的 73 s 才是稳定的那个量。

---

## 3. 窗口内到底发生了什么（0106 → 复位）

host 侧（两轮一致）：

1. adbd 的 FFS 就绪 → Android init 执行 `los23-tb371fc-adb.rc`：`UDC none` → `idProduct 0x0106` → 加 `ffs.adb` → 重新写 UDC（`los23-tb371fc-adb.rc:11-20`）。
2. 主机看到 PID 0104 消失、PID 0106 出现（这就是 t=0）。
3. 之后 **72.6–72.9 s 内主机再没有收到任何 USB 状态变化**（期间每 0.2 s 一次采样，全部 present）。
4. 然后 USB 消失；10.9 s（run1）/17.9 s（run2）后 R108 stage-1 重新枚举 → 是**真正的复位**，不是单纯 USB 掉线。

设备侧（已知、来自上一轮 console 记录）：

- 控制台在 0106 之前 1.7–2.6 s 就断了（`UDC none` 拆掉 CDC），所以**这 73 秒内设备侧没有任何内核输出通道**。
- 上一轮记录：AUTOCONFIG 六项在 uptime ≈88 s 全部 OK、`surfaceflinger` 已启动、**zygote 仍 `<unset>`**、无 panic/oops/BUG。

也就是说：**73 秒的窗口完全在"内核活着但没人看得见"的状态里**，复位前的最后 60–70 秒内核输出为零。

---

## 4. 候选机制清单（按证据强度排序）

### C1 · PMIC watchdog（`wdog-bark` / `wdog-snarl`）——**最强候选**
- 证据：恢复期 `/proc/interrupts` 里存在两条 PMIC 中断：`487: 0 pmic_arb 559939620 Edge wdog-snarl`、`488: 0 pmic_arb 560005156 Edge wdog-bark`（`D:\capture\test-081-run1\console-cdc.txt:351-352`）。
- 驱动：`CONFIG_PM8916_WATCHDOG=m`（`kernel-boot-watchdog-l3-csd/out/.config`），即 PMIC WDT 驱动是模块，注册后会成为第二个 `/dev/watchdog*`。
- 超时值：**不在本仓库**，由 XBL/PMIC 配置（bark 提前量、bite 总时长）。这正是"必须从设备读"的那份数据。
- 支持：固定间隔、与用户态状态无关、PMIC 侧记 Hard Reset + PS_HOLD 的签名完全一致；上一轮记录过 bark/snarl 计数有增长。
- 反对：本次 run1 的恢复期转储里两条计数都是 **0**（注意：那是**新启动**里的观测，按约束不能直接归属上一次内核；且 PMIC 寄存器在 PS_HOLD 断电后是否保持也未确认）。
- 缺什么：复位前一刻的 `wdog-bark`/`wdog-snarl` 计数、`/sys/class/watchdog/*/timeout`（PMIC 那个实例）、`pm8916_wdt` 模块的加载时刻。

### C2 · APCS watchdog（`qcom_wdt`，30 s）+ 喂狗在某点停止——**次强**
- 证据：`drivers/watchdog/qcom-wdt.c` 的 `qcom_wdt_start()`：`bark = timeout − pretimeout`、`bite = timeout`；本机实测 `timeout=30`、`pretimeout=1`（test-080 快照）。
- 内核配置：`CONFIG_QCOM_WDT=y`、`CONFIG_WATCHDOG_NOWAYOUT=y`、`CONFIG_WATCHDOG_HANDLE_BOOT_ENABLED=y`、`CONFIG_WATCHDOG_OPEN_TIMEOUT=0`（cmdline 覆盖为 `watchdog.open_timeout=480`，`los23-pack-local.sh:24,264`）。
- 支持：30 s 是硬超时，只要"最后一帧喂狗"落在 0106+43 s 附近，bite 就落在 0106+73 s。
- 反对：73 s 不是 30 s 的整数倍；要成立必须额外假设"喂狗在 0106+43 s 停止"，而本批数据**没有任何喂狗记录**（kmsg 里没有 `watchdog_ping`，见 test-080 分析）。
- 缺什么：`watchdog_ping` ftrace 事件（掉线前 73 s 全窗口）、`/proc/interrupts` 里 `wdt_bark` 的计数。

### C3 · Android 用户态主动 reboot（`sys.powerctl` / `reboot_on_failure`）
- 证据：Android init 的服务定义与 `reboot_on_failure` 语义属 Android 源树，不在本仓库；本轮未拿到 logcat（两轮都没起 ADB）。
- 支持：能精确到固定秒数（服务超时/重试计数是定值），且会表现为"设备重启、USB 消失"。
- 反对：用户态 reboot 走 `sys.powerctl`，通常会在 PMIC 留下 **`Power-off reason: SOFT`**（软件关机），而这两轮记录的是 **PS_HOLD**；`PS_HOLD` 更像 SoC 侧硬复位/看门狗路径。
- 缺什么：logcat 里 `init: Reboot` / `sys.powerctl` 的最后一条。

### C4 · initramfs 的 120 s 自动回退（**已证伪，但必须写明**）
- 位置：`scripts/tb371fc-linux618-autoreturn.sh:16-20`（`refresh_deadline`：`now + 120`）、`:36-47`（每 2 s 轮询，到点 `restart_board bootloader`）。
- 证伪 1：数值是 **120 s**，不是 73 s。
- 证伪 2：**本轮实际使用的 init（`local-test-081-autoconfig-r2/init`）根本没有调用 `start_autoreturn`**——它只在 `if [ -r "$autoreturn" ]; then` 里 source 该文件，全文没有 `start_autoreturn` 调用。
- 证伪 3：该路径调用 `restart_board bootloader` → `/bin/tb371fc-reboot`，会回到 **Fastboot（VID_18D1）**；而两轮复位后先出现的是 **R108 stage-1（VID_1D6B&PID_0104）**，说明是硬复位后重新进 recovery，不是这条路径。

### C5 · stage-1 等待主机触发的 70 s 读超时（**已证伪**）
- 位置：`scripts/tb371fc-r108-source-handoff.sh:68`：`timeout -s KILL 70 ... read -r line < /dev/ttyGS0`；超时则 `report '6.18 handoff trigger was not received: rebooting to bootloader'` 并 `/bin/tb371fc-reboot`（`:80-83`）。
- 证伪：两轮 `handshake_sent` 都在 `ready` 之后 19 s 内完成（`events.jsonl`：`after_arm_s=19.016 / 18.875`），该 read 已返回，定时器不可能还在跑；而且 70 s 的起点是 `ready`（15:47:48.9），70 s 后是 15:48:58.9，与 15:51:01 的复位相差 2 分多钟。

### C6 · initramfs 的 20 分钟兜底（**已证伪**）
- 位置：`local-test-081-autoconfig-r2/init:49-52`：`( sleep 1200; /bin/tb371fc-reboot ) &`。
- 数值 1200 s，与 73 s 无关；且它同样走 `tb371fc-reboot`（→ Fastboot）。

### C7 · 内核 `watchdog.open_timeout`（**已证伪**）
- 位置：`los23-pack-local.sh:24`（默认 480）、`:264`（写入 cmdline）；部分配方用 1120。
- 语义：内核在无人打开 `/dev/watchdog` 前持续喂狗的时长；480/1120 s 与 73 s 无关。

### C8 · gadget 重配置失败导致"USB 不再回来"（**不能解释复位**）
- 位置：`los23-tb371fc-adb.rc:11-20`（`UDC none` → 改 idProduct → 重新写 UDC）。
- 它能解释"USB 消失且不回来"，但**不能解释 R108 在 10.9/17.9 s 后重新枚举**（那是复位）。
- 而且 0106 事件本身就是这条 rc 成功执行的结果，说明该路径当时是好的。

---

## 5. 排序与判据小结

| 候选 | 数值来源 | 能否解释 73 s | 当前证据 |
| --- | --- | --- | --- |
| C1 PMIC watchdog | XBL/PMIC（**不在仓库**） | **能**（若 bite=73 s 量级） | 中断存在；计数在新启动里为 0，待设备读 |
| C2 APCS watchdog | `qcom-wdt.c`，timeout=30 | 需附加"喂狗在 +43 s 停" | 无喂狗记录，缺 trace |
| C3 用户态 reboot | Android 源树 | 能（若某服务超时定值） | PS_HOLD 更像硬复位，反证 |
| C4/C5/C6/C7 | 本仓库 | **否**（120/70/1200/480） | 已证伪，理由见上 |
| C8 gadget 重配置 | 本仓库 | 否（解释不了复位） | 已排除为复位原因 |

**结论：不是项目定时器。** 73 s 只能来自 (a) PMIC watchdog 的 XBL 配置，(b) APCS watchdog 的喂狗中断，或 (c) Android 用户态的某个定值超时。三者需要的数据都不在现有采集里。

---

## 6. 下一步最小验证（不依赖 ADB）

按"一次能排除一个候选"排序，全部只需要串口/CDC 或一次复位后读数：

1. **确认 PMIC WDT 是否被注册、超时是多少**（开机后 stage-1 立即执行，走 CDC 控制台）：
   ```sh
   for w in /sys/class/watchdog/watchdog*; do
       echo "== $w"
       cat $w/identity $w/timeout $w/state $w/bootstatus 2>/dev/null
   done
   grep -i 'wdt\|wdog' /proc/interrupts
   lsmod | grep -i wdt
   ```
   判据：若存在第二个 watchdog 实例且 `timeout` 在 70–80 s 量级 → C1 直接成立；若只有 `qcom_wdt`（30 s）→ C1 降级。
2. **给 APCS 喂狗加时间戳**（不改超时，只观测）：把 `watchdog` ftrace 事件挂到私有实例并落盘到 TF 卡，掉线后回读。判据：最后一帧喂狗若在复位前 30 s ±1 s → C2 成立。
3. **区分用户态 reboot 与硬复位**：复位后立刻读 PMIC PON 的 `Power-off reason`。`SOFT` → C3；`PS_HOLD` → C1/C2。
4. **保持一条不经过 adbd 的通道**：本轮 CDC 在 0106 前就被 `UDC none` 拆掉，所以 73 s 全盲。最小改法是让 gadget 在 Android 侧也保留一个 CDC ACM function（或 UART），这样复位前最后 73 s 的内核输出可见——**这是把"猜"变成"看"的唯一办法**。

---

## 7. 缺什么数据（明说）

- 复位前 73 s 的任意一条内核输出（现在完全没有）。
- PMIC watchdog 的 bark/bite 配置与复位前一刻的 `wdog-bark`/`wdog-snarl` 计数（恢复期转储是**新启动**的观测，按约束不能归属上一次内核）。
- APCS `watchdog_ping` 的时间序列。
- Android 侧 logcat（两轮都没起 ADB，`adb.snapshot_ok=0`），因此 `sys.powerctl` 之类的用户态重启无法排除。
- PMIC PON 的 `Power-off reason` 在**这两轮**的具体取值（现有记录来自其它轮次）。

---

## 8. 本轮方法说明（避免误解）

- 所有时间都用 `events.jsonl` 的 host UTC 重算，未引用上一轮文档里的 161.5/165.7 s 口径。
- 每个候选都给了 file:line 与实际数值；**没有**把"时间接近"当作证据（C4/C5 就是因为数值与路径都不符被排除）。
- 恢复期的 `/proc/interrupts` 一律标注为"新启动的观测"，未用于归属上一次内核。
- 未修改任何 watchdog 超时、未关闭硬件看门狗、未做 NMI 正对照。
