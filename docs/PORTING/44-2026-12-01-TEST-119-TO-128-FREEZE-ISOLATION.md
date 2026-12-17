# TB371FC / ACK 6.18.65 显示打通与 `test-119`～`test-128` 静默硬锁死二分隔离报告（GPT 复核版）

- **日期**：2026-12-01
- **分支**：`review/offline-round1`（[TB371FC-Kernel-Evolution](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/tree/review/offline-round1)）
- **基线内核**：ACK `android17-6.18-lts` (`c22205f`)，uname `6.18.65-tb371fc-android16-firststage`
- **设备状态**：`<DEVICE-SERIAL>` / `spinel` / slot `a` / unlocked，当前已自动复位回 Fastboot

---

## 1. 一句话总结与当前唯一卡点

- **重大进展**：
  1. `test-119` 定位并根治了 `drivers/clk/clk.c` 跨子系统 `sync_state` 引用计数泄漏，`dispcc-sm8250` 与 PLL0/DSI0/DSI1/NT36532/ktz8866 显示链路彻底打通（DSI `-110`、`vblank timeout`、SMMU fault 全部归零）。
  2. `test-120` 移植 `CONFIG_MEMFD_ASHMEM_SHIM=y` 修复 `SystemServer` ashmem 崩溃，`FATAL EXCEPTION=0`。
  3. **`test-122`～`test-128` 控制变量二分已 100% 排除显示硬件/驱动、120Hz 刷新率、Adreno 650/GMU、SurfaceFlinger/drm_hwcomposer/BootAnimation、并发存储 I/O、温控、内存与大核集群 `cpu4–7`**——停掉 `zygote` 时（`test-125-nozygote`），60.0 FPS 完整图形合成跑满 **10 分钟以上（`commit=54230 fdone=27292 fdt=0 gmu=7`）零冻机、零超时**。
- **当前唯一卡点**：
  - 只要 `zygote` 拉起 `system_server`，在 `SystemServer` 推进至硬件/电源/显示服务初始化或包扫描阶段，所有在线 CPU 会在**无任何前兆**下**瞬时全部静默停摆**；随后 ~28–30 秒内无任何 `NMI`、`arm-pmu` hardlockup、`softlockup`、`RCU stall`、`wdt_bark` 或 2 秒内核心跳输出，最终由硬件 APSS WDT 咬死触发 `PS_HOLD` 硬复位回到 Fastboot。

---

## 2. 实验矩阵与产物指纹（`test-119` ～ `test-128-maxcpus4`）

