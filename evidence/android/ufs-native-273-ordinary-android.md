# 273 · 普通 boot_a 进入机内 UFS 上的 Android

2026-12-05，北京时间。同机 <DEVICE-SERIAL>、A 槽、解锁。沿用 270 的普通 boot v2 布局和实测 DTBO 第 2 项。换入 258 已在 recovery 启动过的同次构建 gzip ACK 内核、原诊断 initramfs、板级 DTB 和命令行。板级 DTB 的唯二新增项是 `/chosen` 的 phandle 和指向它的 `tb371fc_boot_chosen` 导出符号。反编译对照显示合并覆盖层只增加这个符号、phandle 和 `/chosen/tb371fc,dtbo-control` 探针。打包保留普通阳性对照的地址和版本字段。

| 本机产物 | 字节 | SHA-256 |
| --- | ---: | --- |
| `D:/capture/test-273-ack-android-ordinary-boot/test-273-normal-android.img` | 100,663,296 | `1346ca68f73ca231878100f24a6b1c24f232b3dbc773af6fe36abda257d90889` |
| `D:/capture/test-270-ack-labelled-overlay/dtbo-a-entry2-control.img` | 25,165,824 | `7f2238bef5134a945cfb211ef785f57528baa4922ef854c1890158cf9e2059fa` |

## 真机启动和当前阻塞

Fastboot 报告写入 `boot_a`，随后执行普通 `reboot`。`recovery_a` 保留已校验的同机原 TWRP。主机记录 CDC 首字节为 reboot 应答后 17.125 秒。内核 17.656 秒打印 `TB371FC_NATIVE_FIRSTSTAGE_HANDOFF Android init with UFS read-only`，随后 `dm-2` 的 system 和 `dm-4` 的 vendor 均以 EROFS 成功挂载，vendor RAM 叠加也挂载成功。认证 ADB 首次采样内核 uptime 39.04 秒，同次启动确认 SDK 36、ACK `6.18.65-tb371fc-android16-firststage`、`dtbo_idx=2` 以及运行时 `overlay_marker=entry-2`。诊断心跳确认 `tf=off`。`/data` 与 `/metadata` 沿用 258 的临时方案，SELinux 为 Permissive。

这次只到 Android 用户态和 Zygote，直到 82.22 秒 `sys.boot_completed` 一直为空。273 在内核 0.703516 秒记录 `Couldn't find UBWC config data for this platform!`，10 微秒后 `msm-mdss ae00000.display-subsystem: probe with driver msm-mdss failed with error -22`。认证 ADB 确认 `/dev/dri` 不存在，`/sys/class/drm` 只有 `version`，SurfaceFlinger 处于 `restarting`，init 在 57.05 秒记录其在开机完成前已退出 4 次。同一文件里的原厂 QVR/SXR 服务崩溃另行记录，当前图形链最早的直接失败在 MDSS。

同构建 258 的 recovery 日志在约 8.93 秒绑定两个 `msm_dsi`，DPU 和 DRM 随后初始化。已核对 ACK 源码 `drivers/soc/qcom/ubwc_config.c` 的 `qcom_ubwc_config_get_data()` 按运行时根节点 `compatible` 选择数据，`qcom,sm8250` 在匹配表中，无法匹配时返回 `-EINVAL`。273 打包前的基础树根兼容确为 `lenovo,tb371fc qcom,sm8250`，其覆盖层根元数据则是 `qcom,kona-qrd qcom,kona qcom,qrd`。运行时根字段尚未在 273 取证。274 固定 `boot_a`，只改变同一条目的根 `compatible`，并增加实际 FDT 回读。

主机采集器在 82 秒后通过已校验的 Android ADB 主动请求 `reboot bootloader`。同机 Fastboot 返回后恢复原 `boot_a`、`dtbo_a` 和原 TWRP 环境，从 TWRP 重新读回 `boot_a`、`recovery_a`、`dtbo_a` 的完整 SHA-256，均与原厂备份一致。原始 USB、CDC、ADB 和事务日志位于 `D:/capture/test-273-ack-android-ordinary-boot/`。

## 274 · 普通 boot_a 完成 Android 启动并进入设置向导

完整 `boot_a` 与 273 逐字节相同。只改原厂表第 2 项 overlay 根的 `compatible`，从 `qcom,kona-qrd qcom,kona qcom,qrd` 对齐为 `lenovo,tb371fc qcom,sm8250`。`model`、板号、严格外部符号引用、表头、条目偏移与分区尾部保持一致。将新旧 overlay 反编译，去除根 `compatible` 后文本一致，离线合并验证通过。将下方源文件用 `dtc -I dts -O dtb` 编译，排序反编译内容与 274 实测条目相同。基础 ACK FDT 需要导出指向 `/chosen` 的 `tb371fc_boot_chosen` 符号。[实测覆盖层源文件](../../tools/ack-workflow/tb371fc-r108-ordinary-boot.dtso)

