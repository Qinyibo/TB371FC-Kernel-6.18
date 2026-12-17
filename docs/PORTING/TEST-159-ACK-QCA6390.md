# test-159 · 在 156 ACK 桌面基线上接入 QCA6390

2026-12-02，159 已在同机刷入并启动 Android。原始镜像可让 QCA6390 注册 `phy0`，框架 Wi-Fi 扫描仍受旧 vendor HAL 阻拦。运行时对照修正 HAL 路径和模块后，同一次启动已连接现场的 WPA2 测试网络，完成 IPv4 配置并访问网关。

## 找回并核对板级源文件

- `/var/tmp/touch-dts-check/b156.dts` 是 156 打包前留下的扁平 DTS。用 DTC 1.7.0 编译，得到 `23fe4d8106cf28c2a5a2db8779a005ab5dfb4df1a743b53bae46254b97e6610c`，与 156 载荷 `board.dtb` 逐字节相同。将原 DTB 反编译再重编也得到同一 SHA-256。155 到 156 原始 DTS 的差异是 SPI 触控的 `panel` 连接和目标面板的 phandle。
- 159 复用 [同机已通过 Linux 双频扫描的 QCA6390 描述](28-2026-11-28-QCA6390-SCAN.md)，包括 PCIe0 `1c00000`、PHY `1c06000`、`17cb:1101`、GPIO20 及 QCA6390 PMU 的电源。电源引用按 156 DTB 上的实际节点和 `regulator-name` 逐一对应。候选连续生成两次，DTB 字节一致。
- 对两棵设备树逐属性比较，差异只有 PCIe0 及其 PHY 的启用和供电、Wi-Fi endpoint、无线 PMU 以及 GPIO20 pinctrl。继续用仓库验收脚本复核 RAM 范围、TLMM `1c 4` 和 PDC、UFS/USB、天马双 DSI、Adreno 与触控。PCIe1/2 保持禁用。

## 模块、固件和镜像

- `/var/tmp/ack-61865-build/out/arch/arm64/boot/Image` 与 156 Image 逐字节相同。从同目录取无线模块。11 个模块按加载顺序以实际内核和前置模块的导出校验了 1,201 项符号 CRC，同步核对 vermagic。原构建 `Module.symvers` 的 SHA-256 为 `489759433805e9b6667a3e42842e7aebdb7ce11a11a8c3bfa4a48dc08254de68`。
- `amss.bin`、`m3.bin`、同机校准数据 `board-2.bin` 与 11-28 双频扫描记录的哈希相同。模块在 Android 切根前从二阶段 initramfs 加载，最多等 12 秒取 `phy0`。模块或设备失败时记录在 kmsg/CDC 并继续 Android 启动。
- `D:/capture/test-159-ack-wlan-qca6390-img/tb371fc-android16-firststage.img` 是 R108 boot v2 两阶段镜像，占 84,119,552 / 104,857,600 字节。与 156 的一阶段 Kernel、DTB、recovery DTBO 相同。二阶段 Image 和 cmdline 保持同一哈希及 `mem=4608M`。已独立解包比对两级载荷和核对 Windows 落盘哈希。

| 文件 | SHA-256 |
| --- | --- |
| 159 recovery | `cca9120a138f9c9db501d9f14a65c60225106c59e885755b77aa1e537e0cc914` |
| 二阶段 Image | `1e786e51cc0d3db401b5087b88950382b13e01e4af15119840477e13bfe8abd1` |
| 二阶段 board.dtb | `975842c4c9b310747baaec14e88afc98c0b2d0f56479306fa7ee82048918e61d` |
| 二阶段 initramfs | `7907b081d1f56740193253b15369944b21b229bccdbe477c6651990dc9e7bc69` |
| 二阶段 cmdline | `27b6f899ce5b8585fd0db7e7991f14ece99ee84331460207df900908b1b438c6` |

## 真机与运行时对照

