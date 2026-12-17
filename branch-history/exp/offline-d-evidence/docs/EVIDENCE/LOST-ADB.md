# ADB 失联后还能拿什么

对象：TB371FC 离线研发组。结论按"证据强度"排序，每条标注
**[证据]**＝仓库里已经有这次任务留下的实物证据；**[理论]**＝本机没有验证过，
下一轮才可能拿到。

先给结论：ADB 是**最容易死**的一条通道（用户态 adbd + functionfs + 主机 socket），
而 test-076 只用了这一条。器件枚举、CDC 控制台和 PMIC 复位原因是三条已经存在、
但没被同时使用的独立通道。

---

## 1. 主机侧 USB 枚举时序 —— 现在最可靠，且与设备无关

**[证据]** `local-test-076-*/events.jsonl` 里已有 Android gadget → `[]` → R108(0104)
→ Fastboot(18D1:D00D) 的完整序列；两轮都在掉线后 16.3 / 17.6 s 重新枚举。

能拿到：设备消失的**主机时刻**（改进后 ±0.21 s）、重新枚举的时刻与 VID/PID、
R108 与 Fastboot 的驻留时长。
拿不到：器件内部在那一瞬间做了什么。

改进后（`los23-evidence-collect.py`）：`pnputil` 200 ms 采样，独立线程，不受 adb 影响；
`usb-timeline.jsonl` 每样本一行，`events.jsonl` 只记变化。

## 2. CDC-ACM 控制台 —— 唯一能在 ADB 死后继续拿内核日志的通道

**[证据] 通道存在**：
- Android cmdline 带 `console=ttyGS0`（`los23-pack-local.sh`）；
- 诊断 gadget 的 `configs/c.1` 里有 `acm.usb0`
  （`host-work/scripts/test_ack16_diagnostic_init.py` 断言该 symlink）；
- `los23-console-reboot.py` 在 VID 1D6B PID 0104 上读到过 Android 的 `console:/ $`；
- `stage1-cdc.log` / `stage2-cdc.log` 合计 1.6 MB，就是在读这条通道
  （止于 gadget 切到 0106 的 82 s）。

**[理论] 在 ADB 已死之后用它抓内核日志**：test-076 没有任何进程打开过 0106 的 COM 口，
所以"ADB 死后 console 还在出字"这件事**还没有被验证**。这正是下一轮第一件要验证的事，
而且它本身就是一个判据：
- console 还在出字 → 内核/printk 还活着，之前 34.5 s 的沉默只是 adb 先死；
- console 也一起沉默 → 更接近整机挂死（此时才轮到 NMI / 硬件通道）。

怎么拿：主机侧 COM 跟随（本仓库 `los23-evidence-collect.py` 的 console 线程），
认 1D6B:0104 / 1D6B:0106，掉线自动重开，落到 `console-cdc.txt` +
`console-chunks.jsonl`（chunk 带 host_monotonic，可精确到 0.2 s 的串口读）。
注意 gadget 在 adbd 起来时会 `UDC none` → 重配 → 重新 attach，端口会短暂消失，必须重连。

## 3. watchdog bark trace 走 ttyGS0（设备侧后台，不依赖 adb）

**[证据]** `los23-watchdog-trace.sh` 里已经有这个模式：开私有 tracefs instance，
后台 `while read event; do printf ... ; done < trace_pipe > /dev/ttyGS0 &`。
test-076 退化成 `adb shell` 读 `trace_pipe`，ADB 一死就断。

**[理论]** 在 34.5 s 窗口里拿到 `wdt_bark` 那一行：只要那个后台 shell 还在被调度，
它就会把 IRQ 132 的事件写出去，主机 COM 侧就能收到。若整机挂死，它也一起停——
同样是判据。

怎么拿：把 §2 的 console 通道打开，同时把 trace 后台重定向恢复成 ttyGS0，
buffer 提到 512 KB，追加 `events/irq`、`events/sched`。

## 4. pstore / ramoops —— 该复位路径下的负结果

