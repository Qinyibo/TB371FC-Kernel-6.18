# TB371FC 机内 UFS 启动核对

## 机内保存和机内启动

UFS 是平板内置闪存。开发阶段可以在可读的机内文件系统保留已校验的镜像缓存，启动器还要能够挂载该文件系统并找到这些文件。原厂 fstab 使用加密的 F2FS `userdata`，从测试 recovery 或 ACK 读其内容需要单独实测。正式安装使用机内 Android 启动分区和逻辑分区，Android 通过匹配的 fstab 和 AVB 链挂载。172 的 USB 到 RAM 模式可在不修改现有 Android 分区的前提下验证同一批载荷。

## 已核到的分区

既有 HA1W0JA3 的 bootloader 读回显示 `boot_a/b` 各 96 MiB，`recovery_a/b` 各 100 MiB，物理 `super` 为 12 GiB，独立 `metadata` 为 16 MiB。还记录了 `vbmeta_a/b` 和 `vbmeta_system_a/b`。归档的旧启动备份及 R108 R5 包内的 boot 均为 boot v2，4 KiB 页，头部携带 DTB。同机曾将原 recovery 刷回并再次进入 ColorOS，整分区哈希已保存。这条证据覆盖恢复入口与 recovery 回退。[设备分区读回](../../evidence/los23/current-state-2026-11-29/fastboot-getvar-all.txt) · [同机 recovery 恢复](24-2026-11-28-OVERNIGHT-SUMMARY.md)

