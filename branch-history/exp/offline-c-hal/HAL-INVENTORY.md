# 厂商 HAL / init 服务清单 · TB371FC（LineageOS 23 vendor 树）

**状态**：第二版。分类按「启动到桌面」判定，不按「二进制能不能跑」。
**分支**：`exp/offline-c-hal` · **基线**：`965d0c2`
**数据源（只读）**：`\\wsl.localhost\Ubuntu-24.04\var\tmp\tb371fc-los23-local-20261128\minigbm-transport\tree`
**生成物**：`evidence/hal-inventory-2026-11-30/`（脚本可重跑，见 §1）
**约束**：本文件全部来自离线树与既有文档。没有真机操作。凡标 `UNVERIFIED` 的结论都没有本轮实机复现。

---

## 0. 一句话结论

vendor 树里共有 **203 个唯一的 init 服务**（由 **206 条 `service` 声明**产生，3 个名字被声明两次），真正卡在「启动到桌面」这条链上的只有 **13 个**（`T0`）；剩下 190 个里，**128 个是不带 VINTF 声明的外围守护进程**，可以隔离而不触发框架重试，**30 个是带 VINTF 声明的外围 HAL**，隔离时必须同时处理 manifest，否则只是把崩溃换成 `ctl.interface_start` 重试风暴。

同时本轮发现一条强相关证据：`/vendor/etc/seccomp_policy/` 只有 12 个策略文件，而交接里点名的崩溃服务（`qspmhal`、`dspservice`、`wfdhdcphalservice`、`wfdvndservice`、`wifidisplayhalservice`、`sxrservice`、`qvrservice`）恰好全部落在这 12 个策略覆盖范围内，没有策略文件的服务没有一个被报告崩溃。详见 §6。

---

## 1. 方法与可复现

| 步骤 | 命令 | 产物 |
| --- | --- | --- |
| 抽取 rc 服务 + VINTF + `lib*/hw` | `bash scripts/hal-inventory-extract.sh <tree>` | `vendor-extract.tsv` |
| rc 文件面与 `import` 完整性 | `bash scripts/hal-rc-audit.sh <tree>` | `rc-audit.txt` |
| 唯一权威统计 | `bash scripts/hal-stats.sh <tree>` | `stats.tsv`、本文件 §2 的数字块 |
| 去重服务索引 | `bash scripts/hal-service-index.sh vendor-extract.tsv` | `service-index.tsv`（203 行） |
| init 触发器与 `start` 动作 | `bash scripts/hal-init-triggers.sh <tree>` | `init-triggers.txt` |
| seccomp 策略与崩溃服务交叉 | `bash scripts/hal-seccomp-audit.sh <tree>` | `seccomp-audit.txt` |
| 分级 | `python3 scripts/hal-classify.py service-index.tsv` | `service-tiers.tsv`、`service-table.md` |
| 数字一致性校验 | `bash scripts/check-hal-stats.sh` | PASS/FAIL |

产物 SHA-256 见 `evidence/hal-inventory-2026-11-30/SHA256SUMS`。所有脚本对 vendor 树只读，不写回。

**覆盖边界**（必须先说清楚，否则清单会被误用）：

- 本树是 **vendor 侧**。`/system`、`/system_ext`、`/product` 的 init rc、框架侧 `compatibility_matrix.xml`、以及 `init.rc` 本体的 `class_start` 时序都不在树内。所以「某个 class 在哪一阶段被拉起」这一列标的是 AOSP `system/core/rootdir/init.rc` 语义，不是本树实测。
- `lib/hw`、`lib64/hw` 里的 HAL 实现库共 63 + 64 = 127 个，其中 `mapper.minigbm.so`（native HAL `mapper@5.0`）、`vulkan.adreno.so`、Mesa EGL/GLES 不是 init 服务，因此不进服务表，但在 §7 单独列出。
- 树里已含本项目自建件：`lib64/tb371fc-graphics/`、`lib64/tb371fc-soft-security/`、`bin/hw/android.hardware.graphics.allocator-service.minigbm`、`bin/hw/android.hardware.composer.hwc3-service.drm`、`lib64/hw/mapper.minigbm.so`，以及 `etc/vintf/manifest/{hwc3-drm,allocator-minigbm,mapper-minigbm}.xml`。这些是 test-073/074/077 的产物，不是原厂件。

---

## 2. 规模统计

### 2.1 计算口径（第一版 204 / 第二版 203 的差异就出在这里）

「有多少个服务」这句话有三个互不相同的数，第一版把索引文件的行数（含一条空行）当成了服务数，于是对外写了 204。口径定义如下，**权威数字是 `service.unique = 203`**：

| 口径 | 定义 | 值 | 用途 |
| --- | --- | ---: | --- |
| `rc.files.parsed` | `etc/init` 下递归找到的 `.rc` 文件数 | 114 | 文件面 |
| `rc.files.with_service` | 其中至少定义了 1 个 `service` 的文件数 | 106 | 8 个文件只带 `on`/`property` 触发器 |
| `service.declarations` | `^service` 行数，同一名字在多个 rc 里出现就多算 | 206 | 声明面 |
| `service.unique` | 去重后的服务名数量 | **203** | **权威口径** |
| `service.duplicated_names` | 被声明多次的名字 | 3 | `time_daemon`、`vendor.audio-hal`、`wpa_supplicant` |

第一版的 204 来自 `service-index.tsv` 的行数减表头；该文件当时多出一行**空服务名**，因此 204 = 203 + 1 条幽灵行。生成脚本已修：空名行不再进入索引，索引现在正好 203 行，`service-tiers.tsv` 也是 203 行，tier 计数之和 13+19+128+30+13 = 203。

下面这段是机器可校验的权威数字，`scripts/check-hal-stats.sh` 会重算并逐键比对；改数字必须走 `scripts/regen-hal-inventory.sh`，手改这里会直接 FAIL。

```
<!-- stats:begin -->
apex.vendor=1
hw.modules.lib64=64
hw.modules.lib=63
rc.files.parsed=114
rc.files.with_service=106
rc.files.without_service=8
rc.imports.missing=2
rc.imports.total=5
sdk.board_first_api_level=30
seccomp.policies=12
service.declarations=206
service.duplicated_names=3
service.unique=203
tier.T0=13
tier.T1=19
tier.T2=128
tier.T3=30
tier.T4=13
vintf.fragment_files=31
vintf.fragment_hal_entries=35
vintf.main_manifest.packages=53
<!-- stats:end -->
```

### 2.2 其他规模

| 维度 | 数量 | 说明 |
| --- | ---: | --- |
| 主 manifest 声明的 HAL 包 | 53 | `etc/vintf/manifest.xml` 去重后的 `<hal><name>`；第一版写 57 是把 `<interface><name>` 也数进去了 |
| fragment manifest 文件 | 31 | `etc/vintf/manifest/*.xml` |
| fragment 里的 HAL 条目 | 35 | 包名 + 版本去重 |
| `import` 语句 / 目标缺失 | 5 / 2 | 缺失的是 `init.qcom.test.rc` 与 `init.qti.ufs.rc`，见 §8 |
| `lib/hw` + `lib64/hw` 实现库 | 63 + 64 | 含本项目自建件 |
| `/vendor/etc/seccomp_policy/*.policy` | 12 | 与崩溃服务集合重合，见 §6 |
| APEX（vendor 侧） | 1 | `com.android.hardware.gatekeeper.nonsecure.apex` |

### 2.3 分级结果

| tier | 数量 | 含义 |
| --- | ---: | --- |
| T0 | 13 | 桌面必需，不隔离 |
| T1 | 19 | 保留（基础设施 / 缺失代价不明），第一轮不动 |
| T2 | 128 | 可隔离：外围守护进程，无 VINTF 声明 |
| T3 | 30 | 可隔离但需配套 VINTF/feature 处理 |
| T4 | 13 | 待定，需决策或补证据 |
| 合计 | 203 | 等于 `service.unique` |

---

## 3. 启动时序模型（vendor 侧实测的触发点）

下表的「本树动作」列全部来自 `init.qcom.rc` / `init.target.rc` / `init.qcom.usb.rc` 的实际内容（`init-triggers.txt`），不是推测。

