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

## 2026-11-26 · TWRP 暖重启日志快照

- 核对上游 `exp/native-display-6.18@9ae8564`、`exp/android16-6.12@c09f273` 和第一阶段 Issue。沿用 11 月 25 日的 TWRP 暖重启读端，修复无界面模式仍等待 UI 日志的问题，并在 init 阶段把 boot ID、PMIC 日志、挂载表与 pstore 原始记录打包进 tmpfs。新镜像通过独立解包、主机回归和首份真机快照采集。USB 在写入对照标记前断开，暖重启回读仍待验证。[镜像、真机结果和交接](15-2026-11-26-TWRP-WARM-SNAPSHOT.md)

- 后续对照证实关闭应用侧看门狗后仍会重启。重启前抓到 CNSS 在 QCA6390 固件缺失后的超时，以及 WLAN 发起的系统级重启请求。单独屏蔽 recovery CNSS 后，同一 boot ID 运行超过 36 秒，越过原约 22 秒重启点。随后完成受控暖重启，pstore 已挂载但为空。新候选按要求保留在 A 槽 recovery。[运行证据与对照](16-2026-11-26-TWRP-WLAN-RESET.md)

- 恢复 TWRP 3.7.1_12-0 界面自启动。真机确认 DRM 提交与主菜单；修复 Novatek 松手序列中 `TOUCH_MAJOR=0` 覆盖 `TRACKING_ID=-1` 的问题。测试候选保留在 A 槽 recovery。[TWRP 界面和触控记录](17-2026-11-26-TWRP-UI-RECOVERY.md)

- 查明 R108 v3 传给 6.18 的 DTB 内存长度为零。用本机 FDT 和 iomem 生成 v4，保留第二阶段内核和 initramfs，真机装载通过但 6.18 CDC 未出现。跳过显式 USB 解绑后独立探针出现新的一轮 R108 启动；换回真实 6.18 Image 后 150 秒内仍未见第二阶段 CDC。[kexec 内存与入口定位](18-2026-11-26-KEXEC-RAM-AND-ENTRY.md)

## 2026-11-27 · 同机型参考与 R108 对照

- 核对上游后沿用同型号 Linux 6.12 的 CNSS 交接经验。R108 v5 实机确认其 WLAN 节点禁用、载荷已装载并收到触发，150 秒内仍无 6.18 CDC。按同机型 R87 的方法制作并实测单内存区 v6，结果相同。按 R226 配置准备早期控制台选项，并把同机型 framebuffer 入口标记移植到 6.18.64，完成补丁应用检查和 ARM64 交叉汇编。[源头、候选和真机证据](19-2026-11-27-UPSTREAM-KEXEC-REFERENCES.md)

- v7 在完整 6.18 Image 的入口跳板显示紫色色块，证实 R108 已完成控制权交接。真机确认 v8 随后切换成青色，原内核已执行到开启 MMU 之前。v10 真机显示 `MMU ON`，确认 `__enable_mmu` 已成功返回。v11 真机随后显示 `MAP OK`，确认 `__pi_early_map_kernel` 已返回。[画面检查点与镜像哈希](20-2026-11-27-KEXEC-FRAMEBUFFER-CHECKPOINTS.md)

- v12 显示 `VA OK`，确认已跳到虚拟地址入口。v13 显示 `C OK`，确认进入 `start_kernel`。v14 真机确认固件帧缓冲已能显示多行 Linux 启动日志。[实机与镜像记录](20-2026-11-27-KEXEC-FRAMEBUFFER-CHECKPOINTS.md)

