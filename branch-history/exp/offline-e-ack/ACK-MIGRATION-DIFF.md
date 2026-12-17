# ACK 6.18 迁移差异与风险清单（第一轮）

2026-11-30 · 分支 `exp/offline-e-ack` · 基线 `965d0c2` · 只读离线审计，未构建完整内核、未接触真机

本文回答三个问题：Linux stable 6.18.64 与官方 Android Common Kernel（ACK）6.18 差在哪、TB371FC 的板级补丁能不能直接叠、和 `exp/android17-6.18-lts-merge` 已做的工作如何分工。所有结论都带来源（源码路径、配置行或本轮探针产物）。

## 结论

- 基线取 `kernel/common` 的 `android17-6.18-lts`（`c22205f6c5bc5c483d45ffd8d39340a505976a2a`，`6.18.65`），与 `origin/exp/android17-6.18-lts-merge` 分支 `docs/PORTING/44-2026-11-30-ANDROID17-LTS-MERGE.md` 的选择一致（该文件不在本工作树，需从该分支读取）；AOSP 已做完 6.18.40–65 的合并，板级补丁直接叠。
- **板级补丁层面几乎是平移**：按构建脚本顺序实测 25 个补丁，ACK 6.18.65 上的结果与 stable 6.18.64 逐条相同，**没有一处 ACK 特有的套用失败**。差异集中在三处：内核配置（Android 专用接口）、KMI/模块 ABI、以及 076 的 memfd-ashmem C shim 与官方 Rust ashmem 的实现互斥。
- **最大风险是 SELinux 与 Rust 工具链**：stable 侧当前是 `DEFAULT_SECURITY_DAC`、LSM 列表里没有 selinux；ACK 的默认 LSM 串含 `selinux`，迁过去就等于把 SELinux 打开，Android 16/17 用户态必须先有可用策略。ACK 的 ashmem 是 Rust 实现（`depends on SHMEM && RUST`），要引入 rustc 1.7x + bindgen；或者放弃官方 ashmem、继续用自建 C shim，但那要改 `mm/memfd.c`（见下）。

## 基线与引用

| 角色 | 引用 | 提交 | 版本 |
| --- | --- | --- | --- |
| 当前构建基线 | Linux Stable `v6.18.64` | `fd7cfd3`（标签对象 `084d543c`） | `6.18.64` |
| 本地 stable 构建树 | `/var/tmp/tb371fc-evolution-6.18.64/source` | 无 `.git` | `Makefile` 读到 `SUBLEVEL = 64` |
| 当前有效配置 | `/var/tmp/tb371fc-los23-local-20261128/kernel-memfd-ashmem-r1/out/.config`（076 构建） | — | `CONFIG_LOCALVERSION="-tb371fc-android16-firststage"` |
| 迁移目标 | `kernel/common` `android17-6.18-lts` | `c22205f6c5bc5c483d45ffd8d39340a505976a2a` | `6.18.65` |
| ACK 官方配置 | `arch/arm64/configs/gki_defconfig` @ `c22205f` | — | 取默认值处见下 |
| KMI 符号表 | `gki/aarch64/abi.stg` | — | `491,536 → 488,520` 行（6.18.39 → 6.18.65） |

本轮没有完整 ACK 树：从 `codeload` 取 `c22205f` 归档两次都在 103.5 MB 处被断开（`tar` 报 truncated），因此**没有跑真正的 `olddefconfig` 对比**。替代做法是逐文件从 `raw.githubusercontent.com/aosp-mirror/kernel_common@c22205f` 取需要判定的上游文件、并对 25 个补丁做真实 `git apply --check`；配置差异用 `gki_defconfig` 与 076 有效配置逐符号对照。原始数据在 [`evidence/ack/2026-11-30-config-symbols.tsv`](evidence/ack/2026-11-30-config-symbols.tsv) 与 [`evidence/ack/2026-11-30-patchcheck/`](evidence/ack/2026-11-30-patchcheck/)。

## 一、内核配置与 Android 专用接口

`gki_defconfig` 是 defconfig，**没写出来的项取 Kconfig 默认值，不等于关闭**；只有明确写 `=y/=m` 或 `is not set` 的才算结论。