| 阶段 | class 语义（AOSP init.rc） | 本树在该阶段做的事 |
| --- | --- | --- |
| `early-init` | — | `modprobe` 音频模块族（`audio_q6`…`audio_tfa98xx`）、`msm_11ad_proxy` |
| `init` | `class_start core` | `start logd`；`setprop ro.boot.wificountrycode CN` |
| `early-fs` | — | `start vold` |
| `fs` | — | `start hwservicemanager` |
| `post-fs` | — | 空 |
| `late-fs` | `class_start early_hal` | `exec_start wait_for_keymaster` |
| `post-fs-data` | — | `setprop vold.post_fs_data_done 1` |
| `zygote-start` | 框架起 Zygote | — |
| `early-boot` | — | `init.qcom.early_boot.sh`、`init.qti.can.sh`、`setprop ro.sf.lcd_density`；**`start vendor.sensors`** |
| `boot` | `class_start hal` + `class_start core` | `init.qcom.usb.sh`、`setprop sys.usb.config`、各种 `ro.*` 属性 |
| `property:vold.decrypt=trigger_restart_framework` | 框架重启 | `start qcom-c_main-sh`、`wcnss-service`、`vendor.cnss_diag` |
| `property:sys.boot_completed=1` | 桌面已起 | `setprop lmkd.reinit 1`、`start qcom-post-boot`、`start camera_lenovo_service` |

三条对最小化最关键的推论：

1. **`early_hal` 比 `hal` 早得多**。`vendor.keymint-default`、`vendor.boot-hal-1-1`、`vendor.atrace-hal-1-0`、`vendor.sensors` 都在 `late-fs` 就被拉起，早于 `post-fs-data`。这几个不能按「外围 HAL」对待。
2. **`vendor.sensors` 是 `early-boot` 里被显式 `start` 的**，不是靠 `class_start` 拉起。要隔离它，删掉 `start vendor.sensors` 或删掉服务定义，只加 `disabled` 无效（init 对显式 `start` 会忽略 `disabled`）。删的时候必须**按块删**：同一个 rc 文件里往往还有 `on` 触发器（`qvrd_vndr.rc` 在 `on post-fs-data` 建 `/data/vendor/qvr`、在 `on boot` 改 `vblankoffdelay` 属主），整文件替换会把这些一起删掉，见 `MIN-BOOT-VENDOR.md` §3 手段 A。
3. `hwc3-drm`、`allocator.minigbm` 在树里仍是 `disabled`（test-077 才把 `disabled` 去掉），而 `vendor.qti.hardware.display.allocator` 是**没有** `disabled` 的。当前树状态下 `hal` class 起来时只有 QTI allocator 会自启，minigbm allocator 要等显式 `start`。这是 §7 第 1 条冲突的来源。

---

## 4. 分类定义

| tier | 判据 | 处理 |
| --- | --- | --- |
| **T0 桌面必需** | 缺失会直接阻塞启动链（Zygote 等它、SurfaceFlinger 等它、system_server 抛 FATAL） | 不隔离；出问题按「正式修复」处理 |
| **T1 保留** | 基础设施（`core` class、QMI 传输、PD 映射）、或缺失代价未量化 | 第一轮不动，降低变量数 |
| **T2 可隔离（安全）** | 外围守护进程，**没有** VINTF HAL 声明 | 隔离后框架不会重试，因为框架根本不知道它存在 |
| **T3 可隔离（需配套）** | 外围 HAL，**在** vendor VINTF manifest 里声明 | 隔离 rc 的同时移除对应 manifest fragment / feature XML |
| **T4 待定** | 需要决策或补证据 | 见 §6、§8 |

判断「有没有 VINTF 声明」用的是 rc 里的 `interface` 行 + `etc/vintf/manifest*.xml` 的 `<name>` 交集，不是猜的。

---

## 5. 全量服务表

203 行，按 tier 排序，行数等于 `service.unique`。`VINTF interface` 列取自 rc 里的 `interface` 行，并保留 `reboot_on_failure` 这类关键扩展；`-` 表示 rc 未声明（可能仍由 manifest 声明，见 §7）。

