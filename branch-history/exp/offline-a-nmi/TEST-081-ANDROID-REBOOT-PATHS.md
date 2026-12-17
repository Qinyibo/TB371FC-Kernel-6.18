# TEST-081 · Android 主动复位路径穷举与三路判据（追加）

在 `73304ba` 基础上的补充。**本文修正该文 §0-2 的措辞**：`PS_HOLD` 只能证明"SoC 侧硬复位"，**不能**据此排除 Android 主动复位。
所有 Android 侧结论都以**实际镜像**为准（不是凭记忆）：system 分区 `graphics-v2r2-transport/system.raw`（sha256 前缀 `8c94f45d…`，GSI），vendor 分区 `vendor-graphics-v2r2.raw`（`486fa26a…`，erofs）。
未接触设备，未改任何超时。

---

## 0. 结论先行

1. **`PS_HOLD` 不能区分三类复位。** Android 的 `reboot`/`poweroff` 最终都走 `init` 的 `RebootSystem()` → `reboot(2)` → 内核 `machine_restart()` → PSCI `SYSTEM_RESET`，SoC 拉低 PS_HOLD → PMIC 记 `PS_HOLD`。所以"Android 主动复位"和"硬件看门狗 bite"在 PMIC 侧是**同一个签名**。
2. 实际镜像里确实有可执行的 Android 侧复位路径：**5 条 `reboot_on_failure`**（boringssl ×4、apexd ×2 含 bootstrap、vold、netbpfload）与 **5 个 `critical` 服务**（ueventd、servicemanager、keystore2、lmkd、zygote），以及 `services.jar` 里的 framework `Watchdog`。
3. 但按触发时机筛：**早期 oneshot 的 `reboot_on_failure` 都在 0106（≈92 s）之前就执行完了**，落不进 63–73 s 的窗口；真正能落在窗口内的是 **critical 服务崩溃**、**system_server 关机序列**、以及 **vendor 侧关机脚本**。
4. 能定性的最小判据是 **bootreason / BCB / `watchdog0/bootstatus` / 喂狗时间序列 / watchdog 实例清单**，全部可在 Stage-1 或 Stage-2 CDC 执行，见 §3。

---

## 1. `PS_HOLD` 这条记录到底能证明什么、不能证明什么（可直接引用）

> **能证明**：上一次关机是 SoC 侧把 PS_HOLD 拉低造成的——即发生了 SoC 级硬复位（或 PSCI `SYSTEM_RESET`），PMIC 因此断电并在下一次上电时记为 `Power-on reason: Hard Reset and 'cold' boot`、`Power-off reason: PS_HOLD`。
>
> **不能证明**：谁发起的复位。硬件看门狗 bite、内核 `machine_restart()`（panic 重启、`sysrq` 重启）、Android 用户态 `reboot`/`poweroff`（`init` 的 `RebootSystem`）、以及 bootloader 侧复位，**全部**以拉低 PS_HOLD 收场，在 PMIC 寄存器里留下同一条记录。
>
> **因此**：`PS_HOLD` 只能用来**排除"纯 PMIC 掉电/欠压类关机"**（那会记 `SOFT` 或 PMIC fault），**不能**用来排除 Android 主动复位，也不能用来指认看门狗。

对照证据（同一次启动里 SID2/SID4 记 `SOFT`，说明 `SOFT` 与 `PS_HOLD` 是两种不同签名）：
- run1：`console-cdc.txt:63191-63192`（SID0 `PS_HOLD`）与 `:63194-63197`（SID2/SID4 `SOFT`）
- run5：`run5-console.txt:31358-31359`（SID0 `PS_HOLD`）与 `:31361-31364`（SID2/SID4 `SOFT`）

---

## 2. Android 侧可在 60–75 s 量级触发整机复位的路径（穷举，按实际镜像）

### 2.1 `reboot_on_failure`（init 内建；服务失败即整机重启，并写入 reason）

| 服务 | 位置 | 触发条件 | 执行时机 | 能否落在 0106 后 63–73 s |
| --- | --- | --- | --- | --- |
| `boringssl_self_test32/64` | `/system/etc/init/hw/init.rc:512,519` | 自检非 0 退出 → `reboot,boringssl-self-check-failed` | 启动早期（zygote 前） | **不能**（远早于 0106） |
| `boringssl_self_test_apex32/64` | `init.rc:526,533` | 同上 | 早期 | 不能 |
| `apexd` | `/system/etc/init/apexd.rc:8` | `reboot,apexd-failed` | 早期（oneshot，core 前） | 不能 |
| `apexd-bootstrap` | `apexd.rc:18` | `reboot,bootloader,bootstrap-apexd-failed` | 最早期 | 不能 |
| `vold` | `/system/etc/init/vold.rc:10` | `reboot,vold-failed` | 早期 | 不能 |
| `netbpfload` | `/system/etc/init/netbpfload.rc:70` | `reboot,netbpfload-missing` | 早期 | 不能 |

