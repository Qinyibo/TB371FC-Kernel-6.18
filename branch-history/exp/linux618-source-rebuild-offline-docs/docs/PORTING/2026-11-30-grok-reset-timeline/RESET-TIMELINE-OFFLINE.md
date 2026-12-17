> **仅供参考：** 这些只是离线资料，由 Grok 整理/执行，仅供参考。不代表真机验收结论，也不是 Codex 的执行结果，不能当作已在平板上核实的结论。

# test-076 失联与复位时间线（离线审计）

能判定：R1–R9 均在 memfd 生效、Zygote 重启后失联，经 Hard Reset／PS_HOLD 回到同机 Fastboot；已捕获 kmsg 无 panic、无软件重启、无 bark。仅 R4 有 USB 时间线，08:57:52（Asia/Shanghai）DIAG 仍在，08:58:23 采样已消失。不要把 ADB 断流或音频等待当成复位。最重要的未知是复位当下是否仍在喂狗。下一次只改一个观测点：用现成 los23-watch-usb.ps1（约 750 ms）从 Zygote 重启前连续记到 Fastboot，留下最后一次 DIAG 仍在、第一次 absent、第一次 R108。

## 1. 材料范围与时钟约定

### 1.1 读到的材料

- 归档根目录 `C:\Users\Administrator\Documents\Codex\2026-11-28\new-chat-4\work\TB371FC-continue\evidence\los23`：存在 `local-test-076-memfd-ashmem` 以及 `-r2` 至 `-r8`。该目录下没有 r9、r10 或其他 076 归档。
- 本机完整记录 `C:\Users\Administrator\Documents\Codex\2026-11-28\new-chat-4\outputs\tb371fc-linux618-android16`：R1 有 `local-test-076-memfd-ashmem-device` / `-host`，没有 `-streams`。R2–R10 均有 `-device` / `-host` / `-streams`。另有当日增量采集 `collector-smoke-092854` 与 `collector-fastboot-093022`。
- 结论文档 `docs\PORTING\42-2026-11-30-LOS23-TEST-076-MEMFD-ASHMEM.md`（写到 R8）。早期对照 `docs\PORTING\33-2026-11-29-LOS23-PERMISSIVE-WATCHDOG.md`（尤其 test-047 / test-049）。
- R9 已回到 Fastboot。R10 在本审计读取时，磁盘上已有 `returned-fastboot.json` 和上述 collector 事件，但仍按增量处理，不作为已完成归档轮，也不因文件仍可能被写入而打断它。

### 1.2 时钟与误差（不得把下列时间直接当作崩溃时刻）

| 时钟 | 用法 | 误差与限制 |
| --- | --- | --- |
| 客体 uptime | `/proc/uptime` 第一字段；kmsg 第三字段微秒/1e6；ftrace `watchdog_ping` 的秒时间戳 | 表示客体内核单调运行时间，是本报告主轴 |
| `/proc/uptime` 第二字段 | 仅随采样行出现，为 idle 时间，不用于事件排序 | 不要当成主机时间或 Android RTC |
| 主机壁钟 | Asia/Shanghai（UTC+8）。USB 行带 `+08:00`；collector 的 `utc` 已换算 | 用于 USB 消失、R108 枚举、回到 Fastboot 的主机侧锚点 |
| 主机 monotonic | collector 的 `host_monotonic_ns`；`los23-watch-usb.ps1` 的 `elapsed_ms` | 不受壁钟调整影响，下一轮必须同时记下 |
| Android RTC | logcat 的 `01-01 00:01:xx` 随后跳到 `01-09 07:55:xx` | 启动过程会跳变，禁止当作崩溃或失联时刻 |
| 文件 mtime | 关闭或刷新时间，受缓冲影响 | 只能作粗略窗口，不能当精确事件时刻 |
| 采样间隔 | R3 看门狗 sysfs 约 1.2–1.3 s；框架观察约 4 s；R4 USB 实际间隔约 31 s；`los23-watch-usb.ps1` 设计为 750 ms | 必须在表中写明，缺测的格子不得用邻轮填 |

另：ADB 与诊断 gadget（`USB\VID_1D6B&PID_0106\TB371FC-LINUX618-DIAG`）走同一条 USB 路径，ADB 断流与 gadget 消失会一起发生。最后一条成功 ping 只证明捕获窗口内有成功 ping；PMIC 的 Hard Reset／cold boot／PS_HOLD 必须与其他证据一起判读。要区分「采集链路停止」和「设备彻底失去进展」。

### 1.3 PMIC 行在 stage1-cdc 中的位置