| 项 | stable 6.18.64（076 有效配置） | ACK 6.18（gki_defconfig / 源码） | 来源 | 能不能直接用 |
| --- | --- | --- | --- | --- |
| binder 核心 | `ANDROID_BINDER_IPC=y`、`ANDROID_BINDERFS=y`、`ANDROID_BINDER_DEVICES="binder,hwbinder,vndbinder"` | 同名三项相同；`ANDROID_BINDER_IPC_RUST=m`（该选项上游 6.18.64 也有，`drivers/android/Kconfig:17-20`，只是我们没开） | `drivers/android/Kconfig` @ `c22205f`；`/var/tmp/tb371fc-evolution-6.18.64/source/drivers/android/Kconfig:17-20`；076 `.config` | **能直接用**。C binder 路径两边一致；Rust binder 是可选项，不启用不影响启动 |
| Android vendor hook | 无该符号（mainline 无） | `ANDROID_VENDOR_HOOKS=y`、`ANDROID_WRAPFD=y`、`ANDROID_DEBUG_KINFO=y` | `gki_defconfig` @ `c22205f` | ACK 自带，板级补丁不依赖它；厂商模块若用了 ACK hook 才有意义 |
| ashmem | **不存在** `CONFIG_ASHMEM`，树里没有 `drivers/staging/android/` | `ASHMEM=y`，Rust 实现；`config ASHMEM` 依赖 `SHMEM && RUST` | `drivers/staging/android/Kconfig:2-4`、`Makefile:4`、`mm/shmem.c:96-97,5352-5377` | **需改**：迁移后用官方 Rust ashmem，前提是 `CONFIG_RUST=y` 且工具链就绪 |
| memfd / ashmem 兼容层 | 自建 `CONFIG_MEMFD_ASHMEM_SHIM=y`（`mm/memfd-ashmem-shim.c`，非 upstream） | **没有该 Kconfig**（`mm/Kconfig` @ `c22205f` 无 `MEMFD_ASHMEM_SHIM`），但 `mm/Makefile` 仍残留 `obj-$(CONFIG_MEMFD_ASHMEM_SHIM) += memfd-ashmem-shim.o` | 上述两文件；076 `.config`；`origin/exp/android17-6.18-lts-merge` 的 `docs/PORTING/2026-11-30-grok-ack-ashmem/ACK-ASHMEM-AUDIT.md` | **需改**：`los23-ack-memfd-ashmem.patch` 不能直接套。ACK 的 `mm/memfd.c:481` 对所有非 hugetlb memfd 无条件置 `SHMEM_FL_MEMFD`，我们的 shim 只在开关打开时置位，直接叠加会出现双份标记/重复入口 |
| 普通 tmpfs 拒绝语义 | 无 `SHMEM_FL_MEMFD` 即 `-ENOTTY` | 同（`mm/shmem.c:5352-5358` 先判标志） | `mm/shmem.c`、`include/linux/shmem_fs.h:56`（`SHMEM_FL_MEMFD 0x40000000`，两边同值） | **能直接用**，语义一致 |
| dma-heap | `DMABUF_HEAPS=y`、`DMABUF_HEAPS_SYSTEM=y`、`DMABUF_HEAPS_CMA=n` | `DMABUF_HEAPS=y`；`DMABUF_HEAPS_SYSTEM` **未在 gki_defconfig 中启用**（该选项无默认值），CMA 同样未启用 | `drivers/dma-buf/heaps/Kconfig` @ `c22205f`；`gki_defconfig` | **需配**：迁移后要显式打开 system heap，否则 `system:graphics` 分配失败（对照 test-073 的结论）；CMA heap 视是否要 reserved 区再定 |
| pstore | `PSTORE=y`、`PSTORE_RAM=y`、`PSTORE_CONSOLE=y`、`PSTORE_PMSG=n` | 同名三项相同，`PSTORE_PMSG=y` | `fs/pstore/Kconfig` @ `c22205f`；076 `.config` | **能直接用**；ramoops DT 与 041/042 实测结论不变（Hard Reset 跨次不保留） |
| watchdog | `WATCHDOG=y`、`WATCHDOG_CORE=y`、`WATCHDOG_NOWAYOUT=y`、`WATCHDOG_HANDLE_BOOT_ENABLED=y`、`WATCHDOG_OPEN_TIMEOUT=0`、`HARDLOCKUP_DETECTOR` 关；`DPM_WATCHDOG` 上游已有但未开（`kernel/power/Kconfig`） | `WATCHDOG=y`、`HARDLOCKUP_DETECTOR=y`、`HARDLOCKUP_DETECTOR_PREFER_BUDDY=y`、`DPM_WATCHDOG=y`（25 s / 警告 10 s）、`WQ_WATCHDOG=y` | `gki_defconfig`；stable 树 `kernel/power/Kconfig`（`DPM_WATCHDOG` 为上游选项） | **能直接用但行为不同**：ACK 打开了 suspend/resume watchdog 与 buddy 优先的 hardlockup。与 Android `watchdogd` 的 30 s 硬超时交互要重测（对照 047/049 的 pretimeout 结论） |
| LSM / SELinux | `SECURITY_SELINUX=y`，但 `DEFAULT_SECURITY_DAC=y`、`CONFIG_LSM="landlock,lockdown,yama,loadpin,safesetid,ipe,bpf"` —— **运行时不启用 selinux** | `SECURITY_SELINUX=y`；`security/Kconfig` 的 choice 默认 `DEFAULT_SECURITY_SELINUX if SECURITY_SELINUX`，gki 未覆盖，因此 LSM 串为 `"...,safesetid,selinux,smack,tomoyo,apparmor,ipe,bpf"` —— **selinux 真正参与初始化** | `security/Kconfig`（`choice` 与 `config LSM` 默认值）@ `c22205f`；076 `.config` | **必须改准备**：迁过去 SELinux 会真正生效，`init`/`system_server` 没有策略就是负面启动证据。这是本轮**最大风险** |
| 模块签名 / BTF | `MODULE_SIG` 关、无 `DEBUG_INFO_BTF` | `MODULE_SIG=y`（SHA1）、`DEBUG_INFO_BTF=y` | `gki_defconfig` | **需配**：自编模块要么签名、要么关掉；BTF 需要 pahole，工具链要补齐 |
| RUST | `RUSTC_VERSION=0`，无 `CONFIG_RUST` | `RUST=y`（ashmem、binder Rust 都依赖它） | `gki_defconfig`；076 `.config` | **需加**：引入 rustc/bindgen；否则只能放弃官方 ashmem 走 C 回退（与上表一行冲突，需二者择一） |
| zram | `ZRAM=y`，`LZO-RLE`，`ZRAM_ANDROID_IOCTL` 无 | `ZRAM=m`、`ZRAM_ANDROID_IOCTL=y` | `gki_defconfig` | **能直接用**，但 `m` 要在 ramdisk 里带上，或改 `y` |
| KMI / 模块版本 | `MODVERSIONS=y`（无 KMI 裁剪） | `MODVERSIONS=y`；KMI 由 `gki/aarch64/abi.stg` + Kleaf/Bazel 的 `trim_nonlisted_kmi` 定义 | `gki_defconfig`；`origin/exp/android17-6.18-lts-merge` 的 `evidence/android/2026-11-30-android17-lts-baseline.md` | 用 `make` 构建不走裁剪，但**模块必须重编**，见第二节 |

