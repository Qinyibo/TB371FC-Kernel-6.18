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

