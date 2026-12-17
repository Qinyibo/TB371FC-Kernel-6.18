> **仅供参考：** 这些只是离线资料，由 Grok 整理/执行，仅供参考。不代表真机验收结论，也不是 Codex 的执行结果，不能当作已在平板上核实的结论。

# 启动阻塞审计 · test-072 / test-073

审计范围：TB371FC / SM8250，Linux 6.18.64，Android 16 SDK 36。离线审查指定证据，不接触设备、不改正式工作树。时间一律为 Asia/Shanghai。

## 证据索引

| 用途 | 主机路径 |
| --- | --- |
| 072 图形与 init | `C:\Users\Administrator\Documents\Codex\2026-11-28\new-chat-4\outputs\tb371fc-linux618-android16\local-test-072-open-composer-adb\graphics-targeted.txt` |
| 072 崩溃 | 同目录 `crash.txt` |
| 072 服务与 EGL | 同目录 `framework-and-egl.txt` |
| 072 取证末态 | 同目录 `final-state-before-return.txt`（由上述日志指向的同轮小文件） |
| 072 属性 | 同目录 `getprop.txt`（同轮小文件） |
| 072 预检 | 同目录 `preflight.txt` |
| 073 图形 logcat | `...\local-test-073-system-dma-heap-host\graphics-logcat.txt` |
| 073 末态 | 同目录 `graphics-state-end.txt` |
| 073 节点 | 同目录 `device-nodes.txt` |
| 072 vendor 树（WSL，只读抽查） | `/var/tmp/tb371fc-los23-local-20261128/open-composer-transport/tree` |
| 轮次说明 | `...\TB371FC-continue\docs\PORTING\38-2026-11-29-LOS23-TEST-072-COMPOSER-VENDOR.md`、`39-2026-11-29-LOS23-TEST-073-SYSTEM-DMA-HEAP.md` |

072 vendor 树已通过本机 `wsl.exe` 读到，未复制整份 vendor 镜像。

## 072 / 073 时间线

两轮 Android `logcat` 时间均为 `01-01 00:xx`， RTC 未设置，只能用相对启动时刻对齐；文件 mtime 为 Asia/Shanghai 墙钟。

1. **072（开源 Composer v4 + 正式 vendor 命名空间）**  
   主机文件时间 2026-11-29 21:21–21:25。内核 `6.18.64-tb371fc-android16-firststage`，SDK 36，载荷 `/TB371FC-LOS23/vendor-072.raw`（`preflight.txt` 第 1–5 行）。`vendor.hwcomposer-3` 在 rc 中为 `disabled` / `oneshot`，需按需拉起（`preflight.txt` 第 7–15 行）。  
   `crash.txt` 从约 `00:01:24` 开始反复出现 `/vendor/bin/dspservice` 等 vendor 进程 SIGABRT，以及 SurfaceFlinger `output buffer not gpu writeable`。`graphics-targeted.txt` 窗口约 `00:02:51`–`00:03:16`：`zygote` / `zygote_secondary` / `surfaceflinger` 循环拉起后立刻失败。取证末态 uptime `261.48` 秒（`final-state-before-return.txt` 第 1 行）。SELinux 为 `Permissive`（同文件第 147 行）。

2. **073（同一 vendor-072.raw，内核打开 system DMA-BUF 堆）**  
   主机文件时间 2026-11-29 21:36–21:54。构建差分只有 `DMABUF_HEAPS=y`、`DMABUF_HEAPS_SYSTEM=y`，CMA 堆保持关闭（`local-test-073-system-dma-heap\config.diff`）。`device-nodes.txt` 第 1–6 行：Permissive，`/dev/dma_heap/system` 为 `0444 system:system`，SELinux 标签 `dmabuf_system_heap_device`。文档 39 记录该堆可按 UID 1000 / GID 1003 分配 65536 与 21667840 字节并完成 MSM PRIME 导入。  
   `graphics-logcat.txt` 只覆盖约 `00:02:19`–`00:02:20` 的一次 SurfaceFlinger 连接与退出。末态 uptime `142.93` 秒（`graphics-state-end.txt` 第 1 行）。