## 二、KMI 与模块 ABI

- `gki/aarch64/abi.stg` 在 6.18.39 → 6.18.65 之间从 491,536 行变为 488,520 行，`abi.stg.allowed_breaks` 未变（merge 分支已核对）。行数变化本身就说明存在符号增删，**不要假设旧模块能装**。
- 我们的构建是 `make` + 自定义 config，不经过 Kleaf，因此不会生成/裁剪 KMI 视图；模块的实际约束是 `vermagic` + `modversions` CRC。换基线后 in-tree 模块（sdhci-msm、ktz8866、nt36523 等）随树重编即可，**旧的 8 个 4.19 厂商模块仍然阻塞**（见 [09-BLOCKERS.md](docs/PORTING/09-BLOCKERS.md)），本轮没有新证据能推翻。
- 结论：KMI 不是本轮直接阻塞项，但"拿 ACK 内核 + 原 4.19 模块"这条路不成立；Android 17 用户态要按新 KMI 重编/替换。

## 三、板级补丁兼容性表

方法：把每个补丁触及的上游文件按 `c22205f`（ACK）与 `v6.18.64`（stable）分别取原文件，放进临时树，按 `scripts/build-tb371fc-linux618-source.sh` 的顺序做真实 `git apply`。同一顺序在 stable 文件上重跑作为对照。原始结果：[`combined-order.csv`](evidence/ack/2026-11-30-patchcheck/combined-order.csv)、[`combined-order-stable.csv`](evidence/ack/2026-11-30-patchcheck/combined-order-stable.csv)。

