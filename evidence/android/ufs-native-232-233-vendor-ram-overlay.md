# TB371FC 232–233 · 只读 vendor 叠加

用同机回退备份的 `vendor_a` 作 EROFS 底层，从 228 取 `etc/fstab.qcom`、`etc/fstab.tb371fc` 和 `etc/ueventd.rc` 制成 36,864 字节只读 EROFS。主机在原挂载点上用两个只读底层叠加，2,792 个条目与 228 的内容、权限、UID/GID 和扩展属性相符，保留 fstab 硬链接。小镜像 SHA-256 `b0558298ea00a845fbb2934cabd81b90295c18dc018219a0a0315371ee4b41ba`。相较之下，整镜像按 4 KiB 区块对比会改动 480,710,656 字节。

232 启动镜像 SHA-256 `913560f6165d8486ff257088c09228adf37849849af24da70be48ae668eb1ac6`。首阶段将小镜像以只读方式挂在 `/postinstall`，加载同构建 overlayfs 模块。Android 报告跳过设备树的 `tb371fc_vendor_overlay`，仍使用原 vendor fstab，随后 `init_user0` 以状态 25 失败。主机识别到同一设备 Fastboot，恢复并完整回读原 TWRP。

233 把同样的挂载项放进首阶段 ramdisk 的 `fstab.tb371fc`，保留原 AVB 参数和设备树中的其他内容。启动镜像 SHA-256 `636ec55371e7d036e8e129d1651e4169718ab5ae68535a4baaa3c0525046ee29`。内核 9.098 秒实测 `overlay-tb371fc-vendor-ram` 成功挂在 `/vendor`，此前从机内 UFS 映射 `dm-4` 直接挂载 EROFS。15.798 秒日志确认加密数据卷选中 RAM 的 `/dev/block/loop6`，并运行 F2FS 格式化。随后 vold 等待 `android.hardware.boot@1.0::IBootControl/default`，ADB 未枚举，框架启动未完成。内核约 120.25 秒自动回同机 Fastboot，原 TWRP 已恢复并通过整块校验。233 前后 `vendor_a` 整块 SHA-256 都为 `b08b1c213f00078be587f28bfeed298f2db80f1e36f463d266d28f38d25cd016`。`boot_a` 和实体 `misc` 读回与既有基线一致。