3. **对齐结论**  
   073 缩短了内核 DMA-BUF 缺口，但 **Android 分配失败形态与 072 相同**：AIDL `IAllocator/default` 仍未注册，`GraphicBufferAllocator` 对 2944×1840 / usage `1b00` 与 128×128 / usage `300` 仍返回 5，RenderEngine 随后 fatal。073 没有 `getprop.txt`，但末态同样看不到稳定的 SurfaceFlinger，`sys.boot_completed` 在 072 属性表中甚至没有键。

## 基线：图形因果链（已核实，不是新阻塞）

下列事实与任务给定基线一致，有日志支持。

- Composer v4 已注册：`framework-and-egl.txt` 第 5 行 `android.hardware.graphics.composer3.IComposer/default`；072 末态第 156 行 `found`；073 末态第 9 行 `found`。进程为 `android.hardware.composer.hwc3-service.drm`，域 `hal_graphics_composer_default`（072 末态第 155 行，073 末态第 12 行）。VINTF 为 AIDL composer3 版本 4（vendor 树 `etc/vintf/manifest/hwc3-drm.xml`）。
- 073 内核 system heap 可分配并导入所需尺寸：见上节与文档 39。`device-nodes.txt` 第 8–13 行同时存在 `/dev/dri/card0` 与 `renderD128`。
- AIDL `IAllocator/default` 未注册：072 末态第 157 行、073 末态第 10 行均为 `not found`。`framework-and-egl.txt` 的 41 个 AIDL 服务列表中也没有该项。
- 但 **HIDL 旧分配器进程仍在跑**：`getprop.txt` 第 229 行 `[init.svc.vendor.qti.hardware.display.allocator]: [running]`。vendor 树 `etc/init/vendor.qti.hardware.display.allocator-service.rc` 声明该服务，并带 `onrestart restart surfaceflinger`。对应 VINTF（`etc/vintf/manifest/vendor.qti.hardware.display.allocator-service.xml`）只提供 HIDL `android.hardware.graphics.allocator` 3.0/4.0 与 `vendor.qti.hardware.display.allocator`，**不是** AIDL `android.hardware.graphics.allocator.IAllocator/default`。Mapper 仍是 QTI HIDL passthrough 3.0/4.0（`framework-and-egl.txt` 第 56–59 行；`android.hardware.graphics.mapper-impl-qti-display.xml`）。
- Android 分配返回 5：072 `graphics-targeted.txt` 第 1261–1266 行；073 `graphics-logcat.txt` 第 4–9 行。紧接着 `RenderEngine: output buffer not gpu writeable`，SurfaceFlinger 的 RenderEngine 线程 SIGABRT。`crash.txt` 中 **全部 22 条** `Abort message` 都是这句话，对应 22 次 `/system/bin/surfaceflinger`。
- 后果：`getprop.txt` 第 169 行 `init.svc.surfaceflinger=restarting`，第 250–251 行 `zygote` / `zygote_secondary` 均为 `restarting`。`graphics-targeted.txt` 第 181 行起，`servicemanager` 反复找不到 `aidl/SurfaceFlingerAIDL`。072 的 `graphics-targeted.txt`、`crash.txt`、`final-state-before-return.txt` 中 **没有** `system_server` 字样，也 **没有** `[sys.boot_completed]` 键；仅有 `getprop.txt` 第 945 行 `[sys.bootstat.first_boot_completed]: [0]`。这与文档 38/39「`sys.boot_completed` 仍为空」一致。

最小且已有证据支持的图形侧改动（仍属本条因果链，供 Codex 接入 Allocator 时一并处理，不是新的独立阻塞）：在放入匹配的 AIDL Allocator／Mapper 时，停用或移除 `vendor.qti.hardware.display.allocator`，避免 HIDL 旧服务继续占着 `class hal animation`，并避免其 `onrestart restart surfaceflinger` 与新栈互相拉起。073 已证明内核 `system` 堆可用，下一步应让 Android 分配器走这条堆，而不是再扩内核堆。

