# TB371FC 无 TF 卡开发及原生启动

## 现有耗时

起点取主机 `reboot-recovery.log` 最后写入时刻，终点取 USB 采集器首次读到的状态。秒级开销另从二阶段内核日志计算。170 和 171 R2 的原始记录保存在 `D:/capture` 的对应测试目录。

| 实测 | 170 | 171 R2 |
| --- | ---: | ---: |
| Fastboot 发送并写入约 84 MB recovery | 2.38 秒 | 沿用已刷镜像 |
| 从启动命令到认证 ADB | 196.6 秒 | 194.2 秒 |
| 从启动命令到 `sys.boot_completed=1` | 295.6 秒 | 289.7 秒 |
| 二阶段开始解压到 `data.raw: OK` | 64.2 秒 | 69.0 秒 |
| NBD 只读抽样到断开约 537 MB vendor 传输 | 16.4 秒 | 16.3 秒 |
| 二阶段交接 Android 到首次记录框架开机完成 | 117.1 秒 | 113.7 秒 |

当前是 bootloader → R108 旧内核 → kexec 交接 ACK → 准备 system/vendor/data → Android。170 从 reboot 到二阶段约 61 秒，包含首阶段设备枚举和两段串行等待，主机在就绪标记后约 10 秒发触发，板端收到后固定等待 12 秒。框架阶段还带有 GSI、诊断用 RAM data、消化旧 vendor 及 PDB/Lights RAM 修正的成本。DSI 的 180000 ms 是可提前解除的探测闸门，实际计时已包含其影响。

## 开发测试只用一根 USB 线

下一轮保留已验证的 R108 路径和同机可回退的 `recovery_a`。主机负责供应只读载荷，平板在二阶段将通过校验的镜像落到 RAM。卸载 NCM 后沿用 170 正常认证的 USB ADB。让 Android 在运行时仍挂载 USB 上的 system 会把 USB 重枚举和关键磁盘 I/O 绑在一起。162 R2 已实测切到 Android gadget 后 NCM 消失、NBD 超时。

1. 保留同一份系统内容，制作压缩 EROFS system，随包提供原镜像及压缩镜像的 SHA-256。原 GSI 是 2,685,145,088 字节 ext4。离线 LZ4HC 原型为 1,617,625,088 字节，约少 40%。通过文件系统检查后分别只读挂载源和原型，8,722 项的文件内容、符号链接目标、权限、UID、GID 与 xattr 逐项一致，8,722 项都保有 SELinux 标签。原型 SHA-256 为 `95c67d3bc20dfccf430e9f8dd869547a56966e1a35bdc19fdc3c60d38498fc21`，WSL 路径为 `/var/tmp/tb371fc-usb-native-audit.Il2DTI/system.erofs`，复核记录在 `D:/capture/tb371fc-usb-native-offline/erofs-audit.log`。原型尚未上机，需要为测试挂载配置 EROFS，并验证 Android 挂载、SELinux 和 APEX。
2. 复用已实测的专用 USB2 NCM 及只读镜像服务，给 system/vendor/data 统一清单和明确的传输阶段。主机报告网卡地址可用和服务已监听，平板分别记录链路、初次连接、传输进度、校验及失败阶段。参考 053 实机已观察到的 8 MiB 分块续传，对传输失败恢复本次启动中已校验的块。维持全件 SHA-256，错误块限次重传，未校验的文件不得作为磁盘挂载。先用同一协议跨过三件载荷，再按实测择优调整块尺寸、并行数和校验方式。
3. data 原始容量 2 GiB，含元数据共用约 421 MiB 块，余量为应用首次启动预留。170 和 171 R2 单独再读一遍算全件 SHA 分别用了 31.9 和 37.9 秒。优先传稀疏种子或受控压缩输入，在 RAM 保留原容量，并实测流水线展开和校验。以实际 `MemAvailable`、OOM、tmpfs 和 loop I/O 验收整轮，压缩 system 的空间收益需要在 4608 MiB 受限内存配置上实测。
4. 第一次 USB-only 目标是在 TF 槽为空时，两个独立冷启动都达到认证 ADB、Android 完成启动、测试界面与自动回同机 Fastboot。加一次主动截断证明分块恢复。主机记录 NCM 就绪、各载荷校验、物理 USB 重枚举和 Android 上线的单调时钟。开发速度以 reboot 到认证 ADB、到系统完成开机的实测分位数为准。基线是约 195 秒和 290–296 秒，第一阶段目标是开机少于 240 秒并且成功率不下降。

