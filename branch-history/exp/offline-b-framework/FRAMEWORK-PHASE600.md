# FRAMEWORK-PHASE600 · Phase 600 到"主机采集缺口"之间的 Framework 行为

状态：**Rev.3（离线修订，回应第二轮审查）**。本轮不上机、不 ADB、不改任何运行中设备属性、不执行 §7 的任何命令。
基线 `965d0c2`，分支 `exp/offline-b-framework`。
Rev.1 → Rev.2 的改动集中在口径：**253.7 s 是"日志停止时间"，不是"USB 物理复位时间"**；H1/H4 并列待证；喂狗改为"最后一次被观测到"；§7 标注为需批准动作并补齐可行性核对。
Rev.2 → Rev.3 的改动只在 **§7 实验安全设计**与结论边界：Phase 600 等待加超时（7.1）、PID 有效性/唯一性校验（7.2）、先武装独立自动 SIGCONT 再冻结（7.3）、ADB 断开不得永久冻结（7.3 + 7.5/S3）、恢复失败的硬停止条件 S1–S6（7.5）、结论收窄为"`system_server` Phase 600 后的执行依赖"并列出不能证明的五项（7.6）。

---

## 0. 结论（口径已收紧）

**能确认的**：两轮独立启动中，主机侧的 Android 日志与内核日志都在 `SystemService.PHASE_THIRD_PARTY_APPS_CAN_START`（Phase 600）完成之后 **0.2～1.1 s 停止**；停止前一刻，日志里没有任何一条 Framework 主动重启特征（`ShutdownThread` / `sys.powerctl` / `Watchdog KILLING` / `RescueParty` / `panic` / `wdt_bark` 全为 0）。

**不能确认的**：这台设备**是否**在那一刻发生了物理复位、以及复位的发起方。日志停止只能证明**主机侧采集通道**在那一刻不再收到数据；设备之后是否继续运行、是否在更晚的时刻被看门狗咬（H1）或内核 panic（H4）带走，本轮数据无法区分。

**因此本轮不排序、不给偏向性结论**。可交付的是：调用链、时间锚定方法、四条并列假设各自的判据，以及一个能切开"`system_server` 执行依赖 / 底层复位"的离线设计（待批准，本轮不执行）。

**结论边界（Rev.3 收窄）**：§7 那个冻结实验的对象**只是 `system_server` 这一个进程**，它能回答的最多是"`system_server` 在 Phase 600 之后的执行是不是必要条件"。它**不能**推广成"Framework 导致/不导致复位"——`zygote`、`servicemanager`、各 HAL/daemon、`SurfaceFlinger`、`watchdogd` 在冻结期间都照常运行。逐条见 7.6。

---

## 1. 证据、锚定与可观测边界

### 1.1 原始日志（执行端，本次离线回读，只读）

| 轮次 | 目录 | 文件 |
| --- | --- | --- |
| quiet-console | `outputs/tb371fc-linux618-android16/local-test-076-quiet-console-collector-adb5038/` | `android-logcat.txt` 128 MB / 546,046 行；`kernel-kmsg.txt` 41 MB |
| watchdog-pretimeout | `outputs/tb371fc-linux618-android16/local-test-076-watchdog-pretimeout-collector/` | `android-logcat.txt` 185 MB / 793,650 行；`kernel-kmsg.txt` 59 MB / 208,718 行 |

仓库内摘录：`evidence/los23/local-test-076-quiet-console/`、`evidence/los23/local-test-076-watchdog-pretimeout/`。

### 1.2 内核 uptime ↔ logcat 挂钟的锚定

logcat 挂钟在这两轮是**假时钟**（`01-09 07:55`），不能直接当时间用；必须用"同一事件同时出现在 kmsg 和 logcat"来定偏移。可用的锚点是 GNSS HAL 查找：

- kernel：`14,…,253708041,-;servicemanager: Caller(pid=8362,…) Could not find android.hardware.gnss.IGnss/default …`
- logcat：`01-09 07:55:55.853 8362 D GnssJni : Trying IGnss_V2_1::getService()` → `…trying 1.0`

⇒ **pretimeout 轮：uptime ≈ logcat + 197.8 s**；quiet-console 轮同一事件的 kmsg 在 `253165348`，⇒ **uptime ≈ logcat + 197.3 s**。
两轮偏移差约 0.5 s，说明 Android 挂钟不是从 uptime 推出来的：**跨轮不能比 logcat 绝对时间，只能比相对时序**。单轮内误差约 ±0.1 s。

### 1.3 标记

- 【实测】日志里直接读到的时间戳/字符串；
- 【推断】由两点对齐或 AOSP 源码顺序推出；
- 【待证】需下一轮取证。

### 1.4 本轮的可观测边界（Rev.2 新增，最重要）

