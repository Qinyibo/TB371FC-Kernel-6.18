# 项目进度

## 2026-11-20 · Day 1

- 建立独立私有实验仓库，并在 [Issue #1](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/issues/1) 跟踪第一阶段。
- 从旧工程读出四条分支的实际 SHA、`baseline-r108`、项目状态和回移植计划。
- 固定并在本地取得六个公开参考快照、Linux 6.18.64 与两条 ACK 的提交。已读同型号 6.12 的启动和交接材料、重点 DTS、触控补丁及 4.19 参考驱动。
- 检查 R5、KEEP 与 OriginOS 历史样本的 boot/DTBO，直接读取 R5 vendor SDK、FCM 与模块信息。确认 R5 历史 system 是 Android 16 / SDK 36，vendor 是 Android 11 / SDK 30。R5 与 OriginOS iter35 使用相同的 kernel、DTB 和 DTBO 样本，ramdisk 和 vendor/odm 分别不同。
- 验证两份 vendor 的 8 个已声明加载模块逐一哈希一致，均带 4.19 vermagic 和 `__versions`。两份 ramdisk 中 `fstab.qcom` 相同，`init` 不同。直接读取 OriginOS iter35 的 system，确认 Android 16 / SDK 36，并识别其 FCM 5 framework 矩阵。后续离线对比集中在 init、vendor/odm 用户态和 SELinux。真机与内核编译均未进入本轮验证。

- 定位 R5 与 OriginOS iter35 的不同首阶段入口和相同基础 init。抽查的 VINTF、关键 HAL 与 ODM 预编译策略一致，vendor SELinux CIL 不同。[启动接口证据](../../evidence/android/2026-11-20-init-vintf-selinux.md)
- 从 R5 存档解析三个 boot DTB 和 14 个 DTBO。BOE/Tianma 120 Hz DSC 参数与同型号 6.12 参考驱动核对。[设备树证据](../../evidence/dtb/2026-11-20-r5-panel-topology.md)

- 清点 8 个旧 vendor 模块的 429 个去重版本化符号，并补核存档 DTBO 两种面板的 `<120 144 60 30>` 动态帧率声明。[厂商 ABI 证据](../../evidence/android/2026-11-20-legacy-module-abi.md)

- 离线构建 Linux 6.18.64 ARM64 参考内核和 TB371FC 最小 DTB。后者两次结果一致，补丁及校验已保存。实编参考 `vmlinux.symvers` 中，旧模块的 429 个依赖有 261 个同名，168 个未匹配。[构建基线](07-BUILD-BASELINE.md)
- 增加只读 boot v2 检查脚本，验证三份真实存档及合成正常、异常镜像。

- 合并 R5 的 Kona v2.1 DTB 与 DTBO 2、7，两份的 UFS、microSD 与 UART 配置逐项一致。[供电与引脚证据](../../evidence/dtb/2026-11-20-storage-rails.md)
- 核对两条 ACK 的实际 ARM64 KMI 清单，Android 16/17 分别未列出 163/168 个旧模块符号。OriginOS iter35 framework 提供 6.12 的 FCM 202504 矩阵。[KMI 与 VINTF 初筛](../../evidence/android/2026-11-20-ack-kmi-vintf.md)

- Linux 6.18.64 参考配置完成 1,418 个 ARM64 模块的构建和 ELF 核验。完整参考符号表与旧厂商模块对比为 310 个同名，119 个未匹配。
- 只读 DTBO 检查工具通过真实 14 项存档与共享 payload、非法范围等合成测试。

- TB371FC UFS 拓扑补丁两次编译得到相同 DTB，已核对供电、复位与默认节点状态。[构建证据](../../evidence/build/2026-11-20-linux-6.18.64-reference.md#tb371fc-ufs-供电与复位描述)

- Android 16 ACK 的 50 项构建输入已固定并通过官方 Repo 离线解析；从历史 boot ramdisk 独立确认首阶段 ext4、逻辑分区、AVB 与后期 F2FS 文件加密要求。[ACK 构建输入](../../evidence/android/2026-11-20-ack-build-inputs-boot-storage.md)
- TB371FC SDCC2 供电、卡检测和 redriver GPIO 已加入 `BUILD_ONLY` 补丁，驱动对象与 DTB 在两个目录复编一致，9 项电源路径模拟通过。[SDCC2 构建证据](../../evidence/dtb/2026-11-20-sdcc2-wiring.md)

- Linux 6.18.64 的 UFS 早期内建配置已编译出 ARM64 `Image.gz`，ELF 符号和 `modules.builtin` 确认 Qualcomm host/PHY 均已链接，板级节点仍保留禁用。[专项构建](../../evidence/build/2026-11-20-linux-6.18.64-reference.md)

- 原生显示实验完成 NT36532 两种面板的 ARM64 模块构建，板专用 PHY 和面板对象复编一致，级别为 `BUILD_ONLY`。[显示实验](../../evidence/display/2026-11-20-linux-6.18.64-nt36532.md)
- Novatek SPI 触控参考完成 6.18 ARM64 模块链接，确认两种面板固件及 Adreno 650 固件在两个历史 vendor 样本中一致。按六项原型功能记录启动与观测路径。[原型离线输入](../../evidence/android/2026-11-20-prototype-inputs.md)

- BOE 与天马的双 DSI 和双 KTZ8866 设备树已复编一致。内建面板和背光的 6.18 ARM64 内核已链接，模拟验证了同步亮度和失败回退。[板级显示实验](../../evidence/display/2026-11-20-tb371fc-native-display-board.md)

- Linux 6.18.64 USB2 和 USB2+UFS 两份内存诊断镜像已构建，封装及两组 DTB 复验一致。USB2 真机尝试传输了镜像，bootloader 对 `boot` 返回 `unknown command`。设备已回到 R5，后续优先复核同型号 recovery/kexec 启动路径。[诊断构建与真机记录](../../evidence/build/2026-11-20-tb371fc-linux618-diagnostic.md)

- 根据历史实机日志优先验证天马 NT36532。已编译 DPU 压缩宽度修正、固件门控版触控模块与四份 USB2/显示/触控组合 DTB。实际刷帧和输入事件仍待实测。[组合设备树和模块](../../evidence/display/2026-11-20-tb371fc-linux618-display-touch.md)

- 链接 6.18.64 显示与触控完整内核，包含 CDC ACM、QCOM cpufreq、TSENS 和输入事件驱动。两份天马载荷已配好彩条、串口和逐项对照。[构建与载荷](../../evidence/display/2026-11-20-tb371fc-linux618-display-touch.md#完整内核与可测试载荷)

- R108 recovery 第一阶段已在真机启动。USB 串口记录 6.18 USB2 载荷加载至内存，再卸载。经 Magisk 核对了三个回退分区，原 TWRP 已刷回并核验。[恢复启动阶段与真机记录](../../evidence/build/2026-11-20-tb371fc-r108-recovery-load-check.md#2026-11-21-真机结果)

- 首次真机执行 4.19 到 6.18 的 `kexec -e`。USB 按时断开后 6.18 未出串口，约 38 秒后整机重启回 recovery。时序与 4.19 apps 看门狗约 14 秒的 bite 吻合，已刷回 TWRP 并 3/3 核验。第二版用 sysfs 关闭看门狗被 TZ 拒绝，跳转按设计取消。第三版用 `watchdog_v2.enable=0` 不启动看门狗，跳转后不再复位，但 6.18 仍未出 USB 串口，下一步加 ramoops 持久日志。[跳转记录](../../evidence/build/2026-11-21-tb371fc-r108-kexec-handoff.md)

- 6.18 新增 Adreno 650 固件初始化与 QCA6390 RC0 枚举两套独立载荷。已完成 ARM64 GLES 像素读回工具的交叉链接，并从两份 R5 设备树核对 WLAN 引脚与供电。两套载荷封装及解包一致，仍待真机。[GPU 与 PCIe](../../evidence/build/2026-11-21-tb371fc-adreno-pcie.md)

入口：[组合决策](04-ANDROID-KERNEL-DECISION.md)、[硬件清单](03-HARDWARE-INVENTORY.md)、[镜像证据](../../evidence/android/2026-11-20-offline-image-audit.md)。

## 2026-11-25 · 向协作者公开主机侧配方

- 把 2026-11-20/21 放在仓库旁边的主机构建脚本、DTS 中间稿、离线对照 JSON、以及 recovery / kexec 的原始串口与 SHA256 收进 `host-work/`，并增加 [协作者环境说明](12-COLLABORATOR-SETUP.md)。大镜像仍不入库，哈希见 `host-work/ARTIFACTS-SHA256.txt` 与 [跳转镜像校验](../../evidence/build/2026-11-21-tb371fc-r108-kexec-handoff.sha256)。
