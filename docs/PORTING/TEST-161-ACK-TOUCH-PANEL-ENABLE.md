# test-161 · 面板启用后恢复触控

2026-12-02，编译、模块 ABI、镜像回读与首轮真机触控均通过。启动动画出现过半屏花屏，采集结束后再次出现黑屏和 USB 断联。

## 首轮真机结果

158 用 156 验证只关屏后回到同机 Fastboot。21:28 复核 `<DEVICE-SERIAL>/spinel/A`、解锁状态、100 MiB 分区与回退备份后，只写入 `recovery_a`。沿用平板内 TF 卡。实机启动 ID 为 `567b67b4-ee94-4392-ba1d-f21d529f8f4f`。

| 观察 | 结果 |
| --- | --- |
| 启动触控 | 186.150824 与 188.485941 秒均记录 `panel_enabled: touch ready`，固件 0x1A、PID 0x6068。158 在第二次初始化仍卡于 0xA0。 |
| 只关屏／开屏 | 确认 Android 部分唤醒锁生效后，显示 ON → OFF → ON，背光 102 → 0 → 102。关键进程及 ADB 连续，245.929303 秒触控再次就绪。 |
| 真实输入 | 现场确认重开后两半画面正常，可点按和滑动。event0 捕获 50 次 BTN_TOUCH DOWN、51 次 UP，采集从一次触摸中途开始。ABS 坐标样本 X 881–17457、Y 5170–28970，触控 IRQ 从 0 增至 1936。Android 进入 QuickstepLauncher。 |
| 启动花屏 | 用户 21:33:12 拍到半屏噪点，另一半仍显示启动动画的一部分。21:33:43 抓到的 Android 截图呈黑色，拍照与截屏相隔约 31 秒。开屏后 1840×2944 欢迎页截图完整，用户也确认实体画面恢复。花屏成因和冷启动复现性待查。 |
| 后段断联 | 本轮采集 21:36:34 按原设时限结束，当时 USB 和 ADB 仍在线。Windows 设备属性对同一 `USB\VID_1D6B&PID_0106\TB371FC-LINUX618-DIAG` 记录的 LastRemovalDate 为 21:42:23.885837，比采集结束晚约 5 分 50 秒。用户随后报告黑屏，主机复查无 ADB、CDC 或 Fastboot。断联瞬间的内核日志缺失，原因待定。 |
| Wi-Fi | 161 的 Android 日志仍报 `WifiVendorHal: Failed to start vendor HAL`，这轮沿用 156 的设备树与无线配置。后续 [159 板上对照](TEST-159-ACK-QCA6390.md) 已验证 Wi-Fi 客户端连接和 DHCP。 |

本机原始数据位于 `D:/capture/test-161-ack-touch-live` 与同名 `-aux` 目录。现场照片只留本机，SHA-256 为 `9e552c6a53ca28163daa5227d5fef154445646177f12a7e7f102a3a6d2888250`。

| 证据 | SHA-256 |
| --- | --- |
| `console-cdc.txt` | `1bd28b42b69f00f67ccd14ce3c64bc054152cc183a743d22f0d54371819cc3c3` |
| `kernel-kmsg.txt` | `c7f2655302d59eaf0af4b861e42a3a9203d1ea3c6a921120a34afedaf1d00766` |
| `events.jsonl` | `ca5a023c454ad71dc9c86c3feff9051d00dcbcafef6d078e74ba1def244c15fc` |
| `screen-cycle.txt` | `e6123b4eb62e0d960d022c5e1a24e4b9440ee40bc8cb5087e98ccd304d2c6f13` |
| `evdev-live.txt` | `cb84560a0eefc0643ab95fc907fd115910fd6ad49de3f76020954ada4a6b140a` |
| `late-pnp-state.txt` | `4ba6921f066888fb56cf482653739fc6c755d8ee2ae1ead4b8030589e5467740` |

## 157 的故障现场

`D:/capture/test-157-ack-screen-cycle/kernel-kmsg.txt` 保存了第二次初始化的完整顺序。