| tier | service | class | rc | binary | VINTF interface | why |
| --- | --- | --- | --- | --- | --- | --- |
| T0 | `health-hal-2-1` | hal charger | etc/init/android.hardware.health@2.1-service.rc | `/vendor/bin/hw/android.hardware.health@2.1-service` | - | IHealth; BatteryService/HealthService wait on it at boot |
| T0 | `vendor.audio-hal` | hal | etc/init/android.hardware.audio.service.rc,etc/init/hw/init.qcom.rc | `/vendor/bin/hw/android.hardware.audio.service` | - | IDevicesFactory; StartAudioService blocks system_server on IAudioPolicyService |
| T0 | `vendor.boot-hal-1-1` | early_hal | etc/init/android.hardware.boot@1.1-service.rc | `/vendor/bin/hw/android.hardware.boot@1.1-service` | interface android.hardware.boot@1.0::IBootControl default; interface android.hardware.boot@1.1::IBootControl default | IBootControl; update_verifier blocks zygote until boot_control answers |
| T0 | `vendor.graphics.allocator` | hal animation | etc/init/allocator.minigbm.rc | `/vendor/bin/hw/android.hardware.graphics.allocator-service.minigbm` | interface aidl android.hardware.graphics.allocator.IAllocator/default | IAllocator (minigbm); every SurfaceFlinger buffer comes from it |
| T0 | `vendor.hwcomposer-3` | hal animation | etc/init/hwc3-drm.rc | `/vendor/bin/hw/android.hardware.composer.hwc3-service.drm` | interface aidl android.hardware.graphics.composer3.IComposer/default | IComposer AIDL v4; SurfaceFlinger cannot compose without it |
| T0 | `vendor.keymint-default` | early_hal | etc/init/android.hardware.security.keymint-service.rc | `/vendor/bin/hw/android.hardware.security.keymint-service` | - | IKeyMintDevice; earlyBootEnded gate, keystore-backed system services |
| T0 | `vendor.light-qti` | hal | etc/init/android.hardware.lights-qti.rc | `/vendor/bin/hw/android.hardware.lights-service.qti` | - | ILights; system_server PhotonicModulator throws FATAL when /sys/class/backlight is unreachable |
| T0 | `vendor.pd_mapper` | core | etc/init/hw/init.target.rc | `/vendor/bin/pd-mapper` | - | PD map for ADSP/CDSP protection domains |
| T0 | `vendor.per_mgr` | core | etc/init/hw/init.target.rc | `/vendor/bin/pm-service` | - | pm-service; protection-domain QMI broker used by audio/sensors/charging |
| T0 | `vendor.per_proxy` | core | etc/init/hw/init.target.rc | `/vendor/bin/pm-proxy` | - | pm-proxy; started by init when vendor.per_mgr reports running |
| T0 | `vendor.power` | hal | etc/init/android.hardware.power-service.rc | `/vendor/bin/hw/android.hardware.power-service` | - | IPower; PowerManagerService owns the boot phase clock |
| T0 | `vendor.qrtr-ns` | core | etc/init/hw/init.qcom.rc | `/vendor/bin/qrtr-ns` | - | qrtr transport; pd-mapper/per_mgr/ADSP audio routing depend on it |
| T0 | `vndservicemanager` | core | etc/init/vndservicemanager.rc | `/vendor/bin/vndservicemanager` | - | vendor servicemanager; every vendor HIDL/AIDL registration goes through it |
| T1 | `android.thermal-hal` | hal | etc/init/android.hardware.thermal@2.0-service.qti.rc | `/vendor/bin/hw/android.hardware.thermal@2.0-service.qti` | interface android.hardware.thermal@1.0::IThermal default; interface android.hardware.thermal@2.0::IThermal default | IThermal; paired with thermal-engine, cheap |
| T1 | `charger` | charger | etc/init/hw/init.qcom.rc | `/system/bin/charger` | seclabel u:r:charger:s0 | charger class; boot-mode fallback path |
| T1 | `esepmdaemon` | core | etc/init/hw/init.qcom.rc | `/system/vendor/bin/esepmdaemon` | - | core; eSE power sequencing, paired with the nfc stack |
| T1 | `thermal-engine` | main | etc/init/init_thermal-engine.rc | `/vendor/bin/thermal-engine` | - | main; thermal mitigation, removing it risks silent throttling/shutdown |
| T1 | `vendor.adsprpcd` | main | etc/init/vendor.qti.adsprpc-service.rc | `/vendor/bin/adsprpcd` | - | ADSP RPC; audio/effect path may need it |
| T1 | `vendor.adsprpcd_audiopd` | main | etc/init/vendor.qti.adsprpc-service.rc | `/vendor/bin/adsprpcd` | - | ADSP audio PD; same binary, separate PD |
| T1 | `vendor.atrace-hal-1-0` | early_hal | etc/init/android.hardware.atrace@1.0-service.rc | `/vendor/bin/hw/android.hardware.atrace@1.0-service` | interface android.hardware.atrace@1.0::IAtraceDevice default | IAtraceDevice; trivial, only used when tracing |
| T1 | `vendor.cdsprpcd` | main | etc/init/vendor.qti.cdsprpc-service.rc | `/vendor/bin/cdsprpcd` | - | CDSP RPC; used by the camera/audio compute paths |
| T1 | `vendor.drm-clearkey-hal-1-3` | hal | etc/init/android.hardware.drm@1.3-service.clearkey.rc | `/vendor/bin/hw/android.hardware.drm@1.3-service.clearkey` | interface android.hardware.drm@1.0::ICryptoFactory clearkey; interface android.hardware.drm@1.0::IDrmFactory clearkey; interface android.hardware.drm@1.1::ICryptoFactory clearkey; interface android.hardware.drm@1.1::IDrmFactory clearkey; interface android.hardware.drm@1.2::ICryptoFactory clearkey; interface android.hardware.drm@1.2::IDrmFactory clearkey; interface android.hardware.drm@1.3::ICryptoFactory clearkey; interface android.hardware.drm@1.3::IDrmFactory clearkey | clear-key DRM; media stack baseline |
| T1 | `vendor.lowi` | core | etc/init/hw/init.target.rc | `/vendor/bin/sscrpcd` | - | core sscrpcd; shares the sensor lowi path |
| T1 | `vendor.memtrack-hal-1-0` | hal | etc/init/android.hardware.memtrack@1.0-service.rc | `/vendor/bin/hw/android.hardware.memtrack@1.0-service` | interface android.hardware.memtrack@1.0::IMemtrack default | IMemtrack; trivial, framework probes it once |
| T1 | `vendor.qti-chg-policy-sh` | core | etc/init/vendor.qti.hardware.charger_monitor@1.0-service.rc | `/vendor/bin/init.qti.chg_policy.sh` | - | core; charging policy script, disabled by default |
| T1 | `vendor.qti.hardware.display.allocator` | hal animation | etc/init/vendor.qti.hardware.display.allocator-service.rc | `/vendor/bin/hw/vendor.qti.hardware.display.allocator-service` | - | legacy QTI IAllocator; kept so the framework still finds an allocator if minigbm is deselected |
| T1 | `vendor.rmt_storage` | core | etc/init/vendor.qti.rmt_storage.rc | `/vendor/bin/rmt_storage` | - | core, shutdown critical: modem/NV storage hand-off |
| T1 | `vendor.sec_nvm` | core | etc/init/init.spdaemon_wait_spunvm.rc | `/vendor/bin/sec_nvm` | - | core; secure NV mirror, paired with spdaemon |
| T1 | `vendor.sensors` | early_hal | etc/init/vendor.sensors.sscrpcd.rc | `/vendor/bin/sscrpcd` | - | early_hal sscrpcd; started explicitly from init.target.rc on early-boot |
| T1 | `vendor.spdaemon` | core | etc/init/init.spdaemon_wait_spunvm.rc | `/vendor/bin/spdaemon` | - | core; secure processing daemon hand-off |
| T1 | `vendor.tftp_server` | core | etc/init/vendor.qti.tftp.rc | `/vendor/bin/tftp_server` | - | core; modem image transfer path, trivial footprint |
| T1 | `vendor.usb-hal-1-2` | hal | etc/init/android.hardware.usb@1.2-service-qti.rc | `/vendor/bin/hw/android.hardware.usb@1.2-service-qti` | - | IUsb; framework UsbService probes it during Phase 500 |
| T2 | `battery_monitor` | - | etc/init/hw/init.qcom.rc | `/system/bin/battery_monitor` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `bugreport` | main | etc/init/hw/init.qcom.rc | `/system/bin/dumpstate` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `camera_lenovo_service` | late_start | etc/init/hw/init.target.rc | `/vendor/bin/init.dtab.camera.sh` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `chre` | late_start | etc/init/hw/init.qcom.rc | `/vendor/bin/chre` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `cnss-daemon` | late_start | etc/init/hw/init.qcom.rc | `/system/vendor/bin/cnss-daemon` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `dcvs-sh` | late_start | etc/init/hw/init.target.rc | `/vendor/bin/init.qti.dcvs.sh` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `dhcpcd_bond0` | late_start | etc/init/hw/init.qcom.rc | `/system/bin/dhcpcd` | - | DHCP client instances, all oneshot+disabled |
| T2 | `dhcpcd_bt-pan` | late_start | etc/init/hw/init.qcom.rc | `/system/bin/dhcpcd` | - | DHCP client instances, all oneshot+disabled |
| T2 | `dhcpcd_p2p` | late_start | etc/init/hw/init.qcom.rc | `/system/bin/dhcpcd` | - | DHCP client instances, all oneshot+disabled |
| T2 | `dhcpcd_wigig0` | late_start | etc/init/hw/init.qcom.rc | `/system/bin/dhcpcd` | - | DHCP client instances, all oneshot+disabled |
| T2 | `dhcpcd_wlan0` | late_start | etc/init/hw/init.qcom.rc | `/system/bin/dhcpcd` | - | DHCP client instances, all oneshot+disabled |
| T2 | `diag_mdlog_start` | late_start | etc/init/hw/init.qcom.rc | `/system/vendor/bin/diag_mdlog` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `diag_mdlog_stop` | late_start | etc/init/hw/init.qcom.rc | `/system/vendor/bin/diag_mdlog` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `dpmQmiMgr` | main | etc/init/dpmQmiMgr.rc | `/system/vendor/bin/dpmQmiMgr` | interface com.qualcomm.qti.dpm.api@1.0::IdpmQmi dpmQmiService | peripheral daemon, no VINTF HAL declaration |
| T2 | `fastmmi` | - | etc/init/hw/init.qcom.factory.rc | `/system_ext/bin/mmi` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `feature_enabler_client` | late_start | etc/init/feature_enabler_client.rc | `/vendor/bin/feature_enabler_client` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `fm_dl` | late_start | etc/init/init.qti.fm.rc | `/vendor/bin/init.qti.fm.sh` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `fstman` | main | etc/init/vendor.qti.hardware.fstman@1.0-service.rc | `/vendor/bin/fstman` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `fstman_wlan0` | main | etc/init/vendor.qti.hardware.fstman@1.0-service.rc | `/vendor/bin/fstman` | interface vendor.qti.hardware.fstman@1.0::IFstManager default | peripheral daemon, no VINTF HAL declaration |
| T2 | `hostapd` | main | etc/init/hostapd.android.rc | `/vendor/bin/hw/hostapd` | interface android.hardware.wifi.hostapd@1.0::IHostapd default; interface android.hardware.wifi.hostapd@1.1::IHostapd default; interface android.hardware.wifi.hostapd@1.2::IHostapd default; interface vendor.qti.hardware.wifi.hostapd@1.0::IHostapdVendor default; interface vendor.qti.hardware.wifi.hostapd@1.1::IHostapdVendor default; interface vendor.qti.hardware.wifi.hostapd@1.2::IHostapdVendor default | peripheral daemon, no VINTF HAL declaration |
| T2 | `hostapd_fst` | main | etc/init/hw/init.qcom.rc | `/vendor/bin/hw/hostapd` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `hwdiag` | core | etc/init/yepdiag.rc | `/vendor/bin/hwdiag` | seclabel u:r:hwdiag:s0 | peripheral daemon, no VINTF HAL declaration |
| T2 | `ifaa_check` | main | etc/init/nvram.rc | `vendor/bin/ifaa_product` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `iop` | main | etc/init/hw/init.qcom.rc | `/system/vendor/bin/iop` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `iprenew_bond0` | late_start | etc/init/hw/init.qcom.rc | `/system/bin/dhcpcd` | - | DHCP client instances, all oneshot+disabled |
| T2 | `iprenew_bt-pan` | late_start | etc/init/hw/init.qcom.rc | `/system/bin/dhcpcd` | - | DHCP client instances, all oneshot+disabled |
| T2 | `iprenew_p2p` | late_start | etc/init/hw/init.qcom.rc | `/system/bin/dhcpcd` | - | DHCP client instances, all oneshot+disabled |
| T2 | `iprenew_wigig0` | late_start | etc/init/hw/init.qcom.rc | `/system/bin/dhcpcd` | - | DHCP client instances, all oneshot+disabled |
| T2 | `iprenew_wlan0` | late_start | etc/init/hw/init.qcom.rc | `/system/bin/dhcpcd` | - | DHCP client instances, all oneshot+disabled |
| T2 | `irsc_util` | core | etc/init/hw/init.qcom.rc | `/vendor/bin/irsc_util` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `loc_launcher` | late_start | etc/init/hw/init.qcom.rc | `/system/vendor/bin/loc_launcher` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `mlid` | late_start | etc/init/hw/init.qcom.rc | `/vendor/bin/mlid` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `mmi_diag` | main | etc/init/hw/init.qcom.factory.rc | `/system_ext/bin/mmi_diag` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `nqnfcinfo` | late_start | etc/init/hw/init.qcom.rc | `/system/vendor/bin/nqnfcinfo` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `nvram_cc` | main | etc/init/nvram.rc | `/system/vendor/bin/nvram_cc` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `poweroffhandler` | core | etc/init/hw/init.qcom.rc | `/system/vendor/bin/poweroffhandler` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `poweropt-service` | main | etc/init/poweropt-service.rc | `/vendor/bin/poweropt-service` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `profiler_daemon` | late_start | etc/init/hw/init.qcom.rc | `/system/bin/profiler_daemon` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `ptt_ffbm` | - | etc/init/hw/init.qcom.rc | `/system/vendor/bin/ptt_socket_app` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `ptt_socket_app` | main | etc/init/hw/init.qcom.rc | `/system/vendor/bin/ptt_socket_app` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `qcom-c_core-sh` | core | etc/init/hw/init.qcom.rc | `/vendor/bin/init.qcom.class_core.sh` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `qcom-c_main-sh` | main | etc/init/hw/init.qcom.rc | `/vendor/bin/init.class_main.sh` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `qcom-post-boot` | late_start | etc/init/hw/init.qcom.rc | `/vendor/bin/init.qcom.post_boot.sh` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `qcom-sh` | late_start | etc/init/hw/init.qcom.rc | `/vendor/bin/init.qcom.sh` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `qcomsysd` | main | etc/init/hw/init.qcom.rc | `/system/vendor/bin/qcom-system-daemon` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `qdcmss` | late_start | etc/init/qdcmss.rc | `/vendor/bin/qdcmss` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `qfp-daemon` | late_start | etc/init/init_qfp_daemon.rc | `/vendor/bin/qfp-daemon` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `qlogd` | main | etc/init/hw/init.qcom.rc | `/system/xbin/qlogd` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `qmiproxy` | main | etc/init/hw/init.qcom.rc | `/system/bin/qmiproxy` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `qseeproxydaemon` | late_start | etc/init/hw/init.qcom.rc | `/system/vendor/bin/qseeproxydaemon` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `qti-media` | main | etc/init/init.qti.media.rc | `/vendor/bin/init.qti.media.sh` | seclabel u:r:vendor_qti_media:s0 | peripheral daemon, no VINTF HAL declaration |
| T2 | `qti_display_boot` | main | etc/init/init.qti.display_boot.rc | `/vendor/bin/init.qti.display_boot.sh` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `qvop-daemon` | late_start | etc/init/hw/init.qcom.rc | `/vendor/bin/qvop-daemon` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `qvrd_vndr` | late_start | etc/init/qvrd_vndr.rc | `/vendor/bin/hw/qvrservice` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `ssgqmigd` | late_start | etc/init/hw/init.qcom.rc | `/vendor/bin/ssgqmigd` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `sxrd` | late_start | etc/init/sxrd.rc | `/vendor/bin/hw/sxrservice` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `time_daemon` | main | etc/init/init.time_daemon.rc,etc/init/hw/init.qcom.rc | `/vendor/bin/time_daemon` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor-sensor-sh` | late_start | etc/init/vendor.sensors.qti.rc | `/vendor/bin/init.qcom.sensors.sh` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.LKCore-dbg` | late_start | etc/init/hw/init.qcom.rc | `/vendor/bin/LKCore` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.LKCore-rel` | late_start | etc/init/hw/init.qcom.rc | `/vendor/bin/LKCore` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.atfwd` | late_start | etc/init/hw/init.qcom.rc | `/vendor/bin/ATFWD-daemon` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.audio_tc101` | - | etc/init/hw/init.qcom.factory.rc | `/vendor/bin/mm-audio-ftm` | - | factory audio FTM tool, oneshot+disabled |
| T2 | `vendor.audio_tc102` | - | etc/init/hw/init.qcom.factory.rc | `/vendor/bin/mm-audio-ftm` | - | factory audio FTM tool, oneshot+disabled |
| T2 | `vendor.audio_tc103` | - | etc/init/hw/init.qcom.factory.rc | `/vendor/bin/mm-audio-ftm` | - | factory audio FTM tool, oneshot+disabled |
| T2 | `vendor.audio_tc104` | - | etc/init/hw/init.qcom.factory.rc | `/vendor/bin/mm-audio-ftm` | - | factory audio FTM tool, oneshot+disabled |
| T2 | `vendor.audio_tc11` | - | etc/init/hw/init.qcom.factory.rc | `/vendor/bin/mm-audio-ftm` | - | factory audio FTM tool, oneshot+disabled |
| T2 | `vendor.audio_tc222` | - | etc/init/hw/init.qcom.factory.rc | `/vendor/bin/mm-audio-ftm` | - | factory audio FTM tool, oneshot+disabled |
| T2 | `vendor.audio_tc225` | - | etc/init/hw/init.qcom.factory.rc | `/vendor/bin/mm-audio-ftm` | - | factory audio FTM tool, oneshot+disabled |
| T2 | `vendor.audio_tc228` | - | etc/init/hw/init.qcom.factory.rc | `/vendor/bin/mm-audio-ftm` | - | factory audio FTM tool, oneshot+disabled |
| T2 | `vendor.audio_tc229` | - | etc/init/hw/init.qcom.factory.rc | `/vendor/bin/mm-audio-ftm` | - | factory audio FTM tool, oneshot+disabled |
| T2 | `vendor.audio_tc230` | - | etc/init/hw/init.qcom.factory.rc | `/vendor/bin/mm-audio-ftm` | - | factory audio FTM tool, oneshot+disabled |
| T2 | `vendor.audio_tc246` | - | etc/init/hw/init.qcom.factory.rc | `/vendor/bin/mm-audio-ftm` | - | factory audio FTM tool, oneshot+disabled |
| T2 | `vendor.audio_tc247` | - | etc/init/hw/init.qcom.factory.rc | `/vendor/bin/mm-audio-ftm` | - | factory audio FTM tool, oneshot+disabled |
| T2 | `vendor.audio_tc250` | - | etc/init/hw/init.qcom.factory.rc | `/vendor/bin/mm-audio-ftm` | - | factory audio FTM tool, oneshot+disabled |
| T2 | `vendor.audio_tc251` | - | etc/init/hw/init.qcom.factory.rc | `/vendor/bin/mm-audio-ftm` | - | factory audio FTM tool, oneshot+disabled |
| T2 | `vendor.audio_tc252` | - | etc/init/hw/init.qcom.factory.rc | `/vendor/bin/mm-audio-ftm` | - | factory audio FTM tool, oneshot+disabled |
| T2 | `vendor.audio_tc253` | - | etc/init/hw/init.qcom.factory.rc | `/vendor/bin/mm-audio-ftm` | - | factory audio FTM tool, oneshot+disabled |
| T2 | `vendor.audio_tc51` | - | etc/init/hw/init.qcom.factory.rc | `/vendor/bin/mm-audio-ftm` | - | factory audio FTM tool, oneshot+disabled |
| T2 | `vendor.audio_tc53` | - | etc/init/hw/init.qcom.factory.rc | `/vendor/bin/mm-audio-ftm` | - | factory audio FTM tool, oneshot+disabled |
| T2 | `vendor.audio_tc56` | - | etc/init/hw/init.qcom.factory.rc | `/vendor/bin/mm-audio-ftm` | - | factory audio FTM tool, oneshot+disabled |
| T2 | `vendor.cnd` | main | etc/init/cnd.rc | `/system/vendor/bin/cnd` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.cnss_diag` | main | etc/init/hw/init.target.rc | `/system/vendor/bin/cnss_diag` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.dataadpl` | main | etc/init/dataadpl.rc | `/system/vendor/bin/adpl` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.dataqti` | main | etc/init/dataqti.rc | `/system/vendor/bin/qti` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.hbtp` | main | etc/init/hw/init.qcom.rc | `/vendor/bin/hbtp_daemon` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.hvdcp_opti` | main | etc/init/vendor.qti.hardware.charger_monitor@1.0-service.rc | `/vendor/bin/hvdcp_opti` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.ims_rtp_daemon` | main | etc/init/ims_rtp_daemon.rc | `/vendor/bin/ims_rtp_daemon` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.imsdatadaemon` | main | etc/init/imsdatadaemon.rc | `/vendor/bin/imsdatadaemon` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.imsqmidaemon` | main | etc/init/imsqmidaemon.rc | `/vendor/bin/imsqmidaemon` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.imsrcsservice` | main | etc/init/imsrcsd.rc | `/vendor/bin/imsrcsd` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.ipacm-diag` | main | etc/init/ipacm-diag.rc | `/system/vendor/bin/ipacm-diag` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.mdm_helper` | core | etc/init/hw/init.target.rc | `/vendor/bin/mdm_helper` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.mdm_launcher` | core | etc/init/hw/init.target.rc | `/vendor/bin/sh` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.mmid` | - | etc/init/hw/init.qcom.factory.rc | `/vendor/bin/mmid` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.move_wifi_data` | main | etc/init/hw/init.qcom.rc | `/system/bin/move_wifi_data.sh` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.msm_irqbal_lb` | core | etc/init/hw/init.qcom.rc | `/vendor/bin/msm_irqbalance` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.msm_irqbalance` | core | etc/init/hw/init.qcom.rc | `/vendor/bin/msm_irqbalance` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.msm_irqbl_sdm630` | core | etc/init/hw/init.qcom.rc | `/vendor/bin/msm_irqbalance` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.mutualex` | main | etc/init/mutualex.rc | `/vendor/bin/mutualex` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.netmgrd` | main | etc/init/netmgrd.rc | `/system/vendor/bin/netmgrd` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.port-bridge` | main | etc/init/port-bridge.rc | `/system/vendor/bin/port-bridge` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.power_off_alarm` | core | etc/init/hw/init.qcom.rc | `/vendor/bin/power_off_alarm` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.qcc-trd` | late_start | etc/init/init.qdmastats.rc | `/system/vendor/bin/qcc-trd` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.qmipriod` | main | etc/init/qmipriod.rc | `/system/vendor/bin/qmipriod` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.ril-daemon2` | main | etc/init/hw/init.qcom.rc | `/vendor/bin/hw/rild` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.ril-daemon3` | main | etc/init/hw/init.qcom.rc | `/vendor/bin/hw/rild` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.sensingdaemon` | hal | etc/init/hw/init.qcom.rc | `/vendor/bin/sensingdaemon` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.shsusrd` | main | etc/init/shsusrd.rc | `/system/vendor/bin/shsusrd` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.ss_ramdump` | main | etc/init/hw/init.qcom.rc | `/system/vendor/bin/subsystem_ramdump` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.ssgtzd` | late_start | etc/init/ssgtzd.rc | `/vendor/bin/ssgtzd` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.ssr_diag` | late_start | etc/init/hw/init.qcom.rc | `/system/vendor/bin/ssr_diag` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.ssr_setup` | - | etc/init/hw/init.qcom.rc | `/system/vendor/bin/ssr_setup` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.tlocd` | late_start | etc/init/tloc_daemon.rc | `/vendor/bin/tloc_daemon` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.vppservice` | hal | etc/init/vppservice.rc | `/vendor/bin/vppservice` | interface vendor.qti.hardware.vpp@1.1::IHidlVppService vppService; interface vendor.qti.hardware.vpp@1.2::IHidlVppService vppService; interface vendor.qti.hardware.vpp@1.3::IHidlVppService vppService | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.wifilearner` | main | etc/init/vendor.qti.hardware.wifi.wifilearner@1.0-service.rc | `/system/vendor/bin/wifilearner` | interface vendor.qti.hardware.wifi.wifilearner@1.0::IWifiStats wifiStats | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.wigig_hostapd` | late_start | etc/init/vendor.qti.hardware.wigig.supptunnel@1.0-service.rc | `/vendor/bin/hw/hostapd` | interface android.hardware.wifi.hostapd@1.0::IHostapd wigighostapd; interface android.hardware.wifi.hostapd@1.1::IHostapd wigighostapd; interface android.hardware.wifi.hostapd@1.2::IHostapd wigighostapd; interface vendor.qti.hardware.wifi.hostapd@1.0::IHostapdVendor wigighostapd; interface vendor.qti.hardware.wifi.hostapd@1.1::IHostapdVendor wigighostapd; interface vendor.qti.hardware.wifi.hostapd@1.2::IHostapdVendor wigighostapd | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.wigig_supplicant` | main | etc/init/hw/init.qcom.rc | `/vendor/bin/hw/wpa_supplicant` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor_flash_recovery` | main | etc/init/vendor_flash_recovery.rc | `/vendor/bin/install-recovery.sh` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vm_bms` | - | etc/init/hw/init.qcom.rc | `/vendor/bin/vm_bms` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `wfdhdcphalservice` | main | etc/init/android.hardware.drm@1.1-service.wfdhdcp.rc | `/vendor/bin/wfdhdcphalservice` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `wfdvndservice` | main | etc/init/wfdvndservice.rc | `/vendor/bin/wfdvndservice` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `wifi-crda` | late_start | etc/init/hw/init.qcom.rc | `/vendor/bin/init.crda.sh` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `wifi-sdio-on` | late_start | etc/init/hw/init.qcom.rc | `/vendor/bin/init.qcom.sdio.sh` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `wifi_ftmd` | - | etc/init/hw/init.qcom.rc | `/system/vendor/bin/wifi_ftmd` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `wifidisplayhalservice` | main | etc/init/com.qualcomm.qti.wifidisplayhal@1.0-service.rc | `/vendor/bin/wifidisplayhalservice` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `wigighalsvc` | hal | etc/init/vendor.qti.hardware.wigig.supptunnel@1.0-service.rc | `/vendor/bin/wigighalsvc` | interface vendor.qti.hardware.wigig.supptunnel@1.0::ISuppTunnelProvider default | peripheral daemon, no VINTF HAL declaration |
| T2 | `wigignpt` | hal | etc/init/hw/init.qcom.rc | `/vendor/bin/wigignpt` | interface vendor.qti.hardware.wigig.netperftuner@1.0::INetPerfTuner default | peripheral daemon, no VINTF HAL declaration |
| T2 | `wpa_supplicant` | main | etc/init/android.hardware.wifi.supplicant-service.rc,etc/init/hw/init.qcom.rc | `/vendor/bin/hw/wpa_supplicant` | interface android.hardware.wifi.supplicant@1.0::ISupplicant default; interface android.hardware.wifi.supplicant@1.1::ISupplicant default; interface android.hardware.wifi.supplicant@1.2::ISupplicant default; interface android.hardware.wifi.supplicant@1.3::ISupplicant default; interface vendor.qti.hardware.wifi.supplicant@2.0::ISupplicantVendor default; interface vendor.qti.hardware.wifi.supplicant@2.1::ISupplicantVendor default; interface vendor.qti.hardware.wifi.supplicant@2.2::ISupplicantVendor default; interface android.hardware.wifi.supplicant@1.0::ISupplicant default; interface android.hardware.wifi.supplicant@1.1::ISupplicant default; interface android.hardware.wifi.supplicant@1.2::ISupplicant default; interface android.hardware.wifi.supplicant@1.3::ISupplicant default; interface vendor.qti.hardware.wifi.supplicant@2.0::ISupplicantVendor default; interface vendor.qti.hardware.wifi.supplicant@2.1::ISupplicantVendor default; interface vendor.qti.hardware.wifi.supplicant@2.2::ISupplicantVendor default | peripheral daemon, no VINTF HAL declaration |
| T3 | `alarm-hal-1-0` | hal | etc/init/vendor.qti.hardware.alarm@1.0-service.rc | `/vendor/bin/hw/vendor.qti.hardware.alarm@1.0-service` | interface vendor.qti.hardware.alarm@1.0::IAlarm default | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T3 | `dms-hal-2-0` | hal | etc/init/vendor.dolby.hardware.dms@2.0-service.rc | `/vendor/bin/hw/vendor.dolby.hardware.dms@2.0-service` | - | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T3 | `factory_hal_service` | hal | etc/init/vendor.lenovo.hardware.factory@1.0-service.rc | `/vendor/bin/hw/vendor.lenovo.hardware.factory@1.0-service` | - | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T3 | `hqkitservice` | hal | etc/init/vendor.stc.hardware.hqkitservice@1.0-service.rc | `/vendor/bin/hw/vendor.stc.hardware.hqkitservice@1.0-service` | - | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T3 | `ifaa-2-0` | hal | etc/init/vendor.qti.hardware.ifaa@2.0-service.rc | `/vendor/bin/hw/vendor.qti.hardware.ifaa@2.0-service` | - | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T3 | `iop-hal-2-0` | hal | etc/init/vendor.qti.hardware.iop@2.0-service.rc | `/vendor/bin/hw/vendor.qti.hardware.iop@2.0-service` | - | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T3 | `neuralnetworks_hal_service` | hal | etc/init/android.hardware.neuralnetworks@1.3-service-qti.rc | `/vendor/bin/hw/android.hardware.neuralnetworks@1.3-service-qti` | - | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T3 | `pasr-hal-1-0` | hal | etc/init/vendor.qti.power.pasrmanager@1.0-service.rc | `/vendor/bin/hw/vendor.qti.power.pasrmanager@1.0-service` | - | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T3 | `perf-hal-2-2` | hal | etc/init/vendor.qti.hardware.perf@2.2-service.rc | `/vendor/bin/hw/vendor.qti.hardware.perf@2.2-service` | - | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T3 | `qccvndhalservice` | hal | etc/init/vendor.qti.hardware.qccvndhal@1.0-service.rc | `/vendor/bin/hw/vendor.qti.hardware.qccvndhal@1.0-service` | - | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T3 | `qteeconnector-hal-1-0` | hal | etc/init/vendor.qti.hardware.qteeconnector@1.0-service.rc | `/vendor/bin/hw/vendor.qti.hardware.qteeconnector@1.0-service` | - | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T3 | `qti_esepowermanager_service_1_1` | hal | etc/init/vendor.qti.esepowermanager@1.1-service.rc | `/vendor/bin/hw/vendor.qti.esepowermanager@1.1-service` | - | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T3 | `soter-1-0` | hal | etc/init/vendor.qti.hardware.soter@1.0-service.rc | `/vendor/bin/hw/vendor.qti.hardware.soter@1.0-service` | - | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T3 | `tui_comm-1-0` | hal | etc/init/vendor.qti.hardware.tui_comm@1.0-service-qti.rc | `/vendor/bin/hw/vendor.qti.hardware.tui_comm@1.0-service-qti` | - | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T3 | `vendor-factory-hal-1-0` | hal | etc/init/vendor.qti.hardware.factory@1.0-service.rc | `/vendor/bin/hw/vendor.qti.hardware.factory@1.0-service` | interface vendor.qti.hardware.factory@1.0::IFactory default; interface vendor.qti.hardware.factory@1.1::IFactory default | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T3 | `vendor-qti-media-c2-hal-1-0` | hal | etc/init/vendor.qti.media.c2@1.0-service.rc | `/vendor/bin/hw/vendor.qti.media.c2@1.0-service` | - | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T3 | `vendor.bluetooth-1-0-qti` | hal | etc/init/android.hardware.bluetooth@1.0-service-qti.rc | `/vendor/bin/hw/android.hardware.bluetooth@1.0-service-qti` | - | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T3 | `vendor.camera-provider-2-4` | hal | etc/init/android.hardware.camera.provider@2.4-service_64.rc | `/vendor/bin/hw/android.hardware.camera.provider@2.4-service_64` | interface android.hardware.camera.provider@2.4::ICameraProvider legacy/0; interface vendor.qti.hardware.camera.postproc@1.0::IPostProcService camerapostprocservice | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T3 | `vendor.capabilityconfigstore` | hal | etc/init/vendor.qti.hardware.capabilityconfigstore@1.0-service.rc | `/vendor/bin/hw/vendor.qti.hardware.capabilityconfigstore@1.0-service` | - | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T3 | `vendor.cas-hal-1-2` | hal | etc/init/android.hardware.cas@1.2-service.rc | `/vendor/bin/hw/android.hardware.cas@1.2-service` | - | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T3 | `vendor.drm-widevine-hal-1-3` | hal | etc/init/android.hardware.drm@1.3-service.widevine.rc | `/vendor/bin/hw/android.hardware.drm@1.3-service.widevine` | interface android.hardware.drm@1.0::ICryptoFactory widevine; interface android.hardware.drm@1.0::IDrmFactory widevine; interface android.hardware.drm@1.1::ICryptoFactory widevine; interface android.hardware.drm@1.1::IDrmFactory widevine; interface android.hardware.drm@1.2::ICryptoFactory widevine; interface android.hardware.drm@1.2::IDrmFactory widevine; interface android.hardware.drm@1.3::ICryptoFactory widevine; interface android.hardware.drm@1.3::IDrmFactory widevine; interface android.hidl.base@1.0::IBase widevine | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T3 | `vendor.fps_hal` | late_start | etc/init/android.hardware.biometrics.fingerprint@2.1-service.rc | `/vendor/bin/hw/android.hardware.biometrics.fingerprint@2.1-service` | - | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T3 | `vendor.lenovo.battery-hal-2-0` | hal | etc/init/vendor.lenovo.hardware.battery@2.0-service.rc | `/vendor/bin/hw/vendor.lenovo.hardware.battery@2.0-service` | - | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T3 | `vendor.lenovo.misc-hal-1-0` | hal | etc/init/vendor.lenovo.hardware.misc@1.0-service.rc | `/vendor/bin/hw/vendor.lenovo.hardware.misc@1.0-service` | - | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T3 | `vendor.lenovo.performance-hal-1-0` | hal | etc/init/vendor.lenovo.hardware.performance@1.0-service.rc | `/vendor/bin/hw/vendor.lenovo.hardware.performance@1.0-service` | interface vendor.lenovo.hardware.performance@1.0::IPerformance default | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T3 | `vendor.limits-hal` | hal | etc/init/vendor.qti.hardware.limits@1.0-service.rc | `/vendor/bin/hw/vendor.qti.hardware.limits@1.0-service` | interface vendor.qti.hardware.limits@1.0::ILimits default | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T3 | `vendor.media.omx` | main | etc/init/android.hardware.media.omx@1.0-service.rc | `/vendor/bin/hw/android.hardware.media.omx@1.0-service` | - | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T3 | `vendor.move_data_sh` | late_start | etc/init/android.hardware.drm@1.3-service.widevine.rc | `/system/bin/move_widevine_data.sh` | - | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T3 | `vendor.servicetracker-1-2` | hal | etc/init/vendor.qti.hardware.servicetracker@1.2-service.rc | `/vendor/bin/hw/vendor.qti.hardware.servicetracker@1.2-service` | - | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T3 | `vendor.wifi_hal_legacy` | hal | etc/init/android.hardware.wifi@1.0-service.rc | `/vendor/bin/hw/android.hardware.wifi@1.0-service` | interface android.hardware.wifi@1.0::IWifi default; interface android.hardware.wifi@1.1::IWifi default; interface android.hardware.wifi@1.2::IWifi default; interface android.hardware.wifi@1.3::IWifi default; interface android.hardware.wifi@1.4::IWifi default | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T4 | `boringssl_self_test32_vendor` | - | etc/init/boringssl_self_test.rc | `/vendor/bin/boringssl_self_test32` | reboot_on_failure reboot,boringssl-self-check-failed | reboot_on_failure: a failed self-test triggers a reboot, so this is a candidate reset source (test-024 stopped near it) |
| T4 | `boringssl_self_test64_vendor` | - | etc/init/boringssl_self_test.rc | `/vendor/bin/boringssl_self_test64` | reboot_on_failure reboot,boringssl-self-check-failed | reboot_on_failure: same reset hazard as the 32-bit variant |
| T4 | `display-color-hal-1-0` | hal | etc/init/vendor.display.color@1.0-service.rc | `/vendor/bin/hw/vendor.display.color@1.0-service` | - | QDCM colour service; observed exiting and restarting repeatedly in test-076 r2 |
| T4 | `display_hal_service` | hal | etc/init/vendor.lenovo.hardware.display@1.0-service.rc | `/vendor/bin/hw/vendor.lenovo.hardware.display@1.0-service` | interface vendor.lenovo.hardware.display@1.0::IDisplay default | Lenovo display extension; may own panel brightness / DC dimming, overlap with KTZ8866 work is unresolved |
| T4 | `qspmhal` | hal | etc/init/vendor.qti.qspmhal@1.0-service.rc | `/vendor/bin/vendor.qti.qspmhal@1.0-service` | - | IQspmhal; listed as a known crash source in the hand-off, no matching log in this worktree |
| T4 | `sensorscal-hal-1-0` | hal | etc/init/vendor.qti.hardware.sensorscalibrate@1.0-service.rc | `/vendor/bin/hw/vendor.qti.hardware.sensorscalibrate@1.0-service` | - | ISensorsCalibrate; sensors factory calibration only |
| T4 | `tinnokeyboard` | hal | etc/init/vendor.qti.hardware.tinno_keyboard@1.0-service.rc | `/vendor/bin/hw/vendor.qti.hardware.tinno_keyboard@1.0-service` | interface vendor.qti.hardware.tinno_keyboard@1.0::ITinnoKeyBoard default; interface vendor.qti.hardware.tinno_keyboard@1.0::ITinnoKeyBoard default | magnetic-keyboard HAL; input is not on the display path |
| T4 | `touchscreen_hal_service` | hal | etc/init/vendor.lenovo.hardware.touchscreen@1.0-service.rc | `/vendor/bin/hw/vendor.lenovo.hardware.touchscreen@1.0-service` | interface vendor.lenovo.hardware.touchscreen@1.0::ITouchscreen default | Lenovo touch extension; kernel evdev already feeds InputReader, so this is an extra, not a requirement |
| T4 | `vendor.dspservice` | hal | etc/init/vendor.qti.hardware.dsp@1.0-service.rc | `/vendor/bin/dspservice` | interface vendor.qti.hardware.dsp@1.0::IDspService dspservice | IDspService; listed as a known crash source in the hand-off, no matching log in this worktree |
| T4 | `vendor.mot.input-hal-1-1` | hal | etc/init/motorola.hardware.input@1.1-service.rc | `/vendor/bin/hw/motorola.hardware.input@1.1-service` | - | Motorola input HAL; same reasoning as tinno_keyboard |
| T4 | `vendor.qti.vibrator` | hal | etc/init/vendor.qti.hardware.vibrator.service.rc | `/vendor/bin/hw/vendor.qti.hardware.vibrator.service` | - | IVibrator; haptics only, but declared in VINTF |
| T4 | `vendor.sensors-hal-2-0-multihal` | hal | etc/init/android.hardware.sensors@2.0-service-multihal.rc | `/vendor/bin/hw/android.hardware.sensors@2.0-service.multihal` | - | ISensors; SensorService tolerates absence but SystemUI rotation/light sensors retry |
| T4 | `vendor.sensors.qti` | core | etc/init/vendor.sensors.qti.rc | `/vendor/bin/sensors.qti` | - | core sensors daemon; pairs with the sensors HAL |

---

## 6. 已知崩溃服务（单列）

### 6.1 证据状态先说清楚

Chief 交接里点名的崩溃签名是 `minijail_parse_seccomp_filters_from_fd`，以及 `qspmhal`、`dspservice`、`wfdhdcphalservice`、`sxrservice`、`qvrservice`。

**本工作区（`wt-c-hal`）内没有找到这些日志。** 实测：

- `grep -r minijail` 全仓只命中 `host-work/session-helpers/.../adbd-main.src`（那是 AOSP 源码拷贝，不是设备日志）。
- `evidence/los23/local-test-076-quiet-console/android-excerpts.txt` 里没有 minijail 行，只有 18 条 `FATAL EXCEPTION IN SYSTEM PROCESS: main`（PID 2499→6088，间隔约 5 秒，即 system_server 反复重启）和最后三条 `SystemServerTiming`（`StartAudioService` 130 ms、`Phase_550` 576 ms、`Phase_600` 86 ms）。
- 四份含 `dspservice` / `wfdhdcp` 字样的 kernel tail 里，`vendor.dspservice` 都是**正常 started**（如 `init: ... started service 'vendor.dspservice' has pid 21639`），没有 exec 失败。

所以下面的相关性是**离线树里查出来的**，不是实机日志复现的，标 `UNVERIFIED`。

### 6.2 查到的强相关：崩溃集合 == 有 seccomp 策略的集合

`/vendor/etc/seccomp_policy/` 只有 12 个文件：

| 策略文件 | 对应服务 | 交接是否列为崩溃 |
| --- | --- | --- |
| `qspm.policy` | `qspmhal` | 是 |
| `vendor.qti.hardware.dsp.policy` | `vendor.dspservice` | 是 |
| `wfdhdcphalservice.policy` | `wfdhdcphalservice` | 是 |
| `wfdvndservice.policy` | `wfdvndservice` | 交接未点名，同族 |
| `wifidisplayhalservice.policy` | `wifidisplayhalservice` | 交接未点名，同族 |
| `sxr@2.0.policy` | `sxrd`（`/vendor/bin/hw/sxrservice`） | 是 |
| `qvr@2.0.policy` | `qvrd_vndr`（`/vendor/bin/hw/qvrservice`） | 是 |
| `codec2.vendor.base-arm.policy` | `vendor-qti-media-c2-hal-1-0`（32 位策略） | 否 |
| `codec2.vendor.ext-arm.policy` | 同上 | 否 |
| `mediacodec.policy` | `vendor.media.omx` / mediacodec | 否 |
| `imsrtp.policy` | `vendor.ims_rtp_daemon` | 否 |
| `qti-systemd.policy` | `qcomsysd`（默认 disabled） | 否 |

203 个唯一服务里只有这 12 个有策略文件，而交接点名的 7 个崩溃服务**全部**落在里面。反向也成立：没有策略文件的 191 个服务，没有一个被报告崩溃。这个相关性太整齐，不像巧合。

### 6.3 机理假设（`UNVERIFIED`，可证伪）

seccomp 策略在这条链上有两个入口：

1. **init 侧**：init 为服务装策略时调用 libminijail 解析 policy 文件。Android 16 的 init 默认按服务名找 `<service>.policy`，找不到就跳过 seccomp，**不报错**。
2. **服务自身**：部分 vendor 服务（WFD、QSPM、DSP、SXR/QVR 这一族）自己 `dlopen` libminijail 并调用 `minijail_parse_seccomp_filters_from_fd()` 装策略。

如果崩溃签名确实是 `minijail_parse_seccomp_filters_from_fd`，那大概率是**第 2 条**：这些二进制把策略当作自己进程的一部分去解析，而 libminijail / 内核 seccomp ABI 在 6.18 + Android 16 组合下与 Android 11 时代不同（例如 `SECCOMP_RET_*` 处理、`arch` 校验、`PTRACE_SECCOMP_GET_FILTER` 支持），解析失败后进程直接 abort → init 反复 restart。

这解释了两个现象：为什么崩溃是这一小撮服务（它们自带策略解析），以及为什么 `vendor.dspservice` 在 test-076 的 tail 里能正常 started（重启循环里总会有一次成功）。

### 6.4 真机取证清单（纯读取，不写分区）

```sh
# 1) 直接确认崩溃签名是否存在
logcat -b all -d | grep -iE 'minijail|seccomp' | head -100
dmesg | grep -iE 'seccomp|minijail' | head -100