每轮 `*-device\stage1-cdc.log` 都包含至少两段 R108 启动（日志有重复副本）。SID0 第一组出现在前段（约 L681），描述**本轮测试开机**的上电原因；SID0 第二组出现在后段（约 L13104–L13115），与证据里的 `reset-pmic.txt` 原文一致，描述**本轮失联之后**那次 R108 启动的上电原因。两段原文类别相同，但 printk 时间戳不同，是两次启动，不是同一行复制。

重要限制：后段签名与前段（`fastboot reboot recovery` 启动的测试开机）同为 Hard Reset／cold boot + PS_HOLD。因此该 PMIC 原文可以证明发生了经 PS_HOLD 的硬复位，**不能单独证明是硬件 watchdog 咬狗**。

---

## 2. 每轮事件表

时间未另标时区的，主机壁钟均为 Asia/Shanghai。客体时间为 uptime 秒。缺失项写「缺失」，不用邻轮填补。

### 2.1 总表

| 轮次 | memfd / Zygote | 最后有效内核记录 | 最后有效 Android / 框架记录 | 最后成功喂狗 | 主机观察 USB 消失 | R108 重新枚举 | 后段 PMIC SID0 原文 | Fastboot |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| R1 | 客体 109.26 设 `sys.use_memfd=true` 并重启 Zygote。117.81 起 Zygote=1560、system_server=1662 | 缺失连续 kmsg（无 `-streams`）。stage2-cdc 只到 `[   74.885554] TB371FC_ANDROID_FIRSTSTAGE_EXEC`。Android 阶段最后内核记录待确认 | 框架最后一次成功采样 126.32：activity 已注册，window 未注册，`boot_completed` 空。无 android-stream | 缺失（无 ping 轨迹，无 sysfs 采样） | 缺失 | 后段 stage1 有 R108（`entered initramfs` 多次，含后段）。主机 USB 时刻缺失 | `[    0.606935] ... Power-on reason: Triggered from Hard Reset and 'cold' boot`；`[    0.606963] ... Power-off reason: Triggered from PS_HOLD (PS_HOLD/MSM Controlled Shutdown)`（evidence `reset-pmic.txt`，亦见于 device stage1-cdc L13110/L13111） | 同机 `spinel` / `HA1W0JA3` / 槽位 a / 已解锁；`returned-fastboot.json` mtime 2026-11-30 08:42:06（只证明此时已回到 Fastboot，不是复位时刻） |
| R2 | 92.56 生效并重启 Zygote。101.02 Zygote=1291；109.47 system_server=1479 | kmsg 最后 `14,27274,125280989` = 125.280989：`init: starting service 'display-color-hal-1-0'...`（`r2-streams\kernel-stream.txt` 末行；mtime 08:46:11） | 框架最后采样 122.16：activity、window 已注册，`boot_completed` 空。android-stream 末行 `01-09 07:55:50.929` sscrpcd 将重启（RTC，不作崩溃时刻） | 缺失 ping 轨迹。stage2-excerpts 有 `[   76.509768] watchdogd: watchdogd started (interval 10, margin 20)!`，只能证明 watchdogd 已启动 | 缺失 | 后段 stage1 有 R108。主机 USB 时刻缺失 | `[    0.511369] ... Hard Reset and 'cold' boot`；`[    0.511398] ... PS_HOLD ...`（evidence `reset-pmic.txt` / stage1-cdc L13110/L13111） | 同上，mtime 08:47:10 |
| R3 | 92.99 生效并重启 Zygote（此前 `dalvik.vm.boot-dex2oat-threads=2`）。101.43 Zygote=1353；末次 122.60 system_server=1656 | kmsg 最后 `38,26713,123357919` = 123.357919：flags_health_check / `tb371fc-android` 对已删除 `ttyGS0` 的 avc（`r3-streams\kernel-stream.txt` 末行；mtime 08:52:55） | 框架最后采样 122.60：activity、window 已注册，`boot_completed` 空。android-stream 末行 `01-09 07:55:48.527`（RTC） | 无 ping 轨迹。sysfs 观察最后一次 122.54：`state=active timeout=30 pretimeout=1 timeleft=unavailable pid=428`（`r3\watchdog-observation.txt`）。采样间隔约 1.25 s，只能证明 122.54 时设备仍可被 ADB 读 sysfs | 缺失 | 后段 stage1 有 R108。主机 USB 时刻缺失 | `[    0.485652] ... Hard Reset and 'cold' boot`；`[    0.485681] ... PS_HOLD ...`（evidence `reset-pmic.txt` / stage1-cdc L13110/L13111） | 同上，mtime 08:53:56 |
| R4 | 延迟 30 s 后 122.83 生效并重启 Zygote。`delayed-activation`：开始 92.64，结束 122.72。131.31 Zygote=2029、system_server=2142 | kmsg 最后 `14,50116,143175096` = 143.175096：`init: starting service 'exec 131 (/system/bin/flags_health_check UPDATABLE_CRASHING)'...`（`r4-streams\kernel-stream.txt` / evidence `kernel-tail.txt`；stream mtime 08:57:53） | 框架最后采样 139.80：activity 已注册，window 未注册，`boot_completed` 空。android-stream 末行仍有 dex2oat32 first-boot（`01-09 07:55:48.671`，RTC） | ftrace 五次成功 ping，均 `err=0`：96.642004、106.642105、116.642204、126.642305、**136.642412**（`r4\watchdog-trace.txt`）。只证明捕获窗口内最后一次成功 ping 为 136.642，不能证明之后没有 ping。轨迹在 ADB 上采集 | **唯一完整 USB 记录**（`r4\usb-observation.txt`，主机壁钟 +08:00）：08:57:52.3797532 DIAG `USB\VID_1D6B&PID_0106\TB371FC-LINUX618-DIAG` 仍在；**08:58:23.5654064 absent**；08:58:41.8245908 R108；08:58:50.3063788 再次 absent。DIAG 在场到 absent 的采样间隔约 31.19 s，不是 750 ms 连续监视 | 08:58:41.8245908 `USB\VID_1D6B&PID_0104\TB371FC-R108-STAGE1`（同上，主机壁钟） | `[    0.487157] ... Hard Reset and 'cold' boot`；`[    0.487185] ... PS_HOLD ...`（evidence `reset-pmic.txt` / stage1-cdc L13110/L13111） | 同上，mtime 08:58:53，与 08:58:50 USB 再 absent 相近 |
| R5 | 96.50 生效并重启 Zygote（`pm.dexopt.first-boot` 从 verify 改为 skip）。之后 Zygote=1332、system_server=1502 | kmsg 最后 `14,28468,128218622` = 128.218622：`init: starting service 'display-color-hal-1-0'...`（`r5-streams\kernel-stream.txt` / evidence `kernel-tail.txt`） | 框架最后采样 126.17：activity、window 已注册，`boot_completed` 空。android-stream 有 `StartAudioService` 于 `01-09 07:55:48.412`（RTC）；末行 adsprpcd（RTC）。`first-boot-count.txt`：`0 Android log entries matching artd launching dex2oat for first-boot` | ftrace 最后一次成功 ping **129.354370** `err=0`（另有 109.354143、119.354259；`r5\watchdog-trace.txt`）。该 ping **晚于** 最后一条 kmsg 128.218622：说明 kmsg 采集停止时，设备仍在进展且 watchdogd 仍能 ping。最后成功 ping 仍只覆盖捕获窗口 | 缺失 | 后段 stage1 有 R108。主机 USB 时刻缺失 | `[    0.513660] ... Hard Reset and 'cold' boot`；`[    0.513688] ... PS_HOLD ...`（evidence `reset-pmic.txt` / stage1-cdc L13111/L13112） | 同上，mtime 09:03:50 |
| R6 | 96.94 生效并重启 Zygote（`pm.dexopt.first-boot=skip`）。末次 126.60 Zygote=1299、system_server=1485。同轮 32 位探针通过 | kmsg 最后且唯一 DPU 超时：`3,28575,128884590` = 128.884590 `[drm:dpu_encoder_frame_done_timeout:2726] [dpu error]enc33 frame done timeout`（`r6-streams\kernel-stream.txt` / evidence `kernel-tail.txt`） | 框架最后采样 126.60：activity、window 已注册，`boot_completed` 空。`StartAudioService` 于 `01-09 07:55:48.535`（RTC）。`audio-start-probe.txt` 只到 `probe_ready uptime=94.26` 与上述 StartAudioService 行，无栈 | 缺失 ping 轨迹 | 缺失 | 后段 stage1 有 R108。主机 USB 时刻缺失 | `[    0.512029] ... Hard Reset and 'cold' boot`；`[    0.512058] ... PS_HOLD ...`（evidence `reset-pmic.txt` / stage1-cdc L13110/L13111） | 同上，mtime 09:09:03 |
| R7 | 98.07 生效并重启 Zygote（`pm.dexopt.first-boot=skip`），且关闭启动动画。末次 136.40：`bootanim=stopped`，`boot_animation_disabled=1`，Zygote=1277、system_server=1472，activity / window / Allocator / Composer 均已注册 | kmsg 最后 `38,36425,140671749` = 140.671749：`pidof` 对 `vendor_qcc_trd` 的 avc（`r7-streams\kernel-stream.txt`）。`frame-timeout-count.txt`：本轮捕获流中 `0 occurrences of dpu_encoder_frame_done_timeout` | 框架最后采样 136.40，`boot_completed` 空。`StartAudioService` 于 `01-09 07:55:48.413`（RTC）。android-stream 末行 sscrpcd（`01-09 07:55:59.684`，RTC） | 缺失 ping 轨迹 | 缺失 | 后段 stage1 有 R108。主机 USB 时刻缺失 | `[    0.484905] ... Hard Reset and 'cold' boot`；`[    0.484934] ... PS_HOLD ...`（evidence `reset-pmic.txt` / stage1-cdc L13104/L13105） | 同上，mtime 09:13:59 |
| R8 | 93.46 生效并重启 Zygote（同 R7：skip + 关动画）。末次框架采样 131.71：Zygote=1268、system_server=1452，activity / window 已注册，`bootanim=stopped` | kmsg 最后 `38,35468,150348145` = 150.348145：`storaged` 读 sysfs `stat` 的 avc（`r8-streams\kernel-stream.txt` / evidence `kernel-tail.txt`）。其前一条有意义内核活动约为 134.064582 启动 `wfdhdcphalservice`。若 150.348 时间戳可信，则框架观察停止后客体仍有进展 | 框架最后采样 131.71，`boot_completed` 空。进程快照 123.41–125.43：system_server 主线程 `__futex_wait`，`audio.service` `nanosleep_time32`，audioserver `binder_ioctl_write_read`。之后 `audio-binder-state.txt` 原文为 `error: closed`——这是 ADB 断流，不是 Binder 状态，也不是复位时刻。`StartAudioService` 于 `01-09 07:55:48.348`（RTC）。android-stream mtime 09:18:02，早于 kernel-stream mtime 09:18:16 | 缺失 ping 轨迹 | 缺失。`error: closed` 只能说明该次 ADB 命令失败 | 后段 stage1 有 R108。主机 USB 时刻缺失 | `[    0.512846] ... Hard Reset and 'cold' boot`；`[    0.512874] ... PS_HOLD ...`（evidence `reset-pmic.txt` / stage1-cdc L13115/L13116） | 同上，mtime 09:19:02 |
| R9（仅 outputs，未入 evidence 归档） | 94.07 生效并重启 Zygote（`first_boot_filter=skip`）。132.41：Zygote=1824、system_server=1983，activity / window 已注册，`bootanim=stopped` | kmsg 最后 `14,37126,136345702` = 136.345702：`init: starting service 'hqkitservice'...`（`r9-streams\kernel-stream.txt`，mtime 09:22:59） | 框架最后采样 132.41，`boot_completed` 空。`StartAudioService` 于 `01-09 07:55:48.486`（RTC）。`audio-java-probe.txt`：`probe_ready uptime=91.74`；**`java_dump_start uptime=124.57`**，system_server 主线程在 `AudioService$Lifecycle` / `AudioDeviceInventory` 初始化路径上，经 `IAudioPolicyService` 的 `pthread_cond_clockwait` 等待。该栈用于标注音频等待，不在此展开音频实现。`audioserver-native-try.txt` 原文 `error: closed`（ADB 断流）。android-stream 末行 vendor.qti.qspm SIGABRT（RTC `01-09 07:56:00.334`），此类 vendor 短进程失败在多轮出现，不能单独当作复位原因 | 缺失 ping 轨迹 | 缺失。native 尝试 `error: closed` 只说明 ADB 已断 | 后段 stage1 有 R108。主机 USB 时刻缺失 | 后段 SID0：`[    0.512848] ... Hard Reset and 'cold' boot`；`[    0.512876] ... PS_HOLD ...`（`r9-device\stage1-cdc.log` L13106/L13107）。本轮无 evidence `reset-pmic.txt` | 同机 A 槽 Fastboot，mtime 09:23:58 |
| R10（增量，非正式完成轮） | 93.42 生效并重启 Zygote（`first_boot_filter=skip`）。131.71：Zygote=1305、system_server=1542，activity / window 已注册，`bootanim=stopped`，`boot_completed` 空 | 读取时 kmsg 最后 `38,38623,149504782` = 149.504782：`storaged` getattr sysfs（`r10-streams\kernel-stream.txt`，mtime 09:28:18）。只作当时快照 | 框架观察文件 mtime 09:28:01，最后采样 131.71。android-stream mtime 09:28:23，末行仍在等待 `vendor.qti.hardware.soter`（RTC `01-09 07:56:18.953`）。`StartAudioService` 于 `01-09 07:55:48.525`（RTC） | 缺失 ping 轨迹 | collector 启动偏晚，可能已错过消失瞬间。`collector-smoke-092854\events.jsonl`：09:28:54.516 开始时 `transport=not_ready`；09:28:55.878 `matching_interfaces=[]`；此「空接口」只证明该时刻已不在，不是第一消失时刻 | 09:29:04.965 `USB\VID_1D6B&PID_0104\TB371FC-R108-STAGE1`（collector utc `2026-11-30T01:29:04.965+00:00`，换算 Asia/Shanghai） | 后段 SID0：`[    0.513566] ... Hard Reset and 'cold' boot`；`[    0.513595] ... PS_HOLD ...`（`r10-device\stage1-cdc.log` L13107/L13108） | `returned-fastboot.json` mtime 09:29:16。稍后 `collector-fastboot-093022` 于 09:30:23.336 见到 `USB\VID_18D1&PID_D00D\HA1W0JA3`，`transport=fastboot`。增量，不作为正式归档结论 |

