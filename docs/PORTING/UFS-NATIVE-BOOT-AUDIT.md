# TB371FC 机内 UFS 启动核对

## 机内保存和机内启动

UFS 是平板内置闪存。开发阶段可以在可读的机内文件系统保留已校验的镜像缓存，启动器还要能够挂载该文件系统并找到这些文件。原厂 fstab 使用加密的 F2FS `userdata`，从测试 recovery 或 ACK 读其内容需要单独实测。正式安装使用机内 Android 启动分区和逻辑分区，Android 通过匹配的 fstab 和 AVB 链挂载。172 的 USB 到 RAM 模式可在不修改现有 Android 分区的前提下验证同一批载荷。

## 已核到的分区

既有 <DEVICE-SERIAL> 的 bootloader 读回显示 `boot_a/b` 各 96 MiB，`recovery_a/b` 各 100 MiB，物理 `super` 为 12 GiB，独立 `metadata` 为 16 MiB。还记录了 `vbmeta_a/b` 和 `vbmeta_system_a/b`。归档的旧启动备份及 R108 R5 包内的 boot 均为 boot v2，4 KiB 页，头部携带 DTB。同机曾将原 recovery 刷回并再次进入 ColorOS，整分区哈希已保存。这条证据覆盖恢复入口与 recovery 回退。[设备分区读回](../../evidence/los23/current-state-2026-11-29/fastboot-getvar-all.txt) · [同机 recovery 恢复](24-2026-11-28-OVERNIGHT-SUMMARY.md)