1. **`253.708 s`（pre）/ `253.773 s`（quiet）是"主机最后收到的一条内核日志"，不是"设备最后一条内核日志"。** 采集链路是 ADB 上的 `dmesg`/kmsg 流，AP 一旦不复位而只是 USB 链路失效，这个流同样会停。
2. **已经确认的是"主机采集缺口"**：主机侧 `shell` 在 `06:28:27`（pre）/ `06:21:02`（quiet）开始超时，随后 USB 转 `not_ready`，再枚举 R108 stage1，最后回 Fastboot。**"设备在 253.7 s 之后完全停止输出"仍未验证。**
3. **ttyGS0 在 230.53 s 被启用，不代表 253.7 s 之后它还在持续输出。** 该轮 `console-level.txt` 只证明控制台级别被读回为 4、`ttyGS0` 当时处于可写状态（`-W-`），**没有任何证据覆盖 253.7 s 之后的时段**。
4. 由此，下列两类叙述在本轮数据下等价，**不可二选一**：
   - 设备在 ≈253.9 s 死亡 → 采集随死亡停止；
   - 设备在 ≈253.9 s 只是丢了 USB/ADB 链路 → 采集停止，设备继续运行，之后（可能在看门狗窗口 280.659 s 附近）才死亡。

---

## 2. Phase 600 → Phase 1000 的调用链（AOSP 16 = `android16-release`）

### 2.1 SystemServer 主序列里 600 之后的部分

`services/java/com/android/server/SystemServer.java`（括号为行号）：

```
3349  mPackageManagerService.waitForAppDataPrepared();          // 所有包数据就绪
3354  t.traceBegin("PhaseThirdPartyAppsCanStart");
3356  if (webviewPrep != null)
3357      ConcurrentUtils.waitForFutureNoInterrupt(webviewPrep, WEBVIEW_PREPARATION);  // WebView relro 子进程在这里 fork
3359  mSystemServiceManager.startBootPhase(t, SystemService.PHASE_THIRD_PARTY_APPS_CAN_START);  // = Phase 600
3360  t.traceEnd();
3362  if (hsumBootUserInitializer != null) hsumBootUserInitializer.systemRunning(t);  // HSUM 引导用户初始化
3368  NetworkStackClient.getInstance().start();                    // StartNetworkStack
3381  ConnectivityModuleConnector…startModuleService(TETHERING_CONNECTOR_CLASS, …)  // StartTethering
3396  countryDetectorF.systemRunning();
3405  networkTimeUpdaterF.systemRunning();
3414  inputManagerF.systemRunning();                               // inputManagerLifecycleSupport()==false 时
3426  telephonyRegistryF.systemRunning();
3435  mediaRouterF.systemRunning();
3444  mmsServiceF.systemRunning();                                 // 有 FEATURE_TELEPHONY 时
3454  incident.systemRunning();
3468  setIncrementalServiceSystemReady(…)                           // 增量服务
3474  OdsignStatsLogger.triggerStatsWrite();
```

**关键性质：这一整段是 system_server 主线程上的串行代码，每一步都被 `try/catch (Throwable) → reportWtf` 包住**（3369-3378、3382-3393、3397-3403 …）。单步失败只打 `WTF`，**不会让 framework 崩**。所以"日志在 600 之后停"不能归因于某个 Java 异常。

### 2.2 Phase 600 本身做什么

`SystemService.PHASE_THIRD_PARTY_APPS_CAN_START = 600`，语义是"系统服务可以去调第三方代码"。这条 phase 会遍历所有已注册 SystemService 的 `onBootPhase(600)`。本轮实测覆盖 40+ 个生命周期回调，非 0 耗时的只有 `com.android.server.crashrecovery.CrashRecoveryModule$Lifecycle`（3 ms）；其余为 Role 初始化、PermissionPolicy、StagingManager、SafetyCenter、AppSearch、HealthConnect、SensitiveContentProtection、Lineage 的 Profile/LiveDisplay/TrustInterface/LineageSettings/GlobalActions/HealthInterface 等。

### 2.3 从 600 到 1000：真正的闸门是 `bootAnimationComplete`

Phase 1000 不在 SystemServer 里发，在 AMS：`services/core/java/com/android/server/am/ActivityManagerService.java`

```
5162  final void finishBooting() {
5168      if (!mBootAnimationComplete) {        // 没收到 bootAnimationComplete 就直接 return
5169          mCallFinishBooting = true;
5170          return;
5171      }
5176      ZYGOTE_PROCESS.bootCompleted();
5177      VMRuntime.bootCompleted();
5219      mSystemServiceManager.startBootPhase(t, SystemService.PHASE_BOOT_COMPLETED);   // = Phase 1000
5243      SystemProperties.set("sys.boot_completed", "1");
5244      SystemProperties.set("dev.bootcomplete", "1");
5249      mUserController.onBootComplete(…)
5341  public void bootAnimationComplete() {
5346      callFinishBooting = mCallFinishBooting;
5347      mBootAnimationComplete = true;
5349      if (callFinishBooting) finishBooting();
```

