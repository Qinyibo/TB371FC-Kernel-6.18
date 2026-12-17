# 2026-11-27 · UFS PHY 真机隔离

## 当前状态

GitHub 已同步至 `85bd7c8b21dc74e071f6e7a63a6ca87c2fefdaa8`，协作分支为 `collab/twrp-pstore-readback`，第一阶段 Issue #1 评论编号为 `7219403148`。该提交覆盖 v31–v34 真机证据和首次 v34 QEMU 结果。

本轮按用户随后提供的工作区指令执行真机优先流程，根目录 AGENTS.md 已对应更新。文档 22 中的 QEMU 优先接续方案属于上一阶段记录。

设备为 `spinel / HA1YBASN / A 槽`。v35–v37 已取得完整第二阶段报告，v37 成功枚举 UFS 介质及分区。用户要求本轮分析后结束推进、同步 GitHub，并恢复测试前 recovery。

## v35 结果

- 从 v33 派生，仅把 `/soc@0/phy@1d87000/status` 从 `disabled` 改为 `okay`。UFS host 维持禁用，GPIO0–179 保留，GPIO180 有效。独立解包核对 Image、命令行和 initramfs 与 v33 逐字节相同。
- 镜像大小为 85,442,560 字节，SHA256 为 `3a9c702e0d40dff81e7f789f03226c1784ff19ab22cd29c10d1c27904dab30fa`。boot v2 SHA1 ID 核验通过。Fastboot 核对产品、序列号、A 槽、实体 bootloader、解锁状态和 recovery_a 容量后，刷写返回 `OKAY`。
- 主机 +27.849 秒发送一次交接触发，+68.392 秒第一阶段 CDC 断开，+69.644 秒确认第二阶段 USB 标识，+91.660 秒收到完整诊断报告。
- 内核为 `6.18.64-tb371fc-diag`，CPU0–7 在线，boot ID 为 `17324bde-4b9b-4673-a3b3-d0d7841f6a7f`。PHY 前两次探测返回 `-517`，15.386553 秒再次开始探测，15.388342 秒返回 `0`，耗时 1,789 微秒。
- 该对照覆盖 PHY 驱动的资源获取、时钟提供者和 generic PHY 注册。UFS host 禁用期间，PHY 的 power-on、校准、链路和介质枚举仍待验证。Linux 6.18.64 的 `drivers/phy/qualcomm/phy-qcom-qmp-ufs.c` 在 `qmp_ufs_probe()` 注册 PHY，host 随后通过 `phy_init()` 和 `phy_power_on()` 进入后续流程。

完整身份、刷写、时间线、报告、载荷校验和及 DTB 见共享证据目录 `host-work/outputs-raw/tb371fc-linux618-v35-v37-20261127/`。镜像与大载荷位于本机 `artifacts/2026-11-27/v35/`。

## v36 真机结果

v36 从 v34 派生，唯一 DTB 属性变化为删除 `/soc@0/ufshc@1d84000/reset-gpios`。host 与 PHY 均启用，其余载荷与 v34 逐字节相同。镜像 SHA256 为 `84310927132b00f14334ab90396950289b64658e910562bab70c0fa35b0d3c00`，boot v2 SHA1 ID 和独立载荷校验已通过。

`drivers/ufs/host/ufs-qcom.c` 的 `ufs_qcom_init()` 通过 `devm_gpiod_get_optional(..., GPIOD_OUT_HIGH)` 获取复位 GPIO，后续使用 `gpiod_set_value_cansleep()` 切换。v33 已覆盖 GPIO180 注册时的方向读取，v35 已覆盖单独的 PHY probe。删除可选 GPIO 属性用于检查 host 的 GPIO 获取与输出路径是否参与 v34 停机。下一次以实际 host/PHY 返回、CDC 报告、boot ID 和 UFS 链路日志判定。

v36 核对身份和槽位后刷写返回 `OKAY`。+27.913 秒触发，+68.449 秒第一阶段 CDC 断开，+70.761 秒确认第二阶段 USB，+92.381 秒收齐报告。内核 `6.18.64-tb371fc-diag`，CPU0–7 在线，boot ID 为 `a744eea7-788c-47cd-afdb-4fc61ed1dc9d`，第二阶段分区列表为空。

15.304208 秒 PHY 开始探测，15.306874 秒返回 0。15.394190 秒 host 开始探测，15.832853 秒报 `link startup failed 1`，15.862364 秒初始化返回 `-EIO/-5`，15.980602 秒 probe 结束。删除 reset GPIO 后启动可以走完并回传报告，复位 GPIO 获取、输出和时序成为下一对照范围。UFS 链路仍未建立。

## v37 初始复位电平对照

v37 保留 v34 完整 DTB、命令行和 initramfs，第二阶段 Image 仅在 `ufs_qcom_init` 的 `0x19a0e94` 修改一条指令，将 `mov w2,#7` 改为 `mov w2,#3`，对应 `GPIOD_OUT_HIGH` 改为 `GPIOD_OUT_LOW`。active-low reset 在获取时先解除复位，后续 device reset 的置位和释放逻辑继续执行。该候选用于检查获取 GPIO 时立即拉低的影响。

构建器新增显式 `--ufs-reset-initial-deassert` 诊断选项，严格锁定输入 Image SHA256 和指令上下文。独立解包核对只有上述一字节变化，其余载荷一致，boot v2 SHA1 ID 通过。镜像 SHA256 为 `e22c614aabd6a949bb88f2c012b0db3a118c115498df68a2afe4f889535f9ff1`。已核对同设备 A 槽，刷写返回 `OKAY`。

### v37 真机结果