### 2.2 各轮共有、且已核实的事实

- ARM64 memfd 探针在已归档的 R1–R8 均为 `probe_status=0`（大小 4096、名称、文件 ID、写封印、普通 tmpfs `errno=25`）。R6 另有 32 位探针通过。R9/R10 主机目录有同样体量的 `kernel-ashmem-probe.txt` / `android-buffer-probe.txt`，本审计未再逐字复核 R10 进行中的探针全文。
- 所有框架观察中 `sys.boot_completed` 均空，未观察到 `=1`。
- 已检索的 R2–R9 kernel-stream：无 `Kernel panic`，无 `Restarting system`，无 `watchdogd started` 文本（watchdogd 启动行出现在 stage2-cdc / R2 excerpts，早于部分 stream 覆盖或未进 kmsg 流）。无 bark 日志。
- 各轮测试开机的 stage2-cdc 都有 `TB371FC_PSTORE_BEGIN status=mounted` 与立即的 `TB371FC_PSTORE_END`，中间只有当前启动的 ramoops 驱动注册，没有上一轮残留的 console-ramoops / dmesg-ramoops 内容。这是「本轮开机时读取的上一轮复位残留」，不能用来直接证明本轮复位瞬间写过或没写 pstore。
- R1 无 `initial-uptime.txt`（无 streams）。R2–R10 的 `initial-uptime.txt` 是 capture 脚本第一次成功 `cat /proc/uptime` 的结果，文件 mtime 只能粗略对应主机时刻：R2 90.20 @ 08:45:36，R3 90.58 @ 08:52:22，R4 89.85 @ 08:56:59，R5 93.88 @ 09:02:03，R6 94.03 @ 09:07:30，R7 95.11 @ 09:12:14，R8 90.72 @ 09:17:16，R9 91.07 @ 09:22:14，R10 90.42 @ 09:27:19。