**结论**：这一族都会在 0106 之前结束。它们仍然重要，因为**它们会写 bootreason**，是判据的一部分（§3）。

### 2.2 `critical` 服务崩溃 → init 直接重启（无 window 时即首次崩溃就重启）

| 服务 | 位置 | 说明 | 能否落在窗口内 |
| --- | --- | --- | --- |
| `servicemanager` | `/system/etc/init/servicemanager.rc:5`（`critical`）；`:11-13` 有 `class_restart --only-enabled main/hal/early_hal` | 无 `window=` → 首次致命失败即重启 | **能**（它是长期运行的服务） |
| `ueventd` | `init.rc:1345`（`class core` + `critical` + `shutdown critical`） | 同上 | 能 |
| `keystore2` | `/system/etc/init/keystore2.rc:17`（`critical window=0`） | `window=0` 语义最严格 | 能 |
| `lmkd` | `/system/etc/init/lmkd.rc:6`（`critical`） | 同上 | 能 |
| `zygote` | `init.zygote64.rc:20`（`critical window=${zygote.critical_window.minute:-off} target=zygote-fatal`） | **默认 `off`**，即 zygote 反复崩溃**不会**触发整机重启（test-080 里 384 s 那次 mass-kill 就是这个机制在工作但没重启） | 默认不能；除非有人把 `zygote.critical_window.minute` 设成非 off |

### 2.3 `sys.powerctl` / `RebootSystem`（用户态主动重启）

- init 侧：`sys.powerctl` 属性由 `init` 的 property handler 处理（**在这批 rc 文件里 `sys.powerctl` 命中 0**；说明它来自代码：`PowerManagerService`/`ShutdownThread`/`init` 内建 `reboot` 命令）。
- framework 侧：`services.jar` 里确认存在 `WATCHDOG KILLING SYSTEM PROCESS`、`Watchdog`（65 处）、`DEFAULT_TIMEOUT`、`watchdog_timeout` 字符串——即 AOSP 的 `Watchdog` 与 `ShutdownThread` 都在镜像里。
- **关键**：framework `Watchdog` 的默认动作是**杀掉 system_server**（日志 `*** WATCHDOG KILLING SYSTEM PROCESS`），**不是重启整机**。杀 system_server → init 重启 zygote → 框架软重启，USB 不会因此消失。要变成整机复位，必须再经过 `ShutdownThread`/`RebootSystem` 或 critical 服务链。
- `ShutdownThread` 本身要跑一段关机序列（关闭各服务、卸载、`vold` 收尾），**这段耗时会把"发起时刻"和"实际复位时刻"拉开数秒到十几秒**——这是窗口宽度漂移的一个合理来源。

### 2.4 vendor 侧关机脚本

- vendor 分区是 **erofs**（`vendor.raw contains a erofs file system labelled 'TB371FC_GFX_V2'`），debugfs 不适用。
- 本轮**未完成**该扫描（见 §5 的命令）。因此"vendor 里有没有 `reboot`/`poweroff` 脚本"目前是**未知**，不能写"没有"。

---

## 3. 三路最小判据（PMIC watchdog / APCS watchdog / Android 主动复位）

全部可在 **Stage-1（复位后第一次启动）** 或 **Stage-2 CDC** 执行，不依赖 ADB。

