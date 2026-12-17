# 正式收敛拆分方案：kdiag 与 DSI 延迟如何剥离（不上机）

- 冻结：`940efa9d5d4163015e8dab2f9ab87f1dfbc1ff32`。只出方案，不上机，不改 cmdline，不打断 test-146-pfn-probe。
- 用户态 `*sprpcd` 清理是锁死修通**之前**的可逆减噪，**不要当成锁死修复**。
- 顺序硬约束：**先不要剥诊断依赖的 kdiag**；确认抓日志与崩溃面包屑仍可用之后，再把 `tb371fc_dsi_delay_ms` 从 `180000` 改为 `0`。把 DSI 提前会改变面板探针时机，早期崩溃可能失去 ADB。

## 1. 三套时钟（读 timebase 时不要混用）

### 1.1 test-143 有 `timebase.json`；test-144 **没有**

| 文件 | 143 | 144 |
|---|---|---|
| `timebase.json` | 有，8018 字节 | **缺失**（本轮采集缺口，144 也无 `SHA256SUMS`） |
| `run-manifest.json` `startedLocal` | `2026-12-02T08:24:17.9274031+08:00` | `2026-12-02T08:39:16.9136941+08:00` |
| 主机采集起点（events `capture_started` UTC） | 2026-12-02 08:24:14 +08（UTC `00:24:14.009`） | 2026-12-02 08:39:12 +08（UTC `00:39:12.992`） |
| 首条成功 snapshot | 08:27:02.915 +08，uptime **107.28**，rtc=`107`，boot `d0a78235-5caa-426d-9dad-18b904ec5f48` | 08:41:54.633 +08，uptime **103.94**，rtc=`104`，boot `2bb09f1b-ff0f-499e-bfc0-63f42530a947` |
| 143 `adb_lost` | 08:30:40.556 +08，uptime **324.929**，cause=`snapshot_stall` | 144 无官方 timebase；末条 snapshot 的 uptime 字段为空（stall 后失败） |

143 `timebase.json` 的 `rtc_minus_host_s_median=-30554.75` **不是时区差**。它是未同步 RTC 秒数（约等于 uptime，如 107）减去主机 `CLOCK_MONOTONIC` 秒数（首样约 30661），二者相减得到 -30554。不要拿它去换算墙钟。

### 1.2 三套时间怎么用

1. **主机时间**：Windows 采集器 UTC / `startedLocal`（Asia/Shanghai, UTC+8）以及 `host_monotonic_ns`。用来对齐 USB 断开、采集起停、与操作者墙钟。
2. **内核 uptime**：`/proc/uptime`、kmsg 的 `/dev/kmsg` 时间戳（`fac,seq,usec,-;msg` 里 usec/1e6）、`stage-*.txt` 的 `uptime=`、`TB371FC_HB` 的内核秒。用来对齐 DSI 180s、Stage1/2/3、crumb。143 kmsg 覆盖 0.000–313.216s（ADB kmsg 在 adb_lost 的 324.9s 之前结束）。
3. **Android logcat 墙钟**：形态为 `01-01 00:xx:xx.mmm`，RTC 未对时，看起来像 1970-01-01。数值上与 uptime 接近（143 首条 logcat `01-01 00:01:47.238` 对首 snapshot uptime 107.28；末条 `00:05:13.202` 对 kmsg 末 313.216s）。**不要把 logcat 的 01-01 写成主机 12 月 2 日。** 比较用户态事件时，优先用这套秒数或换算成 uptime。

144 缺 `timebase.json`，上述对齐只能用 manifest + snapshots + kmsg 自己拼，残差不会与 143 的线性拟合（slope≈1.00006，residual_max≈0.016s）同等声明。

## 2. 当前临时诊断基线（两轮 cmdline / kdiag 相同）

pre185 里的内核命令行含（节选，完整行在 `pre185-verify.txt`）：

- `tb371fc_dsi_delay_ms=180000`
- `panic=10`
- `sysctl.kernel.hardlockup_panic=1` `sysctl.kernel.softlockup_panic=1`（任务简述写成 `hardlockup_panic=1`，实参带 `sysctl.kernel.` 前缀）
- `cpuidle.off=1` `cpufreq.off=1` `irqchip.gicv3_pseudo_nmi=1` `log_buf_len=4M`

kdiag（两轮 pre185 同一条 init 日志）：

```
TB371FC_KDIAG: init cpuhp=205 stall_ms=600 grace_ms=190000 timer_ms=20 selfheal=1 crumb=32v3 direct_usb=1 allfb=6
```