**本节结论：在 Allocator 接通之前，zygote / SurfaceFlinger 无法稳住，现有日志观察不到独立的 `system_server` 启动失败。**

## Power / Health / Thermal / Lights / Sensors 核对

这五项都有「旧服务声明 + 进程在跑」的证据，但 **没有一条达到「已独立阻塞 `system_server` 或 `sys.boot_completed`」的证明标准**。原因是图形链已经让 zygote 循环重启，framework 侧还没有稳定窗口。下列清点只说明接口是否存在、启动条件、以及它们声称要碰的内核节点。不预写占位 HAL，也不建议放宽温控。

### 1. Power —— 接口已存在，未见独立阻塞

- **证据**：AIDL `android.hardware.power.IPower/default` 已在 072 服务列表中（`framework-and-egl.txt` 第 8 行）。`getprop.txt` 第 226 行 `init.svc.vendor.power=running`。vendor 树 `etc/init/android.hardware.power-service.rc`：`service vendor.power /vendor/bin/hw/android.hardware.power-service`，`class hal`。VINTF `etc/vintf/manifest/power.xml` 声明 AIDL `android.hardware.power` / `IPower/default`。rc 中没有列出内核节点。
- **触发阶段**：`class hal`，与常规 HAL 一起启动，早于 zygote 稳定。
- **真机区分观察**（留给 Codex，本轮不跑）：`dumpsys android.hardware.power.IPower/default` 或对 hint 做一次 `adb shell` 调用，同时看 `logcat -s android.hardware.power` 是否返回 OK，而不是只看进程 `running`。
- **最小备选改动**：当前证据不支持改 Power HAL。若接通图形后 `system_server` 在 PowerManagerService 超时，再对日志做定点分析。

### 2. Health —— HIDL 2.1 进程在跑，AIDL IHealth 未出现

- **证据**：`getprop.txt` 第 123 行 `init.svc.health-hal-2-1=running`。另有 `init.svc.vendor.lenovo.battery-hal-2-0=running`（第 215 行）。vendor 树 `etc/init/android.hardware.health@2.1-service.rc`：`service health-hal-2-1`，`class hal charger`，能力 `WAKE_ALARM BLOCK_SUSPEND`，`file /dev/kmsg w`。VINTF `etc/vintf/manifest/android.hardware.health@2.1.xml` 为 HIDL `@2.1::IHealth/default`，transport `hwbinder`。`framework-and-egl.txt` 的 AIDL 列表中 **没有** `android.hardware.health.IHealth`。
- **触发阶段**：`class hal charger`（早启动 / charger 模式）。
- **真机区分观察**：`lshal --neat | grep -i health` 确认 HIDL `@2.1::IHealth/default` 是否真正注册；再在 Allocator 接通、zygote 稳住后抓 `logcat -s HealthServiceWrapper,BatteryService,SystemServerTiming`。若 framework 只找 AIDL `IHealth/default` 并超时，才构成独立阻塞；若 HIDL 兼容层已接上，则不是。
- **最小备选改动**：现在不要替换或新写 Health HAL。等上述观察出来再决定是保留 HIDL 2.1 兼容，还是补 AIDL 封装。`/dev/kmsg` 可写是 rc 里唯一点名的节点，不是障碍本身。

### 3. Thermal —— HIDL 2.0 与 thermal-engine 都在跑，禁止放松限值

- **证据**：`getprop.txt` 第 93 行 `init.svc.android.thermal-hal=running`，第 176 行 `init.svc.thermal-engine=running`，第 219 行 `init.svc.vendor.limits-hal=running`。vendor 树 `etc/init/android.hardware.thermal@2.0-service.qti.rc` 声明 HIDL `android.hardware.thermal@1.0::IThermal/default` 与 `@2.0::IThermal/default`，进程 `/vendor/bin/hw/android.hardware.thermal@2.0-service.qti`，`user root`。`init_thermal-engine.rc` 中 `thermal-engine` 属 `class main`，并在 `on property:sys.boot_completed=1` 时 `restart thermal-engine`（因此它依赖 boot_completed，而不是挡住它）。`vendor.qti.hardware.limits@1.0-service.rc` 提供 `vendor.qti.hardware.limits@1.0::ILimits`。AIDL 服务列表中没有 `IThermal`。
- **触发阶段**：thermal HAL 为 `class hal`；`thermal-engine` 为 `class main`。
- **真机区分观察**：`lshal --neat | grep -i thermal`，并读 `/sys/class/thermal` 是否有可用 zone。不要改 trip / 限值。若 `system_server` 在 ThermalService 等待 AIDL 而 HIDL 未做兼容，日志会在图形链修复后出现。
- **最小备选改动**：不建议、也不支持放松温控或关掉 `vendor.limits-hal`。当前证据只支持「进程已起来，尚无 framework 侧失败记录」。