# 2) 确认哪些服务在重启循环
getprop | grep '^\[init\.svc\.' | grep -vE 'running|stopped'

# 3) 确认策略文件实际存在性与架构
ls -l /vendor/etc/seccomp_policy/
file /vendor/bin/vendor.qti.qspmhal@1.0-service /vendor/bin/dspservice \
     /vendor/bin/hw/sxrservice /vendor/bin/hw/qvrservice /vendor/bin/wfdhdcphalservice

# 4) 单服务定位：手工拉起并看退出码
stop vendor.dspservice; start vendor.dspservice
logcat -b all -d | grep -A5 'vendor.dspservice'
```

第 3 条特别值得先做：如果 `qspmhal` 的二进制是 **64 位**而策略按 32 位 arch 写，或者反过来，解析必然失败。`codec2.vendor.*-arm.policy` 的命名说明这套策略本来就是按 32/64 位分文件管理的，其他几个没带后缀，可能就是移植时漏了。

### 6.5 逐服务状态

| 服务 | tier | 状态 | 说明 |
| --- | --- | --- | --- |
| `qspmhal` | T4 | `UNVERIFIED` | 交接列为崩溃。QSPM = Qualcomm System Power Manager，桌面路径上不直接参与；可先按 T2 隔离观察 |
| `vendor.dspservice` | T4 | `UNVERIFIED` | 交接列为崩溃，但 test-076 tail 里正常 started。ADSP RPC 与音频相关，隔离前需确认音频路径不依赖 |
| `wfdhdcphalservice` | T2 | `UNVERIFIED` | WFD HDCP；无 VINTF 声明（rc 无 `interface`），可安全隔离 |
| `wfdvndservice` | T2 | `UNVERIFIED` | 同上 |
| `wifidisplayhalservice` | T2 | `UNVERIFIED` | 投屏；有 `vendor.qti.hardware.wifidisplaysession` 在**主 manifest** 里，属 T3 级联项 |
| `sxrd` | T2 | `UNVERIFIED` | XR 服务，`late_start` class；`vendor.qti.hardware.qxr` 的 5 个接口在 fragment 里，隔离需连带移除 |
| `qvrd_vndr` | T2 | `UNVERIFIED` | 同上，`/vendor/bin/hw/qvrservice` |
| `boringssl_self_test32_vendor` / `64` | T4 | **高风险** | 带 `reboot_on_failure reboot,boringssl-self-check-failed`。自检失败会直接触发整机重启。test-024 的两次运行都停在 "vendor 32 位 BoringSSL 自检附近"。**这是本轮最该优先排除的复位候选** |
| `display-color-hal-1-0` | T4 | 已观测异常 | test-076 r2：该服务退出并重启，是日志里最后一条内核事件。非桌面必需，建议隔离 |
| `vendor.fps_hal` | T3 | 已证可隔离 | test-076-fingerprint-absent 用 `unavailable-feature` 把 `ctl.interface_start` 指纹错误从 6113 条降到 0，证明可隔离且不阻塞 |

`boringssl_self_test32/64` 为什么高风险：它们**不在任何 class 里**（rc 无 `class` 行），只有 `reboot_on_failure`。这类服务由 init 按需执行，一旦自检失败就写 BCB 重启。它既不是 T0（不阻塞桌面），也不能随便删（删掉就没自检保护），所以列 T4 并建议**先只做「记录失败原因」的正式修复**，不要用隔离当手段。

---

## 7. VINTF 交叉索引要点

以下是人工核对出来的、会影响「隔离是否干净」的差异，不是机器穷举。

1. **allocator 有双重声明，且当前默认自启的是错的那个。**
   `etc/vintf/manifest/allocator-minigbm.xml` 声明 `android.hardware.graphics.allocator` **v2** `IAllocator/default`；
   `etc/vintf/manifest/vendor.qti.hardware.display.allocator-service.xml` 同时声明 `android.hardware.graphics.allocator` **v3/v4** 和 `vendor.qti.hardware.display.allocator` v3/v4。
   而 rc 侧 `vendor.graphics.allocator`（minigbm）是 `disabled`，`vendor.qti.hardware.display.allocator` 没有 `disabled`。
   → 若不在 test-077 里显式 `start` minigbm allocator，框架拿到的是原厂 QTI allocator，不是已验证的那套。**这是隔离 `vendor.qti.hardware.display.allocator` 之前必须先解决的选择问题**，否则会同时失去两个 allocator。

2. **`android.hardware.light` 只在 fragment 里**（`android.hardware.lights-qti.xml` 声明 `ILights/default`，AIDL）。主 manifest 没有。隔离 lights 时必须一起移除这个 fragment，否则框架会一直等 `ILights`。

3. **`mapper` 是 native HAL，不是 init 服务**：`lib64/hw/mapper.minigbm.so` + `mapper-minigbm.xml` 声明 `mapper@5.0 @5.0/minigbm`。同时 `lib/hw`、`lib64/hw` 里还有 `android.hardware.graphics.mapper@3.0-impl-qti-display.so` / `@4.0`。两套 mapper 并存，靠 `ro.hardware.egl` / gralloc 选择。

4. **XR 族在 fragment 里没有对应 rc**：`vendor.qti.hardware.qxr` 声明 `IQXR{Core,Cam,Split,Mod,Audio}Service` 5 个接口，由 `qvrservice`（服务名 `qvrd_vndr`）提供。隔离 qvrservice 必须移除 `vendor.qti.hardware.qxr-service.xml`。

5. **有声明、没有独立 rc 的包**（由别的进程/库内部提供，别去找 rc）：
   `vendor.qti.hardware.cacert`、`vendor.qti.hardware.data.latency`、`vendor.qti.hardware.mwqemadapter`、`vendor.qti.hardware.camera.postproc`（由 camera provider 提供）、`vendor.qti.ims.callinfo`、`vendor.qti.ims.factory`、`vendor.qti.imsrtpservice`（由 `imsrcsd` 提供）、`com.qualcomm.qti.uceservice`、`vendor.goodix.hardware.biometrics.fingerprint`（由 `fps_hal` 提供）。

6. **Gatekeeper 在 APEX 里**：`apex/com.android.hardware.gatekeeper.nonsecure.apex`，不在 vendor manifest。framework 的 gatekeeper 依赖它，与本树无关，但排查 keystore 问题时别在 vendor 树里找。

7. **`sharedsecret` / `secureclock` 由 keymint service 提供**（`android.hardware.security.sharedsecret-service.xml`、`secureclock-service.xml` 两个 fragment）。隔离 keymint 会连带掉这两个。

8. **`ro.hardware.egl` 不在这棵树里**：`build.prop` 写的是 `ro.hardware.egl=adreno`，而 test-077 用的是 `ro.hardware.egl=mesa`。mesa 的选择来自运行时（第一阶段 initramfs/wrapper 或 `persist.graphics.egl`），不是 vendor 树内的属性。做「固化图形栈」时必须记住这一点，否则会去改一个不在树里的值。

---

## 8. 证据缺口

| 缺口 | 影响 | 补法 |
| --- | --- | --- |
| `minijail_parse_seccomp_filters_from_fd` 无本地日志 | §6 全部标 `UNVERIFIED` | 按 §6.4 真机取证；本轮禁止真机，留给下一轮 |
| framework 侧 `compatibility_matrix.xml` 不在树内 | 无法判定 framework「强制要求」哪些 vendor HAL；T3 隔离的 VINTF 风险无法离线闭环 | 从 system 镜像取 `/system/etc/vintf/compatibility_matrix.xml` |
| Phase 600 之后的复位发起方未知 | 最小 vendor 候选只能收敛变量，不能证明「因此能到桌面」 | 现有证据里 PMIC 每次都是 Hard Reset + cold boot + PS_HOLD；test-076 各轮把复位时刻从 123 s 推到 253 s，说明与启动时序相关而非固定看门狗超时 |
| 无 `/dev/snd` | 音频 HAL 的 ALSA 路径在 test-076 r10 里 `adev_open` 返回 `-19` | 属内核/驱动侧，不在本清单范围，但会决定 `vendor.audio-hal` 是否真的「必需且可用」 |
| vendor matrix 是 `system-sdk 30` / `vendor-ndk 30` | vendor 是 Android 11 世代，跑在 SDK 36 系统上；VINTF 检查口径与实测日志可能不一致 | 与 Chief 确认是否要在最小候选里改 matrix（不建议第一轮动） |
| `import` 目标缺失 2 个：`/vendor/etc/init/hw/init.qcom.test.rc`、`/vendor/etc/init/hw/init.qti.ufs.rc` | `init.qcom.rc` 显式 `import` 了它们，但树里没有这两个文件。init 对缺失的 import **静默继续**，所以看起来只是「那些服务没定义」。若原厂 UFS/test 相关服务本该在这里，我们的服务清单就少了一整块 | 从原厂 vendor 备份或 ColorOS 的 vendor 分区取这两份文件比对；`hal-rc-audit.sh` 已把结果固定在 `rc-audit.txt` |

---

## 9. 变更记录

- **2026-11-30 · 第二版**（C 线审查修订）：
  - 解决 204 / 203 差异。根因是 `service-index.tsv` 多一行空服务名，索引行数被当成了服务数。权威口径定为 `service.unique = 203`（声明 206、重复名 3），`service-index.tsv` 与 `service-tiers.tsv` 现在都是 203 行，tier 计数合计 203。
  - 主 manifest HAL 包数 57 → **53**（第一版把 `<interface><name>` 也数进去了）；fragment 文件数 28 → **31**；`etc/init` 文件数 109+6 → **114**（递归一次，其中 106 个定义服务、8 个不含）。
  - 新增机器可校验的 stats 块与 `scripts/check-hal-stats.sh`，手改数字会直接 FAIL。
  - 新增 `hal-rc-audit.sh`，发现 2 个 `import` 目标缺失。
- **2026-11-30 · 第一版**：全量抽取 init 服务、manifest 包、fragment、`lib*/hw` 实现库、seccomp 策略；建立 T0–T4 分级；发现「崩溃集合 == 有 seccomp 策略集合」的强相关；记录 allocator 双重声明、light 只在 fragment、`ro.hardware.egl` 不在树内三个会误导隔离的坑。