- 首刷前复核 `<DEVICE-SERIAL>`、`spinel`、A 槽、非 userspace Fastboot、已解锁及 `recovery_a` 容量。回退备份 `/var/tmp/tb371fc-overnight-20261128/recovery-backup.img` 为 104,857,600 字节，SHA-256 `2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7`。先开 CDC、USB 监视，再写 `recovery_a`，Fastboot 传送和写入均返回 OK。TF 卡留在平板。
- 二阶段 75.670 秒枚举 PCIe `17cb:1101`，75.702 秒取到 32 个 MSI 并识别 QCA6390 hw2.0，76.275 秒收到 QMI 板号及固件版本，77.252 秒报告 handoff 前 `phy0` 就绪。启动到认证 ADB 和 `sys.boot_completed=1`。Linux `iw` 实扫返回 24 个 BSS，覆盖 2.4 GHz 和 5 GHz。
- 真机跟踪旧 QTI Wi-Fi HAL，五次访问下游 `/dev/wlan` 均返回 `ENOENT`。在 RAM 上仅遮盖旧 `IWifi/default` VINTF 片段，停止旧服务并刷新 `hwservicemanager`，保留 supplicant HAL，Android 通过 `wificond` 创建了 `wlan0` 客户端接口。按现有 vendor init 规则补建 RAM `/data/vendor/wifi/wpa` 和 `sockets`，核对属主与 SELinux 标签后重开 Wi-Fi，框架扫描列表返回 44 条。
- 运行时使用同构建的 161 触控模块替换 156 原模块，内核 599.176 秒报告 Novatek 固件就绪并生成输入节点。现场输入测试网络密码后，界面停在 Saved，框架记为 `FAILURE_NO_RESPONSE`。内核连续报告 `failed to allocate michael_mic shash: -2`，继而无法添加对端。运行内核配置为 `CONFIG_CRYPTO_MICHAEL_MIC=m`，原 159 的模块清单未包含它。
- 核对同次构建 `michael_mic.ko` 的 4 项符号 CRC、vermagic 和端侧哈希后，于 855.67 秒补载，`/proc/crypto` 出现 `michael_mic-generic`。重开 Wi-Fi 后沿用原来保存的配置，858.987 秒通过认证，859.020 秒完成关联。supplicant 为 `COMPLETED`（5 GHz、802.11ax），NetworkStack 记录 DHCP 结果及成功配置，`wlan0` 获得 IPv4 和默认路由，向本地网关发送 3 包均收到回复。系统记录 `PARTIAL_CONNECTIVITY`，外网仍待验证。

原始日志保存在本机 `D:/capture/test-159-ack-wlan-live` 和 `D:/capture/test-159-ack-wlan-live-aux`。后者包含 `android-wifi-hal-file-trace.txt`、`wifi-connection-kmsg.txt`、`michael-module-load.txt`、`wifi-after-michael-kmsg.txt`、`wifi-after-michael-network-stack.txt`、`wifi-after-michael-gateway.txt`。补载的原始模块为 263,664 字节，SHA-256 `fe6d77b7df4d03438f52f432bb6db6b141f14ab9bdacabea26572ce009d83133`。上述运行时变更随重启消失。

## 合并触控的候选镜像

把无线运行时包和 159 的 DTB 加入 161 的二阶段 initramfs。Image、cmdline、第一阶段内核、第一阶段 DTB 和 recovery DTBO 与 159 字节一致。解包确认 boot v2、二阶段四个哈希、12 个无线模块的加载顺序。新镜像 83,939,328 字节，低于 100 MiB 分区容量。

- Windows 路径 `D:/capture/ack-161-159-touch-wifi-candidate/tb371fc-android16-firststage.img`
- SHA-256 `54547520ba02a392bc0e55753fcb1c4edfbed93c64cd3d9c8aa308d8fb332901`
- WSL 构建目录 `/var/tmp/tb371fc-ack-wlan-michael.oaH8wY`

该镜像尚未刷入。运行中的 159 在同一启动超过 31 分钟时，ADB、背光读数和 Wi-Fi 关联仍在。

## Android vendor 候选

通过有线 ADB 分段只读回传实际挂在 `/vendor` 的 loop1，设备端和主机的完整 SHA-256 均为 `ea088ba93f1425347368fd55592dfffb9f27313e989c75fbde92ad10f37868ea`。TF 卡保持在平板，源镜像维持只读。

`tools/ack-workflow/prepare-wlan-vendor.sh <原镜像> <新目录>` 重打 EROFS。两次生成的 `vendor-wlan.raw` 均为 537,075,712 字节，SHA-256 `84e3f26efc3ea894cff9e0fc2233ccc85fb1e284aa4d29bb70b617120d7ba021`。第二次全树回读仅有三处文件差异。移除旧 `IWifi/default` 的 init 与 VINTF 文件，在现有 supplicant init 中补其目录创建。核对了新增命令与原 SELinux 文件标签。产物在 `/var/tmp/tb371fc-vendor-wlan-159-verify/vendor-wlan.raw`，尚未上机。

## 同一次启动的后段阻塞

同一 159 boot ID 上，超过 45 分钟后 Windows 仍枚举认证 ADB，内核持续记下 watchdog 喂狗。读 `/proc/uptime` 和挂载信息能返回，访问部分 `/system` 路径超时。2963.56 和 2968.65 秒采样中，SD、分区及 `loop0` 完成的读请求计数均无增长，`loop0` 有 31 个读请求未完成，SD 分区统计有 1 个 I/O 未完成。RAM `loop2` 的写请求仍在完成，背光读数两个时点均为 102，`bl_power=0`。MMC 平台设备后续采样为 `runtime_status=active`。