### 4. Lights —— AIDL 已注册，但不能证明它真正控制背光

- **证据**：`framework-and-egl.txt` 第 6 行 `android.hardware.light.ILights/default`。`getprop.txt` 第 218 行 `init.svc.vendor.light-qti=running`。vendor 树 `etc/init/android.hardware.lights-qti.rc`：`service vendor.light-qti /vendor/bin/hw/android.hardware.lights-service.qti`，`class hal`，且 **`shutdown critical`**。VINTF `etc/vintf/manifest/android.hardware.lights-qti.xml` 声明 AIDL `android.hardware.light` / `ILights/default`。rc 未列出背光 sysfs 节点。  
  072 末态第 151–154 行：DSI `connected` / `2944x1840` / `enabled`，背光读数 `128`。文档 38、39 同样记录背光 128。同机 Linux 诊断（`evidence/tianma/2026-11-28-visual-touch.txt` 第 35–41 行）曾通过 KTZ8866 sysfs 把亮度改到 511 / 1535 再 **恢复为 128**。因此 072/073 读到的 128 与「恢复后的默认值」无法区分，**不能**据此认为 Android `ILights` 实际改过背光。
- **触发阶段**：`class hal`；`shutdown critical` 表示该服务若在运行中退出，init 可能走 shutdown 路径。本轮该服务保持 `running`，未见因此关机。
- **真机区分观察**：经 AIDL `ILights` 设置屏幕亮度，同时读 KTZ8866（或 DRM 背光）`actual_brightness` / `bl_power`。若 sysfs 不变，则注册不等于控灯，需要把 HAL 指到已验证的 KTZ8866 节点。不要在未做该观察前改 HAL。
- **最小备选改动**：当前证据只支持「先做一次 HAL 与 sysfs 对照」，不支持新写占位 Lights HAL。

### 5. Sensors —— HIDL 2.0 multihal 在跑，SLPI 启动节点未经 073 节点清单证实

- **证据**：`getprop.txt` 第 232–234 行 `vendor.sensors`、`vendor.sensors-hal-2-0-multihal`、`vendor.sensors.qti` 均为 `running`；第 164 行 `sensorscal-hal-1-0=running`；第 191 行 `vendor-sensor-sh=stopped`（oneshot，符合预期）。vendor 树 `etc/init/android.hardware.sensors@2.0-service-multihal.rc` 启动 `/vendor/bin/hw/android.hardware.sensors@2.0-service.multihal`，`class hal`。VINTF 为 HIDL `android.hardware.sensors@2.0::ISensors/default`。`init.vendor.sensors.rc` 在 `on early-boot` 执行 `write /sys/kernel/boot_slpi/boot 1`，并 chown 若干 `/mnt/vendor/persist/sensors/*`。AIDL 列表中没有 `ISensors`。  
  另：`vendor.lenovo.hardware.touchscreen@1.0-service.rc` 把 `touchscreen_hal_service` 放到 `on property:sys.boot_completed=1` 才 `start`，并 chown `/proc/gesture_control` 等 OEM 节点。`getprop.txt` 第 180 行该服务为 `stopped`，与 boot 未完成一致，**不是**启动阻塞。
