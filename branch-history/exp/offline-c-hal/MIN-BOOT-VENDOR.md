# 最小启动 vendor 候选 · TB371FC / LineageOS 23

**分支**：`exp/offline-c-hal` · **基线**：`965d0c2` · **配套**：[`HAL-INVENTORY.md`](HAL-INVENTORY.md)
**约束**：本文所有内容都是**离线候选**。没有任何真机操作、没有刷写、没有改固件分区。
**分级依据**：`HAL-INVENTORY.md` §5 全量表；`T0/T1/T2/T3/T4` 定义见其 §4。

---

## 0. 结论（一句话）

**桌面必需的是 13 个服务（T0）加上 19 个基础设施/低成本服务（T1），共 32 个；其余 171 个里第一轮只动 6 个，且这 6 个全部是无桌面职责、无自有 VINTF 声明的外围服务。**

不建议第一轮做「大扫除」。理由是实测已经证明：**卡住桌面的不是外围服务太多，而是 Phase 600 之后整机复位**（test-076 各轮把复位时刻从 123 s 一路推到 253 s，日志末段没有 panic、没有 RCU stall、没有看门狗 bark）。在这种故障形态下，一次删掉上百个服务只会让复位原因更难归因，而不会让桌面更快出现。

---

## 1. 保留清单

### 1.1 T0 · 桌面必需（13）

| 服务 | class | 为什么不能动 |
| --- | --- | --- |
| `vndservicemanager` | core | vendor servicemanager；所有 vendor HIDL/AIDL 注册的入口 |
| `vendor.keymint-default` | early_hal | `late-fs` 阶段 `wait_for_keymaster` 等它；`earlyBootEnded` 门禁 |
| `vendor.boot-hal-1-1` | early_hal | `IBootControl`；`update_verifier` 等它才放 Zygote |
| `health-hal-2-1` | hal charger | `IHealth`；BatteryService/HealthService 启动即查询 |
| `vendor.power` | hal | `IPower`；PowerManagerService 掌握启动阶段时钟 |
| `vendor.light-qti` | hal | **Phase 600 的 FATAL 就在这里**：`PhotonicModulator` 打不开 `/sys/class/backlight/panel0-backlight/brightness` |
| `vendor.hwcomposer-3` | hal animation | `IComposer` AIDL v4；SurfaceFlinger 没有它不能合成 |
| `vendor.graphics.allocator` | hal animation | minigbm `IAllocator`；SurfaceFlinger 的每块缓冲来自它 |
| `vendor.audio-hal` | hal | **Phase 550 的阻塞点**：`StartAudioService` 经 `AudioProductStrategy` 等 `IAudioPolicyService` |
| `vendor.qrtr-ns` | core | qrtr 传输；`pd-mapper`/`per_mgr`/ADSP 音频路由都走它 |
| `vendor.pd_mapper` | core | ADSP/CDSP 保护域映射 |
| `vendor.per_mgr` | core | pm-service，保护域 QMI 中转 |
| `vendor.per_proxy` | core | `init.svc.vendor.per_mgr=running` 时由 init 拉起 |

### 1.2 T1 · 保留（19）

`vendor.sensors`（`early-boot` 显式 start）、`vendor.lowi`、`vendor.rmt_storage`、`vendor.tftp_server`、`vendor.spdaemon`、`vendor.sec_nvm`、`esepmdaemon`、`vendor.qti-chg-policy-sh`、`thermal-engine`、`android.thermal-hal`、`vendor.adsprpcd`、`vendor.adsprpcd_audiopd`、`vendor.cdsprpcd`、`vendor.usb-hal-1-2`、`vendor.memtrack-hal-1-0`、`vendor.atrace-hal-1-0`、`vendor.drm-clearkey-hal-1-3`、`vendor.qti.hardware.display.allocator`、`charger`。

保留理由分三类：