**推论（判据层面很重要）**：`sys.boot_completed=1` 的唯一入口是 `finishBooting()`，被 `mBootAnimationComplete` 卡住。两轮 `boot_animation_disabled=1`、`bootanim=stopped`，而 logcat 全文里 `OnBootPhase_1000` = 0、`BootAnimation` = 0、`bootanim.exit` = 0、`bootAnimationComplete` = 0【实测】。

所以在该配置下，**`sys.boot_completed` 为空既可能是"没到 Phase 1000"，也可能是"这个配置永远到不了 Phase 1000"**。它不能单独当作"framework 死了"的指标，下一轮应与 `OnBootPhase_1000` 分开看。

### 2.4 600 之前

`SystemServer.java:3093-3102` 起 CrashRecovery 模块；`1282-1284` 注册 RescueParty 健康观察者；phase 顺序 500（`:3039` PHASE_SYSTEM_SERVICES_READY）→ 550（`:3225` PHASE_ACTIVITY_MANAGER_READY）→ 600（`:3359`）。本轮实测 500 用 134 ms、550 用 610 ms、600 用 85 ms。

---

## 3. 250 s 前后 Framework 在做什么（含"能证明什么"）

### 3.1 pretimeout 轮（PID 8362）

| ≈ uptime | 事件 / 状态 | 依据 | 它能证明什么 |
| --- | --- | --- | --- |
| — | **27 次** system_server 崩溃，PID 1772→8105，约 5 s 一次 | 【实测】logcat `*** FATAL EXCEPTION IN SYSTEM PROCESS` ×27 | 230 s 之前 framework 在换代；崩溃原因见下行 |
| — | `java.lang.RuntimeException: Failed to create ashmem: No such file or directory` @ `SystemServer.run(SystemServer.java:983)` → `ApplicationSharedMemory.create` | 【实测】最后一条栈 | 这就是 076 修的 memfd/ashmem 兼容点；**与 253.7 s 的日志停止无因果证据** |
| 230.48 s | 重启 Zygote（`sys.use_memfd=true` 之后），zygote 8253 / system_server 8362 | 【实测】`framework-activation.txt` | 新 framework 起点 |
| 234.89 s | Activity 服务尚未注册 | 【实测】`framework-observation.txt` | 服务注册晚于 Zygote 起点 |
| 243.59 s | Activity 服务可见 | 【实测】同上 | — |
| 247.90 s | Window 服务可见；`boot_completed=`（空）；`bootanim=stopped`、`boot_animation_disabled=1` | 【实测】同上 | 服务栈已起，但 boot 完成闸门未过 |
| 250.659 s | **最后一次被观测到的成功喂狗** `watchdog_ping: watchdog0 err=0`（hard 30 s / pretimeout 15 s） | 【实测】`watchdog-trace.txt` | 只覆盖"观测窗口内"；窗口在 253.9 s 关闭，**之后的喂狗情况未知** |
| ≈250.8 s | Phase 500 完成（134 ms） | 【推断】logcat `07:55:52.929` | — |
| ≈251.8 s | Phase 550 完成（610 ms） | 【推断】logcat `07:55:53.929` | AMS ready |
| ≈253.75 s | **Phase 600 完成（85 ms）** | 【推断】logcat `07:55:55.907` | 相位边界 |
| 253.708 s | **主机收到的最后一条内核日志**：`init: starting service 'display-color-hal-1-0'`，其后一条是 servicemanager GNSS；两条都是常规行 | 【实测】`kernel-tail.txt` | 只证明"采集到这里为止"；**没有** panic / bark / reboot |
| ≈253.9 s | **主机收到的最后一条 Android 日志**：`07:55:56.087 commit_sys_config_file`；此前 8 ms 内刚 fork `WebViewLoader-armeabi-v7a`(9551)、`WebViewLoader-arm64-v8a`(9552) 两个 relro 子进程 | 【实测】+【推断】 | 同上 |
| ≈254 s | `adb shell` 快照连续 5 次 124 超时 | 【实测】`snapshots-tail.jsonl` | 主机→设备通道失效 |
| 主机侧 | `06:28:57` USB `not_ready` → `06:29:15` R108 stage1 → `06:29:29` 回 Fastboot HA1W0JA3 | 【实测】`events.jsonl` | 设备最终确实重启过，但**重启时刻**不在本通道观测范围内 |

**读法（Rev.2）**：Phase 600 完成（≈253.75 s）与内核流末端（253.708 s）在 ±0.1 s 内重合，Android 流多活约 0.15–0.2 s。**这描述的是"日志停止时间相对 Phase 600 的延迟"，不是"物理复位发生在 253.7 s"**。

### 3.2 quiet-console 轮（PID 6311）

同样的相位时间（logcat `07:55:53.932` phase 550、`07:55:55.899` phase 600，与上轮差 <34 ms），但：

