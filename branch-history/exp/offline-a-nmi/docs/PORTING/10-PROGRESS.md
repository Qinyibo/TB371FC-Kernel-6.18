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

### 11-30 内核复位专项 · 首批结论

- 时间基准已对齐：uptime 252.99 对应 host 06:28:22.716Z（snapshots.jsonl），解得 t0=06:24:09.726Z，首次把 USB 事件与内核 uptime 放进同一条数轴。[分析](NMI-RESET-ANALYSIS.md)
- 253.7 至 288.2 秒的 34.5 秒盲区成因在主机侧：Android 级 cmdline 带 `console=ttyGS0`，uptime 230.53 秒的 /proc/consoles 仍是 `EC p`，而主机 stage2-cdc.log 止于 [82.078]。
- `sysctl.kernel.panic_on_rcu_stall=1` 在 6.18.64 是无效参数（无通用 sysctl.* 解析，initramfs 也未写入），"RCU stall 即 panic"这道保险从未生效。
- pretimeout 无日志是必然：`watchdog_notify_pretimeout()` 在 `wdd->gov == NULL` 时直接返回（drivers/watchdog/watchdog_pretimeout.c:102-113），本配置未编入 governor。

### 11-30 内核复位专项 · 第二轮（离线修订，未上机）

- A-P1 伪 NMI 脚本按审查 10 项重写：删掉 6.18 不存在的 `test_lockup=1`、修两处续行、显式处理正常路径的 `-EAGAIN`（成功时 insmod 也返回非零）、改用 `test_lockup: START` / `FINISH in <ns> ns` 判定执行、实测耗时 12.02 s、按 30 s 硬超时核算窗口并插 20 s 间隔、窗口内计数 `watchdog_ping`、`trap` 恢复 `nmi_watchdog`、56 个符号 CRC 与 `Module.symvers` 全一致。配套主机侧模拟 7 场景 27 条断言全通过；**待审，未上机**。
- 时间线文档纠正：`ttyGS0` 在 230.53 秒"已启用"不等于 253.7 秒之后持续有输出；已确认的只是**主机采集缺口**，设备侧持续性仍待验证；Phase 600 后 0.2–1.1 秒是日志停止时间而非 USB 物理复位时间；H1（看门狗 bite）与 H4（panic＋panic=10）**并列待证**；250.659 秒是最后一次被观测到的喂狗。