- v14 屏幕日志定位到 CAM_CC probe 期间的 SError。v15 禁用 CAM_CC 后日志继续滚动，随后灰屏。v16 未观察到交接。v17 保留 v15 的启动设置并禁用 VIDEO_CC，真机在触发后重新启动 R108，150 秒内未取得 6.18 CDC。v18 实测用两次不同的 boot ID 确认设备重启。两轮 PMIC 原因文本一致，尚未得到复位位置或 6.18 CDC。v19 在 CPU0 对照中抓到 R108 的 `kexec` 等待栈，实物内核反汇编确认等待 `umhelper_sem` 写锁。v20 的运行时固件回退开关检查失败并卸载载荷，v21 从 R108 启动时关闭固件回退，首轮报告较早停止，随后证实再次重启。v22 在第二阶段添加屏幕 initcall 日志。[单变量对照与时间线](20-2026-11-27-KEXEC-FRAMEBUFFER-CHECKPOINTS.md#video_cc-对照与重启诊断)

- v22 录像确认已执行到 6.18 驱动初始化，随后灰屏、黑屏。USB 记录随后收到第二轮 R108，仍未收到 6.18 CDC。v23 加 `clk_ignore_unused` 排查未用时钟关闭对启动的影响。[录像和对照证据](20-2026-11-27-KEXEC-FRAMEBUFFER-CHECKPOINTS.md#video_cc-对照与重启诊断)

- v24 录像把灰屏定位到 SM8250 DISP_CC 注册附近。v25 禁用 DISP_CC 后越过灰屏，分段录像记录到 6.18 内核 21.045 秒，尾部反复打印 IRQ 127 的 SPMI 父中断描述符。设备随后重新启动 R108。v26 针对此次描述符打印做单指令对照，已刷入 A 槽 recovery。[录像、镜像与真机记录](20-2026-11-27-KEXEC-FRAMEBUFFER-CHECKPOINTS.md#disp_cc-对照与-pmic-父中断)

- v26 去掉完整 IRQ 描述符后，仍拍到 1,352,408 次被限流的诊断调用，设备随后复位。v27 将 SPMI 父中断改为上升沿，尾部画面未见限流汇总，仍在延迟探测期间复位。v28 的入口日志确认 STM 成功返回，最后打印 `[15.071727] probe start: f100000.pinctrl`，之后重启到 R108。该次交接时设备处于 bootloader Fastboot，A 槽 recovery 保留 v28。[v28 结果、证据与接续位置](20-2026-11-27-KEXEC-FRAMEBUFFER-CHECKPOINTS.md#v28-真机结果与交接)

- 在 Intel macOS 编译同型号 QEMU 11.1.3 并采集 GENI 串口。v28 载荷在生成 DTB 和经适配的板级 DTB 下均进入原 `/init`，独立的 TLMM 与 SPMI/PDC 路由测试通过。QEMU 验证仅移除 TLMM `wakeup-parent` 的对照后，在真机刷入 v29。USB 与新 R108 boot ID 确认移除该属性后仍复位。[QEMU 与实机对照](21-2026-11-27-QEMU-TB371FC.md)

- v30 只禁用 TLMM 节点。QEMU 先确认仍能进入诊断 `/init`，真机随后收到第一份完整 Linux 6.18 CDC 报文，八核在线，尚未枚举到存储分区。[QEMU 与实机对照](21-2026-11-27-QEMU-TB371FC.md)

- v31 真机 CDC 已回传完整扩展报文，确认八核在线。UFS host 和 PHY 在当前 DTB 均禁用。设备状态、镜像校验值、QEMU 复现和接续方向见 [v31 交接](22-2026-11-27-LINUX618-USB-HANDOFF.md)。

- v32 重新启用 TLMM 并保留全部 GPIO 0–180，真机再次取得完整 6.18 CDC 报告、八核在线。结合 gpiolib 的有效 GPIO 方向读取路径，v33 仅放开 UFS_RESET（GPIO180）后也取得完整报文。v34 随后仅启用 UFS host/PHY，150 秒内未见第二阶段 CDC 或新 R108 枚举，继续拆分该功能路径。[TLMM 对照记录](22-2026-11-27-LINUX618-USB-HANDOFF.md)

- 用户补充 v34 日志结束后灰屏，并已手动进入 Fastboot。按最新要求更新为先 QEMU、再真机针对性修复。v34 实际载荷与经计时器适配的板级 DTB 在 QEMU 中于 4.726493 秒进入原 `/init`，但 UFS host/PHY、GCC 与 RPMh RSC 均仍延迟探测，目标 UFS 路径尚待补齐依赖后验证。[当前交接](22-2026-11-27-LINUX618-USB-HANDOFF.md)

## 2026-11-28 · 源码重建与无人值守接续

- 最近的真机基线仍是 [v37](23-2026-11-27-UFS-PHY-ISOLATION.md)。确认八核在线、完整 CDC 回传和六个 UFS LUN 与分区枚举。该轮结束时已恢复 TWRP 并核验 ColorOS 15 启动。
- 新分支实现 6.18.64 与 R108 的源码构建和 boot v2 两级打包，补上 A/B/full DTS、CDC 双向诊断、硬件看门狗配置、系统 ADB 回 Fastboot 和 recovery-only 队列。Windows 上通过源码补丁应用、A/B/full 内存图模拟和 host 写入边界检查。
- M2 将现有显示、触控、Adreno、WLAN 补丁排成同一 6.18.64 源码序列。新增磁吸键盘 wake/reset、QCA6390 Bluetooth 和 SDCC2 独立 DTB。20 个补丁均通过应用检查，另备 Android 16 配置片段。详见 [无人值守交接](24-2026-11-28-OVERNIGHT-SUMMARY.md)。
- 当前会话 WSL2 启动被拒绝。新候选未生成 Image/DTB/.ko/recovery，未达到 `BUILD_ONLY`，本轮无真机写入。

### 11-28 离线接续

- 新增原厂 `0x0103` 电池 ID 与 MM8013/I²C3 探测 DTB。引入 PS5169 参考驱动及模块配置，暂未连接其板级设备节点。M2 累计 23 个补丁通过应用检查。
- 固定并核对 TFA9894 补丁、MTP guard 和 26,245 字节 QS 容器；在 6.18.64 源码快照验证补丁、guard 和 whitespace。增加 TFA9894 与 SM8250/QDSP6 模块独立构建脚本。
- Windows 枚举出新 Android Bootloader 接口，当前 WinUSB 打开请求被拒绝，持续走离线路径。相关模式、序列号差异与构建入口在[交接记录](24-2026-11-28-OVERNIGHT-SUMMARY.md)。
- 增加 CDC 动态模块传输。加入 full 档 M2 统一编译，诊断 Image 与模块共享一次构建并保留 SHA-256、`Module.symvers`、kernel release。选择性应用 USB2/UFS 与 recovery DTS 的源码组合已检查，主机侧模块验真和分块传输通过模拟。
- A/B 可用固定 v37 FDT/audit 生成 162 MiB 候选 DTS，无需等 R108 重新导出内存。以真实归档做 mock FDT 工具测试，两档及错误审计拒绝均通过。full 继续使用实测 FDT 与 iomem。
- Windows 的 Bootloader PnP ProblemCode 为 0，WinUSB 已加载。当前命令进程属于低完整度 AppContainer、无包身份，打开接口返回 Win32 5。WSL2 启动仍拒绝访问。
- 绑定 v37 回退备份至原设备，增加新设备的只读 recovery 采集及序列号、槽位、SHA-256 验证。完成 host 模拟，通过跨设备误配拒绝。Windows 权限升级入口已实际尝试并记录拒绝结果。

### 11-28 实机接管与全量离线构建完成

- 解除本机环境阻塞后完成 `HA1W0JA3`（ColorOS 16 R5 `OPD2413_16.0.0.210(CN01)`，A 槽）真机采集：`recovery_a` 备份一致性校验通过（`2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7`）。
- 构建并实机加载 `tb371fc_pon_fastboot.ko`（`a91213a7...`），验证 PM8150 `0x088f` 从 `0x00` 写入 `0x04` 可免按键重启进 Fastboot，同时证实 `misc` 保留 `boot-recovery` BCB 导致 `fastboot reboot` 回到 `recovery_a`（经原厂 TWRP 启动一次已无损清除并返回 ColorOS 16）。
- 补齐 `CONFIG_WATCHDOG_SYSFS=y` 与 `&spmi_bus/pmic@0/pon@800` 最小节点，实机验证 **Profile A2**（`025be9dbfeb9...`）：八核 `0-7`、六个 UFS LUN、`hardware watchdog armed` 与 120s `start_autoreturn` → `/bin/tb371fc-reboot` 免按键返回 Fastboot 全部 `VERIFIED_ON_DEVICE`。
- **Profile B2**（`737852b0ec0e...`）Stage-1 在真机采集到完整 `r108-runtime.dtb`（972,768 B，`28d75a33...`）和 `r108-iomem.txt`（10,584 B，`df115f7f...`）；Stage-2 因 `<40 4>` + `wakeup-parent` 差异于 CDC 前复位（`STOP_DEVICE_OFFLINE`），设备安全循环于 Stage-1 等待音量减进入 Fastboot 恢复。
- 修复 `prepare-tb371fc-kexec-memory.py` 的 `/reserved-memory` 直接查询及 `android16` `CONFIG_SECURITY_NETWORK=y` 依赖，在 WSL2 ext4 完成 `full`（`ec27e006...`，约 7.17 GiB / `7,702,966,272` B 可用 RAM）、`m2-unified`（`7ee28ede...`，含 1,370 个 `.ko`）、`m2-linux`（1,375 个 `.ko`）、`m2-android16`（1,372 个 `.ko`）与 `audio`（`snd-soc-tfa98xx.ko` + `snd-soc-sm8250.ko`）全量 `BUILD_ONLY` 构建并全部通过 `sha256sum -c`。详见 [接管与构建总结](24-2026-11-28-OVERNIGHT-SUMMARY.md)。

### 11-28 早间真机复验

- R108 Stage-1 支持串口 `TB371FC-FASTBOOT` 退出，真机验证命令回到 Fastboot。Stage-1 也把 bootloader 重启帮助程序接入超时回退路径。
- `full-safe` 使用保守的 `<0 180>` 并移除 TLMM `wakeup-parent`，真机完成约 7.17 GiB 内存、六个 UFS LUN、两次一致的 `boot_a` 首 4 KiB 读取、看门狗激活和回 Fastboot。
- `m2-unified-safe` 真机通过 USB CDC 加载 MM8013、KTZ8866、NT36523 面板和触控四个模块。实际屏幕、背光、触控和电量计功能仍待验证。
- TLMM 探测的回程检测曾超时。随后串口仍能响应，并于北京时间 08:45 成功返回 Fastboot。精确 GPIO 保留范围和本轮结束后的系统恢复仍待确认。见[真机复验记录](24-2026-11-28-OVERNIGHT-SUMMARY.md#早间真机复验)。

### 11-28 GPIO 隔离验收

GPIO 28、29、30 单独放开均复位，31–32 同时放开也复位。最终候选以十进制 `<28 4>` 保留 GPIO 28–31，保持 PDC `wakeup-parent`。`fdtget -tx` 对同一组值输出 `1c 4`。候选真机确认 TLMM probe、CDC、八核、六个 UFS LUN、两次一致的 `boot_a` 首 4 KiB 读回及硬件看门狗。独立从 recovery 镜像提取第二阶段 DTB，核对约 7.17 GiB RAM、TLMM/PDC 及 UFS 节点。源码候选的 DTB 验证也通过。

北京时间 09:17，原 TWRP 已恢复，平板回到 ColorOS 16 `OPD2413_16.0.0.210(CN01)` 的 A 槽。`recovery_a` 回读哈希与同机备份一致。

同机 R108 日志显示天马 NT36532 面板成功绑定。下一轮采用天马面板路径，先验双 DSI/背光及可见测试图，再验触控事件。

[GPIO 验收与恢复日志](../../host-work/outputs-raw/tb371fc-linux618-antigravity-20261128/tlmm-28-4-and-restore.log)

### 11-28 device01 Android 16 软件安全服务

本地协作分支延续 test-009 的真机结果。从串口确认 Android SDK 36、SELinux enforcing、`vold` 与 `keystore2` 运行，启动停在 `android.security.maintenance` 注册前，ADB 对应的 APEX 与 FunctionFS 路径尚未出现。软件 KeyMint 和 Gatekeeper 的 RAM vendor 候选已在 SSH 主机完成 EROFS 和 R108 打包。研究分支 `519686f` 的 QCA6390 双频扫描与天马组合日志供同型号对照。本机保存的 `bdwlan.elf` SHA-256 匹配其扫描实验的板级输入，Linux 无线传输需获准的测试 AP。[本机 Android 交接](../../handoff/2026-11-28-los23-native.md)

test-010 至 test-012 已完成三轮新的真机取证。Gatekeeper APEX 先通过 bootstrap 扫描，随后 test-011 取得了完整 apexd loop 预分配日志。test-012 保留硬件看门狗后进入 Android 第二阶段，记录到 KeyMint 可执行文件为 `unlabeled`、Gatekeeper SharedSecret 服务上下文被 SELinux 拒绝、Gatekeeper 进程退出，以及 `android.security.maintenance` 未安装或未能按 lazy AIDL 启动。设备均回到同机 A 槽 Fastboot。下一步修正 vendor file contexts、service contexts 和 APEX 内服务路径，再进行单一变量真机复验。证据见 `evidence/los23/test-011-devkmsg/` 和 `evidence/los23/test-012-retained/`。

### 11-29 SSH 云端复现与 IPI 追踪

研究分支 `8df2a0d` 已验证软件 KeyMint 和维护服务，并记录 6.18 的跨核等待及两次 6.12.114 的早期启动停滞。当前 SSH 缓存中的 test-012 已重新打包，整镜像与第二阶段载荷和原设备轮次一致。使用本机板级输入接续 CSD/IPI 诊断，候选配套 RAM vendor 已完成 SDK 36 运行库和文件标签的离线回读。各轮输入、命令和验收结果见 [11 月 29 日交接](../../handoff/2026-11-29-cloud-reproduction.md)。

SSH 云端已重建并回读 `device01-ipi`，本机被动真机轮次通过三份 RAM 镜像摘要和 `earlyBootEnded`，在 Wi-Fi CAPEX 开始解压后记录到 Boot HAL 第二次启动。R108 随后记录一次新的载体启动并回到同机 A 槽 Fastboot。尚未达到 ADB 或框架启动，复位来源待确认。研究分支 `2386014` 已在真机验证预编译 SELinux 策略可加载，仍出现同一最后可见阶段。后续单独检验 Boot HAL 自动重启。[本机脱敏证据与清单](../../evidence/2026-11-29/cloud-resume/device01-ipi/)

已对照研究分支 `e58fc26` 在 SSH 云端打包两个候选并完成本机真机验证。NCM 卸载轮三份镜像通过校验，CDC 重新枚举后通过 `earlyBootEnded`，开始解压 Wi-Fi CAPEX，随后复位，ADB 未枚举。CDC-only RAM loop 探针的三次卸载均返回，确认每次 CPU1–7 入队和 CPU0–7 回调进入及退出，并通过 fixture 校验。复位定位继续用 NCM 卸载版隔离 Android 阶段并保留故障日志。[复现交接](../../handoff/2026-11-29-cloud-reproduction.md)
