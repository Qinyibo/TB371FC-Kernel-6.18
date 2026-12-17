# TB371FC · ColorOS 17 · ACK 6.18.65

**[从 M4.1 交接文档开始](HANDOFF-2026-12-12-C17-M4.1.md)**。用户已暂停刷机，设备仍运行 LOS。

从内核仓库根目录执行 `cd os/coloros17/port` 后再运行本文命令。文中的相邻仓库指本内核仓库。这里收录独立工作区 `6079ffb` 的已跟踪文件，构建脚本已调整内核仓库路径。历史校验值对应原始构建。私有输入和 `out/` 镜像均未上传，已有产物仍在原工作区。

## M4.1 · 2026-12-12

最新候选在 `out/c17-m4.1/`，使用同一份 ACK 6.18.65 和冻结 DTBO。状态 **BUILD_ONLY**。平板上运行的是 LOS，C17 未开机。M4.1 继承 M4 的 boot、system、vendor，并修改 product 与 system_ext。两个新目录下的单分区文件只包含本次变化，完整四分区组合在各自的 super.img 中。

[构建清单](evidence/m4.1/BUILD.json) · [完整哈希](evidence/m4.1/SHA256SUMS) · [实机环境和回退注意事项](evidence/m4/device-observations.md) · [M4 构建清单](evidence/m4/BUILD.json)

### 实机检查结果

将候选 XML 和供体 libvintf 放在设备临时目录。通过 VintfObject 的 FileSystem 接口把清单读取指向候选文件，运行时信息来自现机。58 个 XML 均有成功读取记录。旧 kernel target-level 5 与 6.18 不兼容，已按 C17 自带矩阵改为 202604。设备 HAL 级别保留 5。M4.1 的 XML 与 M4 相同，沿用 M4 的实机结果。没有重刷、重启或修改校验要求。

| 工况 | 结果 |
|---|---|
| [原内核级别](evidence/m4/vintf-level5.log) | 运行时返回 1，要求 6.18.y 至少为 202604 |
| [修正后清单及命令行参数](evidence/m4/vintf-device.log) | 仅清单和 C17 vintf 参数均返回 0 |
| [修正后 JNI 参数](evidence/m4/vintf-jni.log) | 返回 0 |
| [全部标志](evidence/m4/vintf-device.log) | 仍返回 1。现机 AVB 报告 0.0，框架要求 1.0 |

未在 C17 实际启动环境验证 APEX 激活、HAL 域切换或用户解密。当前主机上的额外 AVB 检查失败不能据此推断 C17 系统必然无法启动。原 boot 的 permissive 参数仍在，修改过的分区没有重新建立签名链。M3 关于可选调度服务、ODM、Codec2 与链接器的限制仍适用。

### 适配内容

- [APEX 和类路径](evidence/m4/apex.json) 记录 39 个工厂 APEX 的内层 AVB 签名、哈希树、包内公钥与内外名称和版本。验证用包内公钥，不能代替外层 APK 签名信任或 apexd 激活。bootclasspath 和 systemserverclasspath 明确列出的 18 加 4 个不同 JAR 都通过 ZIP 校验并包含 DEX，覆盖 oplus-framework、oplus-services 和 oplus-service-jobscheduler。尚未验证动态合并的完整 ART 类路径。
- [平板特性](evidence/m4/features.json) 从固定 my_product 镜像按名单提取 10 项，写入 system 根目录的 /my_product/etc。覆盖平板标志、任务栏、紧凑窗口、嵌入布局和触控笔截屏等。未引入整份供体 build.prop、射频、刷新率及硬件服务配置。开关实际生效情况待实测。
- 早期 DT、[ramdisk 挂载表](evidence/m4/fstab.tb371fc) 以及三份 vendor 挂载表移除了 formattable，保留 ext4 metadata、f2fs userdata、FBE v2 和原密钥目录。M4.1 还停用了针对供体专有分区的 NAND Swap 初始化，防止它清理 /data/nandswap。没有对实机数据执行这些修改。该改动也会停用该脚本的 zram 初始化，后续要核对平板内存压力。
- 不建议直接刷入。保留相邻工程的 LOS v3 回退包及原厂 recovery_a 救援路径。当前没有新 ROM 刷写或清除数据的授权。历史 fastboot boot 返回 unknown command。临时启动内核无法同时切换物理 super。

### M4.1 复现

使用下文 M3 的本地输入。另需同一 host-tools 的 avbtool.py 和相邻工程 coloros17-prepared/toolchain/dtc-1.7.2 下的 dtc、fdtoverlay、fdtget、libfdt。脚本拒绝覆盖已有输出目录。已有 M3 时只需后面三条本机构建命令。

```sh
python3 build.py
python3 m3.py
python3 audit_apex.py
python3 m4.py
python3 m41.py
```

单独的实机检查入口是 `python3 device_vintf.py --serial "$SERIAL"` 和同命令加 `--jni-only`。仅支持已核对的设备、A 槽、内核版本和固定 C17 库 ABI。该工具在 /data/local/tmp 创建临时目录，运行后清理。默认模式遇到任意非零结果会保存报告并退出失败，包括现机全部标志的 AVB 失败。只对 M4 执行，M4.1 打包时核对清单一致性。首轮级别 5 失败记录保存在 evidence/m4，复现新候选不需要重跑旧输入。

