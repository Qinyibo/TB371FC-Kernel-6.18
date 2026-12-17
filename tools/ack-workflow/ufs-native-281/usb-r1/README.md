# TB371FC · 281 USB UDC R1 协作者刷测包

**状态：离线验证，尚未在任何平板刷测。不是全量 ROM。**
这个包用于在已经成功启动 281 的测试机上，只切换 boot 做 USB A/B 对照。没有 281 匹配系统底座的机器，先停在刷前检查，不要当原厂升级包使用。

## 文件
- `test-281-usb-udc-r1-boot-a.img`：候选，只针对 `boot_a`。修正 Android vendor 运行时覆盖中的 UDC 值。
- `test-281-native-fast-persistent.img`：已实测的 281 boot 基线，用于返回 281，不是你的原厂回退件。
- `dtbo-274-entry2-for-281.img`：两个 boot 共用的、逐字节未改的 DTBO。已有 281 配套 DTBO 时不要再刷一次。文件名相似的 270 DTBO 不是同一件。
- `SHA256SUMS`：三个镜像的完整 SHA-256。Linux/WSL 解压后 `sha256sum -c SHA256SUMS`。Windows 可用 `Get-FileHash -Algorithm SHA256 *.img` 逐项比对。
- `AI-HANDOFF.md`：AI／开发者交接。 `source/`：离线构建方法，不包含签名密钥、设备凭据或任何设备写入工具。

## 刷前必须满足
1. 设备确认为 **TB371FC / spinel**，与已验收的 R108 ABL 及本机 DTBO 入口兼容；当前 A 槽、解锁，真实 bootloader Fastboot（`is-userspace: no`），连接稳定、电量充足。用 `fastboot getvar product`、`fastboot getvar current-slot`、`fastboot getvar unlocked`、`fastboot getvar is-userspace`、`fastboot getvar partition-size:boot_a` 只读检查；`boot_a` 必须为 100663296 B。工具不识别、设备身份或前置条件不确定就停。
2. 先用**自己的机子**验证原 recovery 能进、可从独立路径回真实 Fastboot，并备份并对读回校验 `boot_a`、`dtbo_a`、`recovery_a`。不要用别人的回退文件。先从同机可恢复的 281 baseline 取得亮屏启动结果，再替换单一变量。
3. 机器已有匹配的 Android 16/LineageOS 23 UFS system/vendor 和自己设备上 281 可打开的 FBE 测试卷。没有这套底座、不是专用测试机或还在用原厂数据卷，**不要直接刷**。这不是初次 FBE 初始化包。禁止套用别人的 `userdata/metadata`、测试 PIN、ADB 授权或密钥。
4. 此轮不写 `super`、`vbmeta*`、`userdata`、`metadata`、`recovery_a`、B 槽、ABL/XBL 或其他低级分区。已有配套 DTBO 就保持原样；缺配套 DTBO 先完成 281 基线和独立回退验证，别一次改两项。

## 单一变量刷测
前置都满足且确认本机 281 基线可回退后，只写候选 `boot_a`：
```text
fastboot flash boot_a test-281-usb-udc-r1-boot-a.img
fastboot reboot
```
亮屏等待至少 60 秒，记录 USB 新设备 VID/PID、`adb devices -l`，确认授权 ADB（不能只看 `sys.usb.state`）。有 Android shell 时读取 `getprop sys.usb.controller`、`getprop sys.usb.ffs.ready`、`ls /sys/class/udc`、`cat /config/usb_gadget/tb371fc-diag/UDC`，并记 `getprop sys.boot_completed`。成功后再做带线息屏/唤醒，最后单独做拔线冷启后插线，不混测。首次 ADB 授权使用开发者自己的主机并在平板上确认；严禁禁用认证。

失败或 USB/串口同掉：停止追加写入，先走已验证的物理/独立恢复通道。重新识别并确认是同一设备、真实 Fastboot 之后，仅回写**刷前在这台机备份的** `boot_a`；若本轮仅写了 boot，不碰 DTBO 和 recovery。进原 recovery 读回校验；不得因 Fastboot 找不到而继续试刷或抹数据。

## Windows 一键入口
使用已安装 Google Android SDK Platform-Tools 的 PowerShell，从解压目录运行 `.\Flash-USB-R1.ps1 -PreflightOnly`，按提示填序列号和本机独立 recovery 刚读出的三个备份路径。确认只读检查通过后，运行 `.\Flash-USB-R1.ps1`；输入跨检查的一次设备序列确认后，脚本只刷 boot_a 并重启。若任一门槛不成立（含电量字段无法识别），不写入；别删掉检查来强刷。确需自动化的 AI 可传入 `-Serial`、`-BaselineBootReadback`、`-BaselineDtboReadback`、`-RecoveryReadback`，仍需人确认。