+27.854 秒触发，+68.335 秒第一阶段 CDC 断开，+75.036 秒确认第二阶段 USB，+97.576 秒收齐报告。内核 `6.18.64-tb371fc-diag`，CPU0–7 在线，boot ID 为 `861e9d05-9787-492b-9f41-fbf2af8c8017`。

15.303929 秒 PHY probe 返回 0，15.391757 秒 host 开始探测，15.458353 秒注册 `scsi host0: ufshcd`，15.485055 秒 host probe 返回 0。15.612440 秒检测到 `sda`，30,693,376 个 4096 字节逻辑块，约 126 GB。15.816932 秒识别 `sda1`–`sda15`，15.818024 秒附加 SCSI disk。完整报告的分区列表和日志均归属于第二阶段 boot ID。

v34 初始 assert、v36 删除 GPIO、v37 初始 deassert 三轮对照支持初始复位电平/时序参与停机与链路建立。具体电气时序和源码级最终修复仍待验证。本轮覆盖介质识别和分区枚举，读写正确性、压力、挂载和系统启动尚待后续验证。

用户要求本版本结束后同步 GitHub 并恢复平板，本轮停止新增候选。回退采用已核验的本机原 TWRP 100 MiB 整分区备份，SHA256 为 `2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7`。恢复实际结果见下方收尾记录。

## 上一阶段 QEMU 补充记录

GitHub 首次同步后，模拟副本输出了 debugfs 延迟探测原因。RPMh RSC 等待 `/psci/power-domain-cpu-cluster0`，该域在模拟器中注册失败，日志为 `dt-idle-genpd: failed to alloc PM domain` 和 `ret=-12`。仅在模拟副本删除 RSC 的 `power-domains` 后，RPMh 和 GCC 探测成功，随后触发 GPUCC、OSM L3、BWMON 的访问异常。略过相应 initcall 后，RPMh 的 UFS 供电注册成功，运行停在 USB QCOM probe 的时钟告警附近。

最后一次模拟命令使用了 `qcom_dwc3_driver_init` 黑名单，但日志仍出现 `dwc3_qcom_probe`，该项未实现预期的 USB 路径隔离。UFS host/PHY、link 和合成 LUN 尚未验证。模拟改动留在独立输入目录，v35/v36 使用真机 DTB。原始命令、结果、日志和 provenance 已存入共享证据目录的 `qemu/` 子目录。

## 收尾与下次接续

2026-11-27 北京时间 21:57 起执行恢复，核对同设备和 A 槽，原 recovery_a 整分区镜像刷写返回 OKAY。进入 TWRP 3.7.1_12-0、内核 4.19.157-perf+ 后，读取 recovery_a 整分区 SHA256，与原备份 `2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7` 完全一致。随后重启 ColorOS，已通过 ADB 确认 `sys.boot_completed=1`、槽位 `_a`、版本 `OPD2413_15.0.1.801(CN01)`。北京时间 21:59 前完成设备恢复和启动核验，本日停止推进。

下次围绕 v37 的单指令对照制作可维护的源码级修改，核对实际 GPIO 获取、device reset 调用次序及板级时序，再验证介质读取。当前只已证实 probe 和分区枚举。大载荷和原始视频保留在本机。共享证据目录提供各候选哈希和重建输入清单。

## 源码级 UFS reset 修复候选

2026-11-28 同步 `origin/exp/linux618-source-rebuild` 至 `c682a75ea0a249a2eb7d1cef10933d2194a82aec`。从上游提交引入 `patches/diagnostic/0003-scsi-ufs-qcom-deassert-tb371fc-device-reset-at-probe.patch`。它只对 `lenovo,tb371fc` 将 `devm_gpiod_get_optional()` 的获取初值设为 `GPIOD_OUT_LOW`，保留 DTS 的 active-low GPIO180 定义和驱动后续正常 reset pulse。按 GPIO descriptor 逻辑电平语义，这对应获取时先解除设备复位，和 v37 的单指令实验一致。

已下载 Linux Stable 固定提交 `fd7cfd39c88596fec816639ad83cbf3e9d316372` 对应的 Linux 6.18.64 完整源码归档，归档 SHA256 为 `020d45510c539972e6f14c5c71566878d3b7ef56fb082b3e09134f2ebaade562`。补丁已应用到 `/tmp/linux-6.18.64`，上下文及目标代码检查通过，确认源文件已有 `<linux/of.h>`。Mac 原生 `defconfig` 目前停在内核构建系统无法识别 Apple `ld` 版本；主机还缺 `ld.lld`、`llvm-ar`、`llvm-objcopy` 和 `llvm-readelf`。源码级候选已就绪，内核配置、编译和镜像构建尚未完成，也未进行真机验证。该主机是 Intel macOS，不要求 WSL。

### 当前 bring-up 阶段

当前恢复环境仍是原 TWRP 和 ColorOS。先前诊断使用 `recovery_a` 作为获准的启动载体，由 TWRP 启动后通过 kexec 把 Linux 6.18 Image 装入 RAM 执行；实验并没有把 Linux 内核安装进 recovery 分区，也没有写 `boot_a`。这样做是因为本机 bootloader 实测拒绝 `fastboot boot`，而写 `boot_a` 尚未授权。Android 日常启动使用 boot 分区中的启动镜像，这与目前的恢复载体路径是两件事。

已达成 early-kernel 硬件 bring-up：6.18 内核、CPU0–7、CDC 诊断通道、UFS PHY/host、链路启动和 15 个分区枚举均有真机记录。尚未证明 UFS 读写可靠性，也未让该内核执行 Android first-stage init。距离普通 Android 桌面还有启动镜像与 ramdisk/AVB 链路、vendor/vendor_boot 与动态分区兼容、first-stage mount、SELinux/init/HAL、显示触控及电源等板级驱动工作。当前不能用剩余百分比准确量化，因为 Android 用户空间启动链尚未开始验证。