`grace_ms=190000` 与 DSI 180s 延迟是配套的：面板探针被推到 ADB 起来之后，诊断心跳/面包屑的宽限期也覆盖这一窗。先去掉 kdiag 再改 DSI，早期锁死可能既没有延迟窗口也没有 crumb。

知识库背景（非本方向新证）：`tb371fc_dsi_delay_ms=180000` 的设计就是避免早期崩溃无法取证。115 等轮次把延迟改到 30s 后，释放后很快复位，取证窗口变差。

## 3. 分阶方案

每一阶都要有：进入标记、完成标记、可逆回滚、通过/失败标准。失败即停，回滚后复盘，不跳阶。

### 阶段 A — 保持诊断 cmdline，只做用户态减噪（可在锁死修通前做）

- **进入**：仍使用当前镜像与 cmdline（kdiag 全参数 + `tb371fc_dsi_delay_ms=180000`）。ADB 已在 180s 之前可用（两轮 pre185 在 uptime≈116s）。
- **动作**：按 `VENDOR-DISABLE-LIST.md` 最小集 `stop vendor.adsprpcd vendor.adsprpcd_audiopd vendor.cdsprpcd vendor.sensors`（或四条分写）。可选再停 `vendor.camera-provider-2-4`。不要盲停 `qvrd_vndr` / `sxrd` / `display-color-hal-1-0`。
- **完成标记**：四条进程消失；logcat 不再刷 `will restart after` / `/dev/ion`；`TB371FC_HB` 仍在；ADB 保持。
- **通过**：减噪成功且诊断通道不丢。**即使之后仍然锁死，也只说明减噪不是修复**，阶段 A 仍算通过（目标本来就不是解锁）。
- **失败**：停服务后 ADB 立刻丢失、init 狂重启关键服务、或误停了 `vendor.sensors.qti` 等非目标。立即 `start` 四条（及误停者）回滚。
- **回滚**：`start` 上述服务；不改 cmdline。

### 阶段 B — 锁死路径有主线方案之后，仍保留 kdiag，只改业务观察

- **进入**：方向 1/2 的锁死修复或对照实验已经有明确要观察的“进桌面”行为；阶段 A 的减噪命令已备案。
- **动作**：cmdline **仍然带完整 kdiag**（至少 `stall_ms` / `grace_ms` / `crumb` / `direct_usb` / `selfheal` 维持现状，或按当时诊断需要微调但不得删除）。DSI 延迟暂保持 180000，先确认修通或对照在“延迟面板”条件下的行为与日志完整。
- **完成标记**：在 180s 延迟配置下，能完整抓到进入桌面或再次锁死的 kdiag/crumb/ADB 日志。
- **通过 / 失败** 由该次实验自己的假说定义；本方案只要求**诊断通道不先于实验被拆掉**。
- **回滚**：恢复进入本阶段前的 cmdline 与服务集合。

### 阶段 C — 把 `tb371fc_dsi_delay_ms` 从 180000 改为 0（仍保留 kdiag）

- **进入**：阶段 B 已证明在延迟配置下日志够用；团队接受“面板提前探针，早期崩溃可能没有 ADB”的风险。不要与剥 kdiag 同一轮做。
- **动作**：只改一个参数：`tb371fc_dsi_delay_ms=0`（或从 cmdline 删除该键，需事先确认默认是否为 0）。kdiag 整行保留。`grace_ms=190000` 是否随之缩短是**另一次**评审，本阶默认不动，以免两个窗口同时消失。
- **风险**：DSI/PHY/KTZ8866/面板在开机早期就会 probe（143/144 是在约 185.5s 才看到密集 `TB371FC_PHY*` / `TB371FC_D116`）。若探针路径或随后的提交触发早期硬锁，USB gadget / ADB 可能还没稳定，取证退回串口/cdc/ramoops。
- **进入标记**：新 cmdline 在 pre185 或等价早期转储里可见 `tb371fc_dsi_delay_ms=0`（或确认缺省为 0），且 kdiag init 行仍在。
- **完成标记**：要么（通过）面板在远早于 180s 的时间点完成探针，ADB 仍存活到可采集；要么（失败）在 ADB 建立前复位/锁死，但 CDC/kdiag/crumb 仍按保留的 kdiag 产出。
- **通过标准（建议）**：
  - 开机后 ADB 在一个预先写明的时限内出现（建议仍按现网经验盯 90–120s，具体由执行端定，不得默认为“一定比 180s 更早且更稳”）。
  - kmsg 中 DSI/PHY 探针时间明显早于 180s，且没有把失败误当成“延迟没去掉”。
  - 若未锁死：可读取背光 sysfs（见第 4 节），`bl_power` 与亮度有合理值。
  - kdiag 心跳与（若发生锁死）crumb 仍在。