| 本机产物 `D:/capture/test-274-ordinary-display-compatible/` | 字节 | SHA-256 |
| --- | ---: | --- |
| `dtbo-a-entry2-control.img` | 25,165,824 | `c1000d95b0177df0f52b93a941352b42a6aaf6c8c64c2b4653778ac26cedd372` |
| `runtime-fdt.dtb` | 117,328 | `ee6ee04f941aab4541c49ab964ff399d34e6d05391f540f3a6eb81e0ba6d6d3c` |

主机 CDC 首字节为 reboot 应答后 16.891 秒。Android 认证 ADB 回读运行时根 `compatible=lenovo,tb371fc qcom,sm8250`、`model=Qualcomm Technologies, Inc. kona QRD` 及 `dtbo_idx=2`。内核 **8.934 秒**绑定两路 DSI，9.363 秒注册 `msmdrmfb`，9.707 秒从只读 UFS 交给 Android init。**50.10 秒** ADB 读取 `sys.boot_completed=1`。随后同次观测见动画已停止、SurfaceFlinger running、`system_server` PID 1345、LineageOS `WizardManager` 在前台、`card0` 和 `renderD128` 存在，DSI 为 connected 并报告两个 `2944x1840` 模式。

这是独立于 recovery 的普通 `boot_a` 启动成功，证据覆盖进入设置向导。临时 `/data` 与 `/metadata` 仍由 RAM 方案提供，SELinux 为 Permissive，现场实屏及手触未验收。认证 ADB 在采样后主动回同机 Fastboot。原 `boot_a`、`recovery_a`、`dtbo_a` 完整 SHA-256 已恢复并回读，原 TWRP 在线。

## 275 · 同一对镜像独立复验

275 从已恢复并重新读回的原 TWRP 开始，再写入与 274 完全相同的 273 `boot_a` 和 274 `dtbo_a`，随后执行普通 `fastboot reboot`。实际 Android boot ID 与 274 不同，认证 ADB 在 **50.28 秒**读取 `sys.boot_completed=1`，`system_server` PID 1353，启动动画停止，LineageOS `WelcomeActivity` 在前台。两轮都从机内 UFS 启动并主动回同机 Fastboot。

275 认证 ADB 记录内部屏幕为 1840×2944 且状态为 ON，框架报告 60 Hz 和 120 Hz、默认模式 120 Hz，实际背光读数 102。触控注册为 `NVTCapacitiveTouchScreen`，evdev 坐标范围 X 0–18400、Y 0–29440。`MemTotal=7646540 kB`，约 7.29 GiB，`wlan0` 可读且 operstate 为 down。此轮未测手触事件、实屏观感、刷新率切换或 Wi-Fi 联通。现场 ADB 截图可读到完整设置向导欢迎页。截图保存于本机 `D:/capture/test-275-ordinary-android-repeat/setup-wizard.png`（1840×2944，98,941 字节，SHA-256 `983bd7026339a2b8fb6f1ac4284b939c92ce6a94a7aa0565ac765069f440a217`）。

275 已从认证 ADB 主动回到同机 Fastboot。回退脚本首次 `reboot recovery` 返回 `GetVar Variable Not found`，但设备随后枚举为同机原 TWRP，外层脚本错过转换并超时。重新从已确认的 TWRP 核对两份候选和原 recovery 的哈希，再经同机 Fastboot 一次恢复原 `boot_a` 和 `dtbo_a`，按设备枚举确认回到 TWRP。三个分区的全量原厂 SHA-256 均已读回；无需现场操作。日志在本机 `D:/capture/test-275-ordinary-android-repeat/restore-both-from-confirmed-twrp.log`。下一轮回退应以同机枚举和分区回读判定模式与写入状态。

原 TWRP 只读盘点确认 `userdata` 为 `/dev/block/sda15`（112,170,184,704 字节），`metadata` 为 `/dev/block/sda11`（16,777,216 字节），后者由原 TWRP 挂载为 ext4。此轮只询问设备节点、容量和现有挂载，尚未核实旧 `/data` 文件系统及持久加密的完整回退。下一阶段在这对镜像的启动路径上核对可恢复的实体 `/data` 与 `/metadata`，再测软件 FBE 的重启持久性和 PIN 解锁。这两轮的临时卷和 Permissive 状态只适用于诊断候选。电源关闭后启动、长时间运行、休眠唤醒和 enforcing 尚无本组合的通过证据。

原 TWRP 从 `/sys/class/block/sd*/size` 只读盘点六个 UFS LUN。按 Linux 块设备 `size` 的 512 字节计量单位，合计 127,951,437,824 字节（约 127.95 GB，119.16 GiB），符合 128 GB 规格。另用 `blockdev --getsize64` 读取 `userdata` 约 112.17 GB（104.47 GiB）、`super` 12 GiB 和 `metadata` 16 MiB。原始取数保存于本机 `D:/capture/test-275-ordinary-android-repeat/ufs-capacity-readonly.txt`，该容量证据不表示 LineageOS 已在实体 `userdata` 上挂载 `/data`。