| 子系统 | 补丁 | ACK 6.18.65 结果 | stable 6.18.64 对照 | 判定 |
| --- | --- | --- | --- | --- |
| 板级 DTS 基础 | `patches/platform/0001-0006`（6 个：qcom.yaml 登记、smoke DTS、UFS 拓扑、sd redriver 绑定与 sdhci-msm 排序、SDCC2 拓扑） | 6/6 通过 | 6/6 通过 | **能直接用**（与 merge 分支在真实 6.18.65 树上的 6/6 一致） |
| UFS | `platform/0003` 拓扑 + `diagnostic/0003`（`ufs-qcom.c` 探针前解断言） | 通过；`drivers/ufs/host/ufs-qcom.c` 与 6.18.64 有差异，但补丁 hunk 未落在差异区 | 通过 | **能直接用**；首次编译后仍需真机确认六 LUN 枚举（23 的 v37 结论不变） |
| GPIO / PDC | `prototype/0003`（QCA6390/WLAN 的 tlmm 20）、`diagnostic/0004`（`interrupts-extended = <&pdc 1 IRQ_TYPE_EDGE_RISING>` + tlmm 段）、`display/0006`（tlmm 33/54/77/78 背光使能、tlmm 69 复位） | 补丁本体上下文与 stable 相同；`0004` 只在 Makefile 顺序处失败（见注） | 完全相同 | **能直接用**；PDC 唤醒源仍 `UNKNOWN`（09-BLOCKERS 的 `<40 4>` 结论），与 ACK 无关，别混因 |
| 显示 | `display/0001-0006`（nt36523 面板变体、DSI PHY、ktz8866 背光、native-display DTS） | 0001–0006 全部通过 | 全部通过 | **能直接用** |
| 显示（DPU 宽度） | `display/0007`（压缩 DSI 宽度向上取整，`dpu_encoder_phys_vid.c:133`） | 失败：`patch does not apply` | **同样失败** | **需改**：补丁需要按当前树重定上下文，不是 ACK 特有；上游 6.18.64→6.18.65 该文件有改动 |
| 触控 | `touch/0001`（nt36523 加固 SPI 驱动，新增 6 个文件 + Kconfig/Makefile） | 通过（新目录 6 个文件在 ACK 中均不存在，路径可用） | 通过 | **能直接用**；I2C/SPI 地址与中断线仍需真机核 |
| 音频 | 无补丁（4×TFA9894 / primary TDM / I2C 0x34–0x37 只存在于 6.12 参考与规划文档） | 不存在可套补丁 | 同 | **缺失**：ACK 上要新建板级 DT（TDM、四个 TFA 节点）、重编 `snd-soc-tfa98xx`/`snd-soc-sm8250`，再谈 Android Audio HAL |
| 外围 | `peripherals/0001`（hid-i2c wake gpio）、`0003`（mm8013 pack id）、`0005`（PS5169 redriver） | 3/3 通过；`mm8013.c` 与 6.18.64 有差异，hunk 匹配 | 3/3 通过 | **能直接用**，编译后复核 mm8013 差异行 |
| 恢复 / kexec | `diagnostic/0002`（head.S 入口帧缓冲） | 通过 | 通过 | **能直接用** |
| 恢复（辅助） | `recovery/0001`（分离 kexec reset helper） | 未纳入：依赖 `arch/arm64/kernel/cpu-reset.h`，ACK 与 stable upstream 都没有该文件 | 同 | **需改**：该补丁属于 iQOO/R108 系列的自建文件，需连同其前置文件一起带入或重写 |