| 轮次 | 变量 / 目的 | 镜像 SHA-256（若重编/重打包） | 核心实测结果 |
|---|---|---|---|
| `test-119` | `clk.c` `clk_dev_has_clk_sync_state()` | Image `04601ea4…` / rec `76ae9f12…` | **显示全通**：RCG 4→0，PLL0 锁定，DSI `-110`→0，`vblank`→0，SF/drmhwc/BootAnim 正常翻页；暴露缺 ashmem |
| `test-120` | 移植 `CONFIG_MEMFD_ASHMEM_SHIM=y`；去 `TB371FC_FB`/`SSPP` 刷屏 | Image `173c842c…` / rec `ac647ad3…` | ashmem 修复（`FATAL EXCEPTION=0`）；`195.264s` 出现 `enc33 frame done timeout` 后静默硬锁死，~224s WDT 复位 |
| `test-121b` | `ARM64_PSEUDO_NMI=y` + `HARDLOCKUP_DETECTOR_PERF=y` + `PRETIMEOUT_DEFAULT_GOV_PANIC=y` + `watchdog_thresh=3` + `RCU=5s` + `qcom_wdt` bark (`pretimeout=8`) + `TB371FC_HB`/`SNAP` | Image `4aaa7a38ac8500d57b44919612366e7c25f2d3a160d7066c38cae162822b1211` / rec `dcdf9888…` | `191.3s` `msm_disp_snapshot` 全程 `done`；进入翻页（`197.441s commit=192 fdone=212 fdt=0`）后 `198.1–198.7s` 静默锁死，~226.7s WDT 复位，期间 0 NMI/PMU/RCU/bark |
| `test-122-staticfb` | **对照 A**：复用 `121b`，停 `bootanim`/`surfaceflinger`/`hwcomposer-3`，验证诊断参数并测 120Hz 静态扫描 | 复用 `dcdf9888…`（免刷机） | 验证 `arm-pmu` 8 核计数递增、`watchdog0(30/pre8/panic)`、`watchdog_thresh=3`、`rcu=5s` 生效；`wdt_bark` 为 SPI `GICv3 32 Edge`。纯静态扫描越过 `198s` **存活至 `348s+` 不死**（且核实 `system_server` 因缺 SF 卡等） |
| `test-123-60hz` | **对照 B**：仅改面板为原厂 60Hz VFP（`vsync_start=3916, vsync_end=3918, vtotal=4100`），重编单模块 `panel-novatek-nt36523.ko` | Image 不变 `4aaa7a38…` / rec `815f23cf353851efd405c1fd5883b1fe3d1e66a8f430d389036c855db9f712193` | 确认 `1840x2944@60.0Hz` 翻页；仍于 `197.496884s` 出现 `TB371FC_FDT` -> `enc33` -> `TB371FC_SNAP step=dsi idx=0` 后瞬时锁死，~223.8s WDT 复位。**排除 120Hz 带宽/刷新率** |
| `test-124-nobootanim` | **对照 C**：复用 `123-60hz`，`117.01s` 仅设 `debug.sf.nobootanimation=1` + `ctl.stop bootanim` | 复用 `815f23cf…`（免刷机） | 首次在 `SF`/`drmhwc`/`FD650`/`SystemServer` 运行下越过 `198s`（`205.36s` 仍在线）；`~208.2s` 静默锁死，**全程零 `enc33` 与零 `TB371FC_SNAP`**。**排除 `enc33` 首因与 `BootAnimation`** |
| `test-125-nozygote` | **对照 D**：复用 `123-60hz`，`115.48s` 仅停 `zygote` / `zygote_secondary` | 复用 `815f23cf…`（免刷机） | **全程不死！** `BootAnimation (7145)` + `SurfaceFlinger (7003)` + `FD650 (gmu=7)` 全速 **60.0 FPS** 稳态跑至 **10 分钟+（636s+）** 零丢帧、零锁死 |
| `test-126-live` | **对照 E**：在 `125` 在线至 `636s+` 时活体二分：<br>E1：8 路并发 APK 读 + `16MB fsync` (`232 MB/s`)<br>E2：停 13 个 vendor Power/Thermal/Light/Sensor HAL 后 `ctl.start zygote` | 复用 `815f23cf…`（免刷机） | **E1 全过**（`commit=54230 fdone=27292 fdt=0 gmu=7`，温度 `30–36°C`，空闲 RAM `5.4GB`）。<br>**E2**：1 号 `system_server (26846)` 卡等 `IPower/default` **73s+** 不死（`commit=65048`）并成功触发 Android Watchdog 杀进程与 **工作正常的 `NMI backtrace`**；随后 `init` 重启 2 号 `system_server (29772)`，查完 `IPowerStats`/`IStats`/`IMemtrack` 后 **0.20s**（`738.892s`）触发 `enc33` 并于 `TB371FC_SNAP step=kms` 锁死 |
| `test-127-clean-zygote` | **对照 F**：复用 `123-60hz`，保留全部 HAL，先停 `zygote`，待图形稳态到 `206.46s` 后干净拉起 `zygote` | 复用 `815f23cf…`（免刷机） | 干净拉起 `zygote (8311)`，无 `onrestart` 崩溃；`system_server (8827)` 约 14s 后于 `~221.1s` 静默锁死（零 `enc33`）。4.19 `qpnp-power-on` 确认复位原因为 **`PS_HOLD`**。**排除 `zygote onrestart`** |
| `test-128-maxcpus4` | **对照 G**：仅在 `123-60hz` `payload/cmdline` 追加 `maxcpus=4`（关闭 `cpu4–7`） | Image & initramfs 不变；rec `7a94824f06b07f50e695d03f6d68eb0f71a2b89f419e1b52d158bc8914dcda77` | `pre185` 确认仅 `CPU 0-3` 在线；仍于 `198.7s`（`system_server 8104` 推进 `StartPowerManager` -> `StartLightsService` -> `StartDisplayManagerService` 时）静默锁死（零 `enc33`）。**排除大核/超大核集群 `cpu4–7`** |

