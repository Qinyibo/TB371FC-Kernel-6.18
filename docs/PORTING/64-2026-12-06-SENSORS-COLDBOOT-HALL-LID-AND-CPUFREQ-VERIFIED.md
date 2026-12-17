# 64 · 41 项传感器冷启动自愈、磁吸键盘霍尔合盖息屏、`cpufreq`/`cpuidle` 解锁与后台崩溃清理实机验收

- **日期**：2026-12-06 16:15–17:05 CST（UTC+8）
- **设备**：`device-01`（Lenovo TB371FC / SM8250，A 槽，`product: spinel`，`unlocked: yes`）
- **内核**：`6.18.65-tb371fc-android16-firststage+`（启用 `CONFIG_INPUT_UINPUT=y`，移除 `cpufreq.off=1 cpuidle.off=1`，新增 `firmware_class.path=/vendor/firmware`）
- **协作分支**：`collab/ack618-usb-bugfix`
- **新增源码**：[tb371fc_hall_lid.c](../../tools/sensors/tb371fc_hall_lid.c)
- **更新脚本**：[pack-ack618-ufs-cloud.sh](../../scripts/los23/native/pack-ack618-ufs-cloud.sh)
- **脱敏原始证据**：[2026-12-06-sensors-coldboot-hall-lid-cpufreq-verified.txt](../../evidence/android/2026-12-06-sensors-coldboot-hall-lid-cpufreq-verified.txt)

---

## 一、实机验收汇总

| 验证项目 | 验证等级 | 关键实机证据 |
| --- | --- | --- |
| 磁吸键盘霍尔合盖息屏 / 开盖亮屏 | `DEVICE_VERIFIED` | 内核启用 `CONFIG_INPUT_UINPUT=y`，`tb371fc-hall-lid` 订阅 SLPI `bu52053nvx Hall Effect Sensor Wakeup`（`type=33171002`，低电平有效，`TB371FC_HALL_INVERT=1`）并向 `/dev/uinput` 注入标准 `EV_SW / SW_LID`（`TB371FC Hall Lid Switch`）；Android 原生 `LID_BEHAVIOR_SLEEP` 生效，用户实机合盖即息屏、开盖即亮屏 |
| 冷启动零干预 41 项传感器自动上线 | `DEVICE_VERIFIED` | 定位 SLPI SEE 冷启动初始化 `registry_sensor` 固定需 ~63s（超过 `sensors-hal` 内置 20s 超时）；通过 `tb371fc-sensors-coldboot.sh` 在冷启首次 `boot_completed` 后自动等待 SLPI 就绪、拉起 `sensors-hal` 并软重启一次框架后重绑 `tb371fc-hall-lid`，冷重启零人工干预验收 `Total 41 h/w sensors, 41 running 0 disabled` |
| `cpufreq` 动态调频 + `cpuidle` 深度空闲解锁 | `DEVICE_VERIFIED` | 移除 `cpufreq.off=1 cpuidle.off=1`：`qcom-cpufreq-hw` + `schedutil` 3 集群完整上线（小核 `300MHz~1.80GHz`、大核 `710MHz~2.42GHz`、超大核 `844MHz~2.84GHz`），`psci_idle`（`WFI` + `cpu-sleep-0-0`）息屏 10s 正常进入深度睡眠且 USB 保持 `configured` 无断连 |
| 运行态固件热恢复路径修复 | `DEVICE_VERIFIED` | 内核命令行新增 `firmware_class.path=/vendor/firmware`，消除 `remoteproc0` 运行态 `start` 报 `Direct firmware load for qcom/sm8250/slpi.mdt failed with error -2` |
| 后台无效/崩溃刷屏服务清理 | `DEVICE_VERIFIED` | 移除 `qvrd_vndr.rc`、`sxrd.rc`、`ims_rtp_daemon.rc`、`android.hardware.drm@1.1-service.wfdhdcp.rc`、`vendor.qti.qspmhal@1.0-service.rc`、`vendor.qti.hardware.dsp@1.0-service.rc` 及 `android.hardware.biometrics.fingerprint@2.1-service.{rc,xml}`，消除每毫秒级 `BiometricScheduler` 刷屏与每秒级 minijail `SIGABRT` 崩溃 |
| 既有全套硬件基线回归检查 | `DEVICE_VERIFIED` | 四扬声器（`TB371FCFirstTFA` + `all four unmuted`）、Venus AVC/HEVC 硬解（`IComponentStore/v4l2: found`）、蓝牙（`enabled: true, state: ON`）、息屏 USB 防断连、144Hz 显示、POGO 键盘/触控板、AP500U 手写笔、Wi-Fi 全部无回归 |