**[证据] 注册成功**：`local-test-042-ramoops-report/stage2-excerpts.txt`
`ramoops: using 0x100000@0x9e400000`、`printk: legacy console [ramoops-1] enabled`、
`pstore: Registered ramoops as persistent store backend`；
`console-level.txt` 里 `ramoops-1` 仍是 console。

**[证据] 复位后为空**：`local-test-041-readback/host-result.txt`
`pstore mounted but contained no previous-boot record`。

**结论**：在 PS_HOLD 硬复位路径上，ramoops 目前等于没有。最可能的原因是 bootloader
冷启动重新训练 DDR，把保留区内容破坏掉。要证实，需要一次 warm reset 对照
（`panic_timeout=10` 或 `sysrq-trigger c`）：warm reset 有记录、PS_HOLD 没有，
才能把"ramoops 不可用"写成结论，而不是每轮都重试一次。

## 5. PMIC 复位原因 —— 复位后最早的一条证据（下一次 boot）

**[证据]** `local-test-076-*/reset-pmic.txt`（Android 内核 0.579 s 打印）：
`PMIC@SID0 Power-on reason: Triggered from Hard Reset and 'cold' boot`、
`Power-off reason: Triggered from PS_HOLD (PS_HOLD/MSM Controlled Shutdown)`。

能拿到：复位**确实发生**、类型是 Hard Reset + cold boot、掉电由 PS_HOLD 触发。
拿不到：谁触发了 PS_HOLD（watchdog bite / 温度 / 外部）。
怎么拿：这一条要在**下一次 boot** 才能读到，所以恢复后的第一件事就是采它。
它**不在**每秒快照里（整份 `dmesg | grep` 太重），而是恢复后单独跑一次
`dmesg | grep -i qpnp-power-on`；报告模板强制引用。

## 6. 物理 UART 旁路（ttyMSM0）

**[理论]** cmdline 里有 `console=ttyMSM0,115200n8`，但本机没有引出、没有验证。
如果能接出 UART，它比 USB 更早、更硬：不受 gadget 重配、不受主机 PnP 影响。
需要硬件（测试点/串口板）与一次接线确认，当前不在离线范围内。

## 7. USB 电气层（D+/VBUS 采样、USB 分析仪）

**[理论]** 只有 D+ 掉电的时刻能给出"复位瞬间"，比 PnP 更准；
但要外设（USB 分析仪或带采样示波器），本机没有。当前用 PnP 时序近似（±0.21 s）。

## 8. 让"静默挂死"自己说话：pseudo-NMI / hardlockup

**[理论]，但仓库里已有内核**：`293770f` 已提交 test-078 pseudo-NMI 内核与恢复配方。
若挂死是 CPU 关中断自旋，pseudo-NMI 的 hardlockup detector 可以在 watchdog bite
之前把栈打出来（走 console / kmsg）。配套：`panic_on_warn=1`、`softlockup_panic=1`、
`panic_timeout=10`。这是把"34.5 秒全黑"变成"有栈"的最直接手段。

## 9. 主机侧 NCM 网络通道

**[证据] 主机侧已通**：`los23-ncm-windows.ps1`（192.168.237.1/30）、
`los23-ncm-observe.sh`、`los23-ncm-receive-chunks.sh`。
**[理论]** 作为 adb 之外的 TCP 通道：需要 Android 侧有监听进程，当前没有验证。
优先级低于 CDC console（console 是内核级、无需设备侧用户态配合）。

---

## 优先级（下一轮）

1. **CDC console 跟随**（§2）——唯一可能填掉 34.5 s 窗口的通道；同时把 §3 的 trace 接回来。
2. **USB 200 ms 采样**（§1）——复位时刻从 ±5.8 s 收敛到 ±0.21 s。
3. **下一次 boot 的 PMIC 原因**（§5）——复位类型的后验证据。
4. **pseudo-NMI / hardlockup**（§8）——把挂死变成栈。
5. ramoops warm-reset 对照（§4）——一次性把这条通道判死或判活。
6. 物理 UART（§6）、USB 分析仪（§7）——需要硬件，离线不做。