| # | 判据 | 时间点 | 读什么 | 看到什么就定性 |
| --- | --- | --- | --- | --- |
| J1 | **bootreason** | 复位后第一次启动，最早 | 内核 cmdline 的 `androidboot.bootreason=`；Android 起来后 `/data/misc/bootstat/boot_reason`（`bootstat.rc:16` 已声明该文件） | 以 `reboot,` 开头（如 `reboot,boringssl-self-check-failed`、`reboot,vold-failed`）→ **Android 主动复位**，并直接给出是哪个服务。**实测：run1 的五次启动 cmdline 都没有 `androidboot.bootreason=`**（`console-cdc.txt:449,3533,6620,9736,12867`）——要么 ABL 没转发，要么复位不是 Android 发起；必须用 J2 交叉确认 |
| J2 | **BCB（misc 分区）** | 复位后第一次启动，Stage-1 | `dd if=/dev/block/by-name/misc bs=1 count=2048`（只读） | 含 `reboot,<reason>` / `bootonce-*` → Android 主动复位；为空或非该格式 → 不是 |
| J3 | **`watchdog0/bootstatus`** | 复位后第一次启动 | `/sys/class/watchdog/watchdog*/bootstatus` | 含"was reset by watchdog"位 → **APCS/PMIC 看门狗 bite**；不含 → 指向 Android 主动复位或其它 |
| J4 | **喂狗时间序列** | 窗口内（Stage-2 CDC） | 私有 ftrace 实例里的 `watchdog_ping` 事件 | 最后一帧喂狗 + 30 s（APCS timeout）= 消失时刻（±1 s）→ **APCS bite**；若喂狗持续到消失前 < 30 s → 排除 APCS |
| J5 | **watchdog 实例清单** | 0106 前 2 s（CDC 还活着） | `lsmod | grep -i wdt`、`/sys/class/watchdog/watchdog*/{identity,timeout,state,bootstatus}` | 出现第二个实例（PMIC WDT）且 timeout 在 60–75 s 量级 → **PMIC watchdog** 候选成立；只有 `qcom_wdt` → PMIC 候选降级 |
| J6 | **PMIC WDT 中断** | 复位后第一次启动 | `/proc/interrupts` 的 `wdog-bark`/`wdog-snarl` 两行 | **只能作辅证**：计数属于新启动，且 bark ≠ bite。只有与 J3 同时为正才可用 |

**组合判读**：
- J1 或 J2 命中 `reboot,` → Android 主动复位（**不需要**再看 J3/J4）。
- J1/J2 均为空 **且** J3 命中"was reset by watchdog" → 硬件看门狗（再用 J4/J5 区分 APCS vs PMIC）。
- J1/J2 为空、J3 也为空 → 只剩"内核 `machine_restart`（panic/`sysrq`）"或"bootloader 侧复位"，需要 panic 文本或 bootloader 日志。

---

## 4. 为什么三类复位都会留下 PS_HOLD（机制链）

```
Android 主动复位：  system_server/PowerManagerService → ShutdownThread → sys.powerctl
                     → init RebootSystem() → reboot(2) → kernel machine_restart()
                     → PSCI SYSTEM_RESET → SoC 拉低 PS_HOLD → PMIC: Hard Reset + PS_HOLD
APCS 看门狗 bite：   WDT 计数到 bite → SoC 硬复位 → 拉低 PS_HOLD → 同上
PMIC 看门狗 bite：   PMIC 自己拉复位 → SoC 复位 → PS_HOLD 低 → 同上
内核 panic 重启：    panic=10 → emergency_restart() → machine_restart() → 同上
```

四条的 PMIC 记录完全一致，**唯一能分开的是复位原因（bootreason/BCB）、看门狗 bootstatus、喂狗时间序列**。

---

## 5. 本轮未完成 / 下一步

1. **vendor（erofs）关机脚本扫描未做**。命令（离线，只读）：
   ```sh
   # 需要 erofs 工具；WSL 里若内核支持：
   sudo mount -t erofs -o ro,loop /path/vendor-graphics-v2r2.raw /mnt/vendor
   grep -rn 'reboot\|poweroff\|sys.powerctl' /mnt/vendor/etc/init 2>/dev/null | head -40
   # 或：fsck.erofs --extract=/tmp/vendor-out /path/vendor-graphics-v2r2.raw
   ```
   在拿到结果前，**不能**写"vendor 没有关机路径"。
2. **`services.jar` 里 `Watchdog` 的具体超时值**本轮只确认了字符串存在（`DEFAULT_TIMEOUT` 命中 2 次），**没有**解出数值（dex 常量不在字符串表里）。设备侧获取方式：logcat tag `Watchdog`（需要独立通道），或 `dumpsys` —— 两者都要 ADB/通道，故本轮无法给出数值，**不写成 60 s**。
3. `zygote.critical_window.minute` 的当前取值未读（默认 `off`）。设备侧：`getprop zygote.critical_window.minute`。
4. run2 缺少复位后第一次启动的 PON 记录，待补（run1/run5 已有）。

---

## 6. 对 73304ba 的修正

| 73304ba 的说法 | 修正 |
| --- | --- |
| "H4（Android init 主动复位）在 run1/run5 被排除，因为 PS_HOLD 不是 SOFT" | **撤销该排除**。PS_HOLD 是三类复位的共同签名，不能排除。改为"待 J1/J2 判据"。 |
| "复位 = 硬复位（PS_HOLD）" | 保留：只说明是 SoC 级复位，不说明发起者。 |
