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

### 11-28 天马双 DSI 与背光

- WSL2 ext4 完成 Linux 6.18.64 Tianma M2 构建，校验了 Image、DTB、`Module.symvers` 和同次 1,370 个 ARM64 模块。R108 两阶段 recovery 每版重复打包一致，R5 为 75,198,464 B，SHA-256 为 `d65f382f15d2058a1d395b12d8b41dcaf8f032acd843c31eb93aa7ece3dfaa07`。
- `HA1W0JA3` 真机确认 USB CDC、八核、约 7.17 GiB RAM、六个 UFS LUN、硬件看门狗及回 Fastboot。MSM DPU 驱动两个 DSI 和 PHY，`DSI-1` 以 2944×1840、120 Hz 运行。R5 从 `msmdrmfb` 完整读回彩条并核对哈希，两颗 KTZ8866 的亮度寄存器同时由 511 调到 1535，再恢复为 128。
- 实体屏与触控事件待现场确认。北京时间 10:06，设备在 A 槽 Fastboot，`recovery_a` 保留 R5。[复现命令、哈希与真机证据](25-2026-11-28-TIANMA-DISPLAY-HANDOFF.md)

### 11-28 Adreno、Wi-Fi 与 Android 交接

- Adreno 650 已在 Linux 6.18.64 通过 Freedreno GLES 真机测试，读回两个三角形的预期红绿像素。[Adreno 交接](26-2026-11-28-ADRENO650-HANDOFF.md)
- QCA6390 装入按实测键匹配的同机原厂板级 ELF，两轮独立启动均注册 `phy0` 并成功扫描，分别发现 29、23 个 BSS。两轮均验证 CDC、八核、六个 UFS LUN 和回 Fastboot。关联及联网仍待获准的测试 AP。[Wi-Fi 交接](28-2026-11-28-QCA6390-SCAN.md)
- 协作分支另有天马触控的 96 个真机 evdev 事件，坐标校准、休眠恢复和 Android 输入待测。LineageOS 23 的 test-009 已在 6.18.64 上挂载 RAM 中的镜像，进入第二阶段 init、接管看门狗，并取得 Android 串口 shell。USB ADB、Zygote 和 Android 启动完成仍待验收。[触控实测](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/blob/8753ae3/evidence/2026-11-28/touch/summary.md) · [Android 真机交接](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/blob/8753ae3/handoff/2026-11-28-los23-native.md)
- 同一个 6.18.64 镜像两轮真机通过天马双 DSI 彩条、双 KTZ8866 寄存器、QCA6390 双频扫描、Adreno GLES 硬件像素回读和回 Fastboot。Android 轮次将沿用同机回退路径。[组合实测与复现](29-2026-11-28-INTEGRATED-SMOKE.md)
- 本机 LineageOS 23 候选通过三份 RAM 镜像校验，在 SELinux enforcing 下进入第二阶段 init。串口读到 Linux 6.18.64、SDK 36、A 槽、system/vendor 只读挂载、Binderfs 和运行中的 Android 看门狗。ADB、Zygote 和完整 Android 启动仍待验证。[Android 本机复现](30-2026-11-28-LOS23-LOCAL-CDC.md)
- USB NCM 真机重复了 Android 16 串口启动。三份镜像的传输加设备校验由约 16 分 20 秒缩短到 4 分 16 秒，测试后确认回 Fastboot。[NCM 取证](30-2026-11-28-LOS23-LOCAL-CDC.md)
- 软件 KeyMint / Gatekeeper 的 RAM vendor 候选已打包并上机。三份镜像校验通过，system 与 vendor 已挂载，但 SELinux 策略仍在编译时看门狗窗口到了，设备回到 Fastboot，未能完成控制台探测。[软件安全首轮结果](32-2026-11-28-LOS23-SOFTWARE-SECURITY.md)
- 现场确认天马原生彩条两半完整，固定亮度 50 秒无可见波动。横屏左上角有一个小黑点待原厂对照。实际点按与划动采得 96 个 evdev 事件，含 3 次接触与变化的 X/Y 坐标。组合候选通过 GPU 真机回读、Wi-Fi 扫描及回 Fastboot。[彩条、背光与触控现场验收](31-2026-11-28-TIANMA-VISUAL-TOUCH.md)

### 11-29 LineageOS 23 早期 RCU stall 对照