从本地 R108 R5 档案的首个 sparse 分块读取 liblp 前缀，核对文件 SHA-256、两份几何信息及三个元数据槽的主备校验。样本是 Virtual A/B，三个元数据槽的分区表一致。A 组的 5 个逻辑分区共分配 12,877,033,472 字节，距该组上限只剩 6,819,840 字节，约 6.50 MiB。B 组虽有 11 GiB 配额，5 个 B 槽逻辑分区的实际大小都是零。B 组配额本身无法说明设备还有独立可用空间。该包标记 `OFFLINE_VERIFIED_DEVICE_PENDING`，仅作为布局参照。当前设备布局须另行只读核对。[R5 分区元数据](../../evidence/android/ufs-native-r5-liblp.json) · [AOSP liblp 格式](https://android.googlesource.com/platform/system/core/+/refs/tags/android-16.0.0_r1/fs_mgr/liblp/include/liblp/metadata_format.h)

离线用 AOSP `avbtool info_image` 核对 R5 与 2026-09-20 归档的 `vbmeta_a` 和 `vbmeta_system_a`，两组同名文件逐件哈希相同。根 vbmeta 描述 boot、dtbo、recovery、odm、vendor 并链到 vbmeta_system。后者描述 system、system_ext、product。两者的归档描述仍标记较早的 ZUI 指纹，不能据此确认当前设备或将来的 LineageOS 镜像已通过 AVB。[AOSP avbtool](https://android.googlesource.com/platform/external/avb/+/refs/tags/android-16.0.0_r1/avbtool.py)

173 R1 在认证 ADB 下只读采集当前设备的 `super` 前 2 MiB、`boot_a` 前 4 KiB 和两份各 64 KiB 的 vbmeta。当前 super 的主备 liblp 校验通过，A 组剩余配额仍为 6,819,840 字节，B 槽五个逻辑分区大小均为零。两份 vbmeta 的 SHA-256 与归档 R5 相同。这一轮只读取了 boot 头部，完整 boot 回退材料仍需核实。[实机读回清单](../../evidence/android/ufs-native-173-readback.json) · [实机分区元数据](../../evidence/android/ufs-native-173-liblp.json)

175 通过认证 ADB 对当前只读 `boot_a` 的 100,663,296 字节整分区计算 SHA-256。结果 `6f77311bff0f41c2e07e0d377c55c9601f8f3c805813dc2f755a1f2a106d089e`，与本机原有 KB53 PS5169 修复包的 `boot_a-kb53-ksu33055.img` 逐字节摘要匹配，可直接引用这一份回退材料。同次确认 `userdata` 与 `metadata` 都仍是只读物理块设备。

177 后在同机 bootloader Fastboot 只读复验，`is-userspace=no`。查询 `system_a`、`vendor_a` 的 `is-logical` 和大小均返回变量不存在。单个逻辑分区的恢复仍需从独立启动的 fastbootd 等入口实测。AOSP 的 fastbootd 从 recovery 进入，要求该 recovery 实现对应服务。[AOSP fastbootd](https://source.android.com/docs/core/architecture/bootloader/fastbootd)

同日对 `D:/TB371FC-release/R108-R5-reflash-20261122/super-parts-32m` 的 385 个现存 sparse 分片逐件核对长度与 SHA-256。清单的原始偏移连续，覆盖 12,884,901,888 字节，清单 SHA-256 为 `b001fadc5a65dccecf64404c9814280f27b556012450bedb1f4735c8465ab46c`。本机 R5 回退材料通过完整性检查。当前实体 `super` 已读回元数据，仍待逐个核对逻辑分区的内容与可用恢复入口。

从已校验的 sparse 分片直接流式读取五个 A 槽逻辑分区。五份归档内容的字节数和 SHA-256 均与 R5 发布清单相符，分区块范围与 173 读取的实机元数据相同。该过程不生成解包后的大型文件。当前设备上五份逻辑分区的内容仍需只读核对，可先做 `vendor_a` 以建立首个单分区回退对照。[离线逐分区校验](../../evidence/android/ufs-r5-logical-sources.txt) · [AOSP liblp 布局](https://raw.githubusercontent.com/aosp-mirror/platform_system_core/android-16.0.0_r1/fs_mgr/liblp/include/liblp/metadata_format.h)

178 认证 ADB 下确认实体 super 只读，先复验前 2 MiB 与 173 同一哈希，再直接读取 `vendor_a` 的连续 899,739,648 字节。实机 SHA-256 为 `69d0d33d3b2fc9fe95674693f4d5f51140fcb51e0ca4072018d8e7600ad32a65`，与旧 R5 完整包中的内容不同，与本机 v1.9.2 归档 `baked-kernelsu.json` 的 vendor 记录相同。旧 R5 vendor 无法作为当前 vendor 的精确回退件。此处仍需定位并核对实际的 v1.9.2 镜像，或者从只读实体区备份一次。[178 实机读回](../../evidence/los23/local-test-178-ack-host-ready-short/ufs-vendor-live-hash.txt)

179 复验同一实体 super 元数据，先用 4 KiB 二进制回读验证 ADB 导出，再从只读实体区备份一次当前 `vendor_a`。唯一大文件位于 `D:/capture/test-179-ack-ufs-rollback/vendor_a-v192.raw`，复算为 899,739,648 字节、SHA-256 `69d0d33d3b2fc9fe95674693f4d5f51140fcb51e0ca4072018d8e7600ad32a65`。同一启动还取得其余四个 A 槽逻辑分区的完整实机摘要。`odm_a` 匹配已校验的 R5 归档，`product_a`、`system_ext_a` 和 `system_a` 匹配 v1.9.2 清单，三份实际回退文件仍待核对。单分区恢复入口待实机验证。[179 回退取证](../../evidence/los23/local-test-179-ack-ufs-rollback/ufs-live-probe.txt)

## 180–183 · 机内启动候选与恢复入口

- **180，离线打包通过。** 在保留原 ACK Image、DTB 及命令行的 R108 recovery 中加入只读挂载探针。探针先核对实机 `super` 元数据摘要，然后逐一映射五个 A 槽逻辑分区的完整范围，按 ext4 `ro,noload` 或 EROFS `ro` 挂载。180 尚未上机，供恢复入口可用后的取证。
- **181，实机确认 fastbootd 入口。** 刷回校验过的同机原 TWRP 后，`fastboot reboot fastboot` 能进入 `is-userspace=yes`，能够查询三个 A 槽逻辑分区及 `system_a` 容量。后续只读查询多次遇到 USB 断开和 Windows 错误 31。已自动回到同机 A 槽 bootloader Fastboot。此轮只写回 `recovery_a`，逻辑分区可稳定回写和读回的能力待验证。
- **182，离线出件。** 将 179 已完成 Android 启动的 EROFS 系统内容和同批 vendor 生成独立 UFS 分区镜像。两个镜像均低于实机 A 槽已有分配，原始文件系统内容逐字节相同，附加的 SHA-256 树用开发公钥校验通过。离线模拟的根 vbmeta → vbmeta_system 分链、回滚索引位置和两份树也通过 avbtool 校验。DT 和 ramdisk fstab 由同一模板生成，首阶段从对应 A 槽逻辑分区挂载。GSI 的 `/product`、`/system_ext` 分别来自它自身 system 内容。后续还需把正常 boot ramdisk、一整套板级 AVB 元数据和新安装的 /data 布局组合起来验证。
- **183，离线打包通过。** boot v2 头部解析通过，回读的 ACK Image、DTB 和 ramdisk 均与输入一致。这是 bootloader 直接启动 ACK 的只读候选，里面没有 R108 或 kexec。后续实机结果及挂载修复见 190。

182 的内核配置对 F2FS 安全扩展、软件内联加密回退和 `dm-default-key` 作最小补齐，三个相关 AArch64 对象已编译。184 随后完成了同一配置的完整内核与模块构建。仍需在新 Android 数据卷验证首次初始化和重启持久化。原机 ColorOS 数据卷的 fstab 使用硬件封装密钥，其现有加密格式与当前 ACK 候选不同。

正式验收使用 bootloader → ACK → UFS 逻辑分区这条路径。以独立冷启动到 `sys.boot_completed=1`、两次重启后 `/data` 数据仍在及独立回退能力为准。[镜像与取证](../../evidence/android/ufs-native-180-183-proof.txt)

## 184 · 机内启动的 Android 首阶段

只读挂载 182 的 system 镜像后，根目录的 /init 解析到动态链接的 /system/bin/init。它需要 /system/bin/bootstrap/linker64，适用于 system 已挂载之后。从 Google Android SDK 官方 API 36 ARM64 revision 2 发布包提取出静态首阶段 init，核对 AArch64、无 ELF 解释器及 first-stage mount 和 selinux_setup 入口。首阶段 init 和 182 的 fstab 回读一致。以旧内核和同次构建的两颗显示模块先验证打包器，分别核对模块使用的符号 CRC、boot v2 头、DTB、内核、ramdisk、fstab 和模块加载顺序。原厂同机的 boot 备份也含静态首阶段 init，但头部标记 Android 11。184 使用 API 36 首阶段输入。[Android 16 init 构建规则](https://raw.githubusercontent.com/aosp-mirror/platform_system_core/android-16.0.0_r1/init/Android.bp) · [Android SDK 系统镜像](https://developer.android.com/about/versions/16/get)

检查现有 vendor 后确认，init.target.rc 的两次 mount_all 仍显式打开原厂 fstab.qcom。原表会尝试挂载旧的 ext4 system、vendor、product、system_ext、odm，并用硬件封装密钥处理 userdata。首阶段包处理 UFS 上的只读 system/vendor，后续 vendor 还需接入新的 /data fstab，验证新数据卷和首次开机 SELinux、加密及认证 ADB。不能用原厂 fstab 代替这一步。

184 的完整 ACK 内核和模块已构建。新 boot.img 为 51,593,216 字节，包括 Android 16 的静态首阶段 init、UFS fstab 和同次构建的天马面板、背光模块。包头采用当前 system 的 Android 16.0.0 和 2026-01 补丁级别。包内已去掉 USB 传输和 150 秒面板延时，保留 cpuidle.off=1 与 cpufreq.off=1 作为待上机的初测基线。本轮未向测试机写入任何分区。

同机 bootloader 的 snapshot-update-status 返回 none。B 槽逻辑区为空，机内原型限 A 槽，救援依靠独立 recovery。[/init、fstab 与打包回读](../../evidence/android/ufs-native-184-first-stage.txt)

## 185 · 对齐新系统的数据分区配置

185 复用 184 的完整 ACK 内核、静态首阶段 init、显示模块和启动参数。在 DT 和 ramdisk 的同一份首阶段配置加入 /metadata，因为 Android 要在挂载 vendor 之前找到它。在 vendor 中将原厂的 /data 配置换成用于新卷的 F2FS、v2 文件级加密和软件 metadata 加密，并移除五条会尝试挂载旧 ext4 逻辑分区的记录。分区格式化另走已授权的安装步骤，配置本身没有 formattable。原 /misc 和 /mnt/vendor/persist 记录保持原样，任何实机启用仍要先核对恢复入口以及外围分区写入范围。[AOSP 首阶段挂载实现](https://raw.githubusercontent.com/aosp-mirror/platform_system_core/android-16.0.0_r1/init/first_stage_mount.cpp) · [Android 文件级加密](https://source.android.com/docs/security/features/encryption/file-based)

vendor 重打时以只读原镜像为下层，仅替换 fstab.qcom 并保留 SELinux 标签。解包回读验证 2,791 个条目的属主、权限和扩展属性，2,605 个其余普通文件的内容 SHA-256 一致。新版 boot v2 复核内核、DTB、ramdisk 及两颗显示模块。两参数 fstab 调用仍能复现 182 的 DTB 和文本 fstab。185 的 boot、vendor 和沿用的 182 system 已通过开发签名链的离线回读校验，尚未创建或测试实体数据卷。设备目前仍使用原厂板级签名链。[185 证据](../../evidence/android/ufs-native-185-data-preflight.txt)

## 186 · 找到同版本的回退来源

从旧刷机日志定位到本机 v1.9.2 FullROM 的实际目录。其 385 个原有 sparse 分块均核对长度、SHA-256 和连续覆盖范围。从这些分块和已校验的 liblp 元数据直接流式读取五个 A 槽逻辑分区。五份完整摘要均与 179 的实机摘要相同，五组范围与 173 回读的分区表相同，包括此前缺少回退源的 system_a。没有生成整份 super 或额外的逻辑分区大文件。

同一套归档的 boot_a、vbmeta_a 和 vbmeta_system_a 均通过与 175、173 的同机读回比对。此处验证了回退来源，TWRP fastbootd 的单分区写入、读回和掉线复测仍需上机。当前授权仅覆盖满足前置条件的单分区。完整包内的整写 super 程序只用于查找路径，验证流程不执行它。[186 回退源证据](../../evidence/android/ufs-native-186-exact-rollback.txt)

### 186 · 统一 init 和 vold 的机内数据卷配置

185 沿用的 GSI 有 /system/etc/init/init.tb371fc-native.rc。该脚本仍显式挂载根目录 /fstab.tb371fc，其唯一数据卷指向 USB 测试的 /dev/block/loop2。186 改为在 late-fs 读取 /vendor/etc/fstab.tb371fc，删除旧的根目录 fstab。在 vendor 中给同一份 fstab.qcom 建立 fstab.tb371fc 硬链接，使显式 mount_all 和 Android 16 的默认 fstab 查找读取相同内容，late-fs 仅处理 /data。新卷的 metadata 加密路径设为 /metadata/vold/tb371fc/metadata_encryption，避免把 ColorOS 的原目录当成 LineageOS 的密钥来源。当前 GSI 的 SELinux 规则已覆盖 /metadata/vold 的子路径，实际密钥产生仍待上机。[Android 默认 fstab 查找](https://raw.githubusercontent.com/aosp-mirror/platform_system_core/android-16.0.0_r1/fs_mgr/libfstab/fstab.cpp) · [vold 加密实现](https://android.googlesource.com/platform/system/vold/+/refs/tags/android-16.0.0_r1/MetadataCrypt.cpp)

新的 system 和 vendor 均解包回读，核对文件树、属主、模式、SELinux 扩展属性、符号链接及非目标文件内容，验证两个 fstab 名称是同一 inode。复用 185 的 boot 和早期 /metadata 配置。当前板上已读回的 v1.9.2 根 vbmeta 为 Flags 3，关闭 AVB verification 及 hashtree，vbmeta_system 的回滚索引位置是 2。保留现有 vbmeta 可作为减少试验写入范围的选择，实际启动是否成功仍需实测。新 system、vendor 与复用的 boot 通过开发 AVB 链离线回读，使用与当前分链一致的回滚索引位置 2，板上信任状态待验收。[/data 交接证据](../../evidence/android/ufs-native-186-vold-preflight.txt) · [AOSP fs_mgr 的 AVB 状态处理](https://raw.githubusercontent.com/aosp-mirror/platform_system_core/android-16.0.0_r1/fs_mgr/libfs_avb/fs_avb.cpp)

## 187 · 独立救援通道复测

按需导出工具已在真实 v1.9.2 归档上流式核对完整 system_a，不创建副本。用同一工具导出 16 MiB 的 product_a，复核新文件的完整 SHA-256。目标文件已存在或实机元数据前缀不符时，工具拒绝生成或覆盖。它只处理主机文件，可用来按目标生成同版本的回退件。

fastbootd 复测以 Windows PnP 观察设备，查询串行执行。查询前便见 USB 掉线，读分区大小也再次遇到错误 31。原 TWRP 的普通 recovery 模式则提供了稳定的 root ADB，读回整块 recovery_a 和 super 前 2 MiB 均匹配原机摘要，并由 ADB 自动回到 bootloader。第二次从 bootloader 独立进入同一 TWRP，确认为 system_a 和 vendor_a 建立了 device-mapper，且两者未挂载。从已核对的物理范围完整读取 9.93 GB system_a，约 57 秒后得到与回退源一致的 SHA-256。两轮都从 ADB 自动回到 bootloader Fastboot，分区恢复写入仍待验收。[187 实机与提取证据](../../evidence/android/ufs-native-187-recovery-path.txt)

实际 186 的 GSI 包含 AOSP skip_mount.cfg，明确跳过外置 product 和 system_ext，保留 GSI 内的树。186 vendor 的预编译 SELinux 策略三项标记与对应的 system、product、system_ext 全部匹配，先保留现有策略。实际加载并进入 enforcing 待冷启动实测。[AOSP fstab 挂载过滤](https://raw.githubusercontent.com/aosp-mirror/platform_system_core/android-16.0.0_r1/fs_mgr/libfstab/fstab.cpp) · [AOSP init 预编译策略匹配](https://raw.githubusercontent.com/aosp-mirror/platform_system_core/android-16.0.0_r1/init/selinux.cpp)

## 183、188、190 · 机内直启和安装传输

183 第一轮约 5 秒回 Fastboot，串口未取到字节。随后发现当前 A 槽不可启动、重试为 0。重新激活同一 A 槽并复核后，183 第二轮取得 39,971 字节串口原始数据。ACK 直接进入 init、识别六个 UFS LUN 和 97 个块节点。内核时间 4.055 秒时探针报错，6.087 秒时脚本按计划请求回 Fastboot。回读原 TWRP 为 100 MiB，SHA-256 与同机备份一致。后续 ColorOS 常规开机未观察到 boot_completed，且 A 槽重试再次耗尽。190 上机前重新激活同一个 A 槽，B 槽三项状态未变。

188 在原 TWRP root ADB 下，以文件同步方式将新版 vendor、system 逐件传到 tmpfs，板端完整 SHA-256 一致，分别耗时 17.11 和 54.25 秒。此结果覆盖安装时使用的传输路径。

190 沿用 183 的 ACK Image、DTB 和命令行，仅修复挂载探针重复创建已有块节点的问题，并把脚本报错写入串口采集路径。内核 4.217 秒完成对原机五个 A 槽 ext4 文件系统的只读挂载和根目录读取，随后自动返回同机 Fastboot。189 的空 recovery DTBO 仅有离线镜像。实机只有 recovery_a 写入，无需 TF，也未传入系统镜像。190 证明机内 UFS 的内核读取和挂载路径，正式 Android 仍需走实际的 Android 首阶段、分区安装与持久化数据验收。[实机及产物记录](../../evidence/android/ufs-native-183-188-190-device.txt)

## 机内启动验收

1. 190 实机通过 bootloader 直接加载 ACK、只读挂载五个 A 槽逻辑分区，以及自动回到 Fastboot。
2. 191 已在原 TWRP 的独立入口演练回退。逐一写回原厂 boot_a、整个 vendor_a、以及本次安装会覆盖的 system_a 前缀，均在重启进入原 TWRP 后复核摘要。预期覆盖范围以候选长度为准，system_a 的余下范围保持原样。确认恢复通道后，再安装 LineageOS 和初始化新数据布局。[191 实机回退证据](../../evidence/android/ufs-native-191-exact-restore.txt)
3. 192 已安装三份机内镜像。已验证 system、vendor 在 A 槽的读回，boot_a 写入由 bootloader 确认。192 至 194 均未完成普通启动，原 TWRP 救援入口仍可用。待取得 Android 普通启动日志后，验证两次无 USB、无 TF 冷启动、数据持久化和独立救援入口。[安装与启动对照](../../evidence/android/ufs-native-192-194-install.txt)

## 195–196 · 普通启动的板级覆盖对照

195 从同机原 TWRP 读出完整 24 MiB dtbo_a，主机和板端摘要一致。原 TWRP 命令行报告 dtbo_idx=2。原厂表的 14 个 overlay 在两份 ACK 基础树上均无法通过 libfdt，选中的第 2 项报 FDT_ERR_NOTFOUND。保留表顺序及板号生成空覆盖，对 190、192 两份基础树应用全部 14 项时结果均与原树相同。先实机重写原 dtbo_a、从独立 TWRP 确认完整回读。

196 保持 boot_a 中与 194 相同的 190 内容，只换 dtbo_a，设备仍在约 15 秒后回同机 Fastboot，未取得 CDC。恢复原 dtbo_a，重新进入原 TWRP 后完整回读一致。此结果尚未确认 bootloader 的具体失败阶段。[DTBO 核对证据](../../evidence/android/ufs-native-195-196-dtbo.txt)

197 以相同的 193 镜像对照 recovery_a 入口，160 秒内未观察到 USB 返回。[197 设备末态](../../evidence/android/ufs-native-197-device-state.txt)

## 198–200 · 普通启动正对照

198 同机重新枚举后恢复原 TWRP，确认 recovery_a 完整读回及原 dtbo_a 摘要。199 用原厂 boot 4.19 内核、原厂 boot DTB 和原 TWRP ramdisk 打包，启动命令只向原厂 boot cmdline 附加唯一标记。普通启动在 21.844 秒取得 ADB，内核版本和专属标记均匹配，随后自动回 Fastboot。200 使用 190 的内核、ramdisk、DTB，只替换 cmdline 为 500 字节单字段，仍约 15 秒回 Fastboot，未收到 CDC。可排除普通 boot_a 一概无法执行新 boot v2 镜像，也没有证据表明缩短参数能解决 ACK 早期启动。

原厂 4.19 和 ACK Image 头的 arm64 text_offset 实测分别为 0x80000 和 0x0。此字段与 boot image header 的 kernel_offset 不同。启动器实际放置地址、入口和运行时 FDT 仍需取证。公开 Qualcomm 派生代码仅供参照，不能替代同机证据。[198–200 证据](../../evidence/android/ufs-native-198-200-normal-control.txt) · [Linux AArch64 启动约定](https://docs.kernel.org/arch/arm64/booting.html) · [公开 BootLinux 实现](https://github.com/SHIFTPHONES/android_bootable_bootloader_edk2/blob/sos-3.x/QcomModulePkg/Library/BootLib/BootLinux.c)

## 201–202 · 由 boot_a 辅助验证 UFS

201 在保持原 TWRP 的情况下从 boot_a 进入 R108，板上命令行明确显示 dtbo_idx=2、dtb_idx=0。首阶段因 CNSS 仍绑定，中止向 ACK 交接，观察期内未自动回 Fastboot。202 唯一改动为首阶段设备树的 CNSS status，离线应用实际第 2 项 overlay 后仍为 disabled。[201–202 离线证据](../../evidence/android/ufs-native-201-202-stage1.txt)

202 真机经 R108 交接到 ACK 后成功只读挂载机内五个 A 槽文件系统。新版 system_a 和 vendor_a 挂载为 EROFS，各自 4 KiB 文件头摘要也匹配预期。USB 用于诊断触发及采集，机内镜像无需重新传输。完成后自动回 Fastboot。

203 在 200 的 ACK 直接启动镜像上，仅将 ARM64 Image 的 text_offset 声明改为同机 4.19 的 0x80000，并重新计算 boot v2 ID。正常启动仍在约 15 秒回同机 Fastboot，无 CDC。保留正式 ABL 直启路径继续定位，R108 结果用于确认机内镜像的可读性。[202–203 实机结果](../../evidence/android/ufs-native-202-203-direct-boot.txt)