注：`diagnostic/0001` 与 `0004` 的失败点在 `arch/arm64/boot/dts/qcom/Makefile`（同一位置在 stable 文件上同样失败），是补丁串的顺序依赖（`prototype` 已先插入 `sm8250-lenovo-tb371fc-usb2.dtb` 行），真实构建脚本对这两条另有处理（CRLF 归一与条件分支）。**这类失败与 ACK 无关**，判定以 stable 对照列为准。

## 四、与 `exp/android17-6.18-lts-merge` 的对接

已经做完、本轮不重复：

- 基线选择与两条路线实测对比（自合 `v6.18.64` 得 143 文件/352 块冲突；改取 lts 分支冲突为 0），钉在 `c22205f`（`6.18.65`）。
- 两份 lock manifest（`manifests/android17-6.18-lts.lock.xml` 58 项，`android17-6.18.lock.xml` 对照），逐项 58/58 可解析。
- 六个 `patches/platform` 补丁在真实 6.18.65 树按序实套；静态 DTS 核对（include 图、`&label`、绑定登记、Makefile 目标）。
- 云端 GitHub Actions：`Image`（50,498,048 B，`a1d5f295…`）、`DTB`（109,907 B，`ad226ebc…`）、`vmlinux`、`sdhci-msm.o` 全部编出；两次运行 DTB 相同；`dt_binding_check` 通过。
- 上游同步脚本与工作流（手动 `workflow_dispatch`）。

它标注"未做"、本轮补上的：

1. **配置符号级差异**（本文第一节，含 binder/ashmem/memfd/dma-heap/pstore/watchdog/LSM 的可执行判定）。
2. **Android 接口源码级对照**：Rust ashmem 依赖 `SHMEM && RUST`；`mm/memfd.c:481` 无条件置 `SHMEM_FL_MEMFD`；`mm/Makefile` 残留 shim 行；ACK 无 `MEMFD_ASHMEM_SHIM` 配置——直接决定 076 的 C shim 不能照搬。
3. **25 个板级补丁的 ACK-vs-stable 全量对照**（它只验了 platform 6 个）。
4. 明确"缺失"清单：音频、`display/0007` 重定上下文、`recovery/0001` 前置文件。

仍然缺（需要构建主机/设备，本轮不做）：KMI 覆盖数逐符号核对、厂商模块重编、Android 17 system/vendor 组合、真机启动与 USB/显示验收。

## 五、与主线隔离的验证方案

- **分支隔离**：只改 `exp/offline-e-ack`；不推 `exp/linux618-source-rebuild`，不 cherry-pick 未审候选。合并入主线须单独评审。
- **树隔离**：ACK 快照放 `/var/tmp/tb371fc-ack17-*`，不入库、不覆盖 `/var/tmp/tb371fc-evolution-6.18.64`（当前可启动基线）。补丁套用一律在临时副本上做，源补丁目录只读。
- **构建约束**：`-j4`；先查有没有别人的 make 在跑；磁盘 <100 GB 停手（当前 C 盘可用 188 GB）。完整 `Image` 构建只在构建主机上做，产物 SHA-256 与 `Module.symvers` 单独记录。
- **验收门（离线）**：① 六补丁 + 显示/触控补丁可套；② `make olddefconfig` 后配置增量可解释（重点看被丢弃的 `MEMFD_ASHMEM_SHIM` 与新增的 `ASHMEM/RUST/DPM_WATCHDOG`）；③ DTB 可编且 `model`/`compatible` 正确；④ 模块 `vermagic` = `6.18.65`。
- **禁止项**：本轮及后续都不在真机上验证（adb/fastboot/刷写/重启全部不碰），不动固件分区，不替换主研究基线。

## 六、风险清单（按优先级）