| 内核时刻 | 现场 |
| --- | --- |
| 187.964814 s | `nvt_panel_prepared` 同步启动恢复。 |
| 188.162741 s | 天马固件 `novatek_ts_tm_fw_6.bin` 下载成功。 |
| 188.162972–188.163209 s | 读回固件 0x1A 和芯片 PID 0x6068。 |
| 188.669340 s | ReK 检查重试 51 次，状态仍为 INIT 0xA0，返回 -1。IRQ 启用位于成功分支之后。 |

ACK 的 DRM 面板 `panel_prepared` 回调仍在桥的 pre-enable 阶段。MSM 的实际显示提交在 modeset enable 返回后继续。若 ReK 依赖 TDDI 收到有效扫描帧，同步等待会拖住产生该帧的提交。157 证明了下载成功后状态停在 INIT，扫描帧与 ReK 的关系需要真机对照。

## 候选改动

- [0005 补丁](../../patches/ack-61865/0005-input-nt36523-resume-after-panel-enable.patch) 由 `panel_enabled` 排队固件恢复，显示提交继续运行。面板要关闭、驱动要移除或关闭时同步取消该项工作。沿用原固件、ReK 门槛及 IRQ 启用条件。系统 PM 回调保留，161 先测只关屏的路径。
- 用 156 同次 ACK 构建的头文件、`Module.symvers` 和 Android Clang r596125，在独立 ext4 目录编译。较早的 Ubuntu Clang 21 不支持这份内核使用的 `tpidrro_el0` stack protector 选项。换回固定工具链后，重编原模块的 `.text`、`.modinfo` 和 58 个符号 CRC 与 156 解包件一致。161 新增三个工作队列符号，全部 61 项 CRC 都与当前 Image 的构建匹配。
- 156 与 161 的二阶段 Image、DTB、cmdline 逐字节一致。只替换归档里的 `/bin/nt36523_ts.ko`，源用同一块天马屏的固件。R108 boot v2 recovery 回读字节数为 81,104,896，分区上限为 104,857,600。已确认回读镜像里的模块和独立构建件相同。

| 本机文件 | SHA-256 |
| --- | --- |
| `D:/capture/test-161-ack-touch-panel-enable-img/tb371fc-android16-firststage.img` | `208ba0e53cb0bbd93a65b377dc9d2bfa8e6d0ec58cd9f1a56f72741662d86258` |
| `D:/capture/test-161-ack-touch-panel-enable-img/nt36523_ts.ko` | `f7e3e49e5a33bf09ed9e2bfac04a4c78d604af6ca54cbb62bc61d6d3981cc4fa` |

源文件快照、Android Clang 编译日志和验收件均留在 `/var/tmp/tb371fc-ack-touch.bgjJaq`。可在同一 build output 通过 `make -C /var/tmp/ack-61865-build/out M=<已打补丁的独立模块目录> ARCH=arm64 LLVM=1 LLVM_IAS=1 CONFIG_TOUCHSCREEN_NT36523_SPI=m modules` 重建。

## 实机判据

先用原 156 跑好 158 的显示关开对照。161 单独写同机 `recovery_a`。保留认证 ADB、桌面和原生背光，记录冷开机面板的两次回调及带部分唤醒锁的 OFF → ON。每次都记录 `panel_enabled: touch ready` 或明确的超时和状态。现场触摸时采集 NVT IRQ 增量、evdev 按下和抬起、四角与滑动坐标，保留亮屏和回 Fastboot 证据。

未经现场触摸只能确认固件恢复或输入设备枚举。160 的整机定时唤醒和 159 Wi-Fi 分别保留作独立对照。

下次启动延长 USB、CDC 和 ADB 采集，覆盖末次使用后至少 10 分钟的屏幕超时及随后 2 分钟。再次枚举时先读上一轮 pstore，再继续独立 Wi-Fi 验证。走到关屏前保存最后一次屏幕状态、当前超时和实际触控时间。
