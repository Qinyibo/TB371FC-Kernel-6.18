# Android 16 + Linux 6.18 真机 ADB 候选输入

本轮核对现有启动链、镜像证据和内核配置。首个 Android 里程碑要求在 TB371FC 上通过 Android ADB shell 同时取得 Android 16、Linux 6.18.64 和预期只读挂载的证据。从 Linux 诊断串口报告可分辨 R108 与 6.18 两级，Android 候选仍需产出其自己的启动和 USB 日志。

## 已核对与缺件

| 环节 | 已有证据 | 首个候选仍需准备 |
| --- | --- | --- |
| R108 boot v2 与 kexec | R108 载入独立的 Image、DTB、initramfs 和命令行。Stage-1 校验 SHA-256，加载窗口为 `0xa4000000..0xae1fffff`。此前已在本机通过 CDC 取得 6.18 日志并由 PON 回到 Fastboot | 准备 Android 的 ARM64 ramdisk 和可审计命令行，固定 `androidboot.hardware`、槽位、bootconfig、板型和首阶段 fstab 路径。解包两级，核对恢复镜像的 100 MiB 容量及 kexec 段地址。完整 Android 分区镜像另找 RAM 传输或经授权的只读载体 |
| Android init、ueventd | 明确 AOSP Android 16 初始取证标签，见下方来源。现有 recovery 中 `/init` 是 Linux 诊断 init | 从同一次 AOSP 构建取得 ramdisk 的静态首阶段 `/init`、第二阶段 `init`、`ueventd`、启动 rc、设备权限、配套 linker/APEX 与 SELinux 策略，按产品产物的实际文件位置验证。记录 ueventd 何时发现 UFS 和目标逻辑分区 |
| fstab 与逻辑分区 | 本机真机已有 6 个 UFS LUN、稳定只读块设备访问。ColorOS R5/OriginOS iter35 归档 fstab 声明 A/B 的 system、system_ext、product、vendor、odm 为 ext4、AVB 与 first-stage mount，另外有 metadata 和加密 F2FS data | 采用配套 AOSP arm64 system/vendor 等镜像或专门生成的只读测试 super，固定 A 槽、logical 名称、liblp 元数据、AVB 链与镜像哈希。提前做 `lpdump`、`avbtool` 审计。为诊断使用临时数据空间，真机现有 userdata、metadata 和 super 不参与写入 |
| Binder 与首阶段内核配置 | 6.18 GPU 轮次解析出的配置已有 ext4、loop、tmpfs、BPF、CGROUP_BPF 和 ConfigFS FunctionFS。Binder IPC 尚未启用，DM 为模块，DM Verity、EROFS、F2FS、PSI、USERFAULTFD 关闭 | 准备独立 Android 配置片，启动前审计内建 Binder IPC/Binderfs、SELinux、Device Mapper 和 Verity，文件系统随实际镜像选择。核对 Binder 设备名和权限与 ueventd、`servicemanager` 一致。针对 AOSP bpfloader 与 6.18 的兼容性另做运行检查 |
| USB ADB 和挑战响应 | 单个 DWC3 UDC 的 USB2 CDC 已实测。当前配置启用 `CONFIG_USB_CONFIGFS_F_FS=y`，它选择底层 FunctionFS，单独的传统 FunctionFS gadget 未启用 | 固定 Android 产物中的 `adbd` 与 init rc，先测试板上 UDC 名称、挂载 `/dev/usb-ffs/adb`、`sys.usb.ffs.ready=1` 与绑定的时序。优先保留 R108 CDC 和 6.18 的回退门限，Android 阶段使用一个已验证的 gadget 组合，避免两个 gadget 竞争同一 UDC。预置受信主机公钥，私钥留本机 |

## 首轮验收

- 配套 AOSP Android 16 arm64 的源码清单和 ramdisk/system/vendor 产物尚缺。初始源码审计使用 `android-16.0.0_r1`，manifest 解引用提交为 `2e764235335a27ee8cc8efc16baef4c0f6a5b3fe`，system/core 为 `68be0c2c0006a0740d0b1809abe4717308f90d15`，ADB 为 `ce023afef190b0cea7f8939e9dd5ee3ee79b137b`。候选产物还需固定完整 `repo manifest -r` 和构建目标。[AOSP manifest](https://android.googlesource.com/platform/manifest/+/2e764235335a27ee8cc8efc16baef4c0f6a5b3fe/) · [first-stage mount](https://android.googlesource.com/platform/system/core/+/68be0c2c0006a0740d0b1809abe4717308f90d15/init/first_stage_mount.cpp) · [ConfigFS rc](https://android.googlesource.com/platform/system/core/+/68be0c2c0006a0740d0b1809abe4717308f90d15/rootdir/init.usb.configfs.rc) · [adbd](https://android.googlesource.com/platform/packages/modules/adb/+/ce023afef190b0cea7f8939e9dd5ee3ee79b137b/daemon/main.cpp)
- 真机从同一次启动保存 R108 handoff、6.18 启动标记、Android first-stage mount、ueventd、第二阶段 init、adbd FunctionFS 及一次回 Fastboot。主机在已授权的 ADB shell 取 `uname -r`、`getprop ro.build.version.sdk`（应为 36）、`getprop ro.boot.slot_suffix`、`/proc/self/mountinfo`、目标 dm 映射和 Binder 服务状态。挂载清单与打包清单逐项比对。
- ColorOS 16 + `android16-6.12` 的输入和结果留在 ACK 实验分支。其存储布局可从[历史镜像审核](../../evidence/android/2026-11-20-ack-build-inputs-boot-storage.md)比对。