1. **`core` class**（qrtr-ns、pd_mapper、per_mgr、rmt_storage、tftp_server、spdaemon、sec_nvm、esepmdaemon）—— `core` 是最早一批，动它等于改启动骨架，收益为零。
2. **热/电源保护**（`thermal-engine`、`android.thermal-hal`、`vendor.qti-chg-policy-sh`）—— 去掉不会让桌面更快出现，但会让过热/充电行为失去保护，属于「删了只有坏处」。
3. **与本轮故障可能相关但未验证**（`vendor.adsprpcd*`、`vendor.cdsprpcd`、`vendor.usb-hal-1-2`）—— 音频 HAL 的 `adev_open` 返回 `-19`，ADSP RPC 在链上，第一轮不动以免混淆变量。

> `vendor.qti.hardware.display.allocator` 单独说明：它**不是**桌面必需（minigbm allocator 才是已验收的那个），但它当前是唯一没有 `disabled` 的 allocator，所以 `hal` class 起来时先跑的是它。第一轮保留，见 §5 的「正式修复」。

---

## 2. 隔离清单

### 2.1 Stage-1（本轮候选，6 个服务 / 6 个 rc 文件）

名单文件：`configs/tb371fc-min-boot-min-a.list`。生成器只认这个文件，服务名不写在脚本里。

| 服务 | rc | 类别 | 判断依据 |
| --- | --- | --- | --- |
| `wfdhdcphalservice` | `android.hardware.drm@1.1-service.wfdhdcp.rc` | T2 | WFD HDCP，投屏专用；rc 无 `interface`，框架不知道它存在 |
| `wfdvndservice` | `wfdvndservice.rc` | T2 | 同上 |
| `wifidisplayhalservice` | `com.qualcomm.qti.wifidisplayhal@1.0-service.rc` | T2 | 投屏；会话接口在 fragment 里，属 Stage-2 的连带项 |
| `sxrd` | `sxrd.rc` | T2 | XR；`late_start` |
| `qvrd_vndr` | `qvrd_vndr.rc` | T2 | XR；`/vendor/bin/hw/qvrservice` |
| `display-color-hal-1-0` | `vendor.display.color@1.0-service.rc` | T4→按 T2 处理 | test-076 r2 实测它退出并重启，是日志里最后一条内核事件 |

选这 6 个的理由：**5 个落在 §6 的 seccomp 策略崩溃家族里**（WFD×2 + wifidisplay + XR×2），第 6 个有实测异常；6 个全部不参与桌面链，且除 wifidisplay 外都没有自有 VINTF 声明。这是一次「用最小改动去掉最可能的噪声源」的实验，不是清理。

### 2.2 Stage-2（诊断用，10 个服务，**不建议直接当候选**）

`qspmhal`、`vendor.dspservice`、`vendor.bluetooth-1-0-qti`、`vendor.wifi_hal_legacy`、`wpa_supplicant`、`hostapd`、`vendor.camera-provider-2-4`、`vendor.sensors-hal-2-0-multihal`、`vendor.sensors`、`vendor.qti.vibrator`。

用途只有一个：**把日志面收敛到桌面路径**，看复位是否还在。副作用明确且已知：

- 这些都是 **VINTF 声明的 HAL**，只删 rc 不动 manifest，框架会转成 `ctl.interface_start` 重试风暴（指纹那轮实测 6,113 条）。
- `vendor.sensors` 是 `early-boot` 里显式 `start` 的，删定义才有效。
- 删掉 `vendor.qti.vibrator`/`vendor.sensors-hal` 后 `dumpsys` 会报缺失，但不会阻塞启动。

---

## 3. 隔离机制：三种手段与适用边界

这一节是最容易做错的地方，先写清楚。

### 手段 A · 构建期 rc 块级删除（本轮候选用的）

从目标 rc 文件里**只删掉名单指定的 `service` 块**，原地留一行 marker 注释；文件其余部分逐字节不动。

第一版这里做错了：当时把整个 rc 文件换成纯注释 stub，等于连带删掉了文件里的 `on` 触发器。实际数据里这不是假设——`qvrd_vndr.rc` 在 `on post-fs-data` 里 `mkdir /data/vendor/qvr`、在 `on boot` 里 `chown ... vblankoffdelay`，`sxrd.rc` 在 `on post-fs-data` 里 `mkdir /data/vendor/sxr`。整文件替换把这四条动作一起删了，而它们和「隔离 XR 服务」没有任何关系。现在由 `scripts/remove-rc-service.py` 按块结构处理，`scripts/check-rc-semantics.py` 逐行证明「除了被点名的 service 块，其他一个字节都没动」。