- 偏移 ≈197.3 s ⇒ Phase 600 ≈ **253.2 s**；内核流到 253.773 s，Android 流到 ≈254.3 s（`WifiNative: Failed to start Hal` → `WifiController: DisabledState.enter()`）。
- 即**日志停止**在 Phase 600 之后 **0.6–1.1 s**，最后一个动作是 Wi-Fi stack 起不来，而不是 WebView。

**两轮合并**：停止点不在某一个具体 API，而在"Phase 600 之后系统服务同时去拉第三方/外设"这一段；**最后一条日志因轮次而异**（pre: WebView loader；quiet: Wi-Fi），不能拿"最后一行是什么"当因果。

---

## 4. 可能主动重启整机的路径：触发条件、日志特征、本轮核对

### 4.1 框架侧 `reboot`（PowerManager / ActivityManager）
- 触发：`PowerManagerService.reboot()` → `ShutdownThread.rebootOrShutdown()`（`services/core/java/com/android/server/power/ShutdownThread.java:719`，入口 `:608`）。
- 日志特征：`ShutdownThread: Rebooting, reason=…`；`init: Received sys.powerctl='reboot,…' from pid: …`（`system/core/init/property_service.cpp:399`、`:553-564`）；内核 `reboot: Restarting system`。
- 本轮核对：logcat `ShutdownThread` = **0**，`sys.powerctl` = **0**（logcat 与 208,718 行 kmsg 全文），`reboot:` = **0**【实测】。
- 边界：以上都只在**观测窗口内**成立。

### 4.2 Framework Watchdog
- 触发：`HandlerChecker` 超时（默认 60 s，`Watchdog.java:365` 的 `run()` 循环）。
- 行为：**杀 system_server 进程**（`:955 *** WATCHDOG KILLING SYSTEM PROCESS` → `:957 *** GOODBYE!` → `:962-963 Process.killProcess/System.exit(10)`），**不重启整机**。整机级只有收到 `ACTION_REBOOT` 才走 `rebootSystem()`（`:434` → `:741-748`，日志 `Watchdog: Rebooting system because: …`）。
- 本轮核对：` W Watchdog:` / ` E Watchdog:` / `WATCHDOG` = **0**【实测】；253.7 s 距最后一次被观测到的喂狗 3.0 s，远小于 60 s。
- 边界：这是 **Java 侧**看门狗，与 H1（硬件看门狗 bite）不是同一件事。

### 4.3 RescueParty（crashrecovery 模块）
- 触发：`PackageWatchdog` 记录到持久性崩溃且健康检查未通过，逐级升级（`SystemServer.java:1282-1284` 注册；600 阶段 `CrashRecoveryModule$Lifecycle` 实测 3 ms）；只有最高级才 factory reset/重启。
- 日志特征：tag `RescueParty`。
- 本轮核对：`RescueParty` = **0**【实测】。无法区分"没触发"与"触发了但日志没来得及写"。

### 4.4 `sys.powerctl` / init 主动重启
- 触发：任何进程写 `sys.powerctl=reboot,…` → `system/core/init/reboot.cpp:878 HandlePowerctlMessage()`。
- 日志特征：`init: Received sys.powerctl='…' from pid: N` + 内核 `reboot: Restarting system`。
- 本轮核对：**0**（两条通道）【实测】。当前 SELinux permissive，理论上任意 root 进程都能调 `reboot()`，所以"0 条"是"没有写下这条日志"，不等于"没有进程调过"。

### 4.5 SystemUI / 持久进程崩溃循环
- 触发：进程反复 `FATAL EXCEPTION` → AMS 重启进程；SystemUI 反复崩溃会让桌面起不来，**本身不重启整机**。
- 日志特征：`FATAL EXCEPTION IN SYSTEM PROCESS`（system_server）/ `am_crash` / `Process: com.android.systemui`。
- 本轮核对：`am_crash` = 0、`am_anr` = 0；`Fatal signal` 全部是 vendor 守护进程（dspservice/qspm/ims_rtp_daemon/qvrservice/sxrservice 等，SIGABRT）【实测】。SystemUI 在这两轮里没走到能判定崩溃循环的时长。

### 4.6 硬件看门狗（PMIC，30 s）—— **H1，未排除**
- 触发：`watchdogd` 停止喂 `/dev/watchdog` → 15 s 后 `wdt_bark` IRQ 132 → 30 s 后 PMIC 复位 SoC。
- 日志特征：`watchdog_ping` tracepoint 中断、`wdt_bark`、随后 Hard Reset。
- 本轮核对：**观测窗口内**最后一次喂狗在 250.659 s，最后一次 bark trace 未见 IRQ。若把 250.659 s 当作最后一次真实喂狗，最早 bite 在 280.659 s；而主机流在 253.708 s 就断了，**280 s 前后的窗口完全没有观测**。
- **结论：不能排除。** 只有当"设备确实在 253.9 s 停止运行"被独立证实后，这条才能按算术排除（Rev.1 曾据此排除，Rev.2 撤回）。