- Qualcomm 看门狗由内核预启动并有界续喂后，test-013 与 test-014 均在 SELinux 编译期间记录 RCU stall，约 479 秒达到硬件预超时后返回同机 Fastboot。仅禁用 cpuidle 的 test-014 将报告的故障 CPU 从 6 变为 7，未越过编译。保持其余输入不变做 `maxcpus=4` 对照，软件 HAL 注册和 ADB 尚待真机取证。[诊断、复现与日志](33-2026-11-29-LOS23-PERMISSIVE-WATCHDOG.md)
- test-015 的四核对照在进入 Android 前复现 CPU 1 的 RCU stall。test-016 真机验证 GICv3 和 PMU 启用伪 NMI，随后仍停在策略编译并经看门狗返回同机 Fastboot。发现早期 `qcom-cpufreq-hw` 因 L3 interconnect 路径不可用推迟探测，下一轮实测内建 EPSS L3 provider。[调用栈和伪 NMI 证据](33-2026-11-29-LOS23-PERMISSIVE-WATCHDOG.md)
- test-017 内建 EPSS L3 后，真机八核在线，三簇 CPUFreq `policy0/4/7` 均注册并绑定 `qcom-cpufreq-hw`。system 板端校验通过，vendor 传输连接重置，Android 后续仍待取证。[三簇状态实测](33-2026-11-29-LOS23-PERMISSIVE-WATCHDOG.md#test-017-epss-l3-内建与三簇-cpufreq)
- 同一 test-017 镜像采用限速 NCM 复测，三份 RAM 镜像板端校验通过，进入 permissive 的 Android 第二阶段。原生 watchdogd 配合硬件 `active` 状态，Gatekeeper 和其 SharedSecret 已在 Binder 注册。KeyMint 反复以状态 1 退出，维护服务、ADB、Zygote 和桌面仍未验收。测试后主动回同机 Fastboot。[复测与服务状态](33-2026-11-29-LOS23-PERMISSIVE-WATCHDOG.md#test-017-复用镜像并限制-ncm-发送速率)
- test-019 在同一轮真机验证 L3 和伪 NMI。三份镜像通过，八核 PMU 均有中断计数，进入第二阶段后 CPU 2、3 报 RCU stall，未取得两核 PC。另已离线确认 SDK 36 KeyMint 的两项库依赖存在代际符号差异，test-020 私有库候选已出镜像。ADB 和桌面仍待实测。[实测与 KeyMint 对照](33-2026-11-29-LOS23-PERMISSIVE-WATCHDOG.md#keymint-依赖核对与-test-020-候选)
- test-020 私有库候选真机进入第二阶段，但在 KeyMint 启动前复现看门狗预超时。test-021 保持三份 RAM 镜像及第二阶段载荷，只加 `cpufreq.off=1` 对照。[真机与命令行差异](33-2026-11-29-LOS23-PERMISSIVE-WATCHDOG.md#test-020-真机到达-keymint-之前)
- test-021 真机首次越过软件安全服务关口。KeyMint 四项接口和 Gatekeeper 通过 VINTF 检查，`vdc keymaster earlyBootEnded` 返回 0。常规 apexd 启动后仍出现 CPU 5 RCU stall，ADB 和桌面待测。平板经现场按键恢复同机 Fastboot，后续用 `nohz=off` 单变量对照。[安全服务与 RCU 串口](33-2026-11-29-LOS23-PERMISSIVE-WATCHDOG.md#test-021-停用-cpufreq-的单命令行对照)
- test-022 复现四项 KeyMint 服务并取得真机 `linker64 --list`，两份 SDK 36 库都从私有路径解析。保持周期 tick 后仍见 CPU 7 RCU stall，这次 CPU 4 上的 `init` 栈定位到块设备关闭时的 `csd_lock_wait`。已核对 L3、qnoc、时钟、电源域和 QCE 配置，并开始构建 CSD 诊断与同载荷的 Linux 6.12.114 基线。[链接器、CSD 和版本对照](33-2026-11-29-LOS23-PERMISSIVE-WATCHDOG.md#test-022-真机链接器与-csd-等待)
- 夜间离线完成 test-023 的 Linux 6.18.64 CSD 诊断 recovery 与 test-024 的 Linux 6.12.114 同载荷对照打包，回读校验通过。test-023 recovery SHA-256 为 `90dee1395c044ba4859b03737ff794c1d7ccbce23f75675e28c59db33efde187`，test-024 为 `64a8b5483828056dabdc9876fce121055cb776efb3c0303be834726dcb17abb9`。[离线打包、哈希与实测入口](33-2026-11-29-LOS23-PERMISSIVE-WATCHDOG.md#test-023-与-test-024-离线打包)
- test-023 复验软件 KeyMint 与 `earlyBootEnded`，常规 APEX 开始解压。之后 CPU 3、4 出现 RCU stall，CPU 7 能回传空闲栈。此轮没有 CSD 超时记录，按键恢复后继续同载荷 6.12 对照。[实机证据](33-2026-11-29-LOS23-PERMISSIVE-WATCHDOG.md#test-023-真机对照)
- test-024 的 6.12.114 两轮均进入 Android 第二阶段，分别停在 bootstrap APEX 预分配与 vendor 32 位 BoringSSL 自检附近，均回同机 Fastboot。尚无可用于回归二分的 GOOD 端点。基于原 6.18.64 候选打包 IPI/CSD 追踪，已回读校验。[实机对照与追踪候选](33-2026-11-29-LOS23-PERMISSIVE-WATCHDOG.md#test-024-的-612114-真机对照)
- test-025 真机复验 `earlyBootEnded` 返回 0。Android 开始解压常规 APEX 后串口中止，没有收到 ftrace 转储或内核 panic。USB ADB 未枚举，主机随后重新识别同机 bootloader Fastboot。[追踪实机结果](33-2026-11-29-LOS23-PERMISSIVE-WATCHDOG.md#test-025-的-618-ipi-追踪候选)
- test-025 关闭主机主动探测后，真机再次通过 `earlyBootEnded`，常规 apexd 开始处理 Wi-Fi 压缩包，init 继续到第二次启动原厂 Boot HAL。随后同机回 Fastboot，ADB 尚未枚举。[被动复测](33-2026-11-29-LOS23-PERMISSIVE-WATCHDOG.md#去掉早期探测的复测)
- test-026 的 Wi-Fi APEX 缓存候选通过三份板端镜像校验，在 SELinux 编译阶段触发看门狗预超时，现场按键回同机 Fastboot。尚未跑到 APEX 缓存验收。[真机结果与镜像哈希](33-2026-11-29-LOS23-PERMISSIVE-WATCHDOG.md#test-026-的-wi-fi-apex-缓存对照)
- test-027 在单核 CPU0 上通过 SELinux 编译和 `earlyBootEnded`，常规 apexd 从 Wi-Fi 解压推进到 permission CAPEX，随后同机回 Fastboot，ADB 尚未枚举。[单核实测](33-2026-11-29-LOS23-PERMISSIVE-WATCHDOG.md#test-027-的单核运行对照)
- test-028 八核真机直接加载预编译 SELinux 策略，并通过 `earlyBootEnded`。常规 APEX 开始处理后，串口再次在原厂 Boot HAL 附近中断。同机经采集器回 Fastboot，ADB 尚未枚举。[预编译策略实测](33-2026-11-29-LOS23-PERMISSIVE-WATCHDOG.md#test-028-的-selinux-预编译策略对照)
- test-029 使用 Linux 6.12.114 和同一组预编译策略载荷，实机通过全部 BoringSSL 自检和 `earlyBootEnded`。串口在 Wi-Fi CAPEX 和 Boot HAL 阶段中断，随后回 Fastboot。暂无用于回归二分的 GOOD 端点。[6.12 实机对照](33-2026-11-29-LOS23-PERMISSIVE-WATCHDOG.md#test-029-的-612114-预编译策略对照)
- test-031 关闭 NCM，仅用 CDC 采集。真机 RAM ext4 的三次只读卸载均获得 CPU1–7 的跨核回调，验证文件哈希后回同机 Fastboot。[无大文件传输的 RAM loop 对照](33-2026-11-29-LOS23-PERMISSIVE-WATCHDOG.md#test-030-与-test-031-的-cdc-only-ram-loop-对照)
- test-032 通过 NCM 校验三份 Android RAM 镜像，再卸载 NCM 回到 CDC 启动 Android。KeyMint 和 Gatekeeper 注册，但 init 等待 `earlyBootEnded` 后串口停止，ADB 未枚举，设备回 Fastboot。test-033 的 CDC-only 真机完整校验 system/vendor，但 data 传输 2.97 MB 后主机写入超时，未进入 Android。后续启动对照保留 NCM 作为已验证镜像传输路径，并分别核对 USB 与 IOMMU 证据。[NCM/CDC 实测对照](33-2026-11-29-LOS23-PERMISSIVE-WATCHDOG.md#test-032-在启动-android-前-卸下-ncm)
- test-036 将看门狗打开窗口调到 1120 秒，NCM 三份载荷均通过校验，Android init 启动；CDC shell 仅回显 `stty -echo`，之后同机回 Fastboot。test-037 短探针确认 shell 收到命令并打印 `CONSOLE_BEGIN`，但 `id` 未返回。无 RCU/panic/pretimeout 证据。[036/037](33-2026-11-29-LOS23-PERMISSIVE-WATCHDOG.md#test-034-至-test-037ncm-后的-android-控制台停滞)
- test-041/042 实机证明 `PSTORE_RAM`、`PSTORE_CONSOLE` 和 1 MiB DT ramoops 均正确注册；041/042 复用启动的 pstore 文件仍为空。PMIC 记录每次返回 Fastboot 都是 Hard Reset + cold boot、关机原因为 PS_HOLD，因此 ramoops RAM 无法跨此路径保存记录。停止把它作为主要回传方案，重点回到实时 CDC 日志和复位原因同步采集。[pstore 实机结果](33-2026-11-29-LOS23-PERMISSIVE-WATCHDOG.md#test-041--test-042ramoops-实机诊断)
- test-042 收尾的只读检查记录 HA1W0JA3 / spinel / A 槽 / bootloader 解锁，Fastboot 可见、ADB 不可见，`recovery_a` 容量 `0x6400000`（100 MiB）。保存了 `fastboot getvar all`、ADB 枚举和 Windows USB/PnP 设备快照。[test-042 设备状态](../../evidence/los23/current-state-2026-11-29/)
- test-043 仅在 RAM vendor 的 Boot HAL 服务添加 `oneshot`。真机确认初次状态 1 退出且没有观察到重试，`earlyBootEnded` 返回 0，仍在 Wi-Fi CAPEX 开始解压后失联。test-044 的同版签名 Wi-Fi APEX 缓存被 apexd 接受，随后开始解压 adservices CAPEX，仍在常规激活与 ADB 前失联。两轮都重枚举到 R108 并回同机 Fastboot。test-045 已打包，实时抓取看门狗事件。[两份单变量对照](33-2026-11-29-LOS23-PERMISSIVE-WATCHDOG.md#test-043--test-044分别对照-boot-hal-重试与-wi-fi-capex-解压)
- test-045 真机确认原生 `watchdogd` 设置 30 秒超时并在最后一条 Android 日志后继续喂狗约 10 秒。主机约在最后一次成功 ping 后 29.6 秒观测到 CDC 消失，随后 R108 枚举并回同机 Fastboot。下一步对照完整 CAPEX 缓存和看门狗 bark 预超时。ADB 与桌面待验收。[看门狗跟踪](../../evidence/los23/local-test-045-watchdog-trace/)
- test-046 的 24 个签名 APEX 缓存通过离线读回。真机通过 system / vendor 板端校验，data NCM 传输超时，未进入 Android，设备回同机 Fastboot。test-047 保持上一轮看门狗跟踪，仅加入 15 秒预超时。完整缓存后续保持原载荷，优先对照 data 先传。[046 真机](../../evidence/los23/local-test-046-all-apex-cache/)
- test-047 的预超时未生效，6.18.64 的对应 sysfs 属性只读。真机再次实测 30 秒看门狗，最后一次成功 ping 后约 29.8 秒 CDC 消失并返回同机 Fastboot。后续通过标准 ioctl 设置并读回 bark 窗口，再交给 Android watchdogd。[047 真机](../../evidence/los23/local-test-047-watchdog-pretimeout/)
- test-048 使用同一组缓存载荷，将 data 提到第一份。data 和 system 均通过板端 SHA-256，第三份 vendor 在收到首个数据块后超时，仍在进入 Android 前。设备回同机 Fastboot。test-049 的 ioctl 版预超时镜像已完成离线校验。[048 真机](../../evidence/los23/local-test-048-data-first/)
- test-049 真机通过 ioctl 配置及读回 15 秒预超时，原生 watchdogd 正常设置 30 秒。仍未捕获 bark，最后一条成功 ping 后约 30 秒 CDC 消失，随后回同机 Fastboot。test-051 先传两份各 1 MiB 的小载荷，第三份同一 vendor 在 65.726 秒通过板端校验并回同机 Fastboot。已出 050 r2 完整载荷采样镜像与 052 microSD 只读探针。[049](../../evidence/los23/local-test-049-watchdog-pretimeout-ioctl-r2/) · [051](../../evidence/los23/local-test-051-ncm-fixture-r2/)
- test-050 r2 完整载荷再次卡在第三份。vendor 至少传到 224 MiB，最后仍有约 3.6 GiB 可用内存，两个镜像校验后的 tmpfs 占用为 62%，RX 错误计数未增加。已出 053 的 8 MiB 分块和同次启动断线续传镜像，真机验收待完成。[050](../../evidence/los23/local-test-050-ncm-observe-r2/)
- test-052 真机使用与 6.18.64 Image 匹配的模块，SDCC2 获取卡检测 GPIO 并注册 `mmc0`。没有观察到卡块节点，插卡和读取待验。仍可通过 CDC 回同机 Fastboot。[052](../../evidence/los23/local-test-052-sdcc2-readonly/)
- 052 插卡后识别并只读验证 64 GB microSD。055 清除旧分区并创建 8 GiB FAT32。056 续写回读确认 data 和 vendor，system 重写时 USB 断开，设备回同机 Fastboot。下一步由独立读卡器完成写卡。[056](../../evidence/los23/local-test-056-sdcc2-export-resume/)
- test-054 的 microSD 载荷已由独立读卡器准备并卸载。三份文件完整回读 SHA-256 均通过；板端装载与 Android 启动待实测。[读卡器回读](../../evidence/los23/local-test-054-microsd-reader/)
- 054 实机从 microSD 校验通过 system 和 vendor，证明两份大镜像可绕过 USB 传输。随后在 data 完成和 Android 启动前冷复位，回同机 Fastboot。057 将先处理 data，并记录解压及 SD 读取进度。[054 真机](../../evidence/los23/local-test-054-sdcc2-android/)
- 057 从 microSD 先处理 data，75.327 秒通过完整校验，301.806 秒 system 通过，随后在 vendor 校验期间冷复位并回同机 Fastboot。058 离线校验完成，只改 SD 上限为 50 MHz。059 附加分阶段容量及看门狗采样。[057 真机](../../evidence/los23/local-test-057-sd-data-first/)
- 059 的 50 MHz 上限将 system 校验从约 226 秒降到 117 秒，第三份 vendor 仍未完成。开始校验时 tmpfs 余量约 4.18 GiB、可用 RAM 约 6.37 GiB。设备冷复位回同机 Fastboot。060 已出镜像，继续用完整 data 哈希和 system/vendor 分段校验的诊断候选尝试启动 Android。[059 真机](../../evidence/los23/local-test-059-sd-health/)
- 060 从 microSD 进入 Android 第二阶段，软件安全服务与常规 APEX 激活通过。Zygote 等待 update_verifier，后者等待反复退出的 Boot Control HAL。用户按键回同机 Fastboot，061 已出 RAM /misc 对照。[060 实机](../../evidence/los23/local-test-060-sd-host-verified/)
- 061 完成卡上载荷检查后自动回同机 Fastboot。解包发现早期 initramfs 缺少 RAM misc 分配所需的 /dev/zero，062 补上私有零源并保留失败串口输出。[061 真机](../../evidence/los23/local-test-061-sd-volatile-misc/)
- 062 真机通过 RAM misc、Boot Control HIDL 和 update_verifier，首次启动 Zygote、SurfaceFlinger 与 adbd。QTI Composer 段错误触发重启；ADB 的 FFS ready 事件后 UDC 解绑失败。待验证 Android configfs 兼容改动和主线图形栈。[062 实机](../../evidence/los23/local-test-062-sd-volatile-misc/)
- 长期迁移目标已更新。保留当前 6.18.64 路线完成 ADB 和桌面，提前审计对应 ACK。基线可复测后，在独立 worktree 迁移官方 ACK 6.18。Android 16 匹配的 ACK 6.12 可用于对照。[ACK 迁移计划](34-2026-11-29-ACK-REDWOOD-REFERENCE.md)
- 063 已真机通过认证 USB ADB（Windows libusb 后端）、设备信息、日志和 ADB 回 Fastboot。同轮以匹配模块实测 Android DRM DSI-1 connected、2944×1840，以及背光 128 → 512 → 128。原厂 Composer 空指针崩溃仍会重启框架，桌面待开源栈。[063 真机](../../evidence/los23/local-test-063-android-configfs/)
- 063 复用镜像完成第二次独立启动，真机再次通过认证 ADB 和主动回同机 Fastboot。下一步是加载图形驱动并验证 Android 16 对应的开源 Composer、分配器和 EGL。[复测身份](../../evidence/los23/local-test-063-android-configfs/repeat-adb-identity.txt)


### 2026-11-29 · test-067：R108 主机握手、Linux 6.18.64 与认证 ADB

- **根因确认：此前 Stage-1 返回 Fastboot 是主机未发送交接触发串，不是已证实的设备侧 kexec/内核复位。** `scripts/tb371fc-r108-source-handoff.sh` 在输出 `6.18 handoff ready: waiting for one host trigger` 后，从 `/dev/ttyGS0` 读取一行；仅接受 `TB371FC-LINUX618`。等待 70 秒超时会卸载已加载的 kexec，并通过 `/bin/tb371fc-reboot` 返回 Bootloader。主机必须在 R108 CDC ACM 串口发送 ASCII `TB371FC-LINUX618\n`（LF 结尾）。
- test-067 按上述协议触发：18:54:28 发送触发串，18:54:47 第二阶段 COM4 出现；microSD 上 system/vendor/data 三份镜像校验通过；约 89 秒进入 Android，18:56:18 取得认证 USB ADB。
- USB ADB：Windows 使用独立 ADB Server 端口 5038，`ADB_LIBUSB=1`，host-features 包含 `libusb`。设备枚举为 `VID_1D6B&PID_0106`，Status OK，FriendlyName 为 `TB371FC LINUX618 diagnostics`。
- ADB 身份：`TB371FC-LINUX618-DIAG device usb:1-1`，product `lineage_arm64_bvN4`，model `TrebleDroid`，device `tdgsi_arm64_ab`。Shell 返回 `uid=0(root)`；`uname -r=6.18.64-tb371fc-android16-firststage`；SDK 36；`ro.adb.secure=1`；`sys.usb.ffs.ready=1`；`sys.usb.controller=a600000.usb`。
- 回退验收：`adb reboot bootloader` 成功，主机重新识别 `HA1W0JA3` Fastboot；product `spinel`，current-slot `a`。
- **验收边界：ADB 与 Fastboot 回退链路通过；Android 桌面未通过。** `sys.boot_completed` 为空，`init.svc.zygote` 与 `init.svc.surfaceflinger` 均为 `restarting`。现阶段仍观察到与 test-063 一致的原厂 QTI Composer 崩溃/重启现象；本轮不将其记为已修复，也不宣称 Android 已完整启动。
- 原始本机证据目录：`outputs/tb371fc-linux618-android16/local-test-067-trigger/`，包含 `console.log`（约 1.2 MB）、`trigger.log`、`acceptance-shell.txt`、`acceptance-fastboot.txt`。这些路径是执行端本机输出位置；本次 Git 提交记录证据索引与摘要，不把未提供给仓库的原始文件视为已入库。
- 本轮确认的是主机握手流程；未据此引入内核补丁或图形栈改动。下一步在保持 test-067 启动基线不变的情况下，重新启动并抓取 QTI Composer 的 logcat crash、tombstone、dmesg、DRM/KGSL 及图形设备节点证据，再决定是否替换 Composer/allocator/EGL 栈。

### 2026-11-29 · test-070：原厂 Composer 进入显示属性查询

- 070 删除了 069 initramfs 中重复的天马初始化，保留相同 Image、DTB 和模块。真机复测认证 ADB、天马 2944×1840 DSI connector 和 Fastboot 回退通过。
- 将 DRM 名称改为 `msm_drm` 后，原厂 Composer 越过 068 的首次空指针，随后在 `libsdedrm.so` 读取显示平面属性时崩溃。现场看到灯亮一下后黑屏，桌面仍待打通。开源栈继续使用主线 DRM 名称 `msm`。[离线校验、镜像和真机记录](36-2026-11-29-LOS23-TEST-070-COMPOSER.md)

- 071 使用 Android 16 冻结版 AIDL 编出开源 Composer，复用主线 DRM 名称的 064 on-device 基线。真机默认链接器和进程入口已通过。servicemanager 明确以当前 vendor VINTF 缺少 Composer AIDL 实例拒绝注册。已主动回同机 Fastboot。[构建和真机启动探针](37-2026-11-29-LOS23-TEST-071-OPEN-COMPOSER.md)

- 072 真机由 Android init 启动开源 Composer v4，服务注册、私有 SDK 36 库加载、认证 ADB、DSI 2944×1840、Adreno 650 render 节点 ioctl 及主动回 Fastboot 通过。SurfaceFlinger 的显示和 GPU 缓冲区分配均失败，随后 RenderEngine 崩溃。下一步验证匹配的 Allocator／Mapper。[打包、真机结果和哈希](38-2026-11-29-LOS23-TEST-072-COMPOSER-VENDOR.md)

- 073 实测 `system:graphics` 可从系统 DMA-BUF 堆分配两种尺寸并完成 CPU 回读与 MSM PRIME 导入。Android 框架对应请求仍返回 5，开源 Composer 保持注册。已主动回同机 Fastboot。[系统堆与框架分配对照](39-2026-11-29-LOS23-TEST-073-SYSTEM-DMA-HEAP.md)

- 074 实机定位 minigbm 链接、冻结 AIDL v2 和 Mapper 加载问题。修正后的组合在 RAM 对照中通过 AIDL 注册及两种实际 Android 缓冲区分配。加入 Mesa r30 后，SurfaceFlinger 实测以 Freedreno FD650 运行。现场仍黑屏，`system_server` 启动当前被 Zygote 继承的 CDC FD 拦截。[镜像和实机记录](40-2026-11-29-LOS23-TEST-074-MINIGBM.md)

- 075 移除 Android init 继承的串口 FD，真机 `system_server` 已进入 Java 启动代码。禁用 minigbm UBWC 后，现场确认平板正常显示 LineageOS 启动动画。当前启动止于 ashmem／memfd 兼容 ioctl。[镜像、截图和系统日志](41-2026-11-30-LOS23-TEST-075-ZYGOTE-FD.md)

- 协作分支已用 USB 只读 NBD 跑通无卡 Android 启动。电脑按需提供 system、vendor，平板只预载 data。隔离 Android 的网络命名空间后，连接维持到认证 ADB 和 Composer v4 验收，主机记录 system 实际读取 369,176,576 字节。TF 卡路径作为 076 的固定对照，后续可将已验证的图形栈接到该无卡路径。[协作分支实机交接](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/blob/ee657b28df37eb5ebff401ad75ea5373132e2193/handoff/2026-11-29-open-composer.md)

- 076 的 memfd／ashmem 兼容回移已编出 Image、同次模块和两阶段 boot v2 recovery，`Module.symvers` 与 073 一致。两轮真机探针与图形分配通过，复跑已注册 Activity 和 Window 服务。两轮都在 Android 启动完成前整机复位，经 R108 回到同机 Fastboot。桌面未验收。[构建、镜像与真机结果](42-2026-11-30-LOS23-TEST-076-MEMFD-ASHMEM.md)

- 076 同镜像限 ART 编译线程仍复现。将 Zygote 重启延迟 30 秒后，失联点从约 123–125 秒推迟至约 143 秒，仍与首启 dexopt 相邻。trace 捕获五次正常喂狗，最后一次在 136.642 秒，复位发起方待查。[限制线程与延迟对照](42-2026-11-30-LOS23-TEST-076-MEMFD-ASHMEM.md)

- 076 跳过首次预编译后，首次软件包更新结束并启动到 AudioService，随后仍复位。ARMv7 与 ARM64 的 memfd／ashmem 兼容探针均通过。第六轮失联前捕获 DPU 帧完成超时，当前未确认故障源。[首启及原生显示证据](42-2026-11-30-LOS23-TEST-076-MEMFD-ASHMEM.md)

- 076 真机临时使用 vendor 自带的音频 stub 后已注册 `media.audio_policy`，框架越过 AudioService。接通 KTZ8866 的路径和写权限后，Android 亮度写入通过，框架继续至启动阶段 500 的持久数据块服务。未达 `sys.boot_completed=1`；音频外放和物理画面待验收。[音频、背光与复位实机证据](42-2026-11-30-LOS23-TEST-076-MEMFD-ASHMEM.md)

- 076 两轮板上对照确认，仅补齐 RAM loop 的 system 用户权限后，持久数据块服务完成 Phase 500，系统进入 ActivityManager ready、完成 Phase 550 并启动 SystemUI。随后仍发生复位，未达 `sys.boot_completed=1`。[Phase 500／550 真机证据](../../evidence/los23/local-test-076-desktop-fixtures-r2/)

- 076 指纹 feature 易失对照消除了框架指纹启动重试，但系统仍在 Phase 550 后失联并回 Fastboot。继而应验证早期控制台交接与更接近复位的日志。[指纹对照](../../evidence/los23/local-test-076-fingerprint-absent/)

- 076 复用隔离配置，在运行时控制台级别 4、230.48 秒启动 Zygote 的轮次，通过 Phase 600 后仍复位。启动时刻也改变，无法单独归因于控制台级别。采集脚本已支持指定多个现有 ADB 服务端口，实机发现发生在 5038 的连接。[Phase 600 实机证据](../../evidence/los23/local-test-076-quiet-console/)

- 076 在 Android watchdogd 接管后成功将预超时调为 15 秒并读回，30 秒硬超时保留。约 230 秒启动框架时再次通过 Phase 600，250.659 秒仍成功喂狗，约 253.7 秒后日志停止。实时采集未见预超时 IRQ，设备回到 Fastboot，复位触发者待查。[看门狗对照](../../evidence/los23/local-test-076-watchdog-pretimeout/)

- 077 以上一轮内核为底，已完成图形 vendor 独立只读审核和 recovery 封装。新 vendor 固化了已验证的 minigbm、Mesa、线性缓冲区和 HAL 自动启动配置，实机待测。[图形 vendor 和封装记录](43-2026-11-30-LOS23-TEST-077-GRAPHICS-VENDOR.md)

- 157 直接启动已刷入的 156 recovery，复验 ACK 6.18.65 的认证 ADB、`sys.boot_completed=1` 和原生背光。第二次面板初始化再次出现触控固件恢复失败。发出息屏命令后，主机在内核进入 `s2idle` 附近失去 USB，无法送达唤醒命令。下一轮先用 Android 部分唤醒锁隔离整机休眠，单测面板 OFF → ON 和触控时序。[实机证据与继续条件](TEST-157-ACK-SCREEN-CYCLE.md)

- 158 复用 156，在已确认部分唤醒锁生效的条件下，Android 屏幕 ON → OFF → ON，背光 102 → 0 → 102。认证 ADB、启动 ID 与关键进程连续。原触控在冷启动第二次面板初始化及受控唤醒后仍停在 INIT，暂不能验收。通过 ADB 主动回到同机 A 槽 Fastboot。[实机记录](TEST-158-ACK-SCREEN-ONLY.md)

- 159 复用 156 的 ACK 6.18.65 Image，加入 QCA6390 的 PCIe0、同机板级数据和同次无线模块。真机启动到 Android，Linux 双频扫描通过。RAM 对照停用旧 QTI Wi-Fi HAL 声明并补齐 supplicant 目录后，Android 扫描通过。加入漏打包的同次构建 `michael_mic.ko` 后，已用保存的配置关联 5 GHz 网络、取得 DHCP 地址，网关 3/3 可达。冷启动集成与外网仍待验收。[镜像、失败现场和板上对照](TEST-159-ACK-QCA6390.md)

- 159 后续将 161 触控与无线模块合并为独立 recovery，并从实际只读 vendor 生成仅改动三处文件的 EROFS。两份产物均已离线回读，vendor 两次构建摘要一致。保持当前测试机运行，尚未做新组合冷启动。[合并候选和只读 vendor 构建](TEST-159-ACK-QCA6390.md)

- 159 同次启动后段，ADB 和看门狗仍在线，SystemUI 等待文件页，SD 上 `system.raw` 对应的 `loop0` 有 31 个未完成读请求。RAM 数据盘仍有写入进展，背光 102。同期 DRM 提交等待 fence，二者的因果关系待验证。[块设备计数和同一时刻的内核栈](TEST-159-ACK-QCA6390.md#同一次启动的后段阻塞)

- 162 在 159 的原重启任务中抓到 DRM 关闭等待。经认证 ADB 向该任务发送信号后，同机回 bootloader Fastboot，未使用按键。把同一 ACK Image 和触控、无线模块封装为只从 TF 预载 data、经专用 USB 命名空间只读提供 system 和 vendor 的候选。回读通过，已核对同机回退备份并仅刷入 `recovery_a`，两阶段采集已启动。[镜像与回退证据](TEST-162-ACK-USB-NBD.md)

- 162 第二轮在 NCM 读盘后成功交接 Android，切换 USB 配置后 NBD 超时。163 只关闭这次 USB 切换，主机持续提供 system/vendor 的读请求并越过原超时点。另发现主机的 1 MiB 限制会返回 EINVAL，服务端已修正。163 实机仍有独立的 SurfaceFlinger 退出，需要先取其具体崩溃原因。164 已出镜像，移动 45 分钟自动回退时点并增加磁盘与 DRM 同时取证，用于甄别 159 后段停滞。[实机对照和产物](TEST-162-ACK-USB-NBD.md)

- 164 实机启动到语言设置页，RAM PDB/Lights 修正后读到 `sys.boot_completed=1`。旧 TF vendor 再现 Wi-Fi 框架阻塞，内核无线模块在位。441.08 秒普通息屏进入 `s2idle` 并失去认证 ADB，休眠前 `loop0` 没有积压。55 分钟回退未覆盖。165 已打包图形崩溃到 CDC 的采集变体，供修正 NBD 主机服务后短轮复测。[实机状态与两份镜像](TEST-162-ACK-USB-NBD.md)

- 160 在同机 R108 运行时 DTB 中确认 PM8150 RTC 的闹钟中断，补齐 156 缺失的 RTC 节点，生成只改二阶段 DTB 的独立 recovery。先验证清醒时闹钟 IRQ，后续才据此做定时唤醒对照。镜像与同次模块离线回读通过，尚未刷入。[RTC 候选和 157 断联边界](TEST-160-ACK-RTC-ALARM.md)

- 161 实机确认冷启动的两次触控初始化和只关屏后重开均达到就绪。两半画面在重开后经现场确认正常，实际点按、滑动有原始事件，配置向导进入 QuickstepLauncher。启动动画期间另有半屏花屏照片。短测窗口结束后用户报告黑屏，Windows 记录 USB DIAG 离开，内核现场缺失。[触控、显示与后段断联](TEST-161-ACK-TOUCH-PANEL-ENABLE.md)

- 164 R1 息屏休眠后回到 R108 recovery，原 Android 会话没有恢复。主机复用 R108 串口握手启动 R2，无需按键、拔卡或再次刷写。R2 在 RAM 应用 Wi-Fi 修正后正常关联并取得 IPv4，网关 3/3 可达，两处外网 HTTPS 实测通过。Android 默认验证仍显示部分连接。Wi-Fi 修正的冷启动集成与 55 分钟长测仍待取证。[重启与 Wi-Fi 证据](TEST-162-ACK-USB-NBD.md#164--sd-长时窗口对照)

- 166 将已核验的 PM8150 RTC 模块随 164 载荷在 Android 交接前加载，已出两阶段 recovery。先验证清醒时的独立闹钟 IRQ，随后再用于复现休眠断联。[RTC 镜像与步骤](TEST-160-ACK-RTC-ALARM.md)

- 167 完成 Wi-Fi vendor 的冷启动候选。只从 USB 暂存 vendor，校验后退出 NCM 并恢复原 ADB 路径，system 保持在只读 TF 卡上。镜像已回读核验，待实机验证自动关联与 ADB 重枚举。[离线构建和验收项](TEST-162-ACK-USB-NBD.md#167--只经-usb-暂存-wi-fi-vendor)

- 164 R2 已补实同局域网 4 MiB 双向传输和双方哈希。167b 保持 167 二阶段完全一致，为 R108 增加原有的 140 秒回退程序，已出镜像。[实机数据与回退候选](TEST-162-ACK-USB-NBD.md)

- 168 完成 MM8013 电量计候选。ACK 同次符号和 vermagic 核验通过，载荷在 Android 交接前加载模块，待从真机取得电量与电压。[接线依据与镜像](TEST-168-ACK-MM8013-PROBE.md)

- 164 R2 在约 45 分钟回到同机 Fastboot。回读证实 native CDC relay 还内置 2700 秒，先于 shell 中的 3300 秒。回退前同一时轴上 `loop0` 无积压，Wi-Fi 主动开关后的重连未通过。169 统一计时，已出镜像并通过回读。[实机现场与 169](TEST-162-ACK-USB-NBD.md#169--统一回退计时)

- 167b 首次真机完成 537 MB vendor 全量校验、NCM 退出、认证 ADB 和 Android 开机，TF 卡留在设备内。Wi-Fi 修正随新 vendor 生效，双频扫描取得 38 个条目。打开 Wi-Fi 设置后关联、IPv4、网关和外网 HTTPS 均通过。主动关开 Wi-Fi 后约 46.4 秒自动恢复关联和 IPv4，随后复验网关与外网。第二次冷启动和休眠恢复仍待验。[实机记录](TEST-162-ACK-USB-NBD.md#167--只经-usb-暂存-wi-fi-vendor)

- 168 真机确认 MM8013 驱动绑定，Android 已读到约 5%、3.636 V 和 23.3°C。测试后段内核报 4% 与放电，Android 未识别 AC/USB 供电。普通重启请求后设备枚举 R108，未确认原厂 Android。169b 补首阶段 Fastboot 回退并完成离线回读，长测留待充电后继续。[电量与供电实测](TEST-168-ACK-MM8013-PROBE.md) · [169b 镜像](TEST-162-ACK-USB-NBD.md#169--统一回退计时)

- 核对同机 `boot-recovery` 标记的历史恢复记录。无人值守工具保留原 TWRP 恢复、整分区读回、ColorOS 构建核验的独立入口。170 刷前 Fastboot 通过电量检查，直接进行 ACK 试验。PM8150B 的 SMB5 上游回移仍需适配电源注册回调及验证板级保护。[恢复与充电核对](TEST-168-ACK-MM8013-PROBE.md#恢复原厂系统)

- 170 真机同时通过 537 MB USB vendor 全量校验、认证 ADB、Android 开机、双频扫描、MM8013 电量读数和 900 秒自动回同机 Fastboot。本轮无已保存网络，关联、DHCP 和重连沿用 167b 的独立实测，仍需在 170 系列复验。[170 冷启动与回退](TEST-162-ACK-USB-NBD.md#170-真机)

- 171 真机确认 PM8150 RTC 绑定和可读回的闹钟配置。清醒探测未观察到 IRQ；增加比较器读回后，默认 60 秒息屏在到点前截断 ADB/CDC。下一次先延长 RAM 息屏超时，跨闹钟时点采集 IRQ，随后才试整机唤醒。[171 RTC 实测](TEST-160-ACK-RTC-ALARM.md#171-真机)

- 从 170、171 R2 实测拆出启动耗时。刷写约 2.38 秒，认证 ADB 约 195 秒，完成开机约 290–296 秒。离线 EROFS system 原型减少约 40%，8,722 项内容和元数据一致。优先完成无 TF 的 USB 开发路径和快速实机验证流程，再独立推进从 UFS 原生启动。[无 TF 与开发效率](BOOT-AND-USB-NATIVE-PLAN.md)

- 171 补取同一启动的唤醒记录。内核报告 PCIe PME 唤醒后退出 s2idle，触控固件恢复失败，认证 ADB 短暂重连后再次消失。[RTC 现场](TEST-160-ACK-RTC-ALARM.md#171-真机)

- 172 打包首个无 TF 候选，保留 170 内核和回退。system 改用只读 RAM EROFS，data 继续使用原 ext4 内容。[172 产物与操作](BOOT-AND-USB-NATIVE-PLAN.md#172--首个-usb-only-候选)

- 172 真机三份 USB 载荷均通过校验，随后遇到 DT fstab 遗留的 ext4 设置。173 修正后，同机两次 USB-only 启动均到达认证 ADB 与 `boot_completed=1`，约 289–290 秒，均可回 Fastboot。按阶段实测先缩减 data 展开成本。[173 两轮结果](BOOT-AND-USB-NATIVE-PLAN.md#173-两次无-tf-真机启动)

- 174 把测试 data 从 2 GiB 缩到 1 GiB，保持文件内容和扩展属性一致。实测 242.23 秒到认证 ADB，266.34 秒开机完成，较 173 快约 23 秒。三份 USB 载荷和 1 GiB raw 摘要均通过，设备回到同机 Fastboot。[174 产物与结果](BOOT-AND-USB-NATIVE-PLAN.md#174-缩小测试-data)

- 175/175b 实机重复验证 system 边收边做完整 SHA-256，system 暂存少约 20 秒。175 读回已挂载的 system 全摘要一致，也实测管道能够报告写入失败。175b 认证 ADB 224.86 秒，开机完成 263.69 秒，框架进程稳定并进入设置向导。同机已回 Fastboot，保留 175b。[实机时间与镜像](BOOT-AND-USB-NATIVE-PLAN.md#175-对照-system-边收边校验)

- 176 重现内屏就绪前 SurfaceFlinger 因 EGLConfig 退出，init 随后重启 Zygote。177 只将诊断 DSI 延时从 180 秒减至 150 秒，两轮 USB-only 启动都先读到内屏再进入 Android 首阶段，没有同类崩溃，约 245.2 秒开机完成并进入设置向导。均通过 ADB 回同机 Fastboot，`recovery_a` 保留 177。[两轮实机与后续](BOOT-AND-USB-NATIVE-PLAN.md#177--提前显示探测)

- 机内启动继续做物理盘只读取证。R5 回退包的 385 个 super 分片均通过本机 SHA-256 检查；同机 bootloader Fastboot 无法查询 system/vendor 逻辑分区，单分区可恢复入口待实测。[UFS 回退材料](UFS-NATIVE-BOOT-AUDIT.md)

- 178 无刷写复用 177，仅缩短电脑收到 R108 就绪标记后的等待。认证 ADB 219.16 秒，开机完成 240.91 秒，同机回 Fastboot。实机同时只读核对了物理 `vendor_a` 的完整 SHA-256。[USB 启动计时](BOOT-AND-USB-NATIVE-PLAN.md#178--复用-177-镜像仅缩短主机等待) · [UFS 核对](UFS-NATIVE-BOOT-AUDIT.md)

- 179 复用 178 启动配方，第二轮 241.19 秒开机完成。备出同机当前 `vendor_a` 并复核完整 SHA-256，同时读到其余四个 A 槽逻辑分区的完整摘要。设备通过认证 ADB 返回同机 Fastboot，回读 3698 mV。[启动拆分](BOOT-AND-USB-NATIVE-PLAN.md#179--短等待复验及耗时拆分) · [UFS 回退](UFS-NATIVE-BOOT-AUDIT.md)

- 180/183 两个机内 UFS 只读候选均已打包校验。181 从同机原 TWRP 实测进入 fastbootd，读到了逻辑分区，USB 多次断开，已回同机 bootloader Fastboot。183 后续实测结果见 190。

- 182 出具放入机内 UFS 的 system/vendor EROFS 镜像，按实机现有容量核对。已验证两份 AVB 哈希树和首阶段逻辑分区 fstab；持久化数据所需的三个内核对象已编译。正式机内启动尚未上机。[机内 UFS 进度](UFS-NATIVE-BOOT-AUDIT.md#180183--机内启动候选与恢复入口)

- 184 的 ACK 完整内核与模块已编译，Android 16 静态首阶段 init 已与 UFS fstab 打进同一 boot v2 镜像，解包核对通过。确认现有 vendor 两处 mount_all 仍使用原厂 fstab，第二阶段数据卷接入待完成。当前原机未写入 184。[机内 UFS 进度](UFS-NATIVE-BOOT-AUDIT.md#184--机内启动的-android-首阶段)

- 185 打包加入首阶段 /metadata、新版 vendor 和新卷 /data 配置，vendor 的其余内容和 SELinux 标签经回读。未改写实体磁盘，真实数据卷初始化、板级 AVB 信任和机内冷启动待实测。[机内 UFS 进度](UFS-NATIVE-BOOT-AUDIT.md#185--对齐新系统的数据分区配置)

- 186 从现有 v1.9.2 完整包的 385 个分块流式核对五个 A 槽逻辑分区，与此前同机完整 SHA-256 一致。boot_a 和两份 vbmeta 同源匹配，单分区救援写入待上机。[同版本回退来源](UFS-NATIVE-BOOT-AUDIT.md#186--找到同版本的回退来源)

- 186 重打 system 和 vendor，移除 USB 测试遗留的 loop2 数据卷配置。init 与 vold 共用 vendor fstab，新卷使用独立密钥目录。三份载荷通过离线签名链校验，未写入测试机。[机内 /data 进度](UFS-NATIVE-BOOT-AUDIT.md#186--统一-init-和-vold-的机内数据卷配置)

- 187 流式核对同机 9.93 GB system_a 回退材料，实提取并复核 product_a。TWRP fastbootd 仍有 USB 错误 31；普通 TWRP root ADB 的只读恢复入口已确认，设备可无按键回 Fastboot。[实机记录](UFS-NATIVE-BOOT-AUDIT.md#187--独立救援通道复测)

- 188 用普通 TWRP ADB 将新版 vendor、system 分别传到 tmpfs，板端完整校验耗时 17.11 秒和 54.25 秒。两件仅暂存于内存并清除，TWRP 自动回同机 Fastboot。

- 183 第二轮确认 bootloader 直接启动 ACK，八核在线，识别 6 个 UFS LUN 和 97 个块节点。挂载脚本重复创建 ramdisk 自带的 /dev/loop0 后退出，设备按脚本正常回 Fastboot。190 修正节点复用和报错采集，同机直接启动 ACK，内核 4.217 秒时从机内 UFS 挂载并读取全部五个现有 A 槽文件系统，之后自动回 Fastboot。实机只写入测试 recovery_a，正式 Android 镜像安装和机内冷启动仍待验收。[实机及产物记录](../../evidence/android/ufs-native-183-188-190-device.txt)

- 191 实测独立救援回写。bootloader 写回同机原 boot_a；原 TWRP ADB 写回同机原 vendor_a 和 system_a 的候选覆盖范围；换 boot ID 后复核三个目标及原 recovery_a 的摘要。当前原厂字节已全部核对，未把测试系统写入本轮。[191 证据](../../evidence/android/ufs-native-191-exact-restore.txt)

- 192 已把新的 system、vendor 和 boot 写入机内 A 槽。system 在重启原 TWRP 后，逻辑节点与物理区间的完整写入范围摘要一致；vendor 经缓存刷新后同样通过。正常开机约 14.7 秒回 Fastboot，未看到 Android USB 枚举。193 增加首阶段串口后仍无日志；194 用 recovery 中已验证的同一份 190 镜像走 boot_a 普通启动，也无 CDC。继续调查普通启动路径差异。原 TWRP 仍独立可用。[安装与启动对照](../../evidence/android/ufs-native-192-194-install.txt)

- 195 备出原 dtbo_a 并验证独立整分区回退。196 用可应用的空覆盖表对照普通启动，仍回 Fastboot 且没有 CDC。已恢复原 dtbo_a，并从原 TWRP 读回一致。[DTBO 实机对照](../../evidence/android/ufs-native-195-196-dtbo.txt)

- 197 将 193 的同一份 CDC 诊断镜像临时从 recovery_a 启动。等待 160 秒，CDC、ADB 和 Fastboot 均未枚举。[197 设备末态](../../evidence/android/ufs-native-197-device-state.txt)

- 198 恢复原 TWRP，100 MiB 整块回读一致。199 用原厂 4.19 boot 内核、原厂 boot DTB 和 TWRP ramdisk 走 boot_a 普通启动，21.844 秒后从 ADB 读到专属标记。200 将 190 的参数缩到一个 boot v2 字段，内核、ramdisk、DTB 均不变，仍约 15 秒回 Fastboot，且 CDC 为空。问题范围收窄到 ACK 普通启动所特有的条件。保留机内 system/vendor 与原 TWRP。[198–200 证据](../../evidence/android/ufs-native-198-200-normal-control.txt)

- 201 从 boot_a 正常进入 4.19 R108 收到 CDC。运行时确认 CNSS 仍绑定，已有保护在加载第二阶段前中止。观察期内未自动回 Fastboot，Windows 仅枚举 R108 CDC。202 使用仓库已有 CNSS 设备树处理，离线确认原厂选中的 overlay 不会重新启用该节点，镜像已出，待重新进入 Fastboot 再验收。[201–202 交接](../../evidence/android/ufs-native-201-202-stage1.txt)

- 202 修正 CNSS 后实机通过 R108 诊断交接，ACK 只读挂载了机内新版 EROFS system/vendor，并成功返回 Fastboot。203 从 boot_a 直接启动 ACK，只对照 arm64 Image 加载偏移，仍约 15 秒回 Fastboot，且无 CDC。R108 已完成机内介质定位，正式启动继续走 ABL 直接加载 ACK。[202–203 结果](../../evidence/android/ufs-native-202-203-direct-boot.txt)

- 206 从 recovery_a 启动 ACK，Android init 从 UFS 挂载两份 EROFS 并进入第二阶段。207 用普通 Fastboot reboot 启动后也取得 ACK 日志和 F2FS 缺少 security xattr handler 的证据。两处启动分区均使用 206，207 无法从内核日志独立确认 ABL 实际选择的分区。209 从 TWRP 只读核对主备 GPT、misc 和 boot_a 整分区，定位 boot_a 尾部为 202、199 的残留及零填充。A 槽普通启动间歇退回 Fastboot 的原因待验。[209 交叉复核](../../evidence/android/ufs-native-209-cross-review.txt)
- 212 以 206 的 ACK 内核从恢复分区直启，在只读保护下通过 Android 首阶段挂载机内 `/metadata`、`/system` 和 `/vendor`。旧内核仍在 `/data` 报 F2FS 缺 security xattr handler。[212 实机记录](../../evidence/android/ufs-native-212-metadata-ro.txt)
- 213 沿用 212 的 DTB、ramdisk 和 cmdline，只替换成启用 F2FS 安全扩展属性和 FBE 选项的 184 内核。Android 在 10.625 秒首次只读挂载机内 F2FS `/data`。随后 vold 在准备加密密钥时，因只读保护无法创建 `/metadata/vold/tb371fc`。已按诊断时限回 Fastboot，恢复原 TWRP 并校验整块回读。可写 FBE、用户 0、`boot_a` 普通启动和桌面待验。[213 实机记录](../../evidence/android/ufs-native-213-f2fs-ro.txt)
- 214 将 213 载荷补零至整块 96 MiB，在保留原 TWRP 的情况下测试 `boot_a` 普通启动。约 10.56 秒后回同机 Fastboot，CDC 为空，ADB 未观察到，候选和回退镜像均通过整分区回读。该轮未定位 ACK 在交接前后何处失败。[214 实机记录](../../evidence/android/ufs-native-214-215-boot-fbe.txt)
- 215 用 RAM 中的 ext4 环回卷提供可写 `/metadata`，实体 UFS 保持只读。vold 越过密钥目录创建后回退到普通密钥生成路径，随后内核拒绝向只读 userdata 写入。加密重挂载和用户 0 待验。原 TWRP 已恢复并回读。[215 实机记录](../../evidence/android/ufs-native-214-215-boot-fbe.txt)
- 216 用已验证的 4.19 对照从 `boot_a` 普通启动，24.282 秒读到专属 ADB 标记，自动回 Fastboot。217 的 ACK 镜像只把 panic 等待改成 19 秒，约 14.77 秒后仍回 Fastboot，CDC 无输出。218 紧接着从 recovery 启动后 pstore 可挂载但无历史记录。普通启动卡点仍需 USB 初始化前的观测。[216–218 真机记录](../../evidence/android/ufs-native-216-218-normal-control.txt)
- 首阶段 UFS fstab 生成入口默认包含实测的具名只读 `/metadata`。显式提供并校验同版 vendor fstab 时生成可写条目。离线验证默认 DT 内容与 212 实机镜像一致。
- 219–220 从 UFS 读取 Android，临时使用 RAM `/metadata` 与 `/data`。220 修正了 RAM 数据卷创建方式，实机通过 vold 的软件密钥路径，将空白 loop6 交给加密映射，并在 `/dev/block/mapper/userdata` 成功格式化 F2FS。最终挂载前 vold 等待 Boot Control。实体 UFS 在 ACK 测试中全程只读，临时 vendor 与原 TWRP 均有整分区回退校验。[实机记录](../../evidence/android/ufs-native-219-221-scratch-fbe.txt)
- 221 仅增加 RAM `misc`，加密映射上的 F2FS `/data` 挂载成功，Android 进入 `post-fs-data`。环回路径用于诊断，真实槽位 Boot Control、持久 FBE 和用户 0 待验。F2FS 配额报 `-ESRCH`，已在配置片段补回 `QFMT_V2`，待同载荷复验。原厂 TWRP 和试验前的 vendor 内容已恢复，两块均通过完整哈希回读。[221 实机记录](../../evidence/android/ufs-native-219-221-scratch-fbe.txt)
- 223 保持 221 的内核、initramfs 和 RAM 加密数据卷，只把 DT 的 `/misc` 改为 `/dev/block/by-name/misc`。机内 `/misc` 在六个 UFS LUN 全部只读的条件下可用，Android 再次挂载加密 `/data`，执行 `post-fs-data` 后自动回 Fastboot。实体 `/misc` 前后整块哈希一致，已将具名路径纳入原生 fstab 生成流程。持久 `/data`、用户 0 和 Boot Control 的槽位写入仍待验。[223 实机记录](../../evidence/android/ufs-native-223-physical-misc.txt)
- 222 用 223 的 DTB、命令行和 RAM 加密卷复测，内核配置仅增加 QFMT_V2 及其依赖 QUOTA_TREE。F2FS 在加密 mapper 上成功挂载，223 的配额 `-ESRCH` 消失，`prepareCheckpoint` 返回 0。14 秒观察窗口内尚无用户 0 验收结果。原 TWRP 和 vendor 已验证回退。[222 实机记录](../../evidence/android/ufs-native-222-quota-224-pstore.txt)
- 224 用已知能启动的 ACK 向内核日志写入唯一标记，自动回 Fastboot 后以同一镜像读 pstore。第二轮驱动注册成功，旧标记未读回。该通道没有通过此重启路径的保留对照，空记录不能区分 ABL 和 USB 之前的 ACK 故障。[224 实机记录](../../evidence/android/ufs-native-222-quota-224-pstore.txt)
- 225 将诊断观察窗口延长到 30 秒。从机内 UFS 读取 Android、保留 RAM 加密卷的同一载荷中，`vdc --wait cryptfs init_user0` 于 18.739 秒返回 0，随后启动 Zygote 和 adbd。SurfaceFlinger 在诊断 DSI 延时窗口内两次收到 SIGABRT 并触发 Zygote 重启，仍缺完整启动验收。已自动回 Fastboot，原 TWRP 和试验前 vendor 回读通过。[225 实机记录](../../evidence/android/ufs-native-225-fbe-user0.txt)
- 226 在 Android 交接前加载同构建天马和背光模块，9.919 秒读到双 DSI 链路下的 2944×1840 连接器。24.636 秒再次通过 RAM FBE 用户 0，SurfaceFlinger PID 870 连续，Zygote 与 system_server 仍重启。adbd 已启动，USB 仍由诊断 CDC 占用，主机没有枚举 ADB。65 秒保护发出回退标记后系统仍在运行，延长观察到 151 秒仍未回 Fastboot。暂停写入，设备仍在 226，原 TWRP 与 vendor 已有完整回退件，待同机 Fastboot 枚举后恢复并回读。[226 实机记录](../../evidence/android/ufs-native-226-panel-return.txt)
- 226 后续确认同机 A 槽重新进入 Fastboot。原 TWRP 与试验前 vendor 已恢复，`boot_a`、`recovery_a`、`vendor_a` 和实体 `/misc` 整块回读匹配各自基线。设备回到原 TWRP，可继续定位有显示时的回退故障。[回退记录](../../evidence/android/ufs-native-226-panel-return.txt)
- 普通启动的 206 内核对照使用 207 曾启动的 ACK Image、设备树和命令行，换成进入 Android 前返回的短 init。该镜像从 `boot_a` 启动后 15.47 秒重新枚举同机 Fastboot，CDC 0 字节，因此没有使用同载荷测试当前内核。已恢复原 `boot_a`，并核对原 TWRP、`dtbo_a` 和两份 vbmeta 的整块摘要。普通启动故障仍需独立的早期观测。[实机记录](../../evidence/android/ufs-native-normal-206-minimal-control.txt)
- 227 启用机内 GSI 原有的诊断 ACM＋ADB 规则。Windows 枚举到复合接口，默认 ADB 后端实际执行了已认证的 shell，读到 ACK 6.18.65、SDK 36、`ro.adb.secure=1`。现场确认启动动画可见，框架仍循环重启，`sys.boot_completed` 为空。65 秒回退请求实际进入内核，卡在 MSM DRM 关机的原子提交等待。认证 ADB 核对同次启动、阻塞任务及 97 个实体块节点只读后，对该等待任务发送一次 TERM，同机立即回 Fastboot。原 TWRP 和 vendor 已恢复并核对整块哈希。[227 真机与回退证据](../../evidence/android/ufs-native-227-auth-adb-drm-return.txt)
- 227 R2 沿用同一镜像，从认证 ADB 出现起实时保留崩溃缓冲。四个 `system_server` 实例均因 `ILights.setLightState` 返回 `-13`，在 PhotonicModulator 线程致命退出。自动配置报告未找到预期的 `5-0011` 背光路径。PDB 同时有访问错误，此轮已确认的致命异常来自 Lights。第二轮在到期后自动回 Fastboot，原 TWRP、vendor 和实体 misc 回读通过。[复测证据](../../evidence/android/ufs-native-227-auth-adb-drm-return.txt)
- 227 R4 读到 KTZ8866 已绑定，内屏类名已是 `panel0-backlight`。亮度属性仅 root 可写。通过认证 ADB 对单一 sysfs 属性临时应用 `0664 root:system` 后，Android 将请求亮度和实际亮度同时从 128 调到 102。接下来一次框架致命异常是 PDB 初始化超时。原 TWRP 和 vendor 回读通过。[背光与框架实机记录](../../evidence/android/ufs-native-227-r4-lights-eacces.txt)
- 228 在同一 227 启动镜像上只替换试验 vendor 的 `etc/ueventd.rc`，冷启动后背光属性自动成为 `0664 root:system`。没有再次观察到 PhotonicModulator 陷入致命异常。PDB 重现超时，已查明本轮 RAM 节点为 `0660 root:system`，访问路径的两个专用目录为 `0700 root:root`。同机自动回 Fastboot 并验证恢复。[228 实机及产物](../../evidence/android/ufs-native-227-r4-lights-eacces.txt)
- 已对照公开 ABL 源码与同机 `fastboot boot` 拒绝日志，并确认当前 ACK DTB 选择 `0x988000` UART。COM7 使用 USB Gadget ACM。普通启动仍缺少 USB 之前的直接观测。[ABL 与 UART 核对](../../evidence/android/ufs-native-abl-uart-cross-review.md)
- 229 R2 从机内 UFS 读取 system/vendor，沿用 recovery_a 测试入口和 RAM 加密卷。通过已认证 ADB 修正仅供诊断的 RAM PDB 路径权限后，Android 越过 Phase 500，50.61 秒首次读到 `sys.boot_completed=1`。框架与 SurfaceFlinger PID 一直保持到 110.63 秒，随后 ADB 和 CDC 失联，未看到 Fastboot 或触发原因，回退待设备重新枚举。229 R1 的首次启动另有间歇性 EROFS 读取错误，后续机内系统镜像字节与主机一致。普通 `boot_a`、机内持久 `/data` 与稳定性仍待验收。[229 实机记录](../../evidence/android/ufs-native-229-scratch-pdb-erofs.txt)
- 229 失联后用户再次看到启动动画，同机认证 ADB 恢复并成功进入 A 槽 Fastboot。已恢复原 TWRP 和试验前的 vendor_a，整分区 SHA-256 一致，boot_a、misc 读回也匹配基线。设备停在原 TWRP，电池读数 65%，状态 Charging。此前失联原因仍未确认。[229 恢复记录](../../evidence/android/ufs-native-229-scratch-pdb-erofs.txt)
- 230 确认 229 已有已启用的 I²C3、电量计节点和同次构建的 MM8013 模块，遗漏在首阶段的加载步骤。最小改动镜像已打包、核对模块 12 项 CRC 并回读，待真机。原厂 SMB5 供电链已有同机基准，ACK 的注册回调前置补丁已通过应用检查。[230 镜像与供电证据](TEST-168-ACK-MM8013-PROBE.md#230--恢复机内-ufs-候选的电量计加载)
- 231 在 ACK 6.18.65 机内 UFS 首阶段实测 MM8013 绑定，连续五次读到 65%、4.044 V 和 24.2°C。采样结束后自动回同机 Fastboot，原 TWRP 已恢复并完整回读，boot_a、vendor_a 和 misc 同样与基线一致。230 的 Android 框架电量显示、ACK 充电控制与普通开机仍待验证。[231 实机记录](TEST-168-ACK-MM8013-PROBE.md#231--ack-电量计实机验收)
- 233 真机从机内 UFS 读取 vendor_a，使用 36 KiB 只读内存层替换三个诊断文件，未写 vendor_a。Android 首阶段挂载成功，vold 对 RAM 数据卷启用加密和 F2FS 格式化。Boot Control HAL 等待仍挡住框架启动。已自动回同机 Fastboot、恢复原 TWRP 并读回，vendor_a、boot_a 和 misc 完整摘要一致。[232–233 真机记录](../../evidence/android/ufs-native-232-233-vendor-ram-overlay.md)
- 234 只纠正只读 vendor 叠加层的 /misc 设备路径，Boot Control 等待消失，init_user0 返回 0。RAM PDB 探针后在 48.46 秒验证 sys.boot_completed=1。无需 TF 和 vendor 写入，已经自动回同机 Fastboot、恢复原 TWRP 并通过分区回读。正式 boot_a 路径和机内持久 FBE 仍待验收。[234 真机记录](../../evidence/android/ufs-native-232-233-vendor-ram-overlay.md#234--boot-control-路径对照)
- 235 保持 234 已证实可完成 Android 启动的镜像内容，补零至 96 MiB 后改走 boot_a 普通起机。15.44 秒回同机 Fastboot，CDC 为空，无 ADB。原 boot_a 已恢复，原 TWRP 和机内相关分区读回一致。现需取得普通启动早期的直接信号。[235 同载荷实机记录](../../evidence/android/ufs-native-232-233-vendor-ram-overlay.md#235--同一载荷走普通-boot_a)
- 236 仅把 234 的内核换成 gzip 封装，从 recovery 经认证 ADB 在 50.08 秒读到 sys.boot_completed=1。237 将同一载荷用于 boot_a 普通启动，15.42 秒回 Fastboot，CDC/ADB 无输出。已恢复原启动镜像并校验。只读 logfs/logdump 未获得当轮引导记录，普通启动仍需要 USB 之前的直接证据。[236–237 实机对照](../../evidence/android/ufs-native-232-233-vendor-ram-overlay.md#236237--gzip-加载路径对照)

- 238 实机读到本轮 ABL 加载 recovery 镜像和 Exit EBS。239 复现普通启动失败，总线只见 Fastboot 返回，下一次 recovery 读不到上一轮固件日志。240 在 recovery 上测得入口延时带来 4.087 秒 USB 枚举位移，普通 `boot_a` 两轮仍约 15 秒回 Fastboot。尚无普通路径中的 ACK 执行正向证据。[238–240 对照](../../evidence/android/ufs-native-abl-uart-cross-review.md)
- 241 只读采集原厂 PM8150B 的供电节点和运行时设定。已确认当前 SMB5 回移会主动改写充电限值，并关闭充电器 watchdog。原厂保护还需迁移验证，暂未刷写。设备仍在原 TWRP。[241 板级充电对照](TEST-168-ACK-MM8013-PROBE.md#241-同机充电保护核对)

- 242 将 ACK boot v2 头的版本字段单独换成 216 同机普通启动阳性对照的值，普通启动仍约 15 秒回 Fastboot。写入候选与恢复后整区均已回读校验。普通路径下一步需要新的可观测证据。[242 真机与镜像对照](../../evidence/android/ufs-native-abl-uart-cross-review.md#242-复用已知可启动的-boot-v2-版本字段)
- 243 从原 236 载荷再次完成 Android 启动，并从实际的 dm-default-key、DE/CE v2 策略和用户 0 状态确认两层加密。两个数据卷为 RAM，UFS 持久性和 PIN 冷启动仍待验证。[243 实机和探针](../../evidence/android/ufs-native-243-fbe-policy.md)
- 244 采集同机普通 4.19 与直启 ACK recovery 的最终设备树，两个对照均通过，原 TWRP 和启动镜像已核对回退。协作分支同时实测 USB NBD 无卡启动和 120 Hz，可复用硬件修复。[244 对照及协作复核](../../evidence/android/ufs-native-244-loader-final-fdt.md)
- 245 在 236 机内 UFS 载荷中独立接入协作方的天马面板修复。实机 51.06 秒完成 Android 启动，枚举出 60 和 120 Hz，默认模式为 120 Hz。同机已回原 TWRP，两块启动分区读回通过。刷新率切换和实物图像待验。[245 实机和镜像](../../evidence/android/ufs-native-245-panel-dual-modes.md)
- 246 将同机曾启动的 4.19 内核改为 gzip 后仍从普通 boot_a 启动，25.172 秒验证专属标记。247 将 PM8150 实体键节点独立接入 ACK，机内 UFS 启动完成且注册三种 evdev 能力，实按待验。两轮回退均已读回。[246–247 证据](../../evidence/android/ufs-native-246-247-gzip-keys.md)
- 249 以同机 4.19 普通启动阳性对照实际读出两路 DSI 扫描源都在 0x9c000000，宽 1472×1840、行跨度 11776。核实原厂有 35 MiB 保留区，现有 ACK 将这段地址归入 System RAM。回退已校验。[248–249 实机证据](../../evidence/android/ufs-native-248-249-splash-scanout.md)
- 250 补回 249 实测的开机画面内存保留区，ACK recovery 验证 RAM 布局且完成 Android 启动。普通 boot_a 仍约 14.90 秒返回 Fastboot，两块启动分区均已恢复并回读。[250 双入口证据](../../evidence/android/ufs-native-250-splash-memory-reservation.md)
- 253 实测 ACK 在 6 毫秒读到 8192 个开机画面样本，296 个非黑。252 发现同机 recovery 入口未传 boot v2 扩展命令行字段，253 把参数完整放进主字段后取得记录。现场看到系统，Novatek 触控尚未枚举。设备已核对回退。[251–253 校准](../../evidence/android/ufs-native-251-253-splash-sample.md)
- 254 从机内 UFS 启动的 ACK 加载原归档触控模块和匹配的天马固件，两次报告触控就绪，实测 30 次按下、30 次抬起和连续滑动坐标。Wi-Fi 未通过，主机请求回 Fastboot 并恢复原 TWRP。[254 实机记录](../../evidence/android/ufs-native-254-tianma-touch.md)
- 255 接入 159 的 QCA6390 首阶段装载，真机 Android 可见 wlan0，82.365 秒完成无线关联，DHCP 待取证。同步协作分支 120 Hz、实体键及 8 GB 内存验证边界。[255 与协作进度](../../evidence/android/ufs-native-255-wlan-collab-sync.md)
- 257 合并已接入的硬件修复并采用协作方 80 MiB 高地址保留方案，Android 读到约 7.29 GiB 可用 RAM。修正临时 PDB 测试卷路径权限后，同次启动完成设置向导并到达桌面。Wi-Fi 取得 IPv4，网关 ping 2/2。正式 boot_a、机内持久加密和 enforcing 待验。[257 合并验收](../../evidence/android/ufs-native-257-collab-bundle.md)
- 258 将 257 验证过的临时 PDB 权限修正固化进只读 vendor 叠加层，真机约 49 秒自主完成 Android 启动。111 秒熄屏后 USB 物理链路失联，用户重新插拔后识别到 Fastboot，随后恢复并校验了原 TWRP。已提取实际策略，确认软件安全 HAL 注册权限和严格编译的基线问题。
- 259 保留同机 246 的原厂 DTB、ramdisk 与镜像头参数，普通 boot_a 的 ACK 入口标记从 0 秒调到 4 秒后，Fastboot 返回从 117.932 秒延至 145.563 秒，两轮均耗尽 7 次槽重试。时间支持 ACK primary_entry 已执行，Android 启动仍待打通。两轮均已恢复并整块核对原 boot_a 和原 TWRP。[258–259 证据](../../evidence/android/ufs-native-258-autostart.md)
- 260 仅把 259 的原厂 DTB 换成 ACK DTB，两份入口标记均约 15 秒回 Fastboot，各只消耗一次重试。261 只保留实际选中的首份原厂 DTB，仍在 145.777 秒回 Fastboot，排除需要三份打包结构。原厂覆盖层能在离线应用于原厂 DTB，应用于当前 ACK DTB 返回 FDT_ERR_NOTFOUND。三轮均恢复原 boot_a 并回读。[260–261 入口边界](../../evidence/android/ufs-native-260-dtb-boundary.md)
- 262 保持 260 四秒镜像，临时换用可与同一 ACK DTB 合并的空覆盖表，仍约 14.94 秒回 Fastboot。该覆盖表不足以恢复入口信号。原 boot_a、recovery_a 和 dtbo_a 整块回读均一致，设备停在原 TWRP。[262 取证与回退](../../evidence/android/ufs-native-260-dtb-boundary.md#262--复用-260-镜像独立替换覆盖层)
- 263 将计时块移到 `start_kernel` 调用前。原厂第一 DTB 的普通启动两轮分别 117.642 和 145.892 秒回 Fastboot，差 28.250 秒，均耗尽七次重试。确认 ACK 到达调用 C 入口前的标记。264–265 使用仅改一字节的 DTBO 表头，零/四秒分别 12.324 和 24.865 秒回 Fastboot，各只消耗一次重试，时间差无法证明计时标记执行。已恢复原 boot_a、recovery_a、dtbo_a 并核对全量回读。[263–265 实机证据](../../evidence/android/ufs-native-263-start-kernel-marker.md)
- 266 留用原厂 `dtbo_a`，仅将 ACK DTB 根 `qcom,board-id` 改为 `<0xb 0>`。零/四秒各在约 15 秒回 Fastboot，各消耗一次 A 槽重试且无 CDC。该字段不足以恢复入口信号。原厂第 2 项 overlay 经核对也无 `qcom,pmic-id`。[266 配对结果](../../evidence/android/ufs-native-263-start-kernel-marker.md#266--根节点-board-id)
- 267 在 266 的四秒镜像上仅改根内存节点名称，所有 RAM 范围保持原值。仍在 14.951 秒回 Fastboot，重试 7→6、CDC 0 字节。原厂三个分区已回读，下一轮从有入口信号的原厂 DTB 反向隔离 overlay 的符号依赖。[267 实机与镜像](../../evidence/android/ufs-native-263-start-kernel-marker.md#267--根内存节点名称)
- 268 从 261 的原厂 DTB 移除 `__symbols__`，原厂第 2 项 overlay 离线转为 `FDT_ERR_NOTFOUND`。实机从 261 的 145.777 秒和七次重试退化为 15.010 秒和一次重试，复现 ACK 树的短返回形态。测试后三个分区的原厂哈希逐项一致，ADB 在原 TWRP。[268 实机与分析](../../evidence/android/ufs-native-263-start-kernel-marker.md#268--原厂基础树去除-overlay-符号表)
- 269–271 只替换原厂 DTBO 表索引 2 的数据，表头和其他条目不变。269 无符号引用时仍约 15 秒返回。270–271 配齐 ACK `/chosen` 的符号和覆盖层 fixup 后，零/四秒版分别 20.378 和 24.304 秒回 Fastboot，差 3.926 秒，支持普通 `boot_a` 使用 ACK 树到达 `primary_entry`。两轮各只消耗一次重试，CDC 0 字节。下一步测 `__primary_switched`。[269–271 镜像与配对](../../evidence/android/ufs-native-263-start-kernel-marker.md#269271--原厂表内单项覆盖层对照)
- 272 沿用 ACK DTB 与匹配覆盖层，将计时点移到 MMU 切换及 `finalise_el2` 后、调用 `start_kernel` 前。零/四秒实测 20.372 和 24.307 秒回 Fastboot，差 3.935 秒，确认普通 `boot_a` 已到该汇编标记。原厂三个分区读回一致。[272 镜像与校准](../../evidence/android/ufs-native-263-start-kernel-marker.md#272--ack-基础树进入-start_kernel-调用前)
- 273 普通 `boot_a` 首次带 258 的 ACK 与 Android 载荷从机内 UFS 进 Android init，并在板端 uptime 39.04 秒获得认证 ADB。运行时读到 `dtbo_idx=2` 及覆盖标记，无 TF 卡依赖。MDSS 因 UBWC 数据匹配失败返回 `-EINVAL`，`/dev/dri` 及正常 SurfaceFlinger 缺失，桌面未起。82 秒后从 Android ADB 主动回 Fastboot，原厂三块分区已回读。[273 实机启动与图形阻塞](../../evidence/android/ufs-native-273-ordinary-android.md)
- 274 保持 273 的 `boot_a`，只改 DTBO 第 2 项根 `compatible` 对齐 `qcom,sm8250`，运行时回读确认。两路 DSI、DRM 和 SurfaceFlinger 就绪，50.10 秒认证 ADB 读取 `sys.boot_completed=1`，LineageOS 设置向导在前台。普通启动从机内 UFS 读 system/vendor，数据仍是 RAM，SELinux 仍为 Permissive。主机主动回 Fastboot 并核对三块原厂分区。[274 镜像与运行时取证](../../evidence/android/ufs-native-273-ordinary-android.md#274--普通-boot_a-完成-android-启动并进入设置向导)
- 275 使用与 274 逐字节相同的启动镜像和 DTBO 独立复验，50.28 秒 Android 完成启动，取得 LineageOS 欢迎页截图。框架读到 1840×2944、60/120 Hz，背光读数 102，NVT 触控节点在位，可用内存约 7.29 GiB。实触、联网与持久加密尚待验收。[275 复验与验收边界](../../evidence/android/ufs-native-273-ordinary-android.md#275--同一对镜像独立复验)
- 277/278 删除启动命令行的 DSI 固定延时，同一候选连续两次从普通 A 槽的机内 UFS 完成 Android 启动。重启应答至启动完成为 60.50 / 62.88 秒，较 274/275 均值减少 3.09 秒。双 DSI、系统完成信号和同机回退均保留证据。检查另发现早期 CDC 会等待主机、原厂 `post-fs` 会同步等待 SPU 路径 5 秒。 [分段计时与架构复核](ACK-ORDINARY-BOOT-REVIEW.md#移除-dsi-固定延时的实机对照)
- 279/280 将早期 CDC 采集移到后台。280 将 UDC 绑定延到 Android FunctionFS，主机在 39.09 秒才看到 USB 调试设备，而 Android 在内核 4.11 秒已挂载 UFS system/vendor。两轮重启应答到完成开机为 58.63 / 58.71 秒，认证 ADB、两路 DSI、设置向导均通过。完全拔线冷启动、持久数据和 enforcing 待验收。 [实测与产物](ACK-ORDINARY-BOOT-REVIEW.md#279280-的早期-usb-调整)
- 276 实体数据实验先完成 104.47 GiB userdata 和 16 MiB metadata 的独立完整回退，再用 Android 原生 vold 在 UFS 上初始化加密 F2FS。禁止格式化的 normal 镜像复启通过，CE/DE 文件跨 boot ID 的摘要一致，实测 fscrypt v2 与两组独立密钥标识。首次启动内核计时 56.32 秒，已有数据轮 36.64 秒。 [实机与镜像](../../evidence/android/ufs-native-276-physical-fbe.md)
- 281 合并持久加密卷和已验证的启动优化。Fastboot 重启应答后 47.42 秒完成启动，从开始写入 `boot_a` 算 50.34 秒。再次验证 PIN 前后 CE 可读性与两个摘要。设备已回到校验通过的原 TWRP，保留加密测试数据。 [281 实机与镜像](../../evidence/android/ufs-native-276-physical-fbe.md#281--持久加密与快速启动合并)
- 281 同镜像第二次普通启动完成，重启应答后 45.54 秒，PIN 前后 CE 隔离和跨启动 CE/DE 摘要通过；原 TWRP 及三个原分区读回一致。拔线冷启动与 enforcing 未验收。[第二轮证据](../../evidence/android/ufs-native-276-physical-fbe.md#281-第二轮--同镜像复现)
- 281 第三轮按真机策略取证：18 个文件与 258 哈希一致，确认软件 HAL 在 permissive 下虽已注册、enforcing 所需规则仍缺失；回原 TWRP 三分区读回一致。[实机记录](../../evidence/android/ufs-native-276-physical-fbe.md#281-第三轮--当前-selinux-策略取证)
- 281 实测 Android 只公布 Speaker 路由；设备树禁用 ADSP、无板级四功放节点。ADSP 单变量已离线验证，未刷；两轮均回原 TWRP，亮度往返仍未验收。[运行证据](../../evidence/android/ufs-native-276-physical-fbe.md#281-第四和第五轮--运行态音频链路及亮度边界)
- 281 音频专项：实机 PAS 七模块加载成功；Android 接管后的两轮均无法直读 adsp.mdt。第七轮 USB 失联时回退未确认；更早的固件取证候选仅离线。见[专项证据](../../evidence/android/ufs-native-276-physical-fbe.md#281-音频专项--pas-驱动已加载晚期固件读取仍报-enoent)。