170 的 vendor 传输已在正常链路上达到约 33 MB/s。171 首轮 ACM 和 NCM 都未建立可用传输，重启同一镜像后恢复。优先缩短 data 准备和诊断握手，之后分别 A/B 检查 R108 主机触发等待及固定 12 秒是否能用就绪信号替代。仍有故障的同一路径需要留日志和自动回退。主机脚本应自动连接和报告耗时，换电脑时只需镜像清单、USB 和主机平台工具。

## 正式系统从 UFS 原生启动

把开发传输和设备日用分开。正式设备树和 Android 产品定义应让 bootloader 启动 ACK，并按设备实际的分区表、boot image 版本和 AVB 方式从内部 UFS 读取 system/vendor，使用设备自己的 data。USB 保留 ADB 与更新职责。把 R108 两阶段、镜像 RAM 注入和诊断计时都保留为独立试验配置。

先从同机 stock 固件和既有只读分区记录核对启动分区、槽位、动态分区布局、AVB 及回退。先做可构建的板级产品定义、产物清单和可回退安装配方，再另行确认设备的写入授权。当前资格测试仍只写经校验的同机 `recovery_a`。首次正式组合从 UFS 冷启动，验证断开 USB、无 TF 卡的两次启动、数据持久化、认证 ADB、显示与触控、联网、休眠和充电。

## 日常修 bug 的验证节奏

| 改动 | 最快的实测入口 | 何时完整冷启动 |
| --- | --- | --- |
| Android 属性、HAL 配置、日志采集 | 在已认证的测试机上，用 RAM 中的改动和目标服务重启复现，读取成功条件后就结束 | 配置打包、服务启动顺序或 SELinux 变化需要确认冷启动 |
| 可以安全重载的内核模块 | 同一 Image 和 `Module.symvers` 下单独编该模块，检查 vermagic、依赖与加载失败回退 | 早期绑定、设备依赖、模块初始化顺序变化，或驱动不支持安全卸载 |
| DTS、内建驱动、启动参数、休眠 | 增量构建，只替换本轮变量，沿用已经校验的其余镜像 | 直接做一轮有明确判据的冷启动或显式休眠。升为共同基线前再做第二轮和相邻功能冒烟 |

1. 每项测试先写出最早可判定的观察点。ADB、显示首帧、RTC 清醒 IRQ 和 Wi-Fi 关联各自有短判据。达到判据就归档并返回，只有测试自动回退、温升、休眠或长时稳定性时才等待完整时限。清醒测试在框架起来后先核验 RAM 息屏超时，主动休眠测试才交还给系统电源策略。171 的第二次比较器采集被默认 60 秒息屏截断，增加这项检查可以少跑一轮。
2. 固定工具链、源码、配置及镜像清单，给每个运行前缀留独立的构建输出，复用增量构建目录和缓存。离线先检查哈希、DTB 差异、模块符号和打包回读。靠这些检查把低级配置错误留在主机，实机时间用于判断硬件和系统行为。
3. 采集器自动记录阶段时间与第一个可行动错误。收到同机 Fastboot 并收齐日志尾部后尽早关掉 CDC 独占采集，给下一轮让出串口。Android 可用时取短摘要，原始日志留本机。新工具 `python -B tools/ack-workflow/summarize-boot-run.py <capture目录>` 仅读取采集结果，输出认证 ADB、开机完成、回退和各加载阶段的耗时。缺失观测会保留为空。
4. 同一个失败连续两次时，先换观测点或最小对照。把板端操作集中在持有设备的一方，构建、日志分析和上游对照可离线完成。更新研究分支时附简洁的实机判据和可复现输入，下一位开发者能从已验证步骤继续。

最先落地 USB-only 开发路径和分阶段计时。它们能让手头没有 TF 卡的开发者跑相同镜像，也让后续对首阶段交接、系统存储和 Android 启动成本的优化可重复测量。

