# TB371FC Linux 6.18 移植交接 · Android 16 首阶段

2026 年 11 月 28 日，北京时间。`device01` 已通过 Linux 6.18 诊断启动、天马显示、触控和 Adreno 650 渲染验收。原始 Android 16 `/init` 已在同一台平板上作为 PID 1 执行，首轮停在 `sysfs` 和 `selinuxfs` 挂载。修正版已下载到本机，下一轮从 `test-002` 接续。原生 LineageOS、Android ADB 和桌面仍待验证。

## 平板和镜像

测试机为 `device01 / spinel / A 槽`。最后一次设备记录为首轮结束后回到 bootloader Fastboot（`is-userspace=no`）。最后一次成功写入的是首轮 Android 诊断候选，目标 `recovery_a`，Fastboot 发送和写入均返回 `OKAY`。原 TWRP 整分区回退镜像仍位于 `artifacts/2026-11-25/inputs/recovery-a-full-rollback.img`，SHA-256 为 `2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7`。按工作区约定，仅在用户要求回退时恢复该镜像。[首轮刷写日志](../evidence/2026-11-28/firststage/test-001/flash.log)

| 镜像 | SHA-256 | 实机状态 |
| --- | --- | --- |
| `candidate-test-001/tb371fc-android16-firststage.img` | `84657359e6168698f216287d0494bb5444bda5cab1cbeb8417bb50b7bc8c590f` | 最后一次成功写入 `recovery_a` |
| `candidate/tb371fc-android16-firststage.img` | `6ee23c1f9efe3923312b90bf2dd6e49287ecf4e743ee3e786906c098a7fa1761` | 已独立解包核对，待刷入 |

表中路径相对于 `artifacts/2026-11-28/android16-firststage-device01-73193d6/`。两版均为 78,057,472 字节，清单中 `6.18.64-tb371fc-android16-firststage+` Image 和板级 DTB 的哈希一致。修正版改动集中在 initramfs 和内核命令行。[首轮设备状态](../evidence/2026-11-28/firststage/test-001/returned-fastboot.json) · [修正版载荷清单](../evidence/2026-11-28/firststage/candidate/stage2.sha256)

## 首轮证据与停点

R108 成功交接到 Android 配置的 6.18。准备程序将六个 UFS LUN 及枚举到的分区共 97 个块设备节点设为只读，并将 RAM 内的 ext4 测试镜像只读挂接到 `loop0`。来自 Google SDK API 36 ARM64 默认系统镜像的原始静态 `/init` 随后以 PID 1 执行。CDC 显示它挂载 `sysfs` 和 `selinuxfs` 时均返回 `EINVAL`，Android init 以信号 6 中止并重启。首轮尚未进入只读 `/system` 挂载完成、`selinux_setup` 交接点或 `adbd`。

内核编入了 SELinux，默认 `CONFIG_LSM` 字符串缺少 `selinux`。修正版在 `lsm=` 中显式加入 `selinux`，并在执行 Android init 前用 `MS_MOVE` 将取证程序的 `/sys`、`/proc` 移到 `/tb371fc-mounts/`，为 Android 留出挂载点。CDC 日志转发器继续持有已打开的串口和日志文件描述符。`sysfs` 挂载冲突仍是待验证假设。更新后的采集脚本收到 `PASS` 或 `FAIL` 才启动 14 秒收尾计时，`FIRSTSTAGE_EXEC` 只表示已交给 Android `/init`。[首轮 CDC 原始日志](../evidence/2026-11-28/firststage/test-001/stage2-cdc.log) · [采集脚本](../evidence/2026-11-28/firststage/tools/test-firststage.py)

## 云端与 LOS 输入

本机负责记录、分析、Fastboot 和 CDC 取证。通过 SSH 使用云端构建目录 `/hy-tmp/tb371fc-migration/runs/android16-firststage-device01-73193d6`。内核 Image 和 `.config` 已保留在 `out/`，配置已核对内建 Binder IPC、Binderfs、SELinux、Device Mapper、DM Verity、ext4、EROFS、F2FS 和 USB FunctionFS。项目构建输入以 `73193d6` 为基线，本地协作分支仍为 `75f495d`。