---

## 二、核心根因与实现细节

### 1. 霍尔开合传感器硬件归属与桥接方案
- 实机挂载 `debugfs` 读取 `/sys/kernel/debug/gpio` 确认：原厂霍尔开关 `bu52053nvx`（`gpio175`）与 `dhall@18`（`gpio158`）均标记为 `egpio`（由 SLPI/SSC 独占管辖，AP 侧 `gpio-keys` 不可直接接管）。
- 编写纯 Bionic ARM64 PIE 守护进程 [tb371fc_hall_lid.c](../../tools/sensors/tb371fc_hall_lid.c)，在 `on post-fs-data` 复制至 `/data/misc/tb371fc-hall-lid`（位于 `unrestricted` linker namespace，可正常 `dlopen("libandroid.so")`），订阅 SLPI `bu52053nvx Hall Effect Sensor Wakeup`（`type=33171002`）并通过内核 `CONFIG_INPUT_UINPUT=y` 创建 `TB371FC Hall Lid Switch` 注入 `EV_SW / SW_LID`。
- 实测 ROHM `bu52053nvx` 为低电平有效（开盖 `raw=1.00`，合盖 `raw=0.00`），在 `init.tb371fc.adsp.rc` 为服务配置 `setenv TB371FC_HALL_INVERT 1` 固化正确极性。

### 2. 冷启动 41 项传感器失效精确根因与零干预闭环
- 通过在 ADB 上线第一时间抓取 `sensors-hal` 与 `SensorService` 原始冷启日志，以及控制变量实测 SLPI 全新重启耗时，证实：
  - 即使 `/mnt/vendor/persist`、`pd-mapper` 与 `hexagonrpcd` 均已提前就绪，SLPI SEE 自举上线 `registry_sensor` 仍固定耗时约 **63 秒**；
  - `sensors-hal` 内置 `is_registry_up()` 超时仅 **20 秒**，在开机第 ~36 秒即放弃并返回 `num_sensors=0`，导致 `SensorService` 永久停留在 `No Sensors on the device`。
- 在 `pack-ack618-ufs-cloud.sh` 中补齐 `mkdir /mnt/vendor 0755 root root` 与 `/vendor/bin/tb371fc-sensors-coldboot.sh`（带 `/dev/.tb371fc_sensors_coldboot_done` 幂等锁，`on property:sys.boot_completed=1` 触发）：冷启动后若检测到 `SensorService` 为空，则等到开机满 72 秒自动重启 `vendor.sensors-hal-2-0-multihal`、确认发现 41 项传感器后执行一次干净的框架软重启并重绑 `vendor.tb371fc_hall_lid`。

### 3. `cpufreq` + `cpuidle` 分步隔离解锁
- 第一阶段先仅移除 `cpufreq.off=1` 验证 `qcom-cpufreq-hw` + `schedutil` 3 集群调频与息屏 USB 稳定性；
- 第二阶段再移除 `cpuidle.off=1` 验证 `psci_idle`（`WFI` + `cpu-sleep-0-0`）息屏 10 秒深度睡眠与唤醒稳定性，全部通过后固化至 `pack-ack618-ufs-cloud.sh`。

---

## 三、构建产物哈希（不入 Git）

- `boot_a.img`：`2755be53e8427a7ea2939f31a420713d3e208af75a65e6439470e92f32cc40bd`
- `dtbo_a.img`：`45fc5e3255adb44d9c3979bb6af9b87508da1508a9230585c38c976be45274c8`
- `vendor-ufs.raw`：`e50890f484dfa751b832cafd6f838f41e35d7b84fc50aa858133b0fbd960eb31`
- `super.img`：`7a5d8252c102e527aed20a4422aa7b9f4d2197811fc86d858a9b39036c5f904d`
- `tb371fc-hall-lid`（云端编译 ARM64 PIE）：`2c050a58977b3c9bd684e42486a2dcfd527b272df7d3eb79cf82798c6a9e6f31`