- **触发阶段**：sensors 为 `early-boot` 写 SLPI 节点 + `class hal` / `class core`。
- **真机区分观察**：确认 `/sys/kernel/boot_slpi/boot` 在 6.18.64 上是否存在且写入成功（073 `device-nodes.txt` 未采集该路径）。再 `lshal --neat | grep -i sensors`。`dspservice` 每约 5 秒 SIGABRT（见下）与 SLPI/ADSP 是否有关，要靠这次节点检查才能分开。
- **最小备选改动**：不要预写 Sensors HAL。先确认 SLPI 节点与 persist 注册表；若只是 DSP 固件/节点缺失，应关掉或延后会空转崩溃的 DSP 服务，而不是放宽策略。

## 看到、但还不能写成独立阻塞的现象

- **vendor 残留进程循环崩溃**：`crash.txt` 中除 22 次 SurfaceFlinger 外，`/vendor/bin/dspservice`、`vendor.qti.qspmhal@1.0-service`、`ims_rtp_daemon`、`wfdhdcphalservice`、`qvrservice`、`sxrservice` 各出现 23 次 Cmdline（`wifidisplayhalservice` 1 次）。这些条目 **没有** `Abort message`，只有 `dspservice` 栈在 `main.cfi+108`。`getprop.txt` 中对应服务多为 `restarting`。它们制造噪音，也随 zygote/class 周期一起翻，**没有证据表明其中任何一个单独阻止了 `system_server` 或 `sys.boot_completed`**。
- **audio HAL 缺失**：`graphics-targeted.txt` 第 59–62 行，`audioserver` 启动时 `vendor.audio-hal-aidl` 等服务 not found。这影响音频，不是已证实的启动完成阻塞。
- **zygote 重启时写 `/sys/power/wake_lock` 失败**：`graphics-targeted.txt` 第 152 行（其后每隔约 5 秒重复）`Unable to write to file '/sys/power/wake_lock': open() failed: Permission denied`。这是 zygote `onrestart` 的附带失败，不是 avc 拒绝；指定日志里没有 `avc:`。它不能解释首次 `boot_completed` 缺失，但在图形链修好后应确认 6.18 是否提供该 wakelock 节点。
- 指定的 072/073 日志中 **没有 SELinux `avc:` 拒绝**。两轮都是 Permissive（`device-nodes.txt` 第 1 行；072 末态第 147 行）。enforcing 验收不在本轮。

## 独立阻塞结论

**当前证据不足**——在已核实的图形因果链之外，提不出最多三个、能独立影响 `system_server` 或 `sys.boot_completed` 的问题。Power / Lights 的 AIDL 接口已经在；Health / Thermal / Sensors 是仍在运行的 HIDL 旧声明。它们都还没有 framework 侧的失败记录可引用。

图形修复之后，Codex 最多补抓下面三项（不要一次铺开占位 HAL）：

1. **Allocator 接通、zygote 稳住之后的 `logcat -b all`**，至少覆盖 `system_server`、`SystemServerTiming`、`ActivityManager`、`BatteryService`、`HealthServiceWrapper`、`ThermalService`、`SensorService`、`Watchdog`，以及 `sys.boot_completed` 的赋值。当前 072 图形/崩溃日志里完全没有 `system_server`，无法判断下一处卡点。
2. **`lshal --neat` 与 `service list` 对照快照**（可附带当时的 `getprop`），用来区分：HIDL Health 2.1 / Thermal 2.0 / Sensors 2.0 是否已被 framework 实际取得，还是 Android 16 只在等 AIDL 实例。这一项能决定要不要动这些 HAL。
3. **Lights 与背光对照**：通过 `ILights` 设置亮度，同时读 KTZ8866 或 DRM 背光 sysfs（`actual_brightness` / `bl_power`），并确认 `/sys/kernel/boot_slpi/boot` 是否存在。前者决定 Lights 要不要改接线；后者把 Sensors/DSP 崩溃从「可能的后续问题」里分开。不要在这次观察前放松 `limits-hal` 或温控。

**本报告结论：Codex 下一步仍应先接匹配的 AIDL Allocator／Mapper（并停用仍在运行的 QTI HIDL allocator），不要并行铺 Power/Health/Thermal/Lights/Sensors 占位服务。**