- 为什么不是「加 `disabled`」：init 对**显式 `start <name>`** 会忽略 `disabled`。`vendor.sensors` 就是被 `init.target.rc` 显式 `start` 的。删定义是唯一对所有拉起路径都生效的写法。
- 为什么不是「正则批量删」：rc 是块结构，`on` 块尾部的空行和注释归属下一个关键字之前，用正则按行删很容易把相邻块的行一起带走。按块解析 + 语义自测才可证。
- 边界：**只在构建镜像时生效**。init 在第一阶段就把 `/vendor/etc/init/*.rc` 全部解析完了，运行时再 bind mount 一个 rc 过去，对已定义的服务毫无作用。这条必须写死，否则会做出「以为隔离了其实没有」的实验。
- 附带代价：被删服务会让 init 里针对它的 `start`/`enable` 变成「service not found」告警。非致命，但会出现在日志里，别误判为新故障。

### 手段 B · 运行时 `ctl.stop`（只能诊断）

```sh
setprop ctl.stop vendor.dspservice    # 停
setprop ctl.start vendor.dspservice   # 回
```

- 适用：验证「停掉它之后复位是否消失」这种单变量问题。
- 边界：**非 `disabled` 的服务会被 init 按 `onrestart` 或 class 逻辑拉回来**；`oneshot` 的停掉就没了；有 `onrestart restart audioserver` 这类联动的服务（`vendor.audio-hal`）会连带重启别的进程。所以它只能做诊断，不能当修复。

### 手段 C · feature XML / VINTF fragment 处理（T3 必需）

test-076-fingerprint-absent 已经验证过：把 vendor 的指纹 feature XML 换成 `unavailable-feature`，`has-feature` 返回 false，`ctl.interface_start` 错误从 6,113 条降到 0，且框架照常走到 Phase 600。

- 适用：框架**主动查询**的能力（feature、package）。
- 边界：对「框架按 manifest 声明去等 HAL」的情况，要动的是 `etc/vintf/manifest/*.xml`，不是 feature。两者不要混。

---

## 4. 逐项可逆方案

### 4.1 构建期（推荐主路径）

候选由**名单**驱动：`configs/tb371fc-min-boot-min-a.list`（每行 `服务名<TAB>rc 路径`）。生成器不内置任何服务名，换名单就换候选。

候选目录结构（由 `scripts/gen-min-boot-overlay.sh` 生成）：

```
overlay/etc/init/<被编辑的 rc>     只删目标 service 块，其余逐字节保留，原地留一行 marker
backup/etc/init/<同名 rc>          原始文件，字节一致
replaced-files.tsv                 服务名 / 路径 / 原始 sha256 / 字节数 / 删除行数 / 文件里仍保留的服务
revert.sh                          恢复 + 逐文件校验 sha256
SHA256SUMS                         全部产物哈希
README.md                          应用与回退说明
```

| 步骤 | 命令 | 校验 |
| --- | --- | --- |
| 生成候选 | `bash scripts/gen-min-boot-overlay.sh --tree <tree> --list configs/tb371fc-min-boot-min-a.list --out <dir>` | 逐条校验名单里的服务确实在该 rc 里声明；只删这些 `service` 块，同文件其余服务保留 |
| 应用（到树的副本） | `cp -a <tree> /var/tmp/vendor-min-a && cp -a overlay/etc /var/tmp/vendor-min-a/` | `diff -r` 只应出现 6 个 rc 的差异 |
| 回退 | `./revert.sh /var/tmp/vendor-min-a` | 每行打印 `sha256 OK`，与 `replaced-files.tsv` 比对 |
| 镜像级回退 | 重刷上一版 vendor raw（`vendor-074.raw` 或 test-077 的 `vendor-graphics-v1.raw`） | 与 test-077 的既有回退路径一致，不新增流程 |

一条命令跑完全部离线验证：

```sh
bash scripts/test-min-boot-candidate.sh
```

六个阶段，全在 `/var/tmp` 里做，vendor 树只读，不碰真机：

