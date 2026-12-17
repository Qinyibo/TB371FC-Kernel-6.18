# AI-HANDOFF · TB371FC native UFS 281 USB UDC R1

## 指令
先读 README 和 SHA256SUMS。你是协作排障助手，这份交接不是操作授权。只读检查在前；需要写入、抹数据或改变设备安全状态，另外取得这台设备所有人的明确授权。不要把文件名里有 boot 就当通刷包。

## 证据分层
- BASELINE_DEVICE_VERIFIED：281 原始配对在项目机多次普通 A 槽启动（约 45–47 秒），实体 UFS 加密 F2FS、CE PIN 前后验证、认证 ADB、Tianma 双 DSI 枚举通过。Permissive/诊断版本。不要把 60/120 模式枚举当每个刷新率的物理实测。
- COLLABORATOR_PARTIAL：[05376fb](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/commit/05376fb95196288ec7557e93c423123e167fc770) 在另一个系统组合发现 Android 沿用 4.19 的 `a600000.dwc3`，6.18 实际是 `a600000.usb`。手动绑定成功，采集靠无线 ADB；其冷启动的有线调试尚未验收。其 boot、vendor、DTBO 与 281 不可互换；不采用它的整写 super/禁用 vbmeta。
- CANDIDATE_OFFLINE_ONLY：R1 基于已经真机验过 SHA 为 `ae16dbeccdcb928a4f616fd91e0a7a62013e5fe77374b77d7464998005e2d112` 的 281。内核、嵌入 DTB、header 命令行、boot 容量、第一阶段 init、fstab、存储 guard、配套 DTBO 不变。只在 boot 内只读 vendor 覆盖层加入与已知 donor 匹配的 `etc/init/hw/init.target.rc` 的变体，把两个普通开机的 `vendor.usb.controller` 赋值（包括 persistent default 的覆盖动作）固定到 `a600000.usb`。充电模式以及现有 FunctionFS、adbd、授权规则不变。未执行任何真机写入。
- OPEN_SEPARATE_ISSUE：团队曾观察到第二次熄屏后 USB ADB 与 CDC 双断；无明确 suspend 标记、panic 或可靠重枚举，不能把这类已枚举后掉线当成 UDC 名写错，也不能认定本包已修。实验机最近一次音频试验回退未被独立读回确认，与第三方测试机分开记录。ADSP PAS 固件查找 `-ENOENT`、四扬声器出声、SELinux Enforcing 也不在本包验收范围。

## 先验核对
- 基线参考：[281 实机记录](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/blob/c9ab7164817ee24c2c6db39209a3cbbbabb455bb/evidence/android/ufs-native-276-physical-fbe.md)。配套 DTBO SHA-256 `c1000d95b0177df0f52b93a941352b42a6aaf6c8c64c2b4653778ac26cedd372`。
- 192 已安装参考的 system_a 前缀 1,735,544,832 B、SHA-256 `688c8152d360d0895142d538e83107a4445abfefacc57ef1df8eff0ecddfa4c9`；vendor_a 前缀 541,409,280 B、SHA-256 `f0aa7f96c915b6d01731d05f4722cba157a06dbbb1970550b9fb24b7b1886c76`。这些是构建来源/历史安装参考，不是第三方机器的整分区验证。旧 system 发现实验 ADB 授权，故未打包传播；第三方如未具备兼容底座，需要单独准备无原有授权的可验证系统和本机 FBE，不能复制旧实验凭据。
- 验收不要用仅仅 `sys.usb.state=adb` 判通过。实际 `a600000.usb`、gadget UDC、主机 VID/PID、认证 ADB 四者要能对上。

## 下一轮证据（按顺序）
1. 保存本机回退件并完成只读检查；无法进独立恢复或基线未知就停止。
2. 同机同线同口先跑 281 baseline，再只换 R1 boot；在亮屏状态测 3 次。记录每轮 boot ID、开机完成时间、是否持续可见 USB、属性和认证 ADB。若两次都不能定位，汇报最后成功阶段及原始错误，别试额外分区。
3. 亮屏通过后，再做同一次 boot 的熄屏唤醒对照；最后拔线冷启单独做。失败保留 PnP/USB 与可得的 pstore 日志。请只回传脱敏证据，不要把个人密钥、PIN、序列号、私有网段、设备数据或原始用户卷推上 GitHub。

## 可复现环境
- Windows 主机的 WSL2/Linux，root；需要 Python 3、gzip、GNU cpio/coreutils、util-linux（mount/loop/overlay）、attr（getfattr/setfattr）及 erofs-utils（mkfs.erofs/fsck.erofs）。原 initramfs 的 gen_init_cpio SHA-256 见 281 上一级 README 或 rebuild-281.sh。
- 使用此分支 checkout 内的 tools/ack-workflow/repack-initramfs.py。离线构建入口是 source/build-usb-r1.sh，传入 281 baseline boot、精确 186 vendor 构建输入、gen_init_cpio、完整仓库路径、输出文件。脚本核对输入、原目标 RC 和原 EROFS 的 SHA，保留 RC SELinux 标签/权限，不读写设备。直接刷测已打包候选不需要重新构建。
- 原始 281 使用 ACK 6.18.65 的 test-251 Image 和屏幕延迟已去除的 277 命令行，继承 276 normal 实体 FBE 和 280 之后的 FunctionFS 延迟绑定。关机充电的 vendor action 没改。已离线确认 79 个 cpio 路径中只有 vendor-overlay.erofs 内容变动；把新覆盖层以只读 OverlayFS 叠在该 vendor 上，原 init.qcom.rc 的 import 命中新的 init.target.rc。不得把离线验证写成真机验证。
