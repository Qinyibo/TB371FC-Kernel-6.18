# test-162 · ACK 从 USB 只读读取 system 和 vendor

159 同一次启动后段，TF 上的 `loop0` 系统盘读请求和显示提交同时停止进展。[实机现场](TEST-159-ACK-QCA6390.md#同一次启动的后段阻塞)

162 复用 161/159 合并候选的第一阶段、ACK 6.18.65 Image、board.dtb、cmdline 和触控、无线模块，只重打第二阶段 initramfs。system 使用 159 原镜像，vendor 使用从 159 真机只读回传后重建的候选，RAM data 继续从卡预载。移走 system 和 vendor 的持续 TF 读取是本轮传输对照的目标。TF 卡保留原样，UFS 仍走原有只读守卫。

## 构建与回读

- 用同次构建的 `nbd.ko`。vermagic 与 ACK Image 一致，逐项核对 128 个符号 CRC。内核和板级设备树保持原样。
- 复用 `ee657b28` 的已测试只读 NBD 协议，把 NCM 网口移动到独立网络命名空间。Android 和无线 PHY 留在初始命名空间。通过两个 NBD 块设备只读接入原 loop0/1，以 4 KiB 样本在板上检查身份。主机与打包器均检查完整镜像 SHA-256。
- 构建入口为 `tools/ack-workflow/add-nbd-to-initramfs.py`，两阶段封装沿用 R108 `--source-handoff`。独立解包确认 boot v2、第一阶段内核和 DTB 与基线一致、第二阶段四项哈希通过，NBD attach 工具权限为 0755。

| 文件 | 本机位置 | SHA-256 |
| --- | --- | --- |
| 162 recovery，84,230,144 字节 | `D:/capture/test-162-ack-usb-nbd/tb371fc-android16-firststage.img` | `d49a8aaffc456080eab929c57fbbbd01f1fb221a756e7e3a75156a26072d4372` |
| system | 同目录的 `images/system.raw` | `6bcc3cc42f832a844d00f5204535e09346fd314635df784a42f8d7d227ef7567` |
| vendor | 同目录的 `images/vendor.raw` | `84e3f26efc3ea894cff9e0fc2233ccc85fb1e284aa4d29bb70b617120d7ba021` |

WSL 构建根为 `/var/tmp/tb371fc-ack-nbd.nPjzUq`。镜像同目录保存构建命令、二阶段哈希和主机完整镜像清单。预检复算同机回退备份 104,857,600 字节，SHA-256 `2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7`。

## 上机边界

先打开 CDC 独占采集，再复核 Fastboot 的测试机身份和槽位。镜像写入确认后启动主机只读镜像服务与专用 USB 网卡观察，再启动 recovery。刷入后验收两个只读 NBD、Android 交接后 NCM/ADB 重枚举、WLAN 扫描及主动回同机 Fastboot。

159 的正常 ADB 重启请求超时。原定时器现有 `tb371fc-reboot` 任务仍处于 `kernel_restart → device_shutdown → msm_kms_shutdown → drm_atomic_helper_swap_state` 的可中断等待。再次核对同一启动 ID、任务名、等待函数和实体磁盘只读后，给该任务发送一次 TERM，使 in-progress 重启继续。发出命令后约 4 秒，同机枚举 bootloader Fastboot。此过程未使用按键。回 Fastboot 后复核 `<DEVICE-SERIAL>`、`spinel`、A 槽、已解锁、非 userspace、100 MiB 容量。本轮只写 `recovery_a`，发送和写入均 OK。

实机记录位于 `D:/capture/test-162-ack-usb-nbd-live` 和同名 `-aux`。原回退断点留在 `return-reboot-task.txt` 与 `return-signal-targeted.txt`，本轮刷写与启动回执在 `flash.log` 和 `reboot-recovery.log`。

首轮 75.038 秒校验 RAM data，76.086 秒将 USB `usb0` 移入专用网络命名空间并启用。Windows 为该网卡设置地址，约 3.3 秒后由 Tentative 变为 Preferred。两份主机镜像均已通过哈希校验并开始监听。86.101 秒设备报告 `nbd0 not ready`，86.159 秒执行已验证的 bootloader 重启，同机约 4 秒后重新枚举。首轮没有完成 NBD 握手，未执行 Android 交接。保留同镜像用于主机网络对照。

第二轮在 Windows 为专用 USB 链路加入仅匹配测试地址、端口和服务进程的临时规则。两份只读抽样分别于 82.719 秒和 83.728 秒通过，85.444 秒 `phy0` 就绪，97.483 秒交接 Android。主机在 Android 切换 USB 配置时观察到 NCM 网卡移除和新接口重枚举。115.86 秒设备状态为 `adbd=running`、`ffs_ready=1`，主机未取得认证 ADB。136.165 秒 `nbd1` 报首个连接超时，随后 vendor 读出错，未完成启动。服务端累计读取 system 143,810,560 字节、vendor 41,865,216 字节，两条连接最终关闭。主机确认同机回到 Fastboot，已收起临时防火墙规则。报文捕获未留下可判读握手，结论来自内核时刻、主机接口和文件服务记录。原始目录为 `D:/capture/test-162-ack-usb-nbd-r2` 及同名 `-aux`。

## 163 · 维持原 USB 配置的对照

只从 162 的二阶段命令行移除 `androidboot.tb371fc_usb_adb=1`。第一阶段内核、DTB 和 DTBO 与 162 一致，第二阶段 Image、DTB 和 initramfs 的哈希与 162 完全相同。镜像大小 84,230,144 字节，路径 `D:/capture/test-163-ack-nbd-cdc/tb371fc-android16-firststage.img`，SHA-256 `14ddb32f7ead07346d0c5f48dbde3f608245a292bf9926b7cfe50dce66081d0e`。实机只写同机 `recovery_a`。

82.858 / 83.867 秒通过两份只读抽样，97.620 秒交接 Android。CDC/NCM 保持原配置。已见主机读取约 738 MB system 和 67 MB vendor，跨过 162 第二轮的超时边界。最先观察到的 SurfaceFlinger 信号 6 在约 126.8 秒，init 随后终止 Zygote。137.179 秒起另有 `nbd0: Other side returned error (22)`，该类错误不会使原连接整体断开。未取得桌面。首个图形崩溃早于已记录的 NBD 拒绝，需保留为独立待查项。

当时主机服务限制单次读请求为 1 MiB，同次 ACK NBD 驱动允许最多 65,536 个 512 字节扇区。改为接受最多 32 MiB 的合法读并分块发送，记录被拒绝的长度；主机协议检查已回读 3,149,824 字节的单次请求，并核对越界读和写入拒绝。正确 host 版本需在新一轮 NBD 启动中验证。实时路径 `D:/capture/test-163-ack-nbd-cdc-live` 及同名 `-aux`。

2026-12-03 00:19 现场按键回到同机 bootloader Fastboot。163 原有定时器尚未到期。关闭该轮采集与镜像服务后，保存校验清单 `D:/capture/test-163-ack-nbd-cdc-live-aux/closed.sha256` 并移除临时防火墙规则。

## 164 · SD 长时窗口对照

回到 161/159 合并候选的只读 TF 路径，保持其两级内核、DTB 和 cmdline。二阶段只延后原自动回 Fastboot 的休眠时长（2700 → 3300 秒），增加触发时刻日志及只读的 2 秒磁盘/亮度采样。采样记录与已内建的 DRM 心跳进入同一个内核日志流。持续 5 个间隔有未完成 `loop0` 读而完成量不变时，采样器取一次 SysRq `w`。若阻塞与新回退时点一起移动，再区分关机影响和独立硬件故障。

boot v2 两阶段回读已通过，镜像路径 `D:/capture/test-164-ack-sd-timer/tb371fc-android16-firststage.img`，SHA-256 `7f423f5d86c0b1a6b7ae7d60be1d694f2f5c317da8035ae469c154cbdf477ce5`。构建入口 `tools/ack-workflow/add-sd-drm-observer.py`，本机 WSL 根 `/var/tmp/tb371fc-ack-sd-timer.2LXhgR`。该镜像待独立真机长时取证。

00:19 复核设备 `<DEVICE-SERIAL> / spinel / A`、已解锁、bootloader Fastboot、分区 100 MiB，原备份完整哈希一致。该次刷前电压读数 3669 mV，`battery-soc-ok=yes`，百分比 getvar 不支持。只刷 `recovery_a` 成功，无 TF 操作。83.986 秒交接 Android，`boot_id=552dee94-6338-48a1-bf42-78f8c5f3b6b2`。Android 的电池服务报告 `present=false`、电量与电压均为 0，内核此时无电源供应节点，因此本轮 Android 电量与充电状态不可用。

初始采样器只在交接前留下第一条。主机经认证 ADB 的独立 LIBUSB 端口 5039 恢复采样，201.15 秒已记录 2 秒磁盘/背光样本。通过 ADB 连续保存 dmesg，同一时间轴包含 DRM 心跳和磁盘计数。该轮使用之前已验证的 PDB/Lights RAM 修正，修正前框架确实复现了 FRP EACCES 和 PhotonicModulator 的 Lights HAL 错误 `-13`。修正后 316.04 秒同一启动 ID 上读取 `sys.boot_completed=1`，前台为 LineageOS 语言设置页。原始记录保存在 `D:/capture/test-164-ack-sd-timer-live` 及同名 `-aux`，长时和自动返回结论待采。

用户报告 Wi-Fi 无效。410.76 秒经 ADB 确认 QCA6390 `phy0`、`ath11k`、`michael_mic` 已在同一次启动中就绪，旧 TF vendor 的 `vendor.wifi_hal_legacy` 仍运行，`/data/vendor/wifi/wpa` 缺失。准备复用 159 的 RAM 修正时 ADB 已离线，主机命令回复 device not found，未改动 Wi-Fi 配置。

440.555982 秒触控驱动报告面板关闭，440.87 秒采样亮度 0、`bl_power=4`，`loop0` 未积压，SD 分区仍在完成读取。441.083401 秒记录 `PM: suspend entry (s2idle)`，之后失去 ADB 和有效 CDC 日志。USB 端点曾重新枚举，但未恢复认证 ADB，未记录到 suspend exit 或 Fastboot。这一轮在普通息屏进入休眠时中止，未覆盖原 2700 秒或新的 3300 秒自动回退点。Dmesg 连续记录 `adb-5039-dmesg-live.txt` SHA-256 为 `1d373f9f1e8e8900d108e108b865fe7e2d62860eb1ac64e0dc18100822e00bc8`。后续长时对照须在同次启动先验证部分唤醒锁生效，再单独测试休眠与独立 RTC 唤醒。

后续主机 00:28:59.489 识别 R108 CDC。R108 记录 Hard Reset、cold boot 和 PS_HOLD，原 Android boot ID 未恢复。这组 PMIC 标记也见于计划内的重启，尚无复位发起者的证据。旧采集器已用掉一次握手，R108 的 70 秒读超时未进入 Fastboot，140 秒 fallback 再进 R108 recovery。主机更换独占采集器后，于 00:32:15.678 对新的 R108 发出一次正常二阶段触发。无需按键，无新增刷写。首轮封存清单在 `D:/capture/test-164-ack-sd-timer-live-aux/after-r108.sha256`。重启对照在 `D:/capture/test-164-ack-sd-timer-r2`。

R2 取得新的启动 ID `48c6f1fe-52b9-423c-8f3c-b25d49cd156a`，通过认证 ADB 复用 PDB/Lights 修正，并把本轮 RAM 设置中的息屏时间调到 60 分钟。工具 `tools/ack-workflow/tb371fc-wifi-live-control.sh` 复核设备、启动 ID、RAM 数据盘和原始 VINTF 片段哈希，在本轮内存覆盖旧 Wi-Fi HAL 的声明、补齐 supplicant 目录并重新启用 Wi-Fi。236.81 秒开始应用，随后确认旧服务 `stopped`、supplicant `running`，网络恢复关联、取得 IPv4 地址和路由，网关 3/3 可达。526.33 秒同一启动中 `sys.boot_completed=1`，从 `wlan0` 到两个外部 HTTPS 站点分别返回 200 和 204。Android 默认 Google 验证端点失败，仍显示 `PARTIAL_CONNECTIVITY`。诊断未改网络验证配置，TF vendor 原样保留，冷启动自动联网待验。[脱敏实机记录](../../evidence/los23/local-test-164-ack-sd-timer-r2/wifi-connectivity.txt)

1208.42 秒仍为同一启动。设备通过 `wlan0` 向同网段电脑上传 4 MiB，电脑验证上传内容，再向设备返回另一份 4 MiB，设备校验下载哈希一致。ADB 用来发起命令和读取结果，数据经 Wi-Fi 传送。临时防火墙规则已移除。[双向传输实机记录](../../evidence/los23/local-test-164-ack-sd-timer-r2/wifi-lan-transfer.txt)

同一启动在 1735.88 秒关闭 Wi-Fi。重新启用后 45 秒内没有同时恢复关联和 IPv4。该窗口的内核记录没有无线错误条目，缺少 Wi-Fi 框架与 DHCP 日志，失败阶段仍待验证。2680 至 2700.88 秒的 2 秒连采显示 `loop0` 读请求未积压，背光保持 102，RAM `loop2` 写入和看门狗喂狗继续。2702.28 秒开始关屏，USB 在 01:17:36.553 离开，01:17:40.537 识别到同机 bootloader Fastboot。采集已正常结束。[回退与现场摘录](../../evidence/los23/local-test-164-ack-sd-timer-r2/return-and-power.txt)

回读定位到两个独立回退入口。164 的 init shell 从 2700 改成 3300 秒，随镜像打包的 native CDC relay 仍执行 `seconds() + 2700`，到时用事先打开的文件描述符运行 `tb371fc-reboot`。实机回退时点与后者吻合。相同 relay 二进制也在 167b 中。169 将时限合到 native relay，保留启动交接失败时的快速返回，并把计划时限、触发原因和实际时刻写入 kmsg。[169 构建与 readback](#169--统一回退计时)

## 165 · 保留 NCM 的早期图形崩溃采集

为了在没有 USB ADB 的 NBD 对照中确认 SurfaceFlinger 退出原因，vendor 测试版增加一项最长 600 秒的日志服务，通过 kmsg/CDC 记录图形与 crash buffer。比已验证的 WLAN vendor 源树只多一份小脚本和对应 init 服务，原 WLAN 变更保留，回读确认脚本与诊断 rc 标签。NBD 用已验证的同一 ACK Image 和 system，保持 CDC/NCM，启用 720 秒诊断回退。运行时须配合新主机服务支持超过 1 MiB 的块读取。该版尚未上机。

- recovery 84,230,144 字节，`D:/capture/test-165-ack-nbd-crashlog/tb371fc-android16-firststage.img`，SHA-256 `ddc0dce44f1c7092e0525117b8baef01efbef64076e4950ab4c9c1de16109fd7`。
- vendor `D:/capture/test-165-ack-nbd-crashlog/images/vendor.raw`，SHA-256 `6c36b6cf470860925a05ae9a877c39fcbc36d3a93b145907c0d0017b3cac67fe`。两阶段解包及 `initramfs` 校验通过。

## 167 · 只经 USB 暂存 Wi-Fi vendor

继续复用同一 ACK Image、天马和 QCA6390 载荷。TF 上的 `system.raw` 仍作只读 `loop0`，`data` 从原 TF 载荷解压到 RAM。USB NBD 只提供 537,075,712 字节的 Wi-Fi `vendor.raw`，先核验只读设备和开头样本，再复制到 RAM、主动断开 NBD，并校验全量 SHA-256。`loop1` 只读挂接已校验的 RAM 文件。Android 交接前撤下 NCM，恢复 164 验证过的 ACM USB 描述符，Android 再按既有路径切到认证 ADB。TF 卡可留在设备内。本轮 vendor 来自 159 的三处 Wi-Fi 改动，载荷 SHA-256 `84e3f26efc3ea894cff9e0fc2233ccc85fb1e284aa4d29bb70b617120d7ba021`。

构建用 `add-nbd-to-initramfs.py --stage-vendor --return-after 900`，主机用 `serve-native-nbd.py --vendor-only` 仅提供端口 3718。两阶段 boot v2 回读、首阶段内核/DTB/DTBO 同源比较以及 128 项 NBD 模块符号 CRC 均通过。Recovery 为 84,230,144 字节，路径 `D:/capture/test-167-ack-ram-vendor/tb371fc-android16-firststage.img`，SHA-256 `923f5420fac0ad2aaba735f80c5b2260bc7cd5aa320152bdafee56a500302fa4`。WSL 产物在 `/var/tmp/tb371fc-ack-ram-vendor.ZvGYEN`。

实机待验 `vendor` 全量校验、NCM 断开后 ACM 与认证 ADB 恢复、启动后 Wi-Fi 自动关联及外网访问。167 尚未刷入，164 的长时采集继续。

167b 复用 159 recovery 中的 R108 回 Fastboot 程序，为未完成交接的 R108 加入 140 秒回退。二阶段 Image、DTB、initramfs、cmdline 哈希与 167 一致。首阶段内核、DTB 和 DTBO 逐字节一致，读回确认回退程序与 159 相同。镜像 84,230,144 字节，`D:/capture/test-167b-ack-ram-vendor-r108-return/tb371fc-android16-firststage.img`，SHA-256 `98b45c138386dd8b65d80e65e73554f5e180bb124adb509ac8774f328c9be65d`。首次上机优先这版，仍需实测新镜像的自动回退。

06:41 复核同机 `<DEVICE-SERIAL> / spinel / A`、已解锁、真 bootloader Fastboot、100 MiB `recovery_a` 和同机备份。电压 3699 mV，`battery-soc-ok=yes`。只刷 `recovery_a`，TF 卡保持插入。Fastboot 启动时对 super 的可选探测读请求返回 `unknown command`，随后 `recovery_a` 传输和写入成功。

82.311 秒 NBD 样本通过，主机累计提供 vendor 537,075,712 字节。98.588 秒板端断开 NBD，108.182 秒整份 vendor SHA-256 通过，110.432 秒恢复 CDC ACM，124.147 秒交接 Android。06:44:23 Windows 识别认证 ADB 接口，5037 端口可用，172.82 秒读到新启动 ID。181 秒后回读确认 system 和 vendor 的 loop 均为只读，`/vendor` 为 EROFS `/dev/block/loop1`，内存文件 `/vendor.raw`。旧 Wi-Fi init/VINTF 文件均不存在，新 supplicant 目录属主 `wifi:wifi`、标签 `wpa_data_file`。测试依然使用现有 RAM PDB/Lights 修正，未动态修正 Wi-Fi HAL、未重启 `hwservicemanager`。

239.75 秒首次记录 `sys.boot_completed=1`，supplicant 已运行。300.09 秒读取 38 个扫描条目，其中 28 个为 2.4 GHz、10 个为 5 GHz。该时刻 Android `cmd wifi list-networks` 返回 `No networks`。打开 Wi-Fi 设置后，316.80 秒读到 2 个配置，已关联并取得 IPv4。板端命令未写入网络凭据，也无证据确认配置出现的触发者。372.96 秒采样网关 3/3，两个外部 HTTPS 站点分别返回 200、204。Android 默认验证仍显示部分连接。主机临时 NBD 防火墙规则已移除。[脱敏实机摘录](../../evidence/los23/local-test-167b-ack-ram-vendor-live/cold-boot-wifi.txt)

同一次启动的关开重连实测通过。415.51 秒确认 Wi-Fi 已关闭，415.58 秒发出启用，461.67 秒内核确认重新关联，461.98 秒发现 IPv4，约 46.4 秒。即时检查时尚无 IPv4 默认路由，489.46 秒复查取得默认路由，网关 3/3、外网 HTTPS 204。不需要重新选择网络。先前 164 的 45 秒窗口内未通过，保留原结论边界。原始证据 `D:/capture/test-167b-ack-ram-vendor-live` 及同名 `-aux`。[联网与重连证据](../../evidence/los23/local-test-167b-ack-ram-vendor-live/cold-boot-wifi.txt)

同一启动在 571.75 秒仍可通过认证 ADB 观测 Android。为电量计独立对照，经认证 ADB 请求回 bootloader，589.37 秒记录 Android 诊断服务退出，06:52:01 Windows 枚举同机 Fastboot，06:52:02 主机 fastboot 确认串号。回退无需按键或拔卡，未覆盖 167b 的超时回退时点。封存原始证据摘要在同名 `-aux/closed-evidence.sha256`。

## 169 · 统一回退计时

由 164 生成。`set-native-return-deadline.py --return-at 3300` 验证输入 guard 哈希和原 shell 计时块后，删除该重复块，按 3300 秒编译 native guard。guard 继续保留 UFS 只读设置，为 Android 交接失败保留短时返回。正常返回按二阶段单调时钟的 3300 秒，切根后由原先打开的文件描述符执行。原 154 guard 源重新编译的二进制与 164/167b 中的原件逐字节一致，见摘录。

候选为 `D:/capture/test-169-ack-single-return/tb371fc-android16-firststage.img`，83,939,328 字节，SHA-256 `fb171cd3bc0208f30397776b7e0b6a784bb3594526e35e6a93d2d4ae8f066ec0`。两阶段 boot v2 及载荷全部回读校验，首阶段内核、DTB、DTBO 与 164 一致。二阶段 Image、DTB、cmdline 一致，initramfs 文件对照仅 `init` 和 `bin/tb371fc-android-guard` 不同，反汇编核对 3300 秒。候选尚未刷入。

针对 168 普通重启后停在 R108 的现场，169b 加入 167b 使用的首阶段 140 秒回 Fastboot 路径。保留 169 的全部二阶段哈希，首阶段内核、DTB 和 DTBO 逐字节一致；回读 R108 helper 原件 SHA-256 为 `a7d8f6391965118343a2c8db0c41d854fc85932527faa040bbf664b0b17f9dfa`。169b 为 `D:/capture/test-169b-ack-single-return-r108/tb371fc-android16-firststage.img`，83,939,328 字节，镜像 SHA-256 `a2df130c96d0304ffdd84564e87c39d2fac21240f934ee490a0e431688706ded`，已回读核对，尚未上机。

## 170 · 冷启动同时验 Wi-Fi 和电量

沿用 167b 实测的 NCM 暂存、vendor 全量哈希、脱离 USB 磁盘后切 ADB 的流程，`vendor.raw` 仍用 SHA-256 `84e3f26efc3ea894cff9e0fc2233ccc85fb1e284aa4d29bb70b617120d7ba021`，system 和 data 沿用已插入的 TF 卡。将 168 实测的电量计模块从两阶段回读件中取出，经 SHA-256 `32e003d36cf1bdd6276590393e1152b5fd902ed119f66394d678389363ffe417`、vermagic 和 13 项 CRC 校验后逐字节带入。生成的二阶段 DTB 与 168 实机 DTB 一致。

第二阶段沿用 169 的单一计时方案，设为启动后 900 秒，便于短时复测。R108 首阶段保留 140 秒回 Fastboot 路径。二阶段 Image 与 cmdline 同 167b。对 167b 与 170 的完整 initramfs 文件树比较，变化为 `init`、`bin/tb371fc-android-guard` 以及新增 `bin/mm8013.ko`。boot v2、两阶段全量回读，以及首阶段内核、DTB、DTBO、回退 helper 均复核通过。

镜像 `D:/capture/test-170-ack-wifi-gauge/tb371fc-android16-firststage.img`，84,234,240 字节，SHA-256 `eaa715237056e7de2d3d0ac3f95811975c4dd4d897b123c7b95a2b3e6b647f1d`。构建输入与打包命令在该目录的 `build.sh`，仓库的 `add-mm8013-to-payload.sh --reuse-module` 核验已实测的模块，`set-native-return-deadline.py --return-at 900` 设定回退时点。

### 170 真机

08:19 核对同机 `<DEVICE-SERIAL> / spinel / a`、已解锁、bootloader Fastboot、100 MiB 分区及同机备份哈希。刷前 3807 mV，`battery-soc-ok=yes`，直接测试 170。仅写入 `recovery_a`，TF 卡保留在设备内。

第二阶段 93.685 秒结束 USB NBD 会话，101.745 秒通过 vendor 全量 SHA-256，103.995 秒恢复 CDC。117.714 秒加载 MM8013 后交接 Android。新启动 ID `d53bab79-3f35-42d2-878a-bd2f30c3f928`，137.17 秒取得认证 ADB，沿用现有 RAM PDB 和 Lights 修正，235.39 秒确认 `sys.boot_completed=1`。331.51 秒八核、KeyMint、Gatekeeper、维护服务、2944×1840 DSI、触控输入节点以及 30 秒硬件看门狗均可读。物理画面和触控没有现场复验。

398.41 秒确认 supplicant 运行，两个目录均为 `0770 wifi:wifi u:object_r:wpa_data_file:s0`，扫描到 45 个 2.4 GHz 和 15 个 5 GHz BSS。该启动的 RAM 数据没有保存的网络，未验证关联、DHCP 和重连。167b 的关联与双向联网结果可作为独立参照。

同一启动中 Android 电池服务先后读到 22% 和 21%。398.41 秒内核报放电，Android 报未识别 AC/USB 供电。为独立验证 900 秒回退，把本轮 RAM 设置中的息屏超时调至 20 分钟。55 分钟压力对照和 RTC 定时唤醒分别验收。

898.68 秒仍是同一组 Zygote、system_server 和 SurfaceFlinger。内核 kmsg 在 900.017479 秒记录 `reason=deadline uptime=900 deadline=900`。北京时间 08:35:39.837 Android USB 消失，08:35:43.774 枚举同机 bootloader Fastboot。之后读回 `<DEVICE-SERIAL> / spinel / a`、已解锁、3768 mV。本轮回退通过。[脱敏真机记录](../../evidence/los23/local-test-170-ack-wifi-gauge-live/cold-boot.txt)