云端 `los-input/extracted/LineageOS-23.0-20260109-VANILLA-EXT4-GSI.img` 是已解包的社区 LOS 系统镜像，2,685,145,088 字节，SHA-256 为 `c92d7d5f9962ebc2a93ff4ef4cd155aca254399687f6907593fbf6931c9991fe`。镜像属性确认 ARM64、SDK 36。它未纳入首轮 recovery，后续还需配套核对 vendor、首阶段挂载、SELinux 和 Android ADB。首轮使用的是 RAM 内的小型 ext4 测试镜像，其 `/system/bin/init` 是观测程序，用于记录真实 Android 首阶段完成后以 `selinux_setup` 参数交接的时点。[LOS 发布页](https://github.com/MisterZtr/LineageOS_gsi/releases/tag/v2026.01.09-lineage23.0) · [首阶段 SDK 来源](../evidence/2026-11-28/firststage/inputs/sdk-source.txt)

## 下一次实机入口

从工作区根目录运行。先确认 `device01` 仍在 `spinel` A 槽的 bootloader Fastboot。该 bootloader 对 `fastboot boot` 的历史返回为 `FAILED (remote: 'unknown command')`。以下脚本会核对镜像哈希和设备身份，**实际写入 `recovery_a` 并重启进入 recovery**，将本轮证据存入独立的 `test-002/`。分区写入范围及真机测试约定见 [AGENTS.md](../AGENTS.md)。

```sh
run=artifacts/2026-11-28/android16-firststage-device01-73193d6
artifacts/2026-11-28/tianma-device01-73193d6/venv/bin/python \
  "$run/tools/test-firststage.py" test-002
```

通过条件是 CDC 收齐六个 UFS LUN 的 `TB371FC_ANDROID_STORAGE_RO`、`TB371FC_ANDROID_LOOP_RO`、带 `next=selinux_setup observer=fixture` 的 `TB371FC_ANDROID_FIRSTSTAGE_PASS` 和 `TB371FC_ANDROID_ROOT_MOUNT`，并确认根挂载为只读 ext4、设备返回 Fastboot。`observer=fixture` 标记的是测试镜像中的观测程序收到 `selinux_setup` 参数。若未通过，根据 `stage2-cdc.log` 中的第一个错误检查挂载交接或 LSM。通过后再核对完整 LOS 的 `system` 与配套 vendor、fstab 和 SELinux 输入，依次验证只读挂载、Android ADB 和桌面。

## 真机基线与上游快照

以下四项均在 `device01` 上完成。云端通过 SSH 构建和打包，本机负责分析、Fastboot 和 CDC 取证。触控与 GPU 两轮复用显示内核，增量调整设备树和载荷。

| 项目 | 已取得的证据 |
| --- | --- |
| R108 → Linux 6.18 | A 档八核在线、六个 UFS LUN。复测在第二阶段 CDC 打开后 8.35 秒收齐报告，`failover_init()` 返回 `0`。前次截断原因尚未确定。[A 档 CDC 复测](../evidence/2026-11-28/ufs-cdc/summary.md) |
| 天马显示 | 运行于 `2944×1840 @ 120 Hz`，双 DSI、双 PHY、双 DSC，彩条整帧读回一致，两颗 KTZ8866 有亮度寄存器读回，用户现场确认彩条和可见亮度变化。屏幕两半未分别记录。[显示验收](../evidence/2026-11-28/tianma/summary.md) |
| 天马触控 | Novatek 固件成功加载，采到 96 个 evdev 事件，包含 3 个接触 ID、抬手及 X/Y 坐标变化。坐标校准、休眠恢复和 Android 输入仍待验证。[触控验收](../evidence/2026-11-28/touch/summary.md) |
| Adreno 650 | 第二轮 CDC 握手后，`msm` 打开 `/dev/dri/renderD128`，Mesa 报告 `FD650`，GLES 红绿像素正确读回，GMU 为 `v2.1.8`。仍有 `vdd`、`vddcx` 占位供电提示，GPU 电源管理和 Android 图形栈仍待验证。[GPU 验收](../evidence/2026-11-28/adreno/summary.md) |

本地跟踪引用快照为 `origin/main` → `d2b9cf8`、`origin/exp/native-display-6.18` → `9ae8564`、`origin/exp/linux618-source-rebuild` → `73193d6`。天马、Adreno 650 和 QCA6390 的上游实机资料归档在 `73193d6`，其中 QCA6390 尚无本轮 `device01` 验收记录。工作区 `collab/twrp-pstore-readback` 位于 `75f495d`，领先对应跟踪分支 15 个提交，已有暂存和未暂存改动。`artifacts/` 由 Git 忽略，交接中的原始日志和候选镜像保存在本机工作区。[上游 Android 启动材料](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/blob/73193d6/docs/PORTING/27-2026-11-28-ANDROID16-ADB-INPUTS.md)