---

## 3. 已归档的可复现配置、补丁与脚本清单

- **内核配置与命令行**：
  - [tb371fc-ack61865-test121b.config](configs/tb371fc-ack61865-test121b.config)
    关键项：`CONFIG_ARM64_PSEUDO_NMI=y`、`CONFIG_HARDLOCKUP_DETECTOR=y`、`CONFIG_HARDLOCKUP_DETECTOR_PERF=y`、`CONFIG_SOFTLOCKUP_DETECTOR=y`、`CONFIG_WATCHDOG_PRETIMEOUT_GOV=y`、`CONFIG_WATCHDOG_PRETIMEOUT_DEFAULT_GOV_PANIC=y`、`CONFIG_RCU_CPU_STALL_TIMEOUT=5`、`CONFIG_KALLSYMS_ALL=y`、`CONFIG_FRAME_POINTER=y`、`CONFIG_MEMFD_ASHMEM_SHIM=y`、`CONFIG_PSTORE_RAM=y`、`CONFIG_PSTORE_CONSOLE=y`、`CONFIG_AUDIT=y`、`CONFIG_AUDITSYSCALL=y`
  - [tb371fc-ack61865-test123-cmdline.txt](configs/tb371fc-ack61865-test123-cmdline.txt)：
    ```text
    console=ttyMSM0,115200n8 rdinit=/init loglevel=7 raid=noautodetect clk_ignore_unused panic=10 console=ttyGS0 androidboot.verifiedbootstate=orange lsm=landlock,lockdown,yama,loadpin,safesetid,selinux,ipe,bpf tb371fc.pon-bootloader=1 androidboot.hardware=tb371fc androidboot.fstab_suffix=tb371fc androidboot.slot_suffix=_a qcom_wdt.arm_at_probe=1 watchdog.open_timeout=1120 androidboot.selinux=permissive androidboot.tb371fc_usb_adb=1 printk.devkmsg=on loglevel=8 cpuidle.off=1 cpufreq.off=1 nohz=off csdlock_debug=1 trace_event=ipi:ipi_raise,ipi:ipi_entry,csd:csd_queue_cpu,csd:csd_function_entry,csd:csd_function_exit trace_buf_size=32K sysctl.kernel.panic_on_rcu_stall=1 tb371fc_dsi_delay_ms=180000 irqchip.gicv3_pseudo_nmi=1 nmi_watchdog=1
    ```
  - [tb371fc-ack61865-test128-cmdline.txt](configs/tb371fc-ack61865-test128-cmdline.txt)：在 `123` 末尾仅追加 `maxcpus=4`。
- **源码补丁（`patches/ack-61865/`）**：
  - [0001-clk-fix-genpd-sync-state-leak-for-dispcc.patch](patches/ack-61865/0001-clk-fix-genpd-sync-state-leak-for-dispcc.patch)
  - [0002-mm-port-memfd-ashmem-shim.patch](patches/ack-61865/0002-mm-port-memfd-ashmem-shim.patch)
  - [0003-diag-nmi-wdt-bark-heartbeat-121b.patch](patches/ack-61865/0003-diag-nmi-wdt-bark-heartbeat-121b.patch)
  - [0004-panel-nt36523-60hz-vfp-control-123.patch](patches/ack-61865/0004-panel-nt36523-60hz-vfp-control-123.patch)