从本地 R108 R5 档案的首个 sparse 分块读取 liblp 前缀，核对文件 SHA-256、两份几何信息及三个元数据槽的主备校验。样本是 Virtual A/B，三个元数据槽的分区表一致。A 组的 5 个逻辑分区共分配 12,877,033,472 字节，距该组上限只剩 6,819,840 字节，约 6.50 MiB。B 组虽有 11 GiB 配额，5 个 B 槽逻辑分区的实际大小都是零。B 组配额本身无法说明设备还有独立可用空间。该包标记 `OFFLINE_VERIFIED_DEVICE_PENDING`，仅作为布局参照。当前设备布局须另行只读核对。[R5 分区元数据](../../evidence/android/ufs-native-r5-liblp.json) · [AOSP liblp 格式](https://android.googlesource.com/platform/system/core/+/refs/tags/android-16.0.0_r1/fs_mgr/liblp/include/liblp/metadata_format.h)

离线用 AOSP `avbtool info_image` 核对 R5 与 2026-09-20 归档的 `vbmeta_a` 和 `vbmeta_system_a`，两组同名文件逐件哈希相同。根 vbmeta 描述 boot、dtbo、recovery、odm、vendor 并链到 vbmeta_system。后者描述 system、system_ext、product。两者的归档描述仍标记较早的 ZUI 指纹，不能据此确认当前设备或将来的 LineageOS 镜像已通过 AVB。[AOSP avbtool](https://android.googlesource.com/platform/external/avb/+/refs/tags/android-16.0.0_r1/avbtool.py)

173 R1 在认证 ADB 下只读采集当前设备的 `super` 前 2 MiB、`boot_a` 前 4 KiB 和两份各 64 KiB 的 vbmeta。当前 super 的主备 liblp 校验通过，A 组剩余配额仍为 6,819,840 字节，B 槽五个逻辑分区大小均为零。两份 vbmeta 的 SHA-256 与归档 R5 相同。这一轮只读取了 boot 头部，完整 boot 回退材料仍需核实。[实机读回清单](../../evidence/android/ufs-native-173-readback.json) · [实机分区元数据](../../evidence/android/ufs-native-173-liblp.json)

175 通过认证 ADB 对当前只读 `boot_a` 的 100,663,296 字节整分区计算 SHA-256。结果 `6f77311bff0f41c2e07e0d377c55c9601f8f3c805813dc2f755a1f2a106d089e`，与本机原有 KB53 PS5169 修复包的 `boot_a-kb53-ksu33055.img` 逐字节摘要匹配，可直接引用这一份回退材料。同次确认 `userdata` 与 `metadata` 都仍是只读物理块设备。

177 后在同机 bootloader Fastboot 只读复验，`is-userspace=no`。查询 `system_a`、`vendor_a` 的 `is-logical` 和大小均返回变量不存在。单个逻辑分区的恢复仍需从独立启动的 fastbootd 等入口实测。AOSP 的 fastbootd 从 recovery 进入，要求该 recovery 实现对应服务。[AOSP fastbootd](https://source.android.com/docs/core/architecture/bootloader/fastbootd)

同日对 `D:/TB371FC-release/R108-R5-reflash-20261122/super-parts-32m` 的 385 个现存 sparse 分片逐件核对长度与 SHA-256。清单的原始偏移连续，覆盖 12,884,901,888 字节，清单 SHA-256 为 `b001fadc5a65dccecf64404c9814280f27b556012450bedb1f4735c8465ab46c`。本机 R5 回退材料通过完整性检查。当前实体 `super` 已读回元数据，仍待逐个核对逻辑分区的内容与可用恢复入口。

从已校验的 sparse 分片直接流式读取五个 A 槽逻辑分区。五份归档内容的字节数和 SHA-256 均与 R5 发布清单相符，分区块范围与 173 读取的实机元数据相同。该过程不生成解包后的大型文件。当前设备上五份逻辑分区的内容仍需只读核对，可先做 `vendor_a` 以建立首个单分区回退对照。[离线逐分区校验](../../evidence/android/ufs-r5-logical-sources.txt) · [AOSP liblp 布局](https://raw.githubusercontent.com/aosp-mirror/platform_system_core/android-16.0.0_r1/fs_mgr/liblp/include/liblp/metadata_format.h)

178 认证 ADB 下确认实体 super 只读，先复验前 2 MiB 与 173 同一哈希，再直接读取 `vendor_a` 的连续 899,739,648 字节。实机 SHA-256 为 `69d0d33d3b2fc9fe95674693f4d5f51140fcb51e0ca4072018d8e7600ad32a65`，与旧 R5 完整包中的内容不同，与本机 v1.9.2 归档 `baked-kernelsu.json` 的 vendor 记录相同。旧 R5 vendor 无法作为当前 vendor 的精确回退件。此处仍需定位并核对实际的 v1.9.2 镜像，或者从只读实体区备份一次。[178 实机读回](../../evidence/los23/local-test-178-ack-host-ready-short/ufs-vendor-live-hash.txt)

179 复验同一实体 super 元数据，先用 4 KiB 二进制回读验证 ADB 导出，再从只读实体区备份一次当前 `vendor_a`。唯一大文件位于 `D:/capture/test-179-ack-ufs-rollback/vendor_a-v192.raw`，复算为 899,739,648 字节、SHA-256 `69d0d33d3b2fc9fe95674693f4d5f51140fcb51e0ca4072018d8e7600ad32a65`。同一启动还取得其余四个 A 槽逻辑分区的完整实机摘要。`odm_a` 匹配已校验的 R5 归档，`product_a`、`system_ext_a` 和 `system_a` 匹配 v1.9.2 清单，三份实际回退文件仍待核对。单分区恢复入口待实机验证。[179 回退取证](../../evidence/los23/local-test-179-ack-ufs-rollback/ufs-live-probe.txt)

## 最短的机内验证

1. 以 173 的 USB 启动、回退及同一次启动的 UFS 只读记录为起点。在确定写入前，按分区落实与当前系统匹配的完整恢复材料。
2. 如需减少开发时重复传输，优先从已存在且获得授权的可读文件系统验证机内缓存。需要独立确认空间、断电后再次可读、完整 SHA-256 和恢复入口。当前会话的测试 Android 使用可写 RAM data，所以通过 ADB 写入该 `/data` 只会写进 RAM。
3. 正式安装逐项准备 boot、system、vendor 及所需的 system_ext/product/odm 和匹配的 AVB 元数据。先确认已授权的单分区恢复入口和实际回读，再允许超出 recovery 的写入。机内启动的验收是在拔掉 USB 和 TF 卡后独立冷启动两次，随后验证数据持久化及救援路径。


# TB371FC A 槽回退材料复核

179 的真机读回作为比较基准。此前只完成 vendor 实机原始备份；Windows 发布目录中的同大小镜像并不能代替一致性验证。

本轮依循原始 v1.9.2 构建脚本，找到仍保留完整文件的 WSL 构建缓存，重新流式计算四个分区镜像完整 SHA-256。四个文件均与 179 真机摘要完全一致：system_a、system_ext_a、product_a、vendor_a。第五个 odm_a 与已逐块验证的 R108 R5 本机归档流式输出一致。合计五个 A 槽逻辑分区都有精确内容来源，不再需要为这五个分区重新发起全盘读取。原始镜像和全量日志留本机，另单独归档本机路径。

以上是**内容层**回退材料通过，不等于已验证能安全写回。181 的 fastbootd USB 连接仍抖动，182 的 bootloader-only 对照很稳。充电后先用现有 TWRP 做不写分区的 fastbootd 稳定性对照（不运行 libusb 描述符扫描，单个只读客户端，结束确认回同机 bootloader Fastboot），再推进 ACK 只读 UFS 探针。没有充足电量和可重复的独立回退，不能修改 Android 逻辑分区；不要整写 super。

证据：evidence/los23/local-test-179-ack-ufs-rollback/ufs-live-probe.txt（真机基准）；evidence/android/ufs-r5-logical-sources.txt（R5 归档流式输出）；本机 test-182 核对日志及布置说明。