### 4.7 内核 panic / RCU stall / SError / SMMU —— **H4，未排除**
- 日志特征：`Kernel panic`、`RCU stall`、`SError`、`SMMU`、`watchdog bark`、`Unable to handle`。
- 本轮核对：观测窗口内全部 **0**（kmsg 208,718 行）【实测】。
- **结论：不能排除**——panic 恰好可以发生在流中断之后，且 pstore/ramoops 在本机经 PS_HOLD 路径不保留（见 41/42 轮结论）。

### 4.8 崩溃循环本身
- 230 s 之前 27 次 `Failed to create ashmem @ SystemServer.java:983`。它解释了"为什么 framework 反复换代、Phase 600 被推到 230 s 之后"，**不是 253.7 s 日志停止的解释**。

### 4.9 并列假设（Rev.2 替代表格）

**H1、H4 与下面两条并列，均未排除，本轮不给排序。**

| 编号 | 假设 | 支持它的观察 | 能否被下一轮区分 | 判据 |
| --- | --- | --- | --- | --- |
| H1 | 硬件看门狗 bite（watchdogd 停止喂狗 → bark → PMIC 复位） | 观测窗口关闭于 253.7 s，280.659 s 窗口无观测 | 能（见 §7 阶段 2/3） | kmsg 出现 `wdt_bark`/bark IRQ 计数增加；POFF reason 变化；`/proc/interrupts` 132 计数 |
| H2 | 电源/PMIC 保护或 PS_HOLD 侧硬复位（非软件） | 无 panic、无 powerctl 特征；最终 PMIC 报 `Hard Reset` + `PS_HOLD` | 能（阶段 3，PMIC 寄存器） | FAULT1/FAULT2、UV/OV/OC、PON reason |
| H3 | Phase 600 后负荷触发 SoC 侧复位（含 secure world/SCM） | 两轮日志停止都紧跟 600 完成；第 4 轮"推迟 30 s → 故障随之后移 20 s" | 能（阶段 1，仅限 system_server 执行依赖） | 冻结 `system_server` 后是否仍在原 uptime 附近停止 |
| H4 | 内核 panic / stall / SError / SMMU | 无直接证据；窗口外不可见 | 能（阶段 2 breadcrumb + pstore 排查） | `panic`/`SError`/`SMMU` 或 breadcrumb |

注：`PS_HOLD` 本身**不能**区分 H2 与"框架 reboot"——QCOM 上正常 reboot 也拉 PS_HOLD。要区分只能靠 `ro.boot.bootreason` / `sys.boot.reason` 的 user-space reason。

---

## 5. 缺什么（按优先级）

1. **"设备在 253.9 s 之后是否还在运行"本身**——这是所有其他判断的前提。当前只有"主机采集缺口"。→ §7 阶段 0。
2. PMIC 侧证据：`FAULT1/FAULT2`、`WDOG_STATUS`、POFF reason 变体（现有只有 `PS_HOLD` 一种）。
3. 下次启动后的 `ro.boot.bootreason` / `sys.boot.reason`（区分 user-space reboot）。
4. 复位前最后 0.1–0.3 s 的内核日志（需 breadcrumb 或独立通道）。
5. `bootAnimationComplete` 是否真的被调用过（决定 `sys.boot_completed` 是"没到"还是"永远到不了"）。

---

## 6. 判定逻辑（只给流程，不给结论）

```
1) 先确认设备在日志停止后是否继续运行（心跳/独立通道/冻结测试）
2) 读 reason 链：ro.boot.bootreason / sys.boot.reason
     user-space reason（userrequested / shell / rescueparty…）→ 软件 reboot，按 reason 分类
     只有 Hard Reset + PS_HOLD → 继续
3) 看窗口内是否出现：sys.powerctl / reboot: Restarting system / panic / wdt_bark
     有 → 对应路径（H1 或 H4 或 4.1/4.4）
     没有 → 只是"窗口内没有"；窗口外仍需 4)
4) 用阶段 1 冻结 `system_server`，切开"system_server 执行依赖 / 底层复位"
   注意：这一步只约束 system_server 一个进程，结论不得外推到整个 Framework（见 7.6）
5) 若 H1 仍活：核对 PMIC WDOG_STATUS 与 /proc/interrupts 132 计数
```

---

## 7. 下一轮执行方案（**B-P1：保留，不执行**）

> **批准要求**：本节全部步骤都会**改变设备运行状态**（冻结 `system_server`、加载探针内核），属于"需批准动作"。第一轮审查已决定 **B-P1 保留、不执行**；本轮（Rev.3）只做**离线安全设计**，不运行任何一条命令、不连接设备。
>
> **Rev.3 的改动范围**：只改实验安全设计（7.1–7.7）与结论边界（7.6）。实验目标本身收窄为"`system_server` 在 Phase 600 之后的执行依赖"，**不再**用来证明整个 Framework 的因果。

**六条硬性约束在本节的落点**