### 2.3 R4 主机时钟与客体 uptime 的对照（唯一可对齐的一轮）

若以 `r4-streams\initial-uptime.txt` 的 89.85 秒对应文件 mtime 2026-11-30 08:56:59（Asia/Shanghai；**采样误差：mtime 不是精确采样壁钟**）作粗略锚点：

- 最后一次捕获 ping 136.642 约对应 08:57:45.8。
- 最后一条 kmsg 143.175 约对应 08:57:52.3，与 USB 最后一次 DIAG 仍在 08:57:52.3797532 几乎重合。这更像「采集仍在、gadget 仍在」，而不是此时已经复位。
- USB 第一次采样为 absent：08:58:23.5654064。窗口为约 31.19 s。若以最后捕获 ping 136.642 + 30 s = 166.642，粗略对应 08:58:15.8，落在「仍在」与「absent」之间，与早期 047/049「最后一次成功 ping 后约 29.7–29.8 s CDC 消失」同型，但 **31 s 的 USB 采样间隔不足以把咬狗时刻定死**，也不足以排除 146.642 还有一次未捕获的 ping。
- R108 在 08:58:41.8245908 出现；08:58:50.3063788 再 absent；08:58:53 已有 Fastboot 属性文件。R108 相对 USB absent 采样晚约 18 s，其中包含主机轮询、枚举和 stage1 启动，不能把 08:58:41 当成复位瞬间。

