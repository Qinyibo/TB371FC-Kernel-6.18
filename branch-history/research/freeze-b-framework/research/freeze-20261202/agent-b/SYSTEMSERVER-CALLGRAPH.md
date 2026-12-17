# SystemServer 初始化调用图（基于本套日志实际出现的 Timing / init，而非服务清单）

冻结基线：`Qinyibo/TB371FC-Kernel-Evolution` `review/offline-round1` @ `4cd07760643fa2b2f81080e48fafc86558267db7`。离线研究，证据上限 **E3**，不宣称 E4/E5。未把其它 AOSP 树当作本机源码。

## 1. 方法与日志缺口

- extracts 里 `android-logcat.txt.key.txt` 的匹配上限为 4000 行，早期 vendor `SIGABRT` 会把 `Entered the Android system server` / `SystemServerTiming` 挤出。**test-125、127–133 的 SystemServer 结论已用 PC-20261110AJFF 上 `D:\capture\...\android-logcat.txt` 只读补抽核对**（写入 TEMP，未改原日志）。
- 此前摘要把墙钟 `01-01 00:11:01` 的 `Entered the Android system server!` 记到 test-132。原文件属于 **test-126-live**（pid 26846）。test-132 的进入时刻是 `01-01 00:03:17.933`（pid 8519）。
- console 环形缓冲里多次出现 `panic=0 maxcpus=1 watchdog_v2.enable=0`，**不能当作当轮 cmdline**。当轮真相以 pre185 的 `/proc/cmdline` 与 sysctl 为准（128/132/133 有；125/127/130/131 的 pre185 脚本未转储 cmdline）。

## 2. 总图（日志中实际出现的路径）

```
init
 ├─ (early boot) starting zygote / zygote_secondary
 │     多次被 init SIGKILL 并重启（test-132 等 kmsg 可见；FRAME zygote=restarting）
 │     同期 vendor 进程 SIGABRT（qspm / ims_rtp / qvrservice / sxrservice / dspservice 等）
 │     surfaceflinger 也反复 SIGABRT
 │
 ├─ [实验] pre185 ~up 115s：stop zygote（及部分轮停 HAL）
 │     test-125：此后一直不放行 zygote → 全程无 SystemServer → ADB 未丢失（E3）
 │
 └─ [实验] post205 或 live 再 start zygote
       AndroidRuntime: ZygoteInit
       zygote 派生 system_server
         SystemServerTiming: InitBeforeStartServices
         SystemServer: Entered the Android system server!
         ReadingSystemConfig / StartServices / startBootstrapServices
           StartWatchdog
           InitializeProtoLog, PlatformCompat, FileIntegrity, Installer, ...
           StartActivityManager
           StartPowerManager          ← test-126 / test-130(I6A) 日志在此结束（已停 vendor.power）
           StartThermalManager, InitPowerManagement, Lights, StartDisplayManager
           WaitForDisplay, OnBootPhase_100（含 PowerManagerService / DisplayManagerService 等）
           StartDomainVerificationService（已完成，约 2–3ms）
           StartPackageManagerService  ← test-127/131/132/133 最后一条 Timing（无 took to complete）
         startCoreServices / startOtherServices / OnBootPhase_200+  → 本套日志未见
         sys.boot_completed  → 本套故障轮均未见完成
```

目标不是罗列 100 个服务，而是把下一轮真机取证缩到：**Zygote 是否派生 SS**，以及 **startBootstrapServices 内 StartPowerManager 之前 / WaitForDisplay 之后 / StartPackageManagerService 之内** 这几个阶段。

## 3. 各轮最后观测到的 Timing（原 logcat 补抽）

| 测试 | SS 进入（设备墙钟） | pid | 最后 Timing | 完成？ | 备注 |
|---|---|---|---|---|---|
| test-125-nozygote | 无（887277 行检索） | — | — | — | zygote 保持 stopped，ADB 全程在 |
| test-126-live | 01-01 00:11:01.177 | 26846 | StartPowerManager | 否 | E2 已停 vendor.power；之后 IPower/default 找不到，但 poll 显示 ss 仍活约 70s |
| test-127-clean-zygote | 01-01 00:03:38.001 | 8827 | StartPackageManagerService | 否 | 干净启动（保留 power HAL）；OnBootPhase_100 已完成 |
| test-128-maxcpus4 | 01-01 00:03:16.059 | 8104 | StartDisplayManager | 否 | 更早截断；cmdline 当轮为 panic=10 maxcpus=4 |
| test-129-maxcpus1 | 无 | — | — | — | 仅 ZygoteInit×2；无 boots 拟合；USB 抖动 |
| test-130-live-hal-bisect | 01-01 00:04:30.371 | （I6A 后） | StartPowerManager | 否 | I1–I5 无 zygote 时存活；I6A 停 vendor.power 后才启 zygote |
| test-131-stop11hals-boot | 01-01 00:03:38.859 | 9261 | StartPackageManagerService | 否 | **保留** vendor.power / light-qti，路径与 127/132/133 相同，仍 ADB lost |
| test-132-clean-cmdline-panic | 01-01 00:03:17.933 | 8519 | StartPackageManagerService | 否 | 当轮 panic=1 + hardlockup_panic=1（见 pre185），不是 console 残留的 panic=0 |
| test-133-warm-ramoops | 01-01 00:03:13.324 | 8657 | StartPackageManagerService | 否 | 当轮同样 panic=1 + hardlockup_panic=1，另加 reboot=w |

**不得把「最后一条 Timing」直接写成根因。** logcat 随 ADB/logd 停写而结束，进程可能仍在运行。本套日志没有 system_server 的自然故障调用栈，也没有 Hard LOCKUP / Kernel panic 正文。

## 4. 与断连的时序关系（三套时钟不要混用）

- 设备墙钟未同步，一律写作 `01-01 00:xx`，不能当主机时间。
- 主机时间与 kernel uptime 的线性拟合残差约 0.02–0.07s（有 boots 的轮次）。uptime 超出 last_snapshot 的 timebase 点已标外推。
- 干净启动轮（127/131/132/133）：SS 进入后约 1.1–1.3s 墙钟内走到 PMS 起始，之后还要再过一段时间（以主机时钟 / uptime 计，大约十几秒到几十秒量级）才出现 `adb_lost`（cause=snapshot_stall）。**中间窗口正是断连前取证窗口。**
- test-126：SS 在缺失 IPower 的情况下仍被 poll 观察到存活至 up≈733s，然后 shell 空、ADB 失败。IPower 缺失会卡住 StartPowerManager，但不是「一进入即死」，也不是 127/131 的必要条件。

## 5. 给门禁/分离实验的收缩建议

少数几轮即可验证的分界：

1. **Zygote-only**（不派生 system_server）——对照 test-125（连 zygote 都停，已存活）。若 zygote-only 也存活，则故障在 SS 或 SS 触发的内核路径。
2. **门禁停在 StartWatchdog 之后、StartPowerManager 之前**——覆盖 126/130 的 power HAL 混淆，同时不跳过服务。
3. **门禁停在 WaitForDisplay / OnBootPhase_100 完成之后、进入 StartPackageManagerService 之前**——对准 127/131/132/133 的最后公共观测点。
4. **允许 PMS 完成后再停在 startCoreServices 入口**——判断 PMS 是否为充分触发条件。

详见 `ZYGOTE-ONLY-TEST.md` 与 `SYSTEMSERVER-GATE-PLAN.md`。
