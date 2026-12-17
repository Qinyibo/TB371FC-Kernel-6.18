# Android 16 软件安全 HAL 真机候选

2026-11-28 北京时间。本轮接续[本机 Android 串口启动与 NCM 传输](30-2026-11-28-LOS23-LOCAL-CDC.md)。基线日志显示旧 vendor 的 qseecomd 等待 `/dev/qseecom`，keystore2 等待 HIDL Keymaster 4.0，vold 等待 `android.security.maintenance`。6.18.64 使用 C 版 `CONFIG_ANDROID_BINDER_IPC=y` 和 Binderfs。临时 `/data` 是 RAM loop ext4，挂载行只有 `noatime,nosuid,nodev latemount,wait`。

[DragonBoard RB5 的 Android 产品配置](https://android.googlesource.com/device/linaro/dragonboard/+/2d8664771db45e0e23f9a4aa9611da80760b6728/full.mk#158) 提供长期产品参考。首轮真机定位使用 Android 16 ARM64 SDK 随附的 C++ 软件 KeyMint 与软件 Gatekeeper APEX，保留其余 vendor 文件与现有 SELinux 策略。正式设备产品应从固定 AOSP/LineageOS 源码构建匹配的 HAL、VINTF 与策略。

## 构建输入

| 文件 | SHA-256 |
| --- | --- |
| 官方 SDK arm64-v8a Android 36 r02 的 `vendor.img` | `e4ee80db75e7d784c5d28320afc2f0eaa2a554e21f0f8c3c2d0df820148d5954` |
| 从 SDK 镜像 GPT 提取的 vendor ext4 | `9cbf19cdaddff880d3312a09f20518bbb2785cbcf942c5e236b13f468b3c085e` |
| SDK 软件 KeyMint 可执行文件 | `2417d1c7b147c4dd086e5d9a53110470ec48ef96d64f5c2cc2f1ba8757fbdd46` |
| SDK 软件 Gatekeeper APEX | `1a1ebb19a27b10738b776bd6a8b785b8cb07db4f3d5021556a8a8cf34ab01809` |
| 首轮重建的诊断 vendor EROFS | `4b8b923f54fb99959100fd47c29c14f13edc798552133563cb67d0eb6f30f007` |
| `soft-security-1/tb371fc-android16-firststage.img` | `1c82ce517afffd9000fb0877f749bc67e6a4550a6fb029b8b4112a29520be56d` |

软件 KeyMint 提供 KeyMint、SecureClock、SharedSecret 和远程配置接口的 VINTF 声明。SDK 动态库保存在仅该服务使用的目录。旧 QSEECom、Keymaster、Gatekeeper 共五个 init 文件，以及对应的旧 VINTF 声明从本轮 vendor 副本中移除。原 vendor 的 FCM level 5 和非目标 HAL 声明沿用。EROFS 检查通过，原有 vendor 策略和文件上下文的内容及标签与源文件一致。

## 复跑

[会话脚本目录](../../host-work/session-helpers/2026-11-28-codex/los23-local/) 含 SDK ZIP 定向读取、GPT 提取、vendor 封装和主机工具补丁。沿[本机交接](30-2026-11-28-LOS23-LOCAL-CDC.md)准备 system、vendor B 和临时 data 输入。用 `los23-read-sdk-vendor.py` 读取 SDK `vendor.img`，接着运行 `los23-extract-sdk-vendor.sh`，将其输出放到 ext4 构建根 `sdk-vendor-audit/vendor.ext4`。运行 `los23-soft-security-vendor.sh`，在 `TB371FC_ANDROID_TRANSPORT` 指定其 `soft-security-1/transport` 并以 `prepare-ncm` 和 `pack` 构建。Windows 端使用校验过的传输数据目录，运行主机工具的 `--ncm --security-probe`。真机首次验收读回 AIDL HAL 的服务状态、Android 安全维护服务、策略拒绝、ADB、Zygote 和 `sys.boot_completed`。

## 首轮真机结果

2026-11-28 北京时间 20:46 至 20:52，测试机 <DEVICE-SERIAL>（product spinel、A 槽 Fastboot）写入 `soft-security-1` recovery，并通过 USB NCM 传完三份镜像。板端校验通过：system 在 150.660 秒、vendor 在 186.573 秒、data 在 247.717 秒。随后 `TB371FC_NATIVE_WATCHDOG_RELEASED`，第一阶段 init 把 system 以只读 ext4、vendor 以 EROFS 挂上。

init 接着打开 SELinux 策略：没有 `/vendor/etc/selinux/precompiled_sepolicy`，开始现场编译，并跳过缺失的 `/system/etc/selinux/plat_sepolicy_genfs_202404.cil`。看门狗在 263.725 秒发出 pretimeout（相对 `WATCHDOG_RELEASED` 约 16 秒）。主机工具在策略编译完成、也未跑完 `--security-probe` 之前，确认设备已回到 bootloader Fastboot，并报错 `Returned to Fastboot without completing the Android console probe`。AIDL KeyMint / Gatekeeper 是否注册因此没有读回。

本轮原始串口摘录和哈希见[真机摘录](../../evidence/los23/2026-11-28-soft-security-1.txt)。线程在 20:53 记录了上述结果，20:56 因额度中断。下一轮应沿用同一份 vendor，并用 `TB371FC_KEEP_EARLY_WATCHDOG=1` 让早期进程继续喂看门狗，再确认策略能否完成、软件 HAL 能否注册。