233 已验证从机内 UFS 读取底层 vendor 并在内存中替换试验文件。旧 vendor fstab 的 `/misc` 使用 `/dev/block/bootdevice/by-name/misc`，原先 229 的 DT fstab 另提供 `/dev/block/by-name/misc`。该差异在 ramdisk fstab 路线下应单独对照，当前尚未证明它就是 Boot Control HAL 等待的原因。[AOSP 首阶段 fstab 要求](https://source.android.com/docs/core/ota/dynamic_partitions/implement#fstab-changes) · [AOSP 默认 fstab 的 misc 查找](https://android.googlesource.com/platform/bootable/recovery/+/main/bootloader_message/bootloader_message.cpp)

原始记录在 `D:/capture/test-232-vendor-ram-overlay/` 和 `D:/capture/test-233-ramdisk-fstab-overlay/`。设备最后停在原 TWRP。

## 234 · Boot Control 路径对照

保持 233 的 Image、DTB、boot v2 命令行、首阶段 init 和全部其他 ramdisk 内容不变。只替换 36 KiB 只读层的两个硬链接 fstab 内容，将 `/misc` 的设备路径从 `/dev/block/bootdevice/by-name/misc` 改为 `/dev/block/by-name/misc`。

234 镜像 SHA-256 `eaa701d4667c0ff13a8006729dfc2c4ff13e2250ac5a1c7015abeda31ca09e62`。真机 9.135 秒挂载 vendor 只读叠加层，24.375 秒 `cryptfs init_user0` 返回 0。同机认证 ADB 在 32.50 秒完成 RAM PDB fixture 权限探针，此操作只涉及 RAM 中的 loop54。随后 `system_server` 进入 Phase 1000，48.46 秒读到 `sys.boot_completed=1`。同次读取确认 vendor 来自 dm-4 加只读叠加层，F2FS `/data` 使用测试加密卷，内屏背光属性由 root:system 以 0664 权限持有。屏幕实体画面未作现场确认。

通过同次认证 ADB 请求返回 bootloader，设备枚举同机 A 槽 Fastboot。已恢复原 TWRP，`recovery_a`、`vendor_a`、`boot_a` 与 `misc` 的完整回读都匹配既有基线。设备停在原 TWRP。原始文件位于 `D:/capture/test-234-vendor-native-misc/`。

## 235 · 同一载荷走普通 boot_a

235 完整保留 234 boot v2 镜像，其余补零至 100,663,296 字节。补零后 SHA-256 `328e89928e3f00b5bcbcb880d64bccce6b501bafd0d6f958f1068d6c322dce00`。Fastboot 只刷同机 A 槽 `boot_a`，保留原 TWRP 与已有机内 system/vendor。普通重启命令返回后 15.44 秒重新识别同机 A 槽 Fastboot，CDC 0 字节，ADB 未枚举。原 TWRP 对写入的 96 MiB 读回匹配，再写回原 boot_a 并核对 96 MiB 摘要。最后从原 TWRP 读回 `boot_a`、`recovery_a`、`vendor_a` 和 `misc`，均匹配既有基线。恢复重启命令曾收到 Fastboot 状态字符异常，实际进入 TWRP 并完成读回。

该对照排除了 234 使用的 Android 用户态内容能否在诊断入口完成启动这一变量。尚未取得普通开机下 ABL 交接或 ACK 早期的直接观测，不能把 235 判成已定位的 ABL 故障。原始文件位于 `D:/capture/test-235-boot-a-234-control/`。

## 236–237 · gzip 加载路径对照

236 从已实测通过的 234 提取原始 ARM64 Image，只改变内核存储编码为 gzip，解压回读与 234 的 Image 逐字节一致。ramdisk、DTB、命令行及其余 boot v2 字段与基线一致。236 为 26,656,768 字节，SHA-256 `320f5e46b0f304b4b4b71d3587bbdfdb66dec9243d5bde91e240c4c832379cbf`。从 `recovery_a` 实测到认证 ADB，内核 uptime 50.08 秒时 `sys.boot_completed=1`，随后请求返回 Fastboot，恢复原 TWRP 并校验整分区。

237 将同一份 236 镜像补零至 96 MiB，只通过 `boot_a` 发起普通启动。SHA-256 `61245d76d1ea588b45f0afadeaf53e146353d6937e204be1ba8a20fa127397f1`。在重启命令响应后 15.42 秒重新枚举同机 Fastboot，未收到 CDC 字节或 ADB。这与 235 的 15.44 秒回退一致。gzip 封装在 recovery 路线有效，普通启动失败依旧。235、237 均未观测到 ABL 向 ACK 交接的直接信号。本轮恢复前、后均通过原 TWRP 检查目标分区，最终 `boot_a`、`recovery_a`、`vendor_a` 和 `misc` 全量哈希匹配试验前基线。设备最后为原 TWRP，电量 64%。

235、237 回到 TWRP 后只读检查引导日志分区。两个 `logfs` 镜像的 SHA-256 均为 `b8b5ac87f3d954404fc7ecbdd9ee3b5b0cf5691e5006e6ec55db4c899ff61220`，以只读 vfat 挂载后无文件。237 的 64 MiB `logdump` 只有偏移 0x3c00000 处的 13 个非零字节，包含 ASCII `MARKER-AT-60M`。无本轮可用的 bootloader 日志，且该取样发生在回到 TWRP 之后。235 之后 TWRP 读取的 PMIC Hard Reset / PS_HOLD 仍无法归因到普通开机失败这一跳。该轮没有向 `logfs` 或 `logdump` 写入任何内容。

普通启动时继续沿 USB 初始化之前的直接观测推进，优先找同机板载 UART 测试点和电平，先用可用镜像确认连线和早期输出。记录保存在 `D:/capture/test-235-boot-a-234-control/`、`D:/capture/test-236-gzip-loader-control/` 和 `D:/capture/test-237-gzip-normal-control/`。