---

## 3. 三种解释

### 3.1 硬件 watchdog 咬狗

**支持**

- 用户态 watchdogd 配置为 interval 10、margin 20，硬超时 30 秒。R2 stage2-excerpts：`[   76.509768] watchdogd: watchdogd started (interval 10, margin 20)!`。R3 sysfs：`state=active timeout=30 pretimeout=1 timeleft=unavailable`。与文档 33 及 test-047 / test-049 一致。
- 文档 33 对 test-047 的原文结论：watchdogd 持续喂狗后，按 USB 重绑定对齐，「最后一次成功 ping 后约 29.8 秒 CDC 消失」，随后 R108、回同机 Fastboot，且「未收到 bark、RCU stall 或 panic」。test-049 同样是约 29.7 秒。076 的复位形态与之同型。
- R4 在仅有的 USB 时间线上，从最后一次 DIAG 仍在（约对齐最后 kmsg）到第一次 absent 约 31 s；若从最后捕获 ping 136.642 起算，30 s 点落在该窗口内。
- 后段 PMIC SID0 均为 Hard Reset／cold boot，POFF 为 PS_HOLD，与 MSM 经 PS_HOLD 的硬复位相符（watchdog 咬狗通常走这条路径）。
- 下一轮开机的 pstore 区为空，捕获流中无 panic、无 `Restarting system`，更像未执行完整软件重启路径、或未把日志冲进可保留区域。

