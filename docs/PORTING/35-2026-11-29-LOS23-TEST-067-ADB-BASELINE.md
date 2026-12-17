# test-067：R108 主机握手与 Android 16 认证 ADB 基线

日期：2026-11-29  
设备：<DEVICE-SERIAL> / TB371FC / spinel  
槽位：A  
研究分支：`exp/linux618-source-rebuild`  
前置脚本：`scripts/tb371fc-r108-source-handoff.sh`

## 结论

test-067 证明当前 R108 recovery → Linux 6.18.64 → Android 16（SDK 36）第二阶段 → 认证 USB ADB → Fastboot 回退链路可以在真机上完成。

此前多轮 Stage-1 结束后回到 Bootloader 的直接原因已经定位为主机未发送 R108 等待的交接触发串。该现象不能再被误判为 6.18 内核启动崩溃。

## R108 主机交接协议

脚本在成功加载 kexec、确认 CDC ACM 已配置后输出：

```text
6.18 handoff ready: waiting for one host trigger
```

随后从 `/dev/ttyGS0` 读取一行，接受值为：

```text
TB371FC-LINUX618
```

主机发送内容必须为 ASCII 字节 `TB371FC-LINUX618\n`，即以 LF 结束。脚本等待 70 秒；超时会报告 `6.18 handoff trigger was not received: rebooting to bootloader`，卸载 kexec 并调用 `/bin/tb371fc-reboot`。成功匹配后，脚本报告 `6.18 handoff armed: kernel shutdown without explicit UDC unbind`，等待 12 秒后执行 `/sbin/kexec -e`。

## test-067 时间线

| 时间 | 事件 |
|---|---|
| 18:54:28 | 主机向 R108 CDC ACM 发送 `TB371FC-LINUX618\n` |
| 18:54:47 | Linux 6.18 第二阶段 COM4 出现 |
| 随后 | microSD 上 system、vendor、data 三份镜像校验通过 |
| 约 89 秒 | 进入 Android 第二阶段 |
| 18:56:18 | 认证 USB ADB 出现 |

## A. USB 枚举

- VID/PID：`VID_1D6B&PID_0106`
- Windows PnP Status：`OK`
- FriendlyName：`TB371FC LINUX618 diagnostics`
- Windows ADB 使用独立 Server 端口 5038。
- `ADB_LIBUSB=1` 已设置，`adb host-features` 包含 `libusb`。

## B. 认证 ADB 与 Android Shell

ADB 枚举：

```text
TB371FC-LINUX618-DIAG device usb:1-1
product:lineage_arm64_bvN4
model:TrebleDroid
device:tdgsi_arm64_ab
```

Shell 与系统属性：

| 项目 | 实测值 |
|---|---|
| Shell identity | `uid=0(root)` |
| Kernel | `6.18.64-tb371fc-android16-firststage` |
| Android SDK | `36` |
| `ro.adb.secure` | `1` |
| `sys.usb.ffs.ready` | `1` |
| `sys.usb.controller` | `a600000.usb` |

## C. Fastboot 回退

通过 `adb reboot bootloader` 主动返回 Fastboot：

```text
serial: <DEVICE-SERIAL>
product: spinel
current-slot: a
```

## 验收边界与未解决项

**已通过：**
- R108 Stage-1 主机交接触发。
- Linux 6.18.64 第二阶段 CDC。
- 三份 Android 镜像的板端校验。
- Android 16 第二阶段 init。
- Windows libusb USB 枚举。
- 认证 ADB 与 root shell。
- ADB 主动回到 Bootloader Fastboot。

**尚未通过：**
- `sys.boot_completed` 仍为空。
- `init.svc.zygote` 为 `restarting`。
- `init.svc.surfaceflinger` 为 `restarting`。
- 原厂 QTI Composer 仍有崩溃/重启循环，Android 桌面尚未启动。

因此 test-067 是“认证 ADB 与回退链路通过”，不是“Android 桌面启动通过”。

## 原始证据位置

执行端本机目录：

```text
outputs/tb371fc-linux618-android16/local-test-067-trigger/
  console.log
  trigger.log
  acceptance-shell.txt
  acceptance-fastboot.txt
```

`console.log` 约 1.2 MB。上述为本机路径；除非原始文件另行提交到仓库，否则不能将其视为 Git 已跟踪证据。

## 下一步

保持 test-067 的 recovery、Image、DTB、initramfs、三份 Android 镜像和主机触发协议不变。重新启动并在 ADB 在线期间采集：

1. `logcat -b all -d -v threadtime` 与 `logcat -b crash -d`；
2. `/data/tombstones` 与 ANR；
3. `dmesg`；
4. `/dev/dri`、`/dev/kgsl-3d0`、`/dev/graphics`、DRM/KGSL sysfs；
5. Composer、Gralloc、Mapper HAL 的服务定义与 VINTF。

在获得崩溃栈和底层 GPU/DRM 状态前，不替换整套图形栈，不把 SurfaceFlinger 重启直接归因于 DRM 驱动。
