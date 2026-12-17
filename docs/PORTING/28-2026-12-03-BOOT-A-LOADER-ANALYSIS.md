# boot_a 普通启动、机内挂载和 Android user-0

> **本文件在 2026-12-03 21:53 被 `test-207` 实测推翻过一次，22:40 又被 208/取证重写一次。**
> 当前版本的结论全部有实机日志、AOSP 16 源码和内核源码支撑；仍未定性的部分单独列在第 6 节。

## 1. 接手时的现场与本轮实际完成的动作

接手时平板处于约 30 秒一轮的重启循环（`recovery_a` 里是 `test-206.img`，与 `boot_a` 同镜像，
于是每次 `reboot into recovery` 都走到同一个 `init_user0_failed`），主机侧看不到 ADB / CDC / Fastboot。

本轮完成：

1. **人工进 Fastboot 后读回完整身份组**：`<DEVICE-SERIAL>` / `spinel` / `current-slot a` /
   `unlocked yes` / `is-userspace no` / 电池 3778 mV。**`slot-retry-count:a = 7`（已到上限）**，
   `slot-unbootable:a = no`。
2. **把 `recovery_a` 刷回同机原厂 TWRP**（104,857,600 字节，
   SHA-256 `2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7`），
   断开重启循环、恢复带 root ADB 的救援入口。
3. **`fastboot reboot recovery` 可用**：TWRP 正常启动，`adb shell` 为 root。
   这使后续任何一次失败启动都能自动回到 recovery，**不再需要人工按键进 Fastboot**。
4. 用 TWRP root ADB 完成只读取证（见第 3 节）。

## 2. test-207 的真实结论（更正上一版）

上一版（提交 `25e5d9a`）说「boot_a 失败在 UEFI 加载阶段，早于任何内核输出」。**这是错的。**
207 只写 `boot_a` = `test-206.img`（57,110,528 字节，
SHA-256 `fd1c7b398635f598555118f8897344be90b4106daeded12da36b23d04f71b08e`），
`fastboot reboot` 走普通启动，**16.4 秒后 CDC 枚举**，拿到 10,157 行完整内核日志。

关键日志（`D:/capture/test-207-boot-a-direct-206/device-r1/cdc.log`）：

```
TB371FC_ANDROID_STORAGE_RO disks=6 block_nodes=97
TB371FC-LINUX618-DIAG: TB371FC_NATIVE_FIRSTSTAGE_HANDOFF Android init with UFS read-only
init: [libfs_avb] Returning avb_handle with status: VerificationDisabled
init: Opening SELinux policy
init: Loading SELinux policy
```

→ **UEFI 成功加载了 ACK 6.18.65 内核**，Android init 用机内 UFS 起了第一阶段，
SELinux 策略加载完成（permissive）。加载阶段已通过。

失败点在 15.66 秒：

```
cutils: Failed to mkdir(/data/misc/vold/user_keys): No such file or directory
vold: Failed to prepare /data/misc/vold/user_keys: No such file or directory
vdc: Command: cryptfs init_user0 Failed: Status(-8, EX_SERVICE_SPECIFIC): '0: '
init: Exec service failed, status 25: Rebooting into recovery, reason: init_user0_failed
init: Could not reboot into recovery: Failed to set bootloader message: failed to open /dev/block/bootdevice/by-name/misc
init: InitFatalReboot: signal 6
reboot: Restarting system with command 'recovery'
```

## 3. 根因一：/metadata 从未挂载（已定性、已修复构建，未上机验证）

### 3.1 实机证据

同一个 `cdc.log` 里，**首阶段只挂上了 `/system`(dm-2) 与 `/vendor`(dm-4) 两个 EROFS 逻辑分区**，
没有任何 `/metadata` 的挂载尝试；随后第二阶段所有 `mkdir /metadata/...` 全部失败：