**反证 / 削弱**

- 各轮（含 `fastboot reboot recovery` 启动的前段 stage1）SID0 签名同为 Hard Reset／cold boot + PS_HOLD。PMIC 原文不能单独等同于「咬狗」。
- 没有捕获到 bark / pretimeout IRQ / bite 打印。R3 写明 `timeleft=unavailable`，当前驱动路径读不到剩余秒数。
- 最后一次成功 ping 只证明捕获窗口。轨迹本身经 ADB / 同一 USB 采集，断流后无法证明 ping 已停止。若 146.642 仍有 ping，则 30 s 咬狗点会移出 R4 的粗采样解释。
- R5 最后一次 ping 129.354 晚于最后 kmsg 128.219，说明「kmsg 停了」不等于「喂狗停了」，更不能把采集结束当成咬狗时刻。

**缺口**

- 076 除 R4 外没有可用的主机 USB 时间线；R4 的 USB 间隔约 31 s，不够格。
- 没有独立于该 USB 的第二通道（UART 等）记录咬狗瞬间。
- pstore 在这类复位后未留下上一轮 dmesg，尚不能判断是未写入还是 cold boot 未保留。

### 3.2 Android 或固件主动重启

**支持**

- 后段 POFF 明确是 `PS_HOLD (PS_HOLD/MSM Controlled Shutdown)`，软件重启、固件重启和 watchdog 拉低 PS_HOLD 都可以留下这一行。
- 设备最终稳定回到同机 A 槽 Fastboot（`is-userspace=no`），说明复位后的引导路径有既定交接，不是随机掉电后的无序状态。

**反证 / 削弱**

- R2–R9 已捕获 kmsg 中没有 `Restarting system`、没有 Android `Shutdown` / 主动 reboot 足迹，也没有 kernel panic 后的重启标记。
- 框架侧直到最后一次成功采样，`sys.boot_completed` 仍为空；system_server 仍停在启动路径（R5 起常见 `StartAudioService`），不像一次走完的有序关机。
- 仅设置属性或仅 AudioService 等待，本身不会解释后段 cold boot 与 R108 重新枚举。R8 的 `error: closed` 是 ADB 关闭，不是 `reboot` 命令输出。
- 若是 Android 用户态主动重启且 CPU 仍在运行，通常应在 USB 消失前几秒内看到重启 printk；现有流没有。

**缺口**

- 没有完整的固件 / bootloader 日志（XBL/ABL）说明谁拉了 PS_HOLD。
- 不能排除一个不打内核日志的固件或安全监视器复位。这类假说目前既无正证也无干净反证，只能列为缺口。

### 3.3 先发生 CPU / 总线 / 中断停顿，再后复位

**支持**

- 这与 3.1 并不互斥：若 CPU 或负责喂狗的路径先停，watchdogd 无法在 30 s 内 ping，随后仍会咬狗。文档 33 的 047/049 同样是「无 bark 打印、约 30 s 后 USB 消失」。
- R4：USB 在最后 kmsg / 最后 DIAG 在场之后才消失，中间有数十秒空白，符合「先失去可见进展，再复位」。
- R8：框架观察在 131.71 停止，`audio-binder-state.txt` 已是 `error: closed`，但 kmsg 仍有 150.348 的 storaged 记录——说明至少在这一轮，ADB 工作停止早于最后内核证据。之后仍发生后段 Hard Reset。可见「采集链路停止」不等于「设备已死」，也提示停顿与复位可能分阶段。
- R6 唯一的 DPU 帧超时（128.884590）只出现一次，R7 明确 0 次；它最多说明显示路径有过一次超时，不足以单独作为复位原因，但和「某条总线/显示路径卡住」相容。
- R9 在客体 124.57 抓到 system_server 主线程在 AudioPolicy 等待。这只能标注当时用户态卡点，不能证明等待导致复位，更不能把它与硬件复位混为一谈。

