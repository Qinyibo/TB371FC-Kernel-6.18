# TB371FC TWRP 暖重启快照 · 2026-11-26

上游 `exp/native-display-6.18@9ae8564` 和 `exp/android16-6.12@c09f273` 无更新，第一阶段 Issue 没有评论。本轮延续 [`collab/twrp-pstore-readback@99043a6` 的交接](14-2026-11-25-TWRP-READBACK-HANDOFF.md)。上一轮写入标记后，第一次 recovery 只短暂枚举。后来采到的暖启动空 pstore 缺少与第一次重启的归属证据。

新候选复用上一版的 4.19 #789、三份 DTB 和 `0x27e000000` ramoops。TWRP UI 保持禁用，并去掉等待 `/tmp/recovery.log` 的 init 指令。init 将 pstore 挂载提前到 `/tmp` 挂好后，立即把 boot ID、挂载表、包含 PMIC 复位原因的 dmesg 和 pstore 原始记录收进 `/tmp/tb371fc-pstore.tar`。归档写完才发布文件；采集只使用 RAM。

## 镜像与离线验证

| 项 | 值 |
| --- | --- |
| 本地候选 | `artifacts/2026-11-26/twrp-warm-snapshot/twrp-reader-warm-snapshot.img` |
| 大小 | `85,630,976` 字节 |
| SHA256 | `0a44b69331a5a03a6b3fddc33b45dae3d2ba843dda86fe0a5a65bf0d5f487498` |
| 构建方式 | `scripts/build-twrp-ramoops-reader.py --headless-warm-snapshot`，原 TWRP、#789 Image 和 dtc v1.7.2 |
| 验证级别 | `BUILD_ONLY`，独立解包确认与上轮 warm 候选的内核、DTB 一致；ramdisk 只改了两份 init 配置并加入采集脚本。校验了原版 recovery、#789 和完整回退镜像的输入哈希。 |

`python3 scripts/test-read-twrp-pstore.py` 覆盖旧读端与新快照，包括空 pstore、旧标记、同一 boot ID、挂载缺失和传输截断。实机采集时先记录写入唯一 kmsg 标记的 boot ID。发起一次 `adb reboot recovery` 后，尽快用 `scripts/read-twrp-pstore.py --snapshot-after <写入标记的boot-id> --marker <唯一标记> --serial <序列号> --out <本轮采集目录>` 进行单次 ADB 传输。标记必须出现在 pstore 原始记录中才算保留成功。若快照为空，结合 PMIC 原因和 USB 枚举记录确认是否采到了紧接标记写入的那次 recovery。若设备再次重启或传输中断，保留该事实，继续把重启归属标为未定。

## 真机结果

经本轮授权，在 bootloader Fastboot 确认 `spinel`、历史试验的同一序列号、A 槽和 `recovery_a` 长度后，临时写入候选。该 bootloader 此前对临时 `boot` 请求返回 `unknown command`。刷写前从 Android 读取了原 `recovery_a` 整分区哈希，与本地回退镜像一致。

- 候选成功启动，插入的 init 采集脚本产出 `first-snapshot.tar`，含完整 boot ID、挂载表、PMIC 日志和 pstore 挂载状态。读回的 85,630,976 字节与候选 SHA256 一致。快照显示 `0x200000@0x27e000000` ramoops 已注册、pstore 已挂载、PMIC SID0 报告冷启动，采集时 `/data` 和 `/metadata` 未挂载。这个快照没有上次启动的对照记录。
- 随后的 ADB 挂载表查询返回 `error: closed`，发生在写入对照标记和计划中的暖重启命令之前。设备后来短暂再次枚举成 recovery，未能取得可归属的第二份快照。现有证据无法判定 USB 中断原因，也无法验证暖重启是否保留日志。
- 用户手动回到 Bootloader Fastboot 后，复核了产品、序列号和槽位，将原 TWRP 的 100 MiB 整分区备份刷回 `recovery_a`。启动的原版 TWRP 为 3.7.1_12-0、内核 `4.19.157-perf+`，A 槽 `recovery_a` 整分区读回 SHA256 `2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7`，与刷写前一致。从 TWRP 重启后，原 ColorOS 在 A 槽报告 `sys.boot_completed=1`。

本轮原始记录与候选保存在本地 `artifacts/2026-11-26/twrp-warm-snapshot/`。下一轮可在 init 已打包当前快照后写入绑定当前 boot ID 的对照标记，减少需要主机维持 ADB 的时间。待标记跨暖重启在 pstore 原始记录中读回，再接入 R108 和 6.18。

后续重启循环的定位和单变量对照见 [WLAN 重启诊断](16-2026-11-26-TWRP-WLAN-RESET.md)。