- **本轮构建/采集/活体脚本（`tools/ack-workflow/round-118-128/`）**：
  - `edit_118.py`、`edit_119_clk.py`、`edit_120.py`、`edit_121.py`
  - `build_121.sh`、`build_121b.sh`、`build_123_60hz.sh`、`pack_128_maxcpus4.sh`
  - `pre185_*.sh`、`post185_*.sh`、`post205_start_zygote.sh`、`live_*.sh`、`run_118b.ps1`～`run_128_maxcpus4.ps1`

---

## 4. 锁死前毫秒级现场证据（复核重点）

### 4.1 为什么说不是显示/`enc33`/GPU 引发的锁死
- 在 `125-nozygote` 与 `126-live E1` 中，`SurfaceFlinger + drm_hwcomposer + BootAnimation + Adreno 650 (FD650, a6xx_gmu)` 在完全同一套 `123-60hz` 内核和根文件系统中连续满帧运行超 10 分钟（`commit=54230 fdone=27292 fdt=0 gmu=7`），没有任何 `enc33` 超时、总线异常、温升或内存泄漏。
- 在 `124-nobootanim`（`~208.2s`）、`127-clean-zygote`（`~221.1s`）、`128-maxcpus4`（`~198.7s`）中，冻机前后 **`TB371FC_FDT` / `enc33 frame done timeout` / `TB371FC_SNAP` 全程为 0**。这证明之前在 `120`/`121b`/`123`/`126 E2` 末尾偶见 `enc33 timeout` 只是“全核即将/已经停止调度响应中断”的并发伴生现象，而非原发原因。

### 4.2 锁死与 `SystemServer` 进度之间最关键的两个看似“矛盾”的边界
1. **`test-128-maxcpus4` 锁死时间点（非常早）**：
   - `android-logcat.txt` 末段：`00:03:17.851` `PowerHalLoader` 连上 QTI `vendor.power` (`pid 790`) -> `Power setMode: 7 to: 1` / `Got set_interactive hint` -> `StartLightsService` -> `StartDisplayManagerService`；**未等 `PackageManagerService` 启动**，于 `00:03:18.779`（`~198.7s`）整机瞬时静默锁死。
   - `kernel-kmsg.txt` 末行：`197.536s` `TB371FC_HB ... commit=402 fdone=344 fdt=0 gmu=14` -> `197.848s–197.876s` `servicemanager` 依次找到 `ISystemSuspend/default`、`IPower/default`、`ILights/default` -> `198.741080s` 末行输出后彻底停摆。
2. **`test-126-live E2` 的对照现象（13 个 vendor HAL 已停止，依然锁死！）**：
   - 包括 `vendor.power`、`vendor.light-qti`、`vendor.thermal-engine`、`perf-hal-2-2`、`poweropt-service`、`vendor.sensors*` 在内的 **13 个 vendor HAL 已提前 `ctl.stop` 停止**。
   - 1 号 `system_server (26846)` 阻塞在 `PowerManagerService.nativeInit()` 等 `IPower/default` 长达 **67 秒+**，**全程无冻机**；在 `735.915s` 被 Android Watchdog 查杀并打印了工作正常的 **`NMI backtrace for cpu 7/3`**。
   - `init` 的 `onrestart` 重启了 `audioserver`/`cameraserver`/`media`/`netd`/`wificond`/`zygote`（上述 13 个 vendor HAL 仍保持 `stopped`），拉出 2 号 `system_server (29772)`；`29772` 在 `738.690–738.694s` 刚向 `servicemanager` 查询 `IPowerStats` / `IStats` / `IMemtrack` 后仅 **0.20 秒**（`738.892s`）即触发 `enc33` + `TB371FC_SNAP step=kms` 锁死。