| # | 约束 | 落点 |
| --- | --- | --- |
| 1 | Phase 600 等待要有超时 | 7.1（主机侧轮询 + `T0+420 s` 硬截止，超时即放弃） |
| 2 | PID 有效且唯一 | 7.2（四道校验 + starttime 指纹） |
| 3 | SIGSTOP 前建立独立自动 SIGCONT | 7.3（`setsid` 脱离 adb 会话的恢复器，先 armed 再冻结） |
| 4 | ADB 断开不得永久冻结 | 7.3 + 7.5/S3（恢复器不经过 adbd；兜底 300 s） |
| 5 | 恢复失败要有明确停止条件 | 7.5（S1–S6，含善后处置） |
| 6 | 结论收窄到 system_server 执行依赖 | 7.6（明确列出"不能证明"的五项） |

### 7.0 先做零改动的一步（只读）

```bash
adb shell getprop ro.boot.bootreason ; adb shell getprop sys.boot.reason
adb shell 'dmesg | grep -iE "Power-on reason|Power-off reason|watchdog|wdt|fault"'
adb shell 'cat /proc/interrupts | grep -i wdt'
```

判据：出现 `userrequested`/`shell`/`rescueparty` 之类 → 软件 reboot；只有 `Hard Reset` + `PS_HOLD` → 继续；`/proc/interrupts` 中 `wdt_bark` 计数 >0 → H1 被支持。
注意：这些是只读命令，但仍属"在设备上执行"，需批准。

### 7.1 步骤 A：等待 Phase 600 完成（**带超时，超时即放弃**）

等待必须发生在**主机侧**，轮询采集器已经在写的 `android-logcat.txt`——不额外开 ADB 会话，也不在设备上跑 `while` 循环（设备侧循环在 framework 卡住时会跟着挂住）。

- 起点 `T0`：Zygote 重启时刻（`framework-activation.txt` 的 uptime，两轮分别为 230.48 s）。
- 硬截止：`T0 + 420 s`（实测 Phase 600 出现在 Zygote 起点后约 23 s，留 18 倍余量）。
- 命中条件：`android-logcat.txt` 出现 `SystemServerTiming: OnBootPhase_600 took to complete`。
- **超时处理：打印 `B-P1 TIMEOUT`，退出码 2，不执行任何 `kill`。** 不允许"没等到 600 就冻结"——那等于把实验做成"冻结在任意相位"，结论不可用。
- 命中后 1 s 内必须同时通过 7.2 的 PID 校验，否则同样放弃（退出码 3）。

### 7.2 步骤 B：`system_server` PID 有效性 + 唯一性（冻结前必过）

四道校验，任何一道不过就中止（退出码 3，**不冻结**）：

1. `pidof system_server` 必须恰好返回 **1** 个数字 PID；0 个（尚未起来/已换代）或 ≥2 个（残留、竞态）都中止。
2. `/proc/<pid>/comm` == `system_server`。
3. `/proc/<pid>/cmdline` 含 `system_server`，且**不含** `zygote`。
4. `/proc/<pid>/status` 的 `Uid:` 首列为 `1000`（system），排除误伤 adbd/init。

同时记录 **starttime 指纹**（`/proc/<pid>/stat` 第 22 字段）。冻结前、恢复前、恢复器内部各比对一次：指纹变了 = PID 已被复用，**禁止**对它发任何信号。

### 7.3 步骤 C：先武装自动恢复器，再冻结（**顺序不可颠倒**）

`SIGSTOP` 之后，任何依赖 ADB 会话的恢复都可能因为 ADB 断开而失效。因此在冻结**之前**，在设备上放一个**脱离 adb 会话**的独立恢复器。

一次性写入 `/data/local/tmp/b-p1-resume.sh`（写入后记录 SHA-256，便于事后核对未被人改过）：

```sh
#!/system/bin/sh
# $1 = target pid, $2 = delay seconds, $3 = expected starttime
PID="$1"; DELAY="$2"; WANT="$3"
LOG=/data/local/tmp/b-p1-resume.log
echo "armed pid=$PID delay=$DELAY starttime=$WANT t=$(date +%s)" >> "$LOG"
sleep "$DELAY"
NOW=$(awk '{print $22}' "/proc/$PID/stat" 2>/dev/null)
if [ -z "$NOW" ]; then echo "gone pid=$PID" >> "$LOG"; exit 0; fi
if [ "$NOW" != "$WANT" ]; then echo "pid-reused pid=$PID now=$NOW want=$WANT skip" >> "$LOG"; exit 0; fi
kill -CONT "$PID" && echo "resumed pid=$PID t=$(date +%s)" >> "$LOG"
```

启动（`setsid` + 三处重定向，脱离 adb shell 的进程组，adbd 退出不会被 SIGHUP 带走）：

```sh
adb shell "setsid sh /data/local/tmp/b-p1-resume.sh $PID 300 $STARTTIME </dev/null >/dev/null 2>&1 &"
```