## M3 离线集成 · 2026-12-12

M3 历史产物位于 `out/c17-m3/`。状态为 BUILD_ONLY，flashable=false。设备保持原 LOS。M2 是单独保存的 SELinux 构建，M3 在其上调整两份兼容性矩阵，未修改 boot、内核、驱动、固件及数据加密配置。两版都未在平板启动。下文的 M1 为原始对照。

| 核对项目 | 结果 |
|---|---|
| 策略 | M2 从镜像读回七份 CIL，用 secilc 3.12 严格编译返回 0，未用 -N。M3 的七份输入与 M2 逐字节一致。 |
| 启动分区 | 继承 M1 boot b50cf6ca。M3 super 4ad32ae3，主备 LP 表、四个区段及完整哈希已核对。 |
| 设备对框架 | M3 识别到 SELinux 30.0、VNDK 30 和 SDK 30。六项必需 HIDL 实例有对应声明，旧调度服务标为可选。 |
| 动态库 | 11 个 ELF 的 162 项直接依赖能找到同名文件。包含 init 指定的图形、KeyMint 及 Codec2 私有路径。 |
| init | 按 vendor/default.prop 展开 zygote64_32，扫描 281 个 rc，静态可达的 late mount 只有 /vendor/fstab0。 |

### 策略边界

[生成器](bridge.py) 锁定原始七份文件的哈希。[M2 记录](evidence/m2/BUILD.json) 和 [32 处逐行变更](evidence/m2/edits.json) 可用于复核。先前将 Android 11 的整份公共平台策略与 C17 同时编译，得到 315 处冲突。只保留声明及属性时为 38 处。进一步去除旧平台对新属性集合的重复扩展、旧 debugfs 和 MLS 兼容例外后为 28 处。最后按实际类型收窄旧授权，修正 oemfs 类型和属性归属，限制非 BPF 健康服务的访问并保留原 Wi-Fi keystore 注册者。

旧 plat_pub_versioned.cil 现在只承担符号与版本化表达式的兼容，旧公共文件的 4792 条 allow/allowx 和 1824 条 neverallow/neverallowx 不再叠加。LOS 的 18 条兼容授权也不再导入。C17 平台、system_ext、product 和设备 vendor_sepolicy.cil 的 6340 条 neverallow/neverallowx 逐行保留。严格编译针对这组新输入，不能证明与旧权限行为等价。trial.bin 是主机验证产物，未作为预编译策略注入。原 boot 已有 permissive 参数，当前 LOS 实测 Permissive，C17 的实际模式未知。旧 vendor 大部分文件没有 SELinux xattr，仍需核对启动标记和域切换。

### 接口与风险

- [VINTF 对照](evidence/m3/vintf.json) 仅匹配 system、system_ext 清单与片段中的 HIDL、NDK、SDK 和策略版本。保留供体设备矩阵的其他内容。FCM 5 文件仅有 5.4 内核条目，6.18 出现在 202604 文件中。未运行完整 Android 17 checkvintf，也未验证反向要求、SKU、APEX 合并或内核级别选择。
- [调度服务核对](evidence/m3/scheduler.json) 对 vendor 程序、共享库和 VNDK 30 做名称扫描。LOS 有 android.frameworks.schedulerservice@1.0，C17 没有该 HIDL 实现。M3 仅把该设备要求改为可选，未伪造提供者。静态检索不能排除运行时调用。旧蓝牙和传感器策略允许查找它，须实测调度、音频和传感器。M2 保留原强制要求，便于回退对照。
- [动态库清单](evidence/m3/hal.json) 不验证传递依赖、符号、链接器命名空间和 APEX 激活。[启动清单](evidence/m3/init.json) 仍有 Oplus ODM、my_bigball 等外部导入未解析。Codec2 仍依赖 /data/misc 与绑定挂载。
- 原 vendor/fstab0 和早期 metadata 配置含 formattable，跨系统解密、AVB 与数据安全未验证。不要直接刷入。历史临时启动不受支持，恢复资料见下文。未对设备执行写入、重启或刷机操作。

### 复现

沿用下文列出的本地输入和工具，另需同一 host-tools 目录的 ndk-r27d。输出目录必须不存在。仅复查已有 M3 时可直接运行三个 audit 脚本。M3 脚本校验 [固定 M2 产物](evidence/m2/SHA256SUMS)，复用其中的 system_ext 和原始 product。完整实机镜像与私有输入只留在本地。

```sh
python3 build.py
python3 m3.py
python3 audit_scheduler.py
python3 audit_init.py
python3 audit_hal.py
```

[M3 构建清单](evidence/m3/BUILD.json) · [哈希](evidence/m3/SHA256SUMS)

## M1 历史记录（04efbae）

2026-12-12 M1 为离线集成样本，状态 BUILD_ONLY。严格策略检查 BLOCKED，C17 实机状态 UNKNOWN。禁止将本轮镜像当作已验收刷机包。

## 实机与来源