1. **统计一致性** —— `HAL-INVENTORY.md` 里的 203/206/3 等数字必须与树当前状态一致（21 个键逐一比对），派生表行数必须都等于 `service.unique`。
2. **生成** —— 从名单生成 overlay/backup 到 scratch。
3. **结构** —— overlay、backup、`replaced-files.tsv` 三者的路径集合必须一致；backup 的 sha256 与字节数必须等于树原文件；overlay 的字节数必须与清单一致；overlay **不能与原文件相同**；每个 overlay 必须留下 marker。
4. **语义** —— 逐个文件由 `check-rc-semantics.py` 证明：目标 service 不再定义；其他 service 块逐字节保留；所有 `on` 块逐字节保留且顺序不变；所有 `import` 行保留；被删块之外**每一行原样存活**（逐行序列比对，不是抽样）；另加 `configs/tb371fc-min-boot-preserve.tsv` 里的人工审核清单，逐条断言「这条动作还在」。
5. **rc 语法** —— overlay 与原始文件都要通过结构检查（`^on/service/import` 在行首、缩进命令必须属于某个块、service 必须带路径、同名不重复、无 CRLF/BOM/NUL）。这是静态检查，**不是 init 的真解析**——vendor 树里没有 `/system/bin/init` 可调用。
6. **往返** —— 把整棵 `etc/`（115 个 rc，含 `ueventd.rc`）搬到临时目录 → 应用 overlay → 回退 → 整棵 rc 树的 sha256 必须与套用前一致，且逐文件等于树原值。

当前结果：**PASS，29 项检查 0 失败**。其中 qvrd_vndr.rc 10 项、sxrd.rc 9 项语义检查全过。

反向测试（`bash scripts/test-min-boot-negative.sh`，5 项全过）证明这套测试不是走过场：

- 名单写一个 rc 里不存在的服务 → 生成器 `refuse: ... does not declare [...]`；
- 删掉 overlay 里的 `on boot -> chown ... vblankoffdelay` → 语义阶段报 `all 2 on-block(s) preserved ...` FAIL；
- overlay 与原文件完全一致 → 结构阶段报 `overlay is identical to the original, nothing was isolated`；
- 删掉一个 backup 文件 → `backup rc count 5 != 6`；
- 目标 service 仍被定义（伪造 marker）→ 语义阶段报 `service sxrd is no longer defined` FAIL。

### 4.2 运行时（仅诊断）

| 目标 | 停 | 回 | 风险 |
| --- | --- | --- | --- |
| WFD/XR 五件 | `setprop ctl.stop <name>` | `setprop ctl.start <name>` | 低；`late_start`/`main`，无联动 |
| `display-color-hal-1-0` | `setprop ctl.stop display-color-hal-1-0` | `setprop ctl.start ...` | 低 |
| `qspmhal` / `vendor.dspservice` | 同上 | 同上 | 中；ADSP 路径可能被音频依赖 |
| 指纹（已证） | bind mount feature XML 为 `unavailable-feature` | 卸载 bind mount | 低；test-076 已验证 |
| 背光节点（已证） | 临时映射到同一 inode | 卸载 | 仅诊断；正式修复见 §5 |

---

## 5. 诊断性绕过 vs 正式修复

这张表是本轮的红线：**左边的东西一旦被当成结论，下一轮就会在错的基线上继续**。