**反证 / 削弱**

- 多轮最后 kmsg 仍是普通 init / avc / 服务启动，并不像硬 lockup 或 RCU stall（检索无 `Kernel panic`，无典型 `rcu: ... stall` 命中作为 stall 证据；先前误匹配到的是 `installd` 等无关行）。
- R5 在最后 kmsg 之后仍有成功 ping，反证「kmsg 一停就是全机停顿」。
- 若 150.348 的 storaged 时间戳可信，则 R8 在 ADB 断流后仍有 syscall，不是完整的全 CPU 停顿，最多是部分路径或稍后才停。

**缺口**

- 没有复位前最后 30 s 的连续心跳（喂狗、调度、IRQ）独立记录。
- 没有第二通道区分「USB/ADB 先死但 CPU 仍跑」与「CPU 已停」。

### 3.4 目前最站得住的判断（仍不能定死）

最站得住的是：**失联之后发生了经 PS_HOLD 的 Hard Reset / cold boot，形态与既有 30 秒硬件 watchdog 超时相符；更像「喂狗或整机进展在某个时刻停止之后被咬狗」，而不是已观察到的 Android 有序 reboot。**

不能定死的原因：PMIC 签名在计划内的 recovery 开机中同样出现；076 几乎没有可用的精细 USB 时间线；没有 bark 日志；最后一次 ping 不能外推到 USB 消失之后；R5/R8 已经证明采集停止早于设备停止。因此「纯软件主动重启」证据最弱；「单纯咬狗」和「先停顿再咬狗」目前分不开。AudioService 等待只是启动路径上的用户态卡点，不是复位判据。

---

## 4. 下一次采集方案（只改一个观测点）

### 4.1 下一次只改哪一个观测点

**只改主机侧 USB 枚举监视：从设置 `sys.use_memfd=true` 并重启 Zygote 之前启动，一直跑到设备回到 Fastboot，使用现成的 `los23-watch-usb.ps1`（默认 750 ms），写下完整 jsonl，并在交接里明确摘出三个锚点——最后一次 DIAG 仍在、第一次 absent、第一次 `TB371FC-R108-STAGE1`——同时记录主机壁钟（Asia/Shanghai）和脚本里的 `elapsed_ms` / monotonic。**

不要同时改内核、不要加新的 watchdog 驱动、不要改音频栈、不要另开一条尚未存在的 UART 工程。其余采集（stage1/stage2 CDC、现有 `cat /dev/kmsg` 与 logcat 流、ADB 上的 `watchdog_ping` ftrace、复位后读 pstore、回到 Fastboot 后的属性）按本轮已有做法原样保留，作为对照，不当作本轮「改动点」。

### 4.2 为什么这一项信息量最高

- 它不依赖 ADB。ADB 与 DIAG gadget 会一起失效，但主机 PnP 监视在失效之后仍然能记下「何时消失」以及「何时出现 R108 / Fastboot」。
- R4 已经证明该信号存在，只是采样过疏（约 31 s），无法检验 30 s 超时假说。把同一观测加密到约 750 ms，是对已有方法的收紧，不是新造链路。
- 文档 33 的 047/049 正是用「最后一次成功 ping 到 CDC 消失约 29.7–29.8 s」作为近似判据。076 缺的就是可复用的、足够密的 USB 时间戳。
- pstore 在这类 Hard Reset / cold boot 后连续为空，本轮把它当成「同时改动的新写入点」收益不确定；应先用 USB 时间线检验 30 s 窗口，再决定要不要单独做一次 pstore 存活对照。

### 4.3 可执行步骤（给 Codex，不扩大成驱动改造）

1. 在 `fastboot reboot recovery` 之后、Android ADB 就绪、做 memfd 探针之后，**在重启 Zygote 之前**启动：
   `host-work\session-helpers\2026-11-28-codex\los23-local\los23-watch-usb.ps1`，日志写到本轮 outputs 下独立的 `*-usb.jsonl`，不要事后只摘四行。