3000.91 秒用 SysRq `w` 取到阻塞任务栈。Android 的 SystemUI 和部分系统服务停在文件页等待，新的文件属性查询停在 ext4 inode 读取。后台 `loop0` 工作线程经 `lo_rw_aio → filemap_read → folio_wait_bit_common` 等待 SD 上 `system.raw` 的文件页。另有 DRM 提交线程在 `drm_atomic_helper_wait_for_fences` 等待，两个 self-refresh 工作线程在等 modeset 锁。两条链在同一现场出现，先后关系、SD 控制器是否直接触发以及是否与 161 掉线同源均待验证。该轮 NBD 模块尚未加载时已出现阻塞。

原始记录留在 `D:/capture/ack-wlan-nbd-readback`。 `blocked-stage-snapshots.txt` SHA-256 为 `7ec6a796347bfc0bd223e7e385c15bfef4b67781b3dc940a3fe866df5467914c`。 `blocked-sysrq.txt` SHA-256 为 `05c9a8aaeb2a59d003fe8193e19ed2b5b3c34113a3fe595c2fcce2bc52a95dfa`。 `sd-host-stacks.txt` SHA-256 为 `ee7ebba7e88bf0eb1932d4c3d40f568182607999edce8b01c5d7188c6d09df8b`。

离线复核和本机复算确认，显示心跳的 `commit` 在 2703.329278 秒最后一次增加，`fdone` 在 2723.489275 秒最后一次增加。最早带设备 uptime 的磁盘快照在 2963.56 秒。159 二阶段 init 还有一个启动后 2700 秒执行的自动回 Fastboot 任务，后续实测其卡在 `device_shutdown → msm_kms_shutdown`。同次 ACK 源码会在 MMC shutdown 路径停止块请求及挂起 SD 卡。现有日志不足以确定因果，后续 SD 长时对照应移动自动返回时点并记录实际触发，同时用相同 uptime 采集磁盘计数和 DRM 心跳。该定时器与发生在更早时刻的 157/161 独立掉线应分别调查。

主机保存的 `outputs/tb371fc-microsd-20261129/TB371FC-LOS23/system.raw` 为 2,685,145,088 字节，完整 SHA-256 `6bcc3cc42f832a844d00f5204535e09346fd314635df784a42f8d7d227ef7567` 与原清单相同，且通过 159 initramfs 中三个 system 样本的逐字节复算。该镜像可作为只读传输对照的 system 输入。

test-162 开工时，在同一次启动还发现 159 原定时器的重启任务已经进入 `device_shutdown`，正在等 DRM 上一笔提交的硬件完成。发送信号中断该等待后，同机成功回 Fastboot。后段 SD 读阻塞与关机流程同时存在，现有采样不足以定位哪个先发生。[同机回退与 NBD 对照](TEST-162-ACK-USB-NBD.md)

## 接续

1. 无线运行时打包根据同次构建的 `.config`，在 `CONFIG_CRYPTO_MICHAEL_MIC=m` 时把 `michael_mic` 排在无线驱动前。使用原构建索引复跑，模块顺序仅新增 `michael_mic.ko`，总计 12 个模块、1,205 项符号 CRC 核对通过。后续集成保留 161 触控的面板就绪恢复流程。
2. 保持当前 TF 卡基线并为新 vendor 接通无须搬卡的冷启动测试路径。既有主机只读 NBD 脚本要求 `CONFIG_BLK_DEV_NBD=y`。当前 ACK 同次构建为 `=m`，`nbd.ko` 的 128 项符号 CRC 与同次构建相符。需先确认早期模块装载和只读回读，并将 system 也接到不依赖 TF 持续读取的路径作对照。
3. 冷启动复验 Wi-Fi 开关、关联、DHCP、网关和 Android 网络验证。整机挂起、唤醒后 Wi-Fi 恢复及蓝牙各做独立验证。

复现脚本在 `tools/ack-workflow/`。用 `build-wlan-dtb.py <156-board.dtb> <0003生成的QCA6390.dtsi> <新目录>` 生成 DTB。用 `scripts/build-tb371fc-qca6390-runtime.py <同次ACK构建索引> <已校验固件目录> <运行时目录> --module pci_pwrctrl_pwrseq` 打包模块，再用 `verify-wlan-modules.py <Module.symvers> <运行时目录>/test/wlan` 检查。补入既有的 `regulatory.db` 和签名后，用 `add-wlan-to-initramfs.py <156-initramfs.cpio.gz> <运行时目录> <gen_init_cpio> <新目录>` 生成二阶段归档。沿用仓库的 R108 `--source-handoff` 打包入口。

本机构建目录为 `/var/tmp/tb371fc-ack-wlan.Xtz2yt`，包含构建索引、DT 差异、模块哈希和双级回读。Windows 镜像目录旁保存了精简的校验件。