- **失败标准**：改 0 后在 ADB 出现前复位，且 crumb/CDC 也不完整；或误把 kdiag 一起删了。视为失败，不得据此宣称“DSI 延迟是锁死根因”——本阶只改变探针时机。
- **回滚**：cmdline 恢复 `tb371fc_dsi_delay_ms=180000`，其他不变，重打同一镜像。

### 阶段 D — 最后才考虑剥离 kdiag

- **进入**：阶段 C 在 `dsi_delay=0` 下已经能稳定进到需要的验收点，或团队明确不再依赖 crumb/selfheal/direct_usb。
- **动作**：逐项关 kdiag，而不是一次清空。建议顺序：先减小或关闭与进桌面无强依赖的刷屏（如部分 `allfb`），再评估 `selfheal`，**最后**才动 `crumb` / `grace_ms` / `direct_usb` / 整模块。每项单独一轮。
- **通过**：无 kdiag 时仍能用 CDC/ADB/ramoops 之一证明死活；进桌面验收（第 4 节）不回退。
- **失败**：一关 kdiag 就变成无法归因的“静默冻死”。立即恢复完整 kdiag 行。
- **回滚**：把 `TB371FC_KDIAG: init ...` 所用 cmdline/模块恢复到阶段 C。

## 4. 触控 / 背光 / Wi-Fi 验收项与 143/144 基线

这些基线只来自指定四份目录的窄搜（kmsg、pre185、stage 摘要、logcat）。**不是**完整功能证明。logcat 窄搜（ktz8866 / 5-0011 / bl_power / nt36 / novatek / wpa_supplicant / wificond / cnss 等）在 143/144 的 **ACCEPT 计数为 0**——用户态主缓冲几乎不谈这些子系统，基线主要在 pre185 与 kmsg。

### 4.1 背光（KTZ8866，sysfs `5-0011`）

**已有基线（DSI 延迟到期之前）**：两轮 `pre185-verify.txt` 的 `BACKLIGHT_AND_PIDS_PRE` 一致：

| 项 | 143（uptime=116.16） | 144（uptime=115.85） |
|---|---|---|
| `5-0011/brightness` | 128 | 128 |
| `5-0011/actual_brightness` | 128 | 128 |
| `5-0011/max_brightness` | 2047 | 2047 |
| `5-0011/bl_power` | **4** | **4** |
| 当时 pids | `sf=2384`（仍有一个 SF 实例） | `sf=` 空 |

`bl_power=4` 对应 `FB_BLANK_POWERDOWN` 一类“尚未点亮”的状态，与“180s 前面板还没按正常时机 probe”相符，不能当成坏灯。kmsg 在约 185.5s 有 PHY/DSI 活动，但 **143/144 没有**第二次 `5-0011` / `bl_power` sysfs 采样。kmsg 里与背光芯片相关的可靠命中是模块链表：`Modules linked in: panel_novatek_nt36523 tb371fc_ktz8866 sdhci_msm`（143 于 106.172s，144 于 103.296s）。

历史文档（冻结点 `31-...TIANMA-VISUAL-TOUCH.md`，**不是本轮新测**）：点亮扫描时曾见到亮度可调、`bl_power=0`。

**建议验收（将来上机）**：

- 进入：阶段 C 或已经点亮的延迟配置；记录 sysfs 路径仍为 `5-0011`（I2C 总线 5、地址 0x11，与仓库硬件清单一致）。
- 通过：`actual_brightness` 可读；在未人为关背光时 `bl_power=0`（或与当时驱动约定的“点亮”值一致，需在当场对照，不以 4 为通过）；可把 brightness 在合法范围内改一档并读回 `actual_brightness`；面板有可见变化。
- 失败：节点消失、`bl_power` 一直停在 4 且确认 DSI 已 probe、改亮度无实际变化。
- 回滚：恢复进入前的 cmdline；不要在验收脚本里留下持续性的最大亮度。

### 4.2 触控（Novatek NT36523；goodix 只是指纹）

**本轮窄搜能确定的**：