通过相邻仓库的 adb 指定设备查询，序列号与该仓库 artifacts/2026-12-12/los-preflight/identity 的 device-01 一致。ro.hardware 为 tb371fc，槽位 _a，uname -r 为 6.18.65-tb371fc-android16-firststage+，sys.boot_completed 为 1。以上是当前 LOS 状态。本轮未重启、未写设备，也未重新读取机内分区哈希。历史 fastboot boot 返回 FAILED (remote: 'unknown command')。普通临时内核启动也不会替换机内 LOS super。

- 相邻 6.18 内核移植仓库 codex/coloros17-port 88c37b4c3，冻结标签 tb371fc-ack61865-base-v1.0.0。当天首次远端同步记录见该仓库 docs/history/branch-audit-2026-12-12.md。本轮使用本地提交。
- OPD2413_17.0.0.103(CN01)，Android 17 SDK 37。OTA 来源与 SHA-256 见相邻仓库 os/coloros17/manifest/target-ota.json 和 coloros17-prepared/INPUTS.json。构建直接验证已恢复分区的 SHA-256。
- 复用 LOS v3 boot 的内核、模块和启动命令行，修改 newc 内 fstab.tb371fc 并替换同一布局的板级 DTB。沿用原 dtbo_a。命令行已有 androidboot.selinux=permissive，C17 实际执行模式未确认。
- 使用 C17 system、system_ext、product 和原样 TB371FC vendor。加入设备 late-fs、LOS 30.0 映射与 FCM 5 XML、历史归档 com.android.vndk.v30.apex，在 system_ext 声明 VNDK 30。未混入 SM8750 内核、vendor、固件或整套 my_* 覆盖。C17 的 OplusLauncher、Settings 和 SystemUI 位于 system_ext/priv-app。
- 以冻结 v3 super 的首个稀疏块为模板，保留几何信息、组、设备表、空 B 槽。重新计算 A 槽布局和主备元数据。输出展开为 12 GiB。

## M1 本机复现（仅适用于旧提交）

需要相邻项目 artifacts/2026-12-12 的 los-preflight、coloros17-audit、coloros17-prepared、coloros17-ufs-plan-verified 和 coloros17-ufs-dtb-verified。另用 ~/Documents/Codex/TB371FC-ColorOS14-Port 中的 erofs-utils 1.9.4、liblz4、debugfs 和 VNDK 30。路径见 build.py。仅测试了当前 Intel Mac，增量 EROFS 工具在运行中会临时创建逻辑长度很大的稀疏文件。

在新的输出目录构建。已存在 out/c17-m1 时先归档保留，脚本拒绝覆盖。脚本不会访问 USB。策略出现 neverallow 时保留离线样本并将退出码写入 BUILD.json，构建脚本成功退出只代表样本已生成。

```sh
python3 build.py
python3 audit_init.py
python3 policy_report.py
```

输出在 out/c17-m1，Git 只保存 [构建清单](evidence/m1/BUILD.json)、[哈希](evidence/m1/SHA256SUMS)、[init 清点](evidence/m1/init.json) 和 [策略归因](evidence/m1/conflicts.json)。boot 回读对比内核、ramdisk 和 DTB。两个改动过的 EROFS 通过 fsck.erofs --extract、修改文件读回、权限和标签检查。增量工具会清空根目录共享标签引用，脚本核对原始共享标签、恢复引用并更新 CRC32C。super 经独立解析核对主备表、线性区段和四个分区的完整 SHA-256。

## M1 当时尚未通过的检查

1. 从样本中读取七份 CIL，用 secilc 3.12 严格编译返回 255。315 条 neverallow 中有 182 条平台断言仅与旧版公共策略授权冲突，另有 80 条反向冲突。优先核对旧版公共策略的生成方式和版本化属性展开，再处理 vendor_init 属性及 wificond 注册。未移除断言或注入诊断策略。此试验不能直接推断 Android 17 init 实际的参数和启动结果。
2. 281 个 rc 文件中发现两处 --late。按顶层目录与已解析 import 追踪，只有新增的 /vendor/fstab0 路径可达，另一处位于未引入的 vendor/etc/init/hw/init.target.rc。静态扫描仅展开 ro.hardware，未求值其他属性、APEX 或所有外部导入。unresolved_imports 也包含未扫描的根目录文件。需继续核对 Oplus ODM 服务与 my_product 按需覆盖。
3. 尚未通过组合 checkvintf、APEX 信任、链接器与 32 位音频服务、AVB 和加密数据兼容性验证。修改的 EROFS 不含原厂签名尾部。原 vendor/fstab0 的 userdata 和首阶段 metadata 含 formattable，未证明跨系统保留数据安全。禁止直接用当前数据分区试启动。
4. 历史恢复基线在相邻仓库 artifacts/2026-12-12/los-preflight/v3，哈希见 evidence/2026-12-12-los-v3/SHA256SUMS，boot afe7fb4c、dtbo 45fc5e32、super 633bfa1f。保持 recovery_a 的 TWRP 入口。任何未来写入均需先确认设备、槽位、恢复包与单独的 C17 授权。当前设备无需回退。