## 172 · 首个 USB-only 候选

170 的 Image、DTB、cmdline、MM8013 模块和 Android 载荷版本保留。二阶段 initramfs 只改 `init` 和 `fstab.tb371fc` 两件。保留物理存储只读守卫，取消 SDCC2 载荷路径。NCM 从独立网络命名空间内顺序连接三个只读 NBD 块设备。每个镜像落入私有 tmpfs，检查整件 SHA-256 并断开 NBD。压缩 data 先按 NBD 的 4 KiB 边界补零传送，去除补零后解压成原有稀疏 ext4，核验 2 GiB 逻辑长度和原 170 SHA-256。system/vendor 为只读 RAM loop，data 和 misc 为可写 RAM loop。后续沿用已验证的 CDC 回切和 Android 认证 ADB 流程。

两阶段回读通过，首阶段 kernel、DTB、DTBO 和回退 helper 与 170 逐字节一致。原 140 秒首阶段回退和 900 秒二阶段回退保留。NBD 模块 128 项 CRC 与同次 ACK 产物一致，TLMM 保留区为 `1c 4`，wakeup-parent 仍指向同一 PDC。主机端使用真实 system/vendor/data 文件在回环地址核验三个端口的头尾块读取和断开。第一轮验证关注 USB 完整传输、挂载与 Android 启动。分块续传和缩短计时后续单独对照。

本机产物目录 `D:/capture/test-172-ack-usb-only`。原同机备份校验后才允许刷入 `recovery_a`。

| 文件 | 字节 | SHA-256 |
| --- | ---: | --- |
| `tb371fc-android16-firststage.img` | 84,230,144 | `f9bab6c978b52a0e53ac2bd118c061201f11815ff640fb2828d45de93263d1d9` |
| `images/system.raw` | 1,617,625,088 | `95c67d3bc20dfccf430e9f8dd869547a56966e1a35bdc19fdc3c60d38498fc21` |
| `images/vendor.raw` | 537,075,712 | `84e3f26efc3ea894cff9e0fc2233ccc85fb1e284aa4d29bb70b617120d7ba021` |
| `images/data.gz.nbd` | 158,015,488 | `fea9551f136d220c75da1f711cc8fad69e2a4207eaf214eac3ccf9c38c784928` |

运行 `& 'D:/capture/test-172-ack-usb-only/run-172.ps1'` 可验证同机备份和本轮镜像。设备在同机 Fastboot 时加 `-Execute`，脚本复核 USB 身份、产品、A 槽、解锁和电量，先开启日志和受限 NCM 服务，再写入 recovery。另一个工作站可用仓库中的 `serve-native-nbd.py <images目录> <images.sha256> --usb-only`，并在专用 NCM 接口配置主机 `<LAN-IP>/30`。平板端固定 `<LAN-IP>/30`。

### 172 实机和 173 修正

172 真机三份 USB 载荷分别于 87.714 / 113.140 / 121.350 秒通过板端 SHA-256。194.304 秒切回 CDC，196.445 秒进入 Android 首阶段，约 196.553 秒报告 loop0 的 ext4 超级块无效，未取得 ADB。北京时间 09:16:27 自动回到同机 Fastboot。