| 现状 | 性质 | 正式修复方向 |
| --- | --- | --- |
| 把 vendor 的 `audio.primary.default.so` 单文件 bind 到 Kona 原路径，让 `StartAudioService` 通过 | **诊断性绕过**（test-076-audio-stub 已明确标注） | 让 `audio.primary.kona.so` 能在我们的内核上打开设备：`/dev/snd` 缺失 + `adev_open` 返回 `-19` 是根因，属内核/驱动侧 |
| 把 KTZ8866 的 `brightness` 临时映射到 `panel0-backlight` inode，再改 `0664 root:system` | **诊断性绕过** | 二选一：(a) 让 lights HAL 认 DT compatible `lenovo,tb371fc-ktz8866` / 驱动名 `tb371fc-ktz8866`；(b) 在 sysfs 层提供 `panel0-backlight` 别名。都要过 Unix 权限 + SELinux 两道 |
| 给 RAM loop 的 `/dev/block/loop*` 授 `0660 root:system` 让 `PersistentDataBlockService` 过 Phase 500 | **诊断性绕过**（易失 loop 是试验环境产物） | 真机上让 PDB 指向真实可写块设备，或明确 PDB 在无 data 分区时的降级策略 |
| 把指纹 feature 改成 `unavailable-feature` | **可接受的最小化**（不是绕过：设备确实没有可用指纹） | 若要保留指纹，需移植 goodix HAL 到 SDK 36；否则这个改动应固化进候选并写进发布说明 |
| 用 `ro.hardware.egl=mesa` 走 Mesa FD650 | **正式路线**（已通过 SHA-256 与 SELinux 标签核对） | 固化到运行时属性来源；注意这个值**不在 vendor 树内**（`build.prop` 写的是 `adreno`） |
| `persist.graphics.egl` 空值 + `vendor.minigbm.debug=nocompression` | **正式路线** | 同上 |
| 隔离本轮的 6 个外围服务 | **可接受的最小化**，前提是 Stage-1 单独跑一轮并记录 | 不是修复；如果复位消失，说明噪声源在它们中间，仍需定位到具体那个 |
| 删 `vendor.qti.hardware.display.allocator` 让 minigbm 独占 allocator | **未验证** | 见 §7 第 1 条：两个 allocator 都声明 `android.hardware.graphics.allocator`，先确认框架选哪个，再决定删谁 |

---

## 6. 打包（只生成候选，不执行刷写）

```sh
# 1. 生成候选（只写 --out，不碰 vendor 树）
bash scripts/gen-min-boot-overlay.sh \
     --tree /var/tmp/tb371fc-los23-local-20261128/minigbm-transport/tree \
     --list configs/tb371fc-min-boot-min-a.list \
     --out /var/tmp/tb371fc-min-boot-candidate-min-a

# 2. 一条命令跑完全部离线验证（统计 / 生成 / 结构 / rc 语法 / 往返）
bash scripts/test-min-boot-candidate.sh

# 3. 反向测试：证明上面那套测试真的会失败
bash scripts/test-min-boot-negative.sh

# 4. 打包成 vendor raw：沿用 test-077 既有流水线
#    （本脚本不重复实现 mkfs.erofs/封包，避免和 077 的镜像清单分叉）
```

本轮**没有**生成可刷写的 vendor raw，也**没有**执行任何 `fastboot`/`adb` 命令。`scripts/gen-min-boot-overlay.sh` 只产出 overlay + 备份 + 回退脚本。

---

## 7. 验收判据

按顺序，前一条不过就不看后一条：

1. **镜像级**：新 vendor raw 的 SHA-256 与 `replaced-files.tsv` 一致；`revert.sh` 在副本上全部 `sha256 OK`。
2. **VINTF 无新增错误**：`logcat -b all -d | grep -i vintf` 里不得出现新的 `compatibility` 失败；`getprop | grep init.svc.` 里被隔离的服务应为 `stopped` 或不存在，且**没有** `ctl.interface_start` 针对它们的重试。
3. **启动阶段**：必须复现 test-076 的 Phase 500 → 550 → 600，且 `StartAudioService` 与 `Phase_600` 的耗时不得退化。
4. **复位**：记录最后一次成功 `watchdog_ping` 的 uptime 与内核日志末条 uptime。**只有当末条 uptime 显著超过 253.7 s（test-076 的最好记录）才算 Stage-1 有效**；否则结论只能是「这 6 个不是主因」。
5. **桌面**：`getprop sys.boot_completed` == 1，且 SystemUI 进程存活。

第 4 条要特别强调：**判据不是「有没有复位」，而是「复位点有没有后移」**。当前证据下这是唯一可量化的信号。

---

## 8. 回退