- 内核已加载 `panel_novatek_nt36523` 模块（同上模块行）。这是**面板**模块名，不等于 evdev 触控中断已通。
- init 服务 `touchscreen_hal_service`：143 于 102.898s 启动 pid 855，**103.554s exit status 1**，没有 5s 循环。
- logcat 无 nt36 / novatek 触控事件（ACCEPT=0）。
- `goodix` 只出现在指纹：`/dev/goodix_fp` 缺失。不要放进触控验收，也不进必停集。

仓库历史（同一冻结点天马触控文档）：`nt36523_ts.ko` + evdev 点按/划动曾在更早实验通过。那是历史，不是 143/144。

**建议验收**：

- 进入：面板已点亮（第 4.1 节通过或明确可视）。
- 通过：存在 evdev 节点（名称以当时 `ls /dev/input` 为准，不在本文编造）；人工点按/划动产生坐标事件；Android `InputReader` 若已起来则指针可动。
- 失败：只有 panel 模块、没有 input 设备；或 `touchscreen_hal_service` 再次立刻 exit 1 且无 evdev。
- 回滚：不改必停清单中的显示/传感器服务来“试触控”。指纹缺节点单独记附录。

### 4.3 Wi-Fi（QCA6390 / wificond，不是已关联 AP）

**本轮基线**：

- init 解析了 `/vendor/etc/init/android.hardware.wifi@1.0-service.rc` 与 `android.hardware.wifi.supplicant-service.rc`。
- `vendor.wifi_hal_legacy`：143 于 102.832s 启动 pid 839 后未在观测窗内退出；144 于 99.918s 启动 pid 850。
- `wificond`：两轮都启动 **4** 次。常见失败：`Could not find android.hardware.net.nlinterceptor.IInterceptor/default in the VINTF manifest`，随后 **signal 9** 再拉起（143 首轮约 105.57s pid 1101，110.79s 被杀；144 约 102.70s pid 1115，107.82s 被杀）。
- 未在 `starting service` 列表里看到字面 `wpa_supplicant`。logcat 窄搜无 `wpa_supplicant` / `wlan0` / `WifiService` 命中。
- 这只说明 HAL/wificond **试图起来且不稳定**，不说明扫描或关联成功。

**建议验收（阶段 C 以后，桌面或至少框架已起来时）**：

- 通过：`wificond` 保持 running 而不在 5s 内被 signal 9；`iw`/`wpa_supplicant` 或设置里能看到接口；能扫描到 BSS（仓库规划中的 QCA6390 / ath11k 路径，具体接口名当场 `ip link` 确认）。关联 AP 可作为加分项，不作为第一道门。
- 失败：只有 VINTF 缺失循环、没有 wlan 接口。
- 回滚：不要为了 Wi-Fi 去停无关必停项；VINTF 缺失要单独补声明，不属于本拆分的 cmdline 问题。

## 5. 与用户态减噪的关系（再声明一次）

- 阶段 A 可以、也建议在锁死修通前做，因为它可逆、且不改变 DSI/kdiag 取证窗口。
- 阶段 A **通过**不等于锁死消失。test-145 的知识库记录已经表明，没有 zygote 的纯内存清扫也能锁死。
- 不要把 “停了 *sprpcd 之后某次没锁” 写成根因；那需要方向 1/2 的对照设计。
- 不要在阶段 C/D 同一轮既改 DSI 又剥 kdiag 又停一堆 5s 环（qvr/sxr/color 等）。变量必须拆开。

## 6. 本轮阻塞与反证

- **144 缺少 `timebase.json` 与 `SHA256SUMS`**，主机/uptime 对齐精度低于 143。不影响 logcat 间隔与 init 服务名（kmsg 自带 boottime usec）。
- logcat 不含 init `starting service`（只有 main 缓冲）；服务名必须读 kmsg。这是方法结论，不是设备故障。
- `qvrd_vndr` / `sxrd` / `display-color-hal` 在 logcat 精确串为 0，但 kmsg 有约 5s 崩溃环——反证“logcat 没有就不存在”，也反证“它们是 25ms 刷屏源”。故不要盲停。
- kmsg 无 `/dev/ion` 设备登记日志，用户态稳定 ENOENT：支持“节点不存在”而不是单纯权限问题（公开资料里同类文案有时是 Permission denied，本轮不是）。
- 触控/背光/Wi-Fi 在 143/144 **没有**过 180s 的 sysfs 复测，阶段 C 的验收必须自己采样，不能沿用 pre185 的 `bl_power=4` 当点亮基线。