```
init: Command 'mkdir /metadata/vold' action=post-fs (/system/etc/init/hw/init.rc:645) took 0ms and failed: mkdir() failed on /metadata/vold: Read-only file system
init: Command 'mkdir /metadata/password_slots ...' ... Read-only file system
init: Command 'mkdir /metadata/bootstat ...' ... Read-only file system
init: Command 'mkdir /metadata/ota ...' ... Read-only file system
```

`/metadata` 只是只读 rootfs 上的一个空目录。于是 vold 无处存放 metadata 加密密钥：

```
vold: Failed to create /metadata/vold: Read-only file system
vold: read_key failed in mountFstab
vdc: Command: cryptfs mountFstab /dev/block/by-name/userdata /data false  Failed: Status(-8, EX_SERVICE_SPECIFIC)
```

### 3.2 为什么会缺：DT 里没有 `/firmware/android/fstab/metadata` 节点

AOSP 16 `init/first_stage_mount.cpp:246-252`：

```c
    // Mount /metadata before creating logical partitions, since we need to
    // know whether a snapshot merge is in progress.
    auto metadata_partition = std::find_if(fstab_.begin(), fstab_.end(), [](const auto& entry) {
        return entry.mount_point == "/metadata";
    });
    if (metadata_partition != fstab_.end()) {
        if (MountPartition(metadata_partition, true /* erase_same_mounts */)) { ... }
```

**首阶段只在 fstab 里存在 `mount_point == "/metadata"` 的条目时才挂载 /metadata。**
而首阶段的 fstab 来自设备树（`init: [libfstab] Using Android DT directory
/proc/device-tree/firmware/android/`）。

本仓库 `tools/ack-workflow/set-ufs-first-stage-fstab.sh` 第 20-25、34-37 行：

```bash
if [[ $# = 3 ]]; then
    metadata=$(awk '$1 !~ /^#/ && $2 == "/metadata" { print }' "$3")
    ...
    printf '%s\n' "$metadata" >> "$out/fstab.tb371fc"
    fdtput -c "$out/board.dtb" "$base/metadata"
fi
```

**第三个参数（native vendor fstab）才会把 /metadata 条目写进 DT。**

实际构建链路：`test-204`（→205→206）调用的是**两参数**形式：

```
test-204-direct-ack-native-init/build.sh:18:
bash "$repo/tools/ack-workflow/set-ufs-first-stage-fstab.sh" "$work/seed/dtb" "$work/ufs"
```

而 `test-185` 用的是三参数形式（带 `$dst/native.fstab.qcom`）。
⇒ **206/207 这条线上的 DT 从来就没有 `/firmware/android/fstab/metadata` 节点**，
首阶段自然不会去挂 `/metadata`。这与 3.1 的实机日志完全吻合。

### 3.3 修复：test-208

在 `test-206.img` 的 DTB 上**只加一个节点**（其余逐字节不变）：

```
+                metadata {
+                    fsmgr_flags = "wait,first_stage_mount";
+                    mnt_flags = "noatime,nosuid,nodev";
+                    type = "ext4";
+                    dev = "/dev/block/sda11";
+                };
```

TWRP 实测 `by-name/metadata -> /dev/block/sda11`。此证据仅用于确定物理分区，208
首阶段的 `/dev/block/sda11` 尚无成功挂载记录。

**注意 `parts` 属性不能加 `metadata`**：`first_stage_mount.cpp:782-783` 会对每个条目拼上槽后缀，
`metadata` 会变成 `metadata_a`；metadata 是不分槽的物理分区，uevent 名对不上，
`InitDevices` 空等 10 秒后返回 false，直接让首阶段 `DoCreateDevices()` 失败。

