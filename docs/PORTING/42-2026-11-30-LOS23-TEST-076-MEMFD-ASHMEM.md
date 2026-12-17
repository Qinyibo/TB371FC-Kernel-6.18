# test-076 · memfd 的 ashmem 兼容接口

## 离线校验

075 中 `system_server` 进入 Java 启动流程。Android 16 打开 `sys.use_memfd` 后，在普通 memfd 上发出的 `ASHMEM_GET_SIZE` 仍失败，继而回退到缺失的 ashmem 设备。相同的直接探针在 075 复现了这一行为，并确认普通 tmpfs 文件返回 `ENOTTY`。[075 实机证据](../../evidence/los23/local-test-075-zygote-fd/) · [Android 16 兼容检测源码](https://android.googlesource.com/platform/system/core/+/android16-release/libcutils/ashmem-dev.cpp)

076 以 073 的 Linux stable 6.18.64 源树和有效配置为底。选用 ACK 的 C 兼容层，并对照官方 `android17-6.18` 的实现增加仅限真正 memfd 的入口检查、名称快照和实际长度复制、32 位文件 ID 大小转换。有效配置只增加 `CONFIG_MEMFD_ASHMEM_SHIM=y`。[ACK C 实现恢复提交](https://android.googlesource.com/kernel/common/+/adf38f38c84d55ceca37410417b7e0a72b47d08f) · [ACK 6.18 对照提交](https://android.googlesource.com/kernel/common/+/531718cea1e32dd7cc6c91731f0f6a07c8aae153)

## 已出内核 Image

48,101,384 字节。SHA-256 为 `33d8e027534187117990263e02d8c390c6f5895549ebdb0abe6b0a1985a983c5`。重新读回校验有效配置、Image、同次构建的三份模块及 `Module.symvers`。符号表包含 `memfd_ashmem_shim_ioctl`，`Module.symvers` 的 SHA-256 与 073 一致。[构建清单与证据](../../evidence/los23/local-test-076-memfd-ashmem/)

执行端目录为 `/var/tmp/tb371fc-los23-local-20261128/kernel-memfd-ashmem-r1/out/`。

## 已出 recovery 镜像

沿用 075 两阶段链路，生成 80,596,992 字节的 boot v2 `tb371fc-android16-firststage.img`，SHA-256 为 `fe63433fa7a3e487d84e1967afe5416dd015a02df3527205c3be76cd3aec78b2`。第二阶段 Image 与 076 构建一致，DTB、cmdline 和 TF 卡载荷与 075 一致。回读 DTB 的 TLMM 保留区为 `1c 4`，`wakeup-parent` 与 PDC 的 phandle 均为 `76`。镜像位于执行端 `outputs/tb371fc-linux618-android16/local-test-076-memfd-ashmem/`。[封装校验清单](../../evidence/los23/local-test-076-memfd-ashmem/)

## 真机首轮

核对同机序列号、spinel、A 槽、解锁和原 TWRP 回退镜像后，仅刷 `recovery_a`。八核、六个 UFS LUN、97 个只读实体块节点、TF 卡载荷和认证 ADB 通过。现场在 Android 图形重放前看到屏幕闪一下，未看到动画。

ARM64 的直接探针退出码为 0，memfd 大小返回 4096，名称、文件 ID 和写封印通过。普通 tmpfs 仍返回 `ENOTTY`。在同次开机设置 `sys.use_memfd=true` 并重启 Zygote 后，两项 Android 缓冲区分配通过。117.81 秒读到新 Zygote PID 1560 和 system_server PID 1662，126.32 秒同一 PID 注册 Activity 服务。该次采样 Window 尚未注册，`sys.boot_completed` 为空。

随后 ADB 关闭，设备重新枚举为 R108，PMIC 记录 Hard Reset／cold boot 和 PS_HOLD。现有证据尚无法确定复位发起方。主机沿原串口交接回到同机 A 槽 Fastboot。[首轮实机证据](../../evidence/los23/local-test-076-memfd-ashmem/)

## 真机复跑

复用同一 recovery。再次通过 ARM64 memfd 探针和两项 Android 缓冲区分配。122.16 秒读到 `system_server` PID 1479，Activity 和 Window 均已注册，`sys.boot_completed` 仍为空。Android 日志记录首启 dexopt，包含并行启动的 `dex2oat32`。BootAnimation 已加载动画文件并访问 DRM 渲染节点，此次的物理画面未验收。

持续抓取的内核日志停在 125.281 秒。最后一条是原厂显示色彩服务再次启动，较早也观察到同一服务退出并重启。采集到的末段没有内核 panic 或 RCU stall。设备再次走 R108，PMIC 再次记录 Hard Reset／cold boot 和 PS_HOLD，主机回到同机 A 槽 Fastboot。此前残留 pstore 无记录。首启 dexopt 与复位时间接近，复位发起方待查。[复跑摘录与原始日志哈希](../../evidence/los23/local-test-076-memfd-ashmem-r2/)

## 限制单个 dex2oat 进程的线程数

第三轮复用同一 recovery，在重启 Zygote 前仅增加 `dalvik.vm.boot-dex2oat-threads=2`。板端 ART 日志确认首启任务以 `-j2` 启动，多个进程仍可并行运行。122.60 秒已注册 Activity 和 Window，`sys.boot_completed` 仍为空。最后一份看门狗采样在 122.54 秒，状态为 active，硬超时 30 秒，预超时 1 秒，驱动未提供剩余秒数。持续采集的内核日志停在 123.358 秒，随后再次记录 cold boot、Hard Reset 和 PS_HOLD，经 R108 回到同机 Fastboot。此轮未消除故障。[限线程真机证据](../../evidence/los23/local-test-076-memfd-ashmem-r3/) · [AOSP ART 配置说明](https://source.android.com/docs/core/runtime/configure/art-service)

## 延迟启动 Android 框架

第四轮仍用同一 recovery 和默认 ART 配置。图形重放之后等待 30 秒，在 122.83 秒打开 memfd 路径并重启 Zygote。Activity 在 139.80 秒已注册，随后日志记录 WindowManager 启动和首启 dexopt，内核采集停在 143.175 秒。故障随启动时序后移，超出了第二、三轮停住的 123 至 125 秒区间。

watchdog tracepoint 在 96.642 至 136.642 秒记录五次成功 ping，间隔约 10 秒。Android USB 在抓取停止后才消失，平板再由 R108 回到同机 Fastboot。现有 trace 在 ADB 上采集，无法确认断流后是否还有 ping，也未记录触发 reset 的事件。[延迟对照与 watchdog trace](../../evidence/los23/local-test-076-memfd-ashmem-r4/)

## 暂时跳过首次应用预编译

第五轮在重启 Zygote 前将 `pm.dexopt.first-boot` 从 `verify` 改成 `skip`，同一 recovery、图形配置和其余启动参数照旧。Android 日志捕获到 `UpdatePackagesIfNeeded` 在 588 ms 内结束，没有捕获首启原因下 `artd` 启动 `dex2oat` 的记录。Activity 和 Window 已注册，框架继续到 `StartAudioService`，之后中断。最后一个捕获到的 watchdog ping 为 129.354 秒，`sys.boot_completed` 未出现。PMIC 重报 Hard Reset／cold boot，主机经 R108 回到同机 Fastboot。首启预编译并非复位发生的必要条件。[跳过预编译的真机证据](../../evidence/los23/local-test-076-memfd-ashmem-r5/) · [Android 16 ART skip 处理](https://android.googlesource.com/platform/art/+/refs/heads/android16-release/libartservice/service/java/com/android/server/art/Dexopter.java)

第六轮以 NDK r30 ARMv7 Android 36 编译同一探针，板端比对 SHA 后运行。32 位的 memfd 大小、名称、文件 ID、写封印与普通 tmpfs 拒绝均通过。Android 复现到 `StartAudioService`，触发的进程采样未返回栈。内核最后一条在 128.885 秒报告 `dpu_encoder_frame_done_timeout`，随后设备再次回到 Fastboot。单次 DPU 超时尚不足以归因。[ARMv7 探针、DPU 与复位证据](../../evidence/los23/local-test-076-memfd-ashmem-r6/)

## 关闭启动动画的对照

第七轮在同一 ART 对照上关闭启动动画，保留 SurfaceFlinger、开源 Composer、Mesa 和线性缓冲区。136.40 秒仍可通过 ADB 核对 `bootanim=stopped`，Activity、Window、Allocator 和 Composer 均已注册，`sys.boot_completed` 为空。Android 停在 `StartAudioService`，内核采集到 140.672 秒，未出现第六轮的 DPU 帧超时。设备再次经 R108 回到同机 Fastboot。下一轮改进进程采样，定位 AudioService 启动时的等待链。[关闭动画的真机证据](../../evidence/los23/local-test-076-memfd-ashmem-r7/) · [AOSP SurfaceFlinger 动画开关](https://android.googlesource.com/platform/frameworks/native/+/9bc251964d4369fe766079e0bd5a98cdde84f632)

第八轮复现同一阶段，并在 123.41 至 125.43 秒抓到四组进程快照。主线程 `system_server` 四次都位于同一地址的 futex 等待，原厂 32 位 `audio.service` 主线程位于 nanosleep，`audioserver` 主线程在 Binder ioctl。当前证据只覆盖各进程的主线程，等待对象与 Binder 对端尚未识别。ADB 回读 Binder 状态时关闭，设备再次经 R108 回到同机 Fastboot。[进程与复位证据](../../evidence/los23/local-test-076-memfd-ashmem-r8/)

## 真机确认音频等待链

第九轮的 Java 与 native 混合栈显示，`system_server` 在构造 `AudioDeviceInventory` 时通过 `AudioProductStrategy` 等待 `IAudioPolicyService`。同轮早期采样缺少 `media.audio_policy`，`/dev/snd` 不存在。[框架主线程实机证据](../../evidence/los23/local-test-076-memfd-ashmem-r9/)

第十轮抓到 `audioserver` 同步等待 HIDL 6.0 `openPrimaryDevice`。32 位原厂 HAL 的目标线程停在 `audio.primary.kona.so` 的 ALSA mixer 重试。后续日志记录 `adev_open` 失败并向 `audioserver` 返回 `-19`。这一段能解释早期等待，返回后音频服务注册与整机复位仍需单独判定。[原生调用栈与失败返回](../../evidence/los23/local-test-076-memfd-ashmem-r10/)

## 同一镜像验证音频及背光

复用 076 recovery，保持 TF 卡 vendor 与真机 UFS 只读。将 vendor 自带 ARM32 `audio.primary.default.so` 单文件 bind 到 Kona 的原路径，两个路径的设备号与 inode 一致，HAL PID 3417 的映射吻合。153.77 秒 `media.audio_flinger` 与 `media.audio_policy` 都已注册。Android 后续多次完成 `StartAudioService`，首个记录耗时 125 ms。Sound Trigger 随原厂 primary 停用，外放未测。

同轮 `system_server` 的下一条致命异常出现在 PhotonicModulator。strace 显示 QTI Lights 尝试打开 `/sys/class/backlight/panel0-backlight/brightness` 返回 ENOENT，真机 KTZ8866 节点为 `5-0011`，最大值 2047。332.11 秒临时映射到同一个 sysfs inode 后，异常改为 EACCES。对实际节点将 0644 root:root 调成 0664 root:system 后，Android 写入值变为 102，`actual_brightness` 也为 102。用户目视待确认。

框架随后在启动阶段 500 报 `PersistentDataBlockService init timeout`，其配置指向缺失的试验环境路径。连续看门狗 trace 最后观测到 497.214 秒成功 ping，之后 USB 断联并经 R108 到同机 Fastboot。相对于原厂音频轮，录得更长存活时间，复位触发源仍未确认。[音频、背光、PDB 与回退证据](../../evidence/los23/local-test-076-audio-stub/)

### 隔离试验通过 Phase 500

继续复用 076，保留音频和背光对照。第一轮的持久数据块路径指向试验 RAM 文件，但 Linux 拒绝 system 用户打开 loop 节点。第二轮仅给该易失 loop 节点授予 `0660 root:system`。PID 1904 在 0 ms 内完成 `PersistentDataBlockService` 的 Phase 500 回调，ActivityManager 进入 ready，完成 Phase 550 并启动 SystemUI 进程。尚未出现 `sys.boot_completed=1`。最后捕获的成功 ping 在 131.810 秒，内核流持续到 139.095 秒，设备随后回到同机 Fastboot。实体 UFS 保持只读。[初轮权限故障](../../evidence/los23/local-test-076-desktop-fixtures/) · [权限复验与 USB 事件](../../evidence/los23/local-test-076-desktop-fixtures-r2/)

第三轮使用相同的对照配置，采集改用实际占有该 USB 接口的 ADB 端口 5037。RAM 对照在 132 秒就绪，等待 35 秒后于 167.73 秒启用 memfd 并重启 Zygote。新 PID 4332 同样在 0 ms 完成持久数据块的 Phase 500 回调，188.183 秒进入 ActivityManager ready，完成 Phase 550。187.007 秒仍有成功喂狗，内核流的最后一条在 189.576 秒，密集重复的日志是原厂指纹服务的启动请求失败。之后 USB 消失并经 R108 回到同机 Fastboot，桌面尚未通过。两轮故障都出现在框架越过 Phase 550 后，内核 uptime 不同。指纹服务刷屏与复位的因果关系仍待验证。[延迟复验实机证据](../../evidence/los23/local-test-076-desktop-fixtures-r3/)

### 指纹声明单变量对照

仍复用 076 recovery，保留图形、音频、背光和隔离 RAM 配置。仅用易失 bind mount 将 vendor 的指纹 feature XML 换成 Android 16 `SystemConfig` 支持的 `unavailable-feature`。167.31 秒启动框架后，PackageManager 实测 `has-feature` 返回 false。采集窗口内 `StartFingerprintSensor` 从两条变为零条，`ctl.interface_start` 指纹错误从 6,113 条变为零条。PID 5042 同样完成 Phase 500、启动 SystemUI、完成 Phase 550，随后再次失联。最后捕获成功 ping 在 189.199 秒，内核流持续至 193.305 秒，设备经 R108 回同机 Fastboot。指纹启动重试的日志洪峰可以排除为本轮复位的必要条件，尚未看到 `sys.boot_completed=1`。[对照证据](../../evidence/los23/local-test-076-fingerprint-absent/) · [Android 16 SystemConfig](https://android.googlesource.com/platform/frameworks/base/+/refs/heads/android16-release/services/core/java/com/android/server/SystemConfig.java) · [Android 16 SystemServer](https://android.googlesource.com/platform/frameworks/base/+/refs/heads/android16-release/services/java/com/android/server/SystemServer.java)

### 低控制台日志级别下越过 Phase 600

保留同一隔离 guest 配置，运行时将控制台日志级别读回为 4，继续通过 ADB 收集 `/dev/kmsg`。因 ADB 接入端口从 5037 转为 5038，自动启动脚本的级别核验退出后改用 `dmesg -n 4` 确认，再于 230.48 秒启动新 Zygote。本轮的启动时刻比指纹对照更晚。

PID 6311 完成 Phase 550 后启动 SystemUI，并在 86 ms 内完成 Phase 600。没有观测到 `sys.boot_completed=1`。249.824 秒仍成功喂狗，日志保存至 253.773 秒，随后 USB 断开，经 R108 回到同机 Fastboot。时序与控制台级别一同变化，因此本轮仅证明可以到达 Phase 600。[实机证据](../../evidence/los23/local-test-076-quiet-console/)

### Android 接管后的预超时对照

复用 076 recovery 和相同隔离 guest，把配置对齐到控制台级别 4、约 230 秒启动 Zygote。通过 Android 已打开的同一 watchdog 描述符设置预超时，读回从 1 秒变为 15 秒，硬超时一直为 30 秒；同时用私有 tracefs 实例监听 `wdt_bark` IRQ 132。PID 8362 再次完成 Phase 550 和 Phase 600。250.659 秒最后一次观察到成功 ping，内核流止于 253.708 秒；之后 USB 断开，经 R108 回到同机 Fastboot。ADB 日志中没有看到预超时 IRQ 或 panic。由于该观察通道先失去响应，证据无法排除窗口之外的中断或复位。桌面仍待验证。[看门狗实机证据](../../evidence/los23/local-test-076-watchdog-pretimeout/)

### 正式 Lights 接入约束

当前 vendor 的 `android.hardware.lights-qti.xml` 声明 `android.hardware.light.ILights/default`，旧进程由 `vendor.light-qti` 启动。Android 16 源树冻结了 v1 和 v2，两版均声明 `setLightState(int id, HwLightState state)` 与 `getLights()`，后续按实际 vendor manifest 和框架接口需求选择版本。以 DT compatible `lenovo,tb371fc-ktz8866` 或驱动名 `tb371fc-ktz8866` 识别真实设备。校验 `max_brightness`，授权仅覆盖真实背光属性，分别验证 Unix 权限和 SELinux。临时路径映射只用于诊断。[AOSP AIDL v1](https://android.googlesource.com/platform/hardware/interfaces/+/refs/heads/android16-release/light/aidl/aidl_api/android.hardware.light/1/android/hardware/light/ILights.aidl) · [AOSP AIDL 构建版本](https://android.googlesource.com/platform/hardware/interfaces/+/refs/heads/android16-release/light/aidl/Android.bp) · [KTZ8866 驱动](../../host-work/staged/staged-tb371fc-ktz8866.c)

enforcing 下的图形策略需独立验证。