**武装确认（必须成功才能继续）**：3 s 内 `adb shell cat /data/local/tmp/b-p1-resume.log` 必须看到 `armed pid=… starttime=…`，且 `starttime` 与 7.2 记录一致。看不到 → 退出码 4，**不冻结**。

设计要点：

- **谁触发**：设备上那个 `setsid` 出去的 `sh` 进程。它与 adbd、与当前 adb 会话、与 `system_server` 都无父子关系，**不依赖 ADB**。
- **多久**：`DELAY = 300 s`。观测窗口设计为 180 s，留 120 s 余量；正常路径由主机在 180 s 时显式 `kill -CONT`，恢复器 300 s 那次是**兜底**（对已在运行的进程 `SIGCONT` 是幂等 no-op）。
- **ADB 断开时**：恢复器照常在 300 s 触发，`system_server` 不会永久冻结；主机重连后仍能从 `b-p1-resume.log` 看到 `resumed`。
- **PID 复用保护**：恢复器自己比对 starttime，宁可不动，也不误伤新进程。
- **兜底之外还有一层**：主机侧另起一个**独立进程**（不是当前采集器）在 `T_stop + 330 s` 尝试 `adb -s HA1W0JA3 shell "kill -CONT $PID"`；它失败无害，成功则提前恢复。这一层只做冗余，不作为主机制。

### 7.4 步骤 D：冻结、观测、恢复

```sh
adb shell "kill -STOP $PID"
adb shell "awk '{print \$3}' /proc/$PID/stat"    # 期望 'T'
```

- 冻结后立刻校验状态为 `T`；不是 `T` → 退出码 5，立即 `kill -CONT`，本轮作废。
- 观测 180 s，只看**主机侧**信号：日志停止、USB 失效、设备回 Fastboot。
  **注意**：`system_server` 冻结后，`am` / `cmd` / `settings` 这类走 system_server 的命令会一起挂住，**判据里禁止使用它们**；只用 `dmesg`、`cat /proc/…`、主机侧 USB 事件。
- 好路径恢复：`adb shell "kill -CONT $PID"`，确认 `/proc/<pid>/stat` 第 3 字段不再是 `T`。
- 恢复确认失败时不要反复重试，直接进入 7.5。

### 7.5 自动恢复失败时的停止条件（硬规则）

| 编号 | 条件 | 动作 |
| --- | --- | --- |
| S1 | 恢复器 3 s 内未出现 `armed` | 退出码 4，**不冻结**，本轮作废 |
| S2 | 冻结后 `/proc/<pid>/stat` 第 3 字段不是 `T` | 退出码 5，立即 `CONT`，本轮作废 |
| S3 | 冻结后 360 s 仍无 `resumed`，且状态仍是 `T` | **判定恢复失败**：退出码 6，**停止整个实验系列**，不再跑任何臂 |
| S4 | starttime 指纹变化 | 退出码 7，不发任何信号，重新解析 PID |
| S5 | 观测到 `panic` / `wdt_bark` / `sys.powerctl` | 立即停止系列，转 H1/H4 取证 |
| S6 | 设备在观测窗口内自己回 Fastboot | 本轮记为"窗口内失去设备"，**不改判**，按 §6 流程走 |

S3 的善后（必须写清楚）：`system_server` 被永久冻结**不等于设备损坏**——init 不监视它，`adbd`、`zygote`、各 HAL、`watchdogd` 都还在跑，USB 通道还在；但这一台设备的 framework 已不可用。处置只有一条：走**已批准**的复位流程把设备带回同机 A 槽 Fastboot（属需批准动作），**不允许在冻结态上继续叠加任何实验**，也不允许在同一轮里再跑第二臂。

### 7.6 本实验能证明什么、不能证明什么（结论收窄）

**能证明的**：`system_server` 在 Phase 600 之后的**执行**，是不是"日志停止 / 设备复位"的必要条件。做法只有两态：冻住 / 不冻住，看停止点是否消失或后移。

**不能证明的（明确排除在结论之外）**：

1. **不能推出"Framework 整体"的因果。** 冻结的只是 `system_server` 这一个 Java 进程；`zygote`、`servicemanager`、`hwservicemanager`、各 HAL/daemon、`SurfaceFlinger`、`watchdogd` 都还在正常工作，它们的行为完全没有被这次实验约束。任何"Framework 导致复位"的表述都超出本实验。
2. **不能定位到代码段。** 只有"冻住/不冻住"两态，没有段级（WebView / NetworkStack / Role / SystemUI）区分；段级二分是 7.10 的独立步骤，不并入本实验结论。
3. **不能区分 H1/H2/H4。** 本实验只回答"依赖不依赖"，不回答"谁复位的"。判据 B 成立只把 H3 的权重抬高，**不排除** H1（看门狗 bite）与 H4（内核 panic）。
4. **不能把"冻住后仍然停止"读成"与 framework 无关"。** 冻结也可能只是把某个定时器/看门狗窗口推到 300 s 之后，需要看实际停止的 uptime 才能谈。
5. **单轮不构成结论。** 至少两条臂（600 冻结 / 550 冻结对照）结果一致，才允许写"依赖"或"不依赖"。