3. **`test-127-clean-zygote` 时间线（`vendor.power` 等全在，无 `onrestart`）**：
   - `kernel-kmsg.txt` 记录 `8827` 在 `219.10–219.11s` 成功拿到 `ISystemSuspend`/`IPower`/`ILights`，`219.616s` `TB371FC_HB commit=3282 fdone=1791 fdt=0 gmu=7`，`OnBootPhase_100` 完成，直到 `221.235s`（已进入 `StartPackageManagerService`）才停摆。

### 4.3 值得 GPT 重点复核的并发环境线索
- **遗留高侵入诊断 cmdline（自早期 RCU/CSD 调试一路带到 `128`）**：
  `cpuidle.off=1 cpufreq.off=1 nohz=off csdlock_debug=1 trace_event=ipi:ipi_raise,ipi:ipi_entry,csd:csd_queue_cpu,csd:csd_function_entry,csd:csd_function_exit trace_buf_size=32K`
- **高频 SELinux permissive 审计风暴**：每次锁死前 `kernel-kmsg.txt` 都伴随数十条/秒 `type=1400 audit(... permissive=1)` 及 `audit: backlog limit exceeded`（因为 `dev="loop2"` `/data/vendor/...` 以及 `SystemServer`/HAL `permissive` 审计）。
- **为何伪 NMI + PMU + RCU + wdt_bark 全部无输出**：`test-126 E2` 证明 `trigger_all_cpu_backtrace()` 的 NMI IPI 机制在 CPU 活着时能正常触发并打印；而真正冻机时连每 2 秒一次、跑在 `cpu0` 之外的 `TB371FC_HB`、以及 `GICv3 32` `wdt_bark` 中断都没有一丝输出，高度说明问题发生点导致 **全部在线 CPU 同时卡死在总线访问/关中断/时钟门控/全局互连或 PMIC/RPMh 级故障中**，只能等硬件 APSS WDT 倒计时咬死 `PS_HOLD`。

---

## 5. 供 GPT 复核的关键问题与下一步控制变量建议

请 GPT 结合本仓库完整源码补丁（`patches/ack-61865/`）、`.config` 与上述对照结果，重点复核：
1. **Control H1（`maxcpus=1`）**：在 `128` 验证 4 核仍锁死后，单核 `maxcpus=1` 启动可一刀劈开 **“多核 SMP/IPI/CSD/自旋锁死锁”** vs **“单核即可触发的硬件总线/时钟/外设寄存器 hang”**。
2. **Control H2（剥离遗留诊断 cmdline 与 `audit` 风暴）**：去掉 `cpuidle.off=1 cpufreq.off=1 nohz=off csdlock_debug=1 trace_event=...` 并测试 `audit=0`，排除 `nohz=off` + `csdlock_debug=1` + 32K IPI/CSD ringbuffer + 审计队列在 `SystemServer` 高并发 IPI/syscall 下的潜在死锁或中断风暴。
3. **为何 `126 E2` 在停掉 `vendor.power`/`vendor.light-qti` 后 2 号 `system_server` 仍能在 0.2s 锁死，而 1 号 `system_server` 卡等 `IPower/default` 73s+ 不死？**
   - 是 `126 E2` 里被 `onrestart` 拉起的服务（如 `audioserver`、`cameraserver`、`netd`、`wificond`）或其触发的某个内核路径？
   - 还是 `SystemServer` 内部跨过某个初始化点（如 `ISystemSuspend` / `binder` / `ashmem` shim / 调度组 `libprocessgroup` / 属性设置 / GPU-Vulkan-HWUI-Skia 上下文初始化）才触发的全局锁死？
4. **若仍需抓最后瞬间调用栈**：当前 `tb371fc` 的 `pstore`/`ramoops` 在 `PS_HOLD` 硬复位后是否仍会被原厂 4.19 `recovery_a` 擦除或覆盖，是否有更可靠的物理取证手段？