**209 源码复核**。AOSP 16 首阶段的设备枚举优先按 GPT `PARTNAME` 匹配。当前分区名是 `metadata`，因此正式 fstab 沿用 `/dev/block/by-name/metadata`，并省略 `slotselect`。208 使用 `/dev/block/sda11`，在该实现中需要实测证明能匹配，不宜将它当成正式默认值。metadata 从 fstab 加入冷插拔清单，不放进会自动拼接槽后缀的 vbmeta/parts。[AOSP BlockDevInitializer](https://raw.githubusercontent.com/aosp-mirror/platform_system_core/android-16.0.0_r1/init/block_dev_initializer.cpp)

### 3.4 test-208 构建与产物

WSL（Ubuntu-24.04，`/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg`）+ `fdtput`/`fdtdump`：

| 项 | 值 |
|---|---|
| 镜像 | `D:/capture/test-208-dtb-metadata-first-stage/test-208.img` |
| 大小 | 57,110,528 字节（与 206 相同） |
| SHA-256 | `d6a64d2f90c1095d1d191124ab8d7bdbbe1d45bc2d93bb02640171788ba579a2` |
| 相对 206 的差异 | **仅 DTB 新增 metadata 节点**（`fdtdump` 全量 diff：删除 0 行内容，新增 6 行内容） |
| kernel / ramdisk / cmdline | 与 206 逐字节一致（readback `cmp` 通过） |
| boot v2 头 | `dtb size: 115142`，`dtb address: 0x1f00000`，其余字段与 206 一致 |

## 4. 根因二：F2FS 缺少 SELinux 安全标签支持

207 两次都读到 F2FS checkpoint，随后立即出现 `SELinux: (dev sda15, type f2fs) has no security xattr handler`。两次 `mount(2)` 都以同一错误返回。Android bionic 将日志中的文案映射到 `EOPNOTSUPP`（95）。同轮出现的 25 是 `vdc` 进程退出状态。[bionic 错误文案表](https://raw.githubusercontent.com/aosp-mirror/platform_bionic/android-16.0.0_r1/libc/private/bionic_errdefs.h)

207 的 ACK 内核启用 `CONFIG_F2FS_FS_XATTR`，未启用 `CONFIG_F2FS_FS_SECURITY`。`fs/f2fs/xattr.c` 没有为该内核注册 security handler。`security/selinux/hooks.c` 的 `sb_check_xattr_support()` 在检查根 inode 的 `security.selinux` 时打印了与实机相同的警告，随后尝试 genfs 回退。207 无成功回退日志。应使用已有启用该选项的内核验证旧卷只读挂载，保留逐文件安全标签。

207 使用实体 UFS 只读保护。随后 `fsck.f2fs` 尝试更新 superblock 并以 255 退出。需要复测确定挂载成功后是否仍触发 fsck。旧卷解密、写入和 user-0 初始化另行验收。现在没有依据清 userdata。[209 交叉复核](../../evidence/android/ufs-native-209-cross-review.txt)

## 5. 本轮的新退化：A 槽普通启动完全起不来（**未定性**）

### 5.1 现象

* 刷入 `test-208.img` 后 `fastboot reboot`：30 秒后设备**停在 fastboot**，CDC 全程 0 字节。
* **对照实验**：把 `test-206.img`（与 207 实测能启动的镜像逐字节一致）刷回 `boot_a`
  再 `fastboot reboot`：**同样停在 fastboot，CDC 仍然 0 字节**。
  ⇒ **不是 208 的 DTB 改动造成的。**
* TWRP 下回读 `boot_a` 前 57,110,528 字节，SHA-256 =
  `fd1c7b398635f598555118f8897344be90b4106daeded12da36b23d04f71b08e`
  ⇒ **刷写确实落地，镜像与 207 完全一致。**
* `fastboot reboot recovery` → **TWRP 正常启动**（root ADB 可用）。
  ⇒ **bootloader 本身能引导镜像；坏的只是 A 槽的普通启动路径。**
* `fastboot getvar all` 与 207 时的快照**完全一致**（214 行，无新增/缺失变量）。
* `slot-retry-count:a` 从 7 变成 6 ⇒ **确实发生过一次启动尝试**，
  所以不能断定「bootloader 阶段就失败」；也可能是内核早期就死了，USB CDC 从未枚举。
* `devinfo` 的 `ANDROID-BOOT!` magic 完好；`logfs` 是空 FAT12；`logdump` 无法挂载
  ⇒ **没有 bootloader 崩溃日志可用**。

### 5.2 已排除

* 镜像内容：回读哈希与 207 一致（见 5.1）。
* DTB 尺寸上限：edk2 `QcomModulePkg/Library/BootLib/BootLinux.c` 的限制是
  `RamdiskLoadAddr - DeviceTreeLoadAddr ≥ fdt_totalsize`，即 0x1000000→0x1f00000 = 15 MiB，
  而 DTB 只有 115 KB，远在限内。
* bootloader 整体失效：`fastboot reboot recovery` 正常。

### 5.3 设备侧状态变化（与 207 相比只有这些）

1. `recovery_a`：test-206.img → 原厂 TWRP。
2. `boot_a`：test-206.img → test-208.img → test-206.img（回读哈希已验证）。
3. 槽位元数据被 `fastboot set_active b` → `set_active a` 改写过一次
   （`set_active` 本身**不会**清零 retry-count，实测两次都仍为 7；
   但切槽后重读变成 6，说明该 bootloader 的计数语义与 AOSP 不同，或计数由别处维护）。
4. `fastboot set_active` 是本轮唯一一次会**写入 bootloader 持久状态**的操作。

### 5.4 候选假设（按可疑度）

1. **`fastboot set_active` 改写的持久槽位/设备状态使 bootloader 不再进入 A 槽普通启动**
   （edk2 `DeviceInfoInit()` 会在 magic 不匹配时按策略重置持久状态；`SetRotAndBootState`
   / anti-rollback 状态也可能被改写）。可验证方向：读 `uefivarstore` / `devinfo` 全文，
   找 `BootReason`、`BootIntoRecovery`、slot info 等字段并与 207 之前的快照比对。
2. **USB 侧问题**：内核可能正常运行但 host 侧看不到 CDC（该项目历史上出现过 USB 通道卡死，
   `fastboot getvar` 全部超时）。此时「停在 fastboot」这一现象本身需要重新解释——
   fastboot 重新枚举也可能只是 host 侧重新识别到了 bootloader。
3. **`dtbo_a` overlay 应用失败**：cmdline 带 `androidboot.dtbo_idx=2`，
   edk2 会把 dtbo overlay 应用到追加 DTB 上再交给内核；
   `dtbo_a` 前 32 KiB 看起来完好（magic `d7b7ab1e`），但未做整体校验。
4. A 槽 retry-count 语义与耗尽判据未知，可能已消耗到某个阈值导致直接跳过 A 槽。

## 6. 需要交叉排查的两个问题（提请 Gemini 复核）

**问题 1：补齐 F2FS 安全属性后，验证旧卷挂载**

* 复现材料在 `D:/capture/test-207-boot-a-direct-206/device-r1/cdc.log`。
* 保持同一物理 userdata，仅验证已有 `CONFIG_F2FS_FS_SECURITY=y` 内核的只读挂载。分别记录首阶段 `/metadata`、vold 打开密钥以及 user-0 初始化的结果。

**问题 2：复现 A 槽普通启动退化**

* 209 只读核对了主、备 GPT、`misc` 和 `boot_a` 整分区摘要。A 槽 active、priority 3、retries 6、success 0、unbootable 0，与 Fastboot 快照相符。缺少 207 之前的 GPT 字节，切槽和普通启动退化的因果仍未验证。
* `misc` 三条记录是 AOSP Virtual A/B merge、kernel cmdline flags 和 misctrl。`boot_a` 尾部已逐段匹配 202、199 和零填充。可用相同 206 镜像补零至 96 MiB，作为尾部是否影响加载的独立对照。[209 只读原始结果](../../evidence/android/ufs-native-209-cross-review.txt) · [AOSP misc 布局](https://android.googlesource.com/platform/bootable/recovery/+/android16-qpr2-release/bootloader_message/include/bootloader_message/bootloader_message.h) · [Qualcomm GPT 槽位实现](https://android.googlesource.com/platform/hardware/qcom/bootctrl/+/8d5e2b337916fd8df3175f39e7b56e146a1f8ba3/boot_control.cpp)

## 7. 现场状态（写本文件时）

* 平板：<DEVICE-SERIAL> / spinel / A 槽 / unlocked，**当前停在 TWRP recovery（root ADB 在线）**，
  可随时 `adb reboot bootloader` 往返 Fastboot，**不再需要人工按键**。
* 机内：`boot_a` = `test-206.img`（回读哈希已验证，与 207 一致）、
  `recovery_a` = 原厂 TWRP（哈希已验证）、`system_a` / `vendor_a` = ACK 候选、
  `/metadata`(sda11) 与 `/data`(sda15) **未做任何写入**（sda15 保持原样以便复核 F2FS 挂载）。
* 槽位：`current-slot a`，`slot-retry-count:a = 6`，`slot-unbootable:a = no`，
  `slot-successful:a = no`。**每次 A 槽启动尝试都会消耗计数，需控制尝试次数。**
* 产物：`D:/capture/test-208-dtb-metadata-first-stage/test-208.img`
  （SHA-256 `d6a64d2f90c1095d1d191124ab8d7bdbbe1d45bc2d93bb02640171788ba579a2`）。
* 工作区：`<HOST-HOME>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification`，
  分支 `exp/ack156-hardware-qualification`。
* 205/206 留下的两处未提交改动（`tools/ack-workflow/set-ufs-first-stage-fstab.sh`、
  `tools/ack-workflow/ufs-android-boot.cmdline`）随本文件一并提交。

## 8. 仍成立的离线结论（与 207/208 无关）

* **boot v2 header 布局**与原厂 `boot_a` 逐字段一致
  （`page_size=4096`、`kernel_addr=0x8000`、`ramdisk_addr=0x01000000`、
  `second_addr=0`、`tags_addr=0x100`、`dtb_addr=0x1f00000`、
  `header_version=2`、`header_size=1660`）。
* **追加 DTB 位置**按 edk2 的
  `DtbOffset = page_size*(1+kernel页+ramdisk页+second页+recovery_dtbo页)` 计算，
  两份镜像该偏移处均为合法 `0xd00dfeed`。
* **arm64 Image 头**两份 `magic_64` 都在偏移 56 = `ARM\x64`，edk2 读到的
  `ImageSize` / `flags` 自洽（ACK：ImageSize=0x2ff0000、flags=0x0a）。
* **AVB**：两份 boot 镜像都没有 AVB footer，原厂那份同样没有却能启动。
* **UEFI 内核缓冲尺寸**已由算术排除：原厂需 `KernelSizeReserved` ≥ 64,301,568
  而 ACK 只需 ≥ 59,498,496，原厂能启动即证明保留区够大。
* **DTBO overlay**：196 换成空覆盖表后结果不变。
* **bootloader 是 UEFI/edk2**（`kernel:uefi`），`logfs`(8 MiB) / `logdump`(64 MiB)
  存在，但**不支持 fastboot fetch**；实测 `logfs` 是空 FAT12、`logdump` 无法挂载。
* **首阶段没有全量块设备冷插拔**：Android 16 的 `init/` 里搜不到 `Coldplug`，
  `BlockDevInitializer::InitDevices()` 只为 `devices` 集合里的分区建节点与 by-name 软链。
* **首阶段挂载不强制只读**：`first_stage_mount.cpp` 里没有 `MS_RDONLY`，
  读写由 fstab 条目自身的 `mnt_flags` 决定。
* 首阶段可按 fstab 的 `metadata` 标签回放 uevent 并建立 by-name 链接。正式配置使用分区名，避免依赖 Linux 盘符。