从 172 recovery 二次解包确认 `/firmware/android/fstab/system` 的 `type="ext4"`、`mnt_flags="ro,noload"`，虽然外层 ramdisk 中的 fstab 已改成 EROFS。Android 16 首阶段优先采用设备树 fstab。173 只把这两个 DT 属性改成 `erofs`、`ro`，保留同一 loop0、ramdisk、Image、cmdline 和三份载荷。生成工具要求输入同一次构建的 DTB，避免两份 fstab 再次失配。[AOSP FirstStageMount](https://android.googlesource.com/platform/system/core/+/refs/tags/android-16.0.0_r1/init/first_stage_mount.cpp)

173 recovery 84,230,144 字节，SHA-256 `074c8de95e79e762efd32c1ff804a5f122bede2724df9e138425478e011c6ad7`，路径 `D:/capture/test-173-ack-usb-erofs/tb371fc-android16-firststage.img`。两阶段回读校验通过。该目录保存 `build.sh`、`dtb.diff` 和 `run-173.ps1`。三份 USB 载荷从归档清单给出的迁移后路径直接读取。

### 173 两次无 TF 真机启动

<DEVICE-SERIAL> 同机两次用相同 recovery 和三份 USB 载荷启动。第二次沿用已经刷入的 recovery。两轮均取得认证 ADB、`sys.boot_completed=1` 和 CPU 0–7 在线。设备无 mmcblk 节点，`/system`、`/vendor` 从 RAM 镜像以只读 EROFS 挂载，`/data` 从可写 RAM ext4 挂载。DRM 读到 DSI-1 已连接、2944×1840。仍需人眼和实际触控复验。两轮均通过 ADB 请求重启，回到同一设备的 bootloader Fastboot。

| 阶段 | R1 | R2 |
| --- | ---: | ---: |
| 重启至认证 ADB | 267.93 秒 | 267.88 秒 |
| 重启至 `boot_completed=1` | 289.96 秒 | 288.88 秒 |
| USB system 传输 | 48.59 秒 | 49.06 秒 |
| USB system 断开后的 SHA-256 | 28.89 秒 | 28.90 秒 |
| USB data 传输 | 4.76 秒 | 4.80 秒 |
| data 展开及全镜像校验 | 70.83 秒 | 70.85 秒 |

先降低测试 data 的逻辑大小，并保留全量哈希校验。开发启动仍使用主机 USB 和临时 RAM 数据。正式机内启动按独立的 [UFS 核对记录](UFS-NATIVE-BOOT-AUDIT.md) 推进。[两轮核验](../../evidence/los23/local-test-173-ack-usb-erofs/qualification.txt)

### 174 缩小测试 data

用 `resize2fs` 将 173 的 ext4 测试种子由 2 GiB 缩到 1 GiB。文件系统检查通过。只读挂载前后逐项比较 28 个路径的内容哈希、大小、类型、权限、属主、修改时间及扩展属性，一致。内核、设备树、cmdline、system 和 vendor 沿用 173。仅二阶段 init 的 data 参数和同名镜像清单条目更新，板端仍核对完整的压缩和解压后 SHA-256。

使用 `prepare-usb-data-contrast.py` 从已验证 USB ramdisk 和较小种子生成二阶段对照及 NBD 清单。主机继续从同一目录读取基线 system 和 vendor，使用 `serve-native-nbd.py --usb-only --data-image <新种子>` 提供第三份镜像。这样只需要存一份基线 system 和 vendor。

| 174 产物 | 字节 | SHA-256 |
| --- | ---: | --- |
| recovery | 84,230,144 | `b4f3fadd91c8bff995dfbbf5586dfa85eb1de805f4820daef81ca7765b677f3a` |
| `data.gz.nbd` | 153,329,664 | `d0649df16a842b37fce53408008958a6984254ee946598f0731dae58ac3be7f9` |
| 展开后的 `data.raw` | 1,073,741,824 | `f2c4190489278cb6305b58eda942108d2e1298e307ab991e8d5b79210e3793c1` |

本机产物、构建回读日志和启动脚本位于 `D:/capture/test-174-ack-usb-data1g`。

174 真机三份 USB 载荷和展开后的 1 GiB data 校验全部通过。认证 ADB 为 242.23 秒，`boot_completed=1` 为 266.34 秒，较 173 两轮快 22.54–23.62 秒。data 展开和校验由约 70.84 秒降至 37.21 秒。ADB 读到 1 GiB 的 loop2，`/data` 可用 607,592 KiB。本轮有 Android 运行时证据和同机 Fastboot 回退证据，物理显示、触控和长时稳定性沿用独立验收。[174 实机与计时](../../evidence/los23/local-test-174-ack-usb-data1g/qualification.txt)

174 的 system USB 传输和传完后的校验分别用时 49.03 和 24.32 秒。下一次先做 system 传输同时校验的独立对照，仍核对完整镜像摘要。机内缓存和原生 UFS 启动继续使用既有的只读布局核对结果。

### 175 对照 system 边收边校验

只改 system 的暂存流程。通过同一个 BusyBox 管道将 USB 读到的字节写入临时文件，同时计算 SHA-256。管道任一环节失败均退出。断开 NBD 后需满足完整长度与摘要，才将临时文件改为启动器使用的名字。该摘要覆盖同一流中交给写入端的字节。读回 RAM loop 上的内容是独立检查。vendor、data 和回退沿用 174。

175 recovery SHA-256 `eb00243cab188238aa9c5bb596123b9716128aecdbbe720380e84f7515130c91`。175b 将设置 `pipefail` 成功也设为管道的前置条件，镜像 SHA-256 为 `5887a1619133398f26360a82dbc24bd4d388595e9f4bcadbf62cfbfb40f0e628`。两份镜像均为 84,230,144 字节，两阶段回读通过，路径分别在 `D:/capture/test-175-ack-usb-stream-sha` 和 `D:/capture/test-175b-ack-usb-stream-sha`。

175 真机从开始接收 system 到摘要通过用时 53.20 秒，174 同区间用时 73.35 秒。175 从 NBD 断开到摘要通过不足 0.01 秒。在 Android 启动后读回已挂载的只读 loop0，全镜像 SHA-256 匹配原 system。用 ramdisk 中同一份 BusyBox 实测 `pipefail` 能传回前级退出码，`tee` 向 `/dev/full` 写入失败时管道返回 1。Android 已开机并主动回同机 Fastboot。[板上核对](../../evidence/los23/local-test-175-ack-usb-stream-sha/175-stream-integrity.txt)

175 的主机只轮询 5037，Windows 将认证 ADB 交给了本机已有的 5038 服务。当后者被发现时才完成 RAM PDB 与背光权限探针，故此轮的 Android 开机时间不用于速度对照。复测同时观察 5037、5038、5039，使用已认证的那条连接。

175b 再次在无 SD 块设备的情况下完成 USB-only 启动。三份镜像全量验证，认证 ADB 224.86 秒，较 174 提前 17.37 秒。开机完成 263.69 秒，较 174 提前 2.65 秒。两次取样的 system_server 和 SurfaceFlinger PID 相同，启动动画已结束，前台是 LineageOS 设置向导。端到端收益低于 system 暂存阶段的收益，Android 首阶段交接至开机完成这段反而多用了约 15 秒。175b 通过 ADB 回同机 A 槽 Fastboot，`recovery_a` 保留 175b，Fastboot 读数 3717 mV。[板端与框架证据](../../evidence/los23/local-test-175-ack-usb-stream-sha/175b-framework-proof.txt) · [分段计时](../../evidence/los23/local-test-175-ack-usb-stream-sha/175b-timing.json)

下轮优先把 Android 交接后的耗时拆给 init、DSI/DRM、PDB、SystemServer 和设置向导。诊断用 DSI 180 秒闸门仍在，本轮未单独改变它。175b 实机 ARM64 特征含 `sha2`，当前 ACK 配置未打开 `CONFIG_CRYPTO_USER_API_HASH`。若继续缩短 data 准备，可在板上对照现有 BusyBox 与使用 ARM SHA 指令的实现，再依据实测决定是否引入。

### 176 · 复现早起 Android 的图形重启

沿用已刷入的 175b，无额外刷写。设备 153.847 秒进入 Android 首阶段，DSI 的延迟探测到 185.312 秒才解除。期间 SurfaceFlinger 在 166.546、171.357、176.333、181.410 秒收到 SIGABRT。日志记录 `no suitable EGLConfig found`，对应 init 立即停止 Zygote。SystemServer 第四个可见实例在 184.613 秒启动并保持，197.493 秒 AMS 就绪，207.504 秒启动动画结束。PDB 在存活实例上初始化仅用 1 毫秒。主机认证 ADB 223.99 秒，开机完成 264.72 秒，随后通过 ADB 返回同机 Fastboot。[176 实机时间线](../../evidence/los23/local-test-176-ack-usb-timing/android-timing.txt)

在相同载荷的 175b/176，Android 交接后会在 DSI 探测前重跑框架。下一份 177 仅把二阶段命令行的 DSI 延时从 180000 ms 改为 150000 ms。保持恢复控制台、模块、物理盘只读和两阶段返回路径。实机需同时核对 CDC 恢复、DSI 连接和模式、SurfaceFlinger 是否仍因 EGLConfig 退出、开机时间及回 Fastboot。

### 177 · 提前显示探测

镜像 `D:/capture/test-177-ack-dsi-150s/tb371fc-android16-firststage.img`，84,230,144 字节，SHA-256 `cd5acb26e2155c33affdfdac597602b1230b582fd1272708eb116539d0a89ba0`。同目录 `build.sh` 核对 175b 回退镜像和载荷，改写唯一一个命令行参数，并在打包后重新解包。首阶段内核、DTB、DTBO、init、回退程序和二阶段 Image、DTB、initramfs 均与 175b 一致。

R1 在 141.343 秒恢复 CDC，152.545 秒解除 DSI 等待，153.050 秒读到 2944×1840 的已连接内屏，153.055 秒进入 Android 首阶段。日志仅有一次 `boot_progress_system_run`，采样到的启动时段未记录 SurfaceFlinger SIGABRT。认证 ADB 223.55 秒，开机完成 245.25 秒，进入设置向导；随后用 ADB 返回同机 Fastboot。[R1 开机与计时](../../evidence/los23/local-test-177-ack-dsi-150s/r1-timing.json)

R2 无额外刷写。140.595 秒恢复 CDC，152.545 秒解除 DSI 等待，153.309 秒读到内屏，153.314 秒交接 Android。再次只记录一次 SystemServer 启动，开机时段无 SurfaceFlinger SIGABRT，认证 ADB 223.86 秒、开机完成 245.21 秒。两轮相较 176 从重启到开机完成均缩短约 19.5 秒。两轮读到背光 102、无 SD 块节点，通过 ADB 返回同机 Fastboot。实际画面和触摸待现场验收。[R2 开机与计时](../../evidence/los23/local-test-177-ack-dsi-150s/r2-timing.json)

两轮主机在约 27.3 秒看到首阶段就绪标记，在约 37.3 秒发交接令牌。首阶段令牌之后仍有 12 秒延时。继续做首阶段单变量对照时应保留同一触发判据和自动返回；150 秒的显示等待仍是诊断参数，后续可用控制台和显示就绪状态替代固定计时。

### 178 · 复用 177 镜像，仅缩短主机等待

保持同机已刷入的 177 和完全相同的 USB 载荷。本机独立采集脚本只把识别到 R108 ready 后的最短等待从 6 秒改成 1 秒，设备端就绪检查、令牌、收到令牌后的 12 秒和自动回退一致。178 日志先观察到 CPU0，再观察到 ready，随后只发一次令牌。从收到 ready 到发送用了 4.78 秒，177 两轮为 9.95–9.96 秒。观察到的时间也受 CDC 读取周期影响。无需为这一项重新刷写。

178 真机认证 ADB 219.16 秒，`boot_completed=1` 240.91 秒，较 177 两轮分别早约 4.4–4.7 和 4.3 秒。先恢复 CDC，再连接内屏并进入 Android，同一次启动到设置向导。三份载荷校验通过，最后经 ADB 回同机 Fastboot。主机短等待仍需第二次独立复验。[178 实机计时](../../evidence/los23/local-test-178-ack-host-ready-short/timing.json)

### 179 · 短等待复验及耗时拆分

复用 178 主机设置与 177 recovery，无额外刷写。第二次独立启动取得认证 ADB 219.42 秒，`boot_completed=1` 241.19 秒。按主机记录与二阶段内核 uptime 对齐，约 50 秒花在旧恢复环境启动、握手和内核交接。二阶段约 139.7 秒准备 RAM 镜像及校验，随后约 13.8 秒恢复 CDC 并等板级就绪。交接 Android 到开机完成约 37.3 秒。固定等待与调试采集有各自的成本。目前开机需要每次传送并验证约 2.3 GB 载荷，这条路径测出的总时间不能估算正式 UFS 启动速度。完成只读 UFS 取证后通过 ADB 回同机 Fastboot，电压 3698 mV。[179 计时](../../evidence/los23/local-test-179-ack-ufs-rollback/timing.json)