2. 保持现有 capture：`initial-uptime.txt`（第一次 `cat /proc/uptime` 时同时记下主机壁钟与 monotonic，作为客体-主机锚点）、`kernel-stream`（`cat /dev/kmsg`）、`android-stream`、以及 R4/R5 那种 `watchdog_ping` ftrace 周期转储。转储失败也要留下最后一次成功读取的主机时间。
3. 重启 Zygote，按原计划观察框架与（若需）Java 栈。音频实现仍归 DeepSeek，本轮取证只标注等待时间，不改音频。
4. USB jsonl 必须覆盖：DIAG 仍在、DIAG/全部匹配接口变为空、`TB371FC-R108-STAGE1` 出现、随后 absent、`VID_18D1&PID_D00D\HA1W0JA3` Fastboot 出现。
5. 复位后沿用现有前后阶段 CDC：从后段 stage1 抄 SID0 PON/POFF 原文；从本轮随后一次测试开机的 stage2 看 pstore 是否仍空。不要为了「顺便」改 pstore 配置。
6. 停止条件：已记录到 Fastboot 属性，或与 R9 相同已回到 Fastboot。不要因为采集文件还在写而中断设备。

### 4.4 需要的时钟锚点与复位后如何关联

- 锚点 A：第一次成功的 `/proc/uptime` + 同一瞬间的主机壁钟 + monotonic（改进点仅在于给现有 `initial-uptime.txt` 旁记下主机时间；若怕范围扩大，也可把这对时写在 USB jsonl 启动记录里，仍算同一观测点的附属字段）。
- 锚点 B：最后一次成功 `watchdog_ping` 的客体时间（现有 ftrace，不改）。
- 锚点 C：USB 最后一次 DIAG 仍在、第一次 absent、第一次 R108（本轮唯一改动的输出）。
- 关联：用锚点 A 把 B、C 放到同一时间轴。复位后用后段 stage1 的 SID0 原文与 R108 枚举对应「发生了 Hard Reset」；用 `(第一次 absent 的主机时刻) − (最后一次成功 ping 按锚点 A 换算的主机时刻)` 与 30 s 硬超时比较。

### 4.5 若仍缺第二采集通道时的近似判据

目前没有独立于该 USB 线的 UART 或硬件 trace。可用的近似判据（与 047/049 相同类型）如下。

- 若第一次 USB absent 落在「最后一次成功 ping + 30 s」附近（加上 750 ms 轮询、约 1 s pretimeout、以及最后一次 ping 本身最多 10 s 的间隔误差），则支持硬件 watchdog 在喂狗停止后咬狗。仍不能区分「watchdogd 自己停 ping」与「CPU/总线先停导致无法 ping」。
- 若 USB 在最后 kmsg / 最后 ping 之后几乎立即消失（远小于 30 s），且仍无 `Restarting system`，则更像尚未记录到的短路径复位，而不是 30 s 咬狗；此时才值得下一轮再单独开一项（例如 pstore 存活或 bark 可见性），本轮不要一起改。
- 若 USB 消失远大于 30 s + 10 s 间隔，则 30 s 咬狗假说变弱，需要重新考虑喂狗仍在或超时并非 30 s。
- ADB `error: closed`、AudioService 等待、单次 DPU 超时，只能说明采集或用户态卡点，不能单独判定复位时刻。
- 最后一条成功 ping 不得写成「咬狗前最后一次喂狗」。只能写成「捕获窗口内最后一次成功 ping」。

### 4.6 明确不要做的事

- 不要操作平板以外的「顺手」刷写或改主工作树、改脚本、推 Git。
- 不要把 R10 增量文件当成正式完成轮来结案。
- 不要在同一轮同时改 watchdog 驱动、pretimeout、pstore 布局或音频栈。一次只改上述 USB 观测点。

---

## 5. 证据缺口与待确认

- R1 没有 kernel/android stream，Android 阶段最后有效内核记录待确认。
- R2、R3、R5–R9 的主机 USB 消失时刻与 R108 主机壁钟待确认（后段 CDC 能证明 R108 发生过，但不能给出主机时刻）。R10 collector 启动时已经 `not_ready`，第一消失时刻待确认。
- R1–R3、R6–R10 的 `watchdog_ping` 轨迹缺失；R3 只有 sysfs 状态，没有 ping 时间戳。
- `timeleft=unavailable` 的驱动限制未在 076 解决，待确认是否仍无法读剩余秒数。
- 各轮后段与前段 PMIC 签名同类，计划内 `fastboot reboot recovery` 是否必然留下 Hard Reset／PS_HOLD，有 076 前段原文支持，但机理待确认。
- pstore 在此类复位后为何持续为空（未写 / 未冲刷 / cold boot 不保留）待确认。
- R8 最后 kmsg 150.348 与前一条 134.065 之间是否还有未捕获的活动，待确认。
- R9/R10 尚未写入 `evidence\los23` 归档。
- 无第二采集通道时，076 还不能把「咬狗」和「先停顿再咬狗」分开。