| 层级 | 操作 | 说明 |
| --- | --- | --- |
| 文件级 | `./revert.sh <tree-copy>` | 逐文件 sha256 校验，已自测 |
| 镜像级 | 重刷上一版 vendor raw | 与 test-077 一致：`vendor-074.raw` / `vendor-graphics-v1.raw` |
| 分区级 | 仅 `recovery_a` | 沿用既有授权范围；本候选不引入新的分区写入 |
| 属性级 | `setprop ctl.start <name>` / 卸载 bind mount | 运行时诊断的回退 |

---

## 9. 未解决阻塞（按对桌面的影响排序）

1. **Phase 600 之后整机复位，发起方未知。** 每轮都是 PMIC Hard Reset + cold boot + PS_HOLD，内核日志末段无 panic / RCU stall / 看门狗 bark。复位时刻随时序后移（123 s → 253 s），说明与启动进度相关而不是固定超时。本候选能收敛噪声，但不能证明能消除复位。
2. **`vendor.light-qti` 是 Phase 600 的确定性故障点。** 现在靠临时 sysfs 映射 + 权限绕过，属诊断手段。正式修复（DT compatible 或 sysfs 别名）未做。
3. **`vendor.audio-hal` 的根因在内核侧**（`/dev/snd` 缺失、`adev_open` `-19`），当前靠 bind 32 位 `audio.primary.default.so` 绕过。
4. **allocator 选择未闭环**：minigbm（`disabled`）与 QTI（无 `disabled`）同时声明 `android.hardware.graphics.allocator`，框架实际选谁没有实机确认。
5. **`boringssl_self_test32/64_vendor` 带 `reboot_on_failure`**，是尚未排除的复位候选。删它不算修复（会失去自检保护），正确做法是让它自检通过或把失败原因打出来。
6. **`minijail_parse_seccomp_filters_from_fd` 在本工作区无日志**（详见 `HAL-INVENTORY.md` §6.1）。§6.2 的「崩溃集合 == 有 seccomp 策略集合」是离线强相关，需要一次真机取证才能定案。

---

## 10. 变更记录

- **2026-11-30 · 第三版**（第二轮审查修订：rc 替换语义）：
  - **修正整文件替换丢动作的问题**。第一版把目标 rc 整体换成注释 stub，连带删掉了 `qvrd_vndr.rc` 的 `on post-fs-data -> mkdir /data/vendor/qvr 0770 system system`、`on boot -> chown system system /sys/module/drm/parameters/vblankoffdelay`，以及 `sxrd.rc` 的 `on post-fs-data -> mkdir /data/vendor/sxr 0770 system system`。
  - 改为块级删除：`scripts/remove-rc-service.py` 只删名单里的 `service` 块并原地留一行 marker，文件其余部分逐字节保留。不再有「文件内服务数必须等于名单数」的限制——同文件的其他 service 现在是被**保留**而不是被拒绝。
  - 新增 `scripts/check-rc-semantics.py`：逐行序列比对证明「被删块之外每一行原样存活」，并断言其他 service、全部 `on` 块、全部 `import` 仍在。
  - 新增 `configs/tb371fc-min-boot-preserve.tsv`：qvrd/sxrd 三条必须保留的动作，人工审核后机器校验。
  - harness 从五阶段扩到六阶段，检查项 20 → **29**，0 失败；反向测试 4 → **5** 项。
  - `replaced-files.tsv` 增加两列：删除行数、同文件保留的服务。
- **2026-11-30 · 第二版**（C 线审查修订）：
  - 服务总数口径改为 **203 个唯一服务 / 206 条声明 / 3 个重名**（第一版误用索引行数 204），§0 的「其余 171 个」随之修正。
  - 候选改为**名单驱动**：`configs/tb371fc-min-boot-min-a.list`、`configs/tb371fc-min-boot-min-b.list`；生成器 `scripts/gen-min-boot-overlay.sh` 不再内置服务名。
  - 新增 `scripts/check-init-rc.py`（rc 静态语法检查）、`scripts/check-hal-stats.sh`（文档数字与树一致性）。
  - `scripts/test-min-boot-candidate.sh` 重写为一条命令 PASS/FAIL harness，新增 `--candidate` 用于校验已有候选目录。
  - 新增 `scripts/test-min-boot-negative.sh`。
- **2026-11-30 · 第一版**：首版最小启动候选与分类。
