# TB371FC Linux 6.18 Preview 1 底层适配基线

2026-12-09（北京时间）。基线为协作分支 8cca04ccbd1e744649f9cdc8969cd9fab46668af。内核上游为 Android common c22205f6c5bc5c483d45ffd8d39340a505976a2a，固化源码树为 b92d2f87b5e0140ad92c8877638a1f679fc90b93。其他分支的审计起点见 [引用快照](refs.txt)。

本分支的交付目标是可复用的 Linux 6.18 硬件适配底座。完整 LOS、Android
ROM 和具体 ROM 的 device/vendor 产品树属于后续消费者工程，不是本分支的
必要构建依赖。

## 底层构建

使用区分大小写的 Linux 文件系统。ACK 源码有 13 组仅大小写不同的路径。安装 GNU make、C 编译器、bison、flex、OpenSSL 与 libelf 开发包、pahole、bc 和设备树工具。Clang 使用 Android prebuilts clang/host/linux-x86 提交 af3fae2c8e67673c43217d0cf75dbf3f268de272 的 clang-r596125。将已有合法来源的原厂固件放到独立目录，路径和 SHA-256 以 [固件清单](embedded-firmware.sha256) 为准。

外部依赖的最终审计见 [external-dependencies-final-audit-20261211.md](external-dependencies-final-audit-20261211.md)。公开工具可用 `scripts/preview/fetch-public-tools.sh` 获取并用 `verify-public-tools.sh` 检查。该审计明确列出仍需从合法原厂 ROM 恢复的受限固件、initramfs、vendor-pack 和回滚 DTBO 资源。
`a650_sqe.fw` 的正式 Q00028.1 来源与历史 vendor-pack 变体见 [firmware-variants-20261211.md](firmware-variants-20261211.md)。

原厂资源恢复方法和已确认的 TB371FC PRC 工厂版本见 [factory-resource-recovery-20261211.md](factory-resource-recovery-20261211.md)。

运行 `scripts/preview/build-preview.sh OUTPUT_DIR CLANG_BIN FIRMWARE_DIR`。入口直接使用固化源码与 `tb371fc_defconfig` 同轮构建 Image、模块与板级 DTB/DTBO。构建过程生成独立的校验清单。

需要生成底层 boot/vendor 侧产物时，准备资源工作目录后运行
`scripts/preview/pack-bottom-layer.sh WORK_DIR OUTPUT_DIR/kernel OUTPUT_DIR/package`。
详细输入要求见 [底层构建说明](bottom-layer-build.md)。

云端已生成 [1,364 个模块与核心产物哈希](kernel-build.sha256)。S5K4H7 模块包含 __versions 段，vermagic 为 6.18.65-tb371fc-android16-firststage+ SMP preempt mod_unload modversions aarch64。未完成全新 clone 构建与设备端加载验证。

## 整合范围与状态

| 范围 | 来源与最终位置 | 本候选状态 |
| --- | --- | --- |
| UFS、8 GB、Pogo、显示、USB、相机、指纹、音频板级配置 | 12 月 9 日 #15 镜像的 DTB，见 HANDOFF-2026-12-05-ACK618-UFS.md。固化至 kernel/arch/arm64/boot/dts/qcom/sm8250-lenovo-tb371fc-ufs.dts，普通启动覆盖层单独编译 | DTB、DTBO 编译通过，覆盖合并后 /chosen 返回 entry-2。DTS 仍使用部分数字 phandle |
| NT36523、书写笔、双 DSI、60/120/144 Hz、背光 | patches/display、patches/touch、patches/ack-61865，驱动进入 kernel/drivers 对应子系统 | 编译通过。旧 60Hz 单档对照由多刷新率实现替代。原服务器恢复的 panel follower 生命周期已固化到 `kernel/drivers/input/touchscreen/nt36523/`，并保留 0005、0006 作为追溯补丁 |
| Venus | ACK 补丁 0012、0017、0018、0020、0021，固化于 kernel/drivers/media/platform/qcom/venus | 编译通过。花屏与 ByteBuffer 问题见 12 月 9 日历史交接 |
| Codec2 | 提交 eb594b7f46997c7d5f3fe8bf36011b507b0746dc 的项目快照加已持久化压缩输入同步, 固化于 android/c2-v4l2 | 在已有 LineageOS Soong 图中复编组件库，SHA-256 为 1b5ce456b7bf8b2e780acebd7a76eb4cd1b9d3163224ccbf0a12f0638d985bdc，与历史已刷入的库完全一致。完整 Android 产品、APEX 签名及 Vendor 安装尚未验收 |
| 双摄与后摄 AF | ef97d2f、ca4cab3、f0db641，驱动进入 kernel/drivers/media/i2c | 编译通过，Camera HAL 仍待正式产品集成与二进制来源核对 |
| QS 音频 | 本地 audio-qs 归档的 121d75c TFA98xx 源码进入 kernel/sound/soc/codecs | 编译通过，四功放用户态路由、USB 音频与容器固件仍待候选验证。单功放枚举锁定实验留在原分支 |
| PD/PPS、笔充电、Goodix | ab7d17e、5c8c1e0、b8ad652，源码进入 kernel/drivers/power/supply、input/misc 与 tee | 编译通过，SMB1396/CTN730 板级绑定与 Gatekeeper 用户态仍待整合和候选验证 |
| PS5169、microSD、蓝牙 | patches/peripherals、patches/platform、ACK 0009，固化于 kernel/drivers 与 kernel/net | 已整合。DP、OTG、MTP、microSD 和蓝牙候选行为待实测 |
| 传感器、霍尔、人脸、休眠 | 原分支的 SLPI、hexagonrpcd、霍尔服务及电源记录 | 仍待独立 Vendor 构建验证。霍尔桥接器保留在用户空间 |
| 原生 Vendor、相机与音频 HAL、SELinux、VINTF、Gralloc、init | 历史源码与证据保存在 tools/、scripts/los23/、docs/PORTING/ 及来源分支 | 作为独立外部资源输入管理。资源位置、哈希、恢复方式和不可公开文件边界见 `recovered-resources.md`、`vendor-pack-audit.md` 与 `bottom-layer-build.md` |

已有补丁保留作追溯。诊断用 NMI、kexec/recovery 路线及 Venus 试验补丁不进入构建入口。历史设备验证见仓库交接文档。当前候选的底层构建入口不依赖 LOS，历史设备镜像仍单独标注其来源和验证状态。

最终收尾构建、打包哈希、资源边界和后续 ROM 复用方式见
[最终交接文档](final-handoff-20261211.md)。