| # | 风险 | 触发条件 | 证据 | 处置 |
| --- | --- | --- | --- | --- |
| R1 | SELinux 从"未启用"变成"启用"，Android 起不来 | 迁到 ACK 后用默认 LSM 串 | 076 `.config` `CONFIG_LSM` 无 selinux、`DEFAULT_SECURITY_DAC=y`；ACK `security/Kconfig` 的 choice 默认选 SELinux | 先准备策略/`androidboot.selinux=permissive` 对照，再谈 enforcing |
| R2 | Rust 工具链缺失 → `CONFIG_ASHMEM` 拿不到 | 用 ACK 官方 ashmem | `drivers/staging/android/Kconfig:2-4` 依赖 `SHMEM && RUST`；stable 侧 `RUSTC_VERSION=0` | 要么补 rustc/bindgen，要么明确走 C 回退并改 `mm/memfd.c` |
| R3 | 076 的 C shim 直接套到 ACK 上冲突/双标记 | 迁移时照搬 `los23-ack-memfd-ashmem.patch` | ACK `mm/memfd.c:481` 无条件置位；`mm/Makefile` 残留 shim 目标但无 Kconfig | 迁移版单独重写，不复用 076 补丁 |
| R4 | dma-heap system 未启用 → `system:graphics` 分配失败 | 直接拿 gki_defconfig 起步 | `drivers/dma-buf/heaps/Kconfig`；`gki_defconfig` 无 `DMABUF_HEAPS_SYSTEM` | 在板级 fragment 里显式打开 |
| R5 | 模块签名/BTF 工具链缺口 | 用 gki_defconfig 的 `MODULE_SIG=y`、`DEBUG_INFO_BTF=y` | `gki_defconfig` | 自编模块签名或关闭；装 pahole |
| R6 | 旧 4.19 厂商模块不可用 | 想省重编 | `abi.stg` 488,520 行、`allowed_breaks` 未变；09-BLOCKERS | 按新 KMI 重编，不试装 |
| R7 | DPM watchdog + Android watchdogd 交互未验证 | 迁移后首次启动 | gki 打开 `DPM_WATCHDOG=y`（25 s；上游 `kernel/power/Kconfig` 已有，我们当前没开）；047/049 的 pretimeout 结论 | 单独做一轮超时对账再判 |
| R8 | `display/0007` 需重定上下文 | 迁移后第一次叠显示补丁 | 本轮探针；stable 对照同失败 | 重生成补丁，不手改 hunk |

## 六点五、复现

```powershell
# 1) 25 个板级补丁在 ACK 6.18.65 与 v6.18.64 上的对照（输出 CSV）
$code = Get-Content host-work\session-helpers\2026-11-30-ack-migration\ack-patch-check.ps1 -Raw
Invoke-Expression $code
$code = Get-Content host-work\session-helpers\2026-11-30-ack-migration\ack-patch-order.ps1 -Raw
Invoke-Expression $code
# 对照：把 \ack\ 换成 \stable\ 再跑一遍

# 2) stable 侧 ACK 专属符号的阴性检查（WSL）
wsl -d Ubuntu-24.04 -e bash host-work/session-helpers/2026-11-30-ack-migration/stable-negative.sh

# 3) 取 ACK 快照（本轮两次截断，需换网络或重试）
wsl -d Ubuntu-24.04 -e bash host-work/session-helpers/2026-11-30-ack-migration/ack-lts-fetch.sh

# 4) 完整树到手后跑真正的配置对比（本轮未跑）
wsl -d Ubuntu-24.04 -e bash host-work/session-helpers/2026-11-30-ack-migration/ack-config-check.sh
```

## 七、本轮未做与下一步

未做：完整 `olddefconfig` 对比（ACK 归档两次截断在 103.5 MB，未重试成功）、完整内核构建、KMI 逐符号覆盖、真机。

下一步（按顺序）：

1. 在构建主机上 `repo init -u .../kernel/manifest -b common-android17-6.18-lts`，`repo sync -j8`，检出 `c22205f`，用 `scripts/verify-ack17-lts-merge.sh` 复核版本与补丁可套性（merge 分支已备）。
2. 用 076 有效配置做一次真实 `olddefconfig`，把被丢弃/新增的符号落成 diff（本轮只做了符号级预判）。
3. 决定 ashmem 路线（Rust 官方 vs C 回退），相应改 `mm/` 与配置；同步处理 dma-heap system、模块签名、BTF。
4. 只在离线侧推进：套补丁 → 编 DTB 与 `Image`（`-j4`）→ 记录 SHA-256；真机验收另立任务，仍需 Chief 授权。

## 边界

本轮只读源码与配置：没有改任何内核树、没有构建、没有接触设备。结论适用于"能不能迁、迁之前要改什么"，不代表 ACK 6.18 在 TB371FC 上能启动。