### 7.7 为什么不直接 `setprop ctl.stop zygote`（可行性核对结论）

1. **权限层：可行。** Android 16 的 `property_service.cpp` 对 `ctl.*` **只做 SELinux MAC 检查**（`CheckControlPropertyPerms` `:475-502`，`CheckPermissions` `:505-520` 的 `StartsWith(name,"ctl.")` 分支），**没有 uid==root 的硬限制**；`ctl.start/stop/restart` 的权限按 `ctl.<service>` 判（`:484` 的 legacy 名、`:495` 的 `ctl.stop$zygote`）。当前构建 SELinux 为 permissive（audit 行普遍 `permissive=1`），即使 `shell`/`su` 域缺 `set ctl_zygote_prop` 也不会被拒——但**若后续切回 enforcing 就会失败**，这是方案的环境依赖。
2. **语义层：不可靠。** init 的 `Service::Stop()` 杀的是该 service 的**进程组/cgroup**。`system_server` 是 zygote fork 出来的独立进程、有自己的 cpuset 与 oom_score_adj，是否仍在 zygote 的 cgroup 内随版本/配置而变；若不同组，`ctl.stop zygote` 之后 zygote 死了而 `system_server` 还活着继续跑 Phase 600 之后的工作，**判据直接失效**。这一点只能上机验证，离线不能补。
3. **可逆性差**：stop 之后要 `ctl.start zygote` 才能恢复，期间 framework 状态彻底丢失；相比之下 `SIGSTOP` 只是暂停，且能自动恢复。
4. **替代方案排序**：`kill -STOP system_server`（首选，可逆、语义精确、可自动恢复）＞ `kill -9 system_server`（zygote/init 会重建 framework，等价"重启框架"，噪声大，不推荐）＞ `setprop ctl.stop zygote`（权限可行但语义不可靠，仅备选）＞ `stop`（会停掉 adbd，直接丢观测通道，禁止）＞ `am hang`（会触发 framework Watchdog 60 s 后杀 system_server，等价重启，且不可控，禁止）。

### 7.8 阶段 2：内核最小探针（把"停止点"从 0.2 s 压到 0 ms）

在实验分支给三条复位入口各加一行 `pr_emerg` + `mdelay(50)`（**只打印，不改行为**）：`kernel/reboot.c::kernel_restart()`、`drivers/firmware/psci/psci.c::psci_sys_reset()`、QCOM `qcom_scm` 的 warm-reset 出口。

判据：末尾出现 breadcrumb → **软件复位**（按 reason 再分类）；末尾普通日志后静默且**无** breadcrumb → **低于内核的复位**（H1/H2）。
停止条件：两轮无 breadcrumb 且无新信息 → 撤探针，转 PMIC。
回退：独立分支 + `recovery_a` 刷回已验证镜像；UFS 保持只读。

### 7.9 阶段 3：PMIC 寄存器与 reason 复核（见 7.0）

### 7.10 阶段 4：若指向 framework，再二分 Phase 600 后的负载

每轮只改一个变量（都在 Zygote 重启前设置，不改镜像）：`ro.disable_relro 1`（去掉 pretimeout 轮最后的 WebView relro fork，对应 `SystemServer.java:3356-3357`）→ 关 Wi-Fi stack（对应 quiet-console 轮最后的动作）→ 停 SystemUI（仅定位用）。
每轮记录：停止 uptime、最后一条 logcat、最后一条 kmsg、`/proc/interrupts` 132 计数。
本节属于**段级二分**，与 7.1–7.6 的"冻结/不冻结"是两类实验，结论不合并。

---

## 8. 已核实清单

| 项 | 值 | 来源 / 口径 |
| --- | --- | --- |
| Phase 600 完成 → **日志停止** | 0.2 s（pre）/ 0.6–1.1 s（quiet） | 本文 1.2 的锚定；**不是物理复位时间** |
| Phase 500 / 550 / 600 耗时 | 134 / 610 / 85 ms | logcat SystemServerTiming |
| 最后一次**被观测到**的喂狗 | 250.659 s（hard 30 / pre 15） | watchdog-trace；窗口外未知 |
| system_server 崩溃次数（230 s 前） | 27 | logcat FATAL EXCEPTION |
| 崩溃原因 | `Failed to create ashmem` @ SystemServer.java:983 | 栈 |
| ShutdownThread / sys.powerctl / Watchdog KILLING / RescueParty / panic / bark / SMMU | 观测窗口内全 0 | logcat + kmsg 全文 |
| `OnBootPhase_1000` / `BootAnimation` / `bootAnimationComplete` | 全 0 | logcat 全文 |
| 主机侧采集缺口起点 | pre `06:28:27`、quiet `06:21:02`（host shell 超时） | events.jsonl |
| 最终归宿 | R108 → 同机 Fastboot HA1W0JA3 | events.jsonl |
