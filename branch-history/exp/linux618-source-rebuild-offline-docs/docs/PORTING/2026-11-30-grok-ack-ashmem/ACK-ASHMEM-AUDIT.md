> **仅供参考：** 这些只是离线资料，由 Grok 整理/执行，仅供参考。不代表真机验收结论，也不是 Codex 的执行结果，不能当作已在平板上核实的结论。

# test-076 memfd／ashmem 兼容补丁离线审计



审计对象：Lenovo TB371FC（spinel / SM8250），当前运行 Linux stable 6.18.64 + Android 16 / LineageOS 23 GSI。Android 16 用户态作为固定对照，本报告不建议改用户态。离线范围只读了工作区、075 日志、WSL 073／076 内核树和官方源码；未操作平板、ADB、Fastboot、串口或 USB，未改主工作区，未占用或启动编译，未执行 git 提交或推送。

对照树：

- 工作区补丁／脚本／探针：`C:\Users\Administrator\Documents\Codex\2026-11-28\new-chat-4\work\TB371FC-continue\host-work\session-helpers\2026-11-28-codex\los23-local\`（`los23-ack-memfd-ashmem.patch`、`los23-build-memfd-ashmem.sh`、`los23-memfd-ashmem-probe.c`）
- 073 基线源码：`/var/tmp/tb371fc-los23-local-20261128/kernel-system-dma-heap-r3/source`（`Makefile` 第 2–4 行：`VERSION = 6`、`PATCHLEVEL = 18`、`SUBLEVEL = 64`；该目录无 `.git`，基线提交 SHA 待确认）
- 073 有效配置：`/var/tmp/tb371fc-los23-local-20261128/kernel-system-dma-heap-r3/out/.config`（mtime 2026-11-29 21:38:03 Asia/Shanghai）
- 076 独立构建：`/var/tmp/tb371fc-los23-local-20261128/kernel-memfd-ashmem-r1`（审计时无正在运行的 make；未触碰该目录中的构建）
- 官方 ACK 固定点：`kernel/common` 分支 `android17-6.18` 的 `531718cea1e32dd7cc6c91731f0f6a07c8aae153`。该 SHA 本身是 `ANDROID: iommu/vt-d: pKVM: increase PKVM_MAX_IOMMU_NUM`，用作分支钉扎／HEAD 快照，不是 memfd／ashmem 的实现提交。
- Android 16 libcutils：`platform/system/core` 的 `android16-release` / `libcutils/ashmem-dev.cpp`

---

## 结论

**1. 官方 ACK 在钉扎提交上是什么？**  
在 `531718cea1e32dd7cc6c91731f0f6a07c8aae153` 的树上，现行实现是 Rust：`drivers/staging/android/ashmem.rs` 的 `ashmem_memfd_ioctl()` / `ashmem_memfd_ioctl_inner()`，由 `mm/shmem.c` 的 `shmem_ashmem_ioctl()` 在确认 `SHMEM_FL_MEMFD` 后调用。`CONFIG_ASHMEM` 依赖 `SHMEM && RUST`。同树中不存在 `mm/memfd-ashmem-shim.c` 与 `mm/memfd-ashmem-shim.h`（对这两个路径请求 `?format=TEXT` 均返回 404）。较早的 `adf38f38c84d55ceca37410417b7e0a72b47d08f` 是“恢复 C 版 memfd-ashmem shim”（因为 `CONFIG_KASAN_SW_TAGS` 会关掉 `CONFIG_RUST` 进而关掉 `CONFIG_ASHMEM`），它与钉扎树上的 Rust 实现不是同一条代码路径。必须保留的后续约束（钉扎树中已具备）是：只对真正的 memfd 生效、`GET_NAME` 用 dentry 快照且只写实际名称加 NUL、32 位 `GET_FILE_ID` 写 32 位宽度、未知 ioctl 返回 `ENOTTY`。

仅设置 `sys.use_memfd=true` 不能通过，因为 Android 16 libcutils 在属性为 true 之后，仍要用 `ASHMEM_GET_SIZE` 探针确认内核兼容层；失败就会缓存为“无 memfd 支持”，并回退到不存在的 ashmem 设备。075 日志已经对上这条路径。

**2. 076 回移有没有实际风险？现在能不能测？**  
**可以测，而且不必先改补丁。** 076 把 C shim 作为可选的 `CONFIG_MEMFD_ASHMEM_SHIM` 回移到 stable 6.18.64，语义上覆盖了上述必须保留的约束。独立构建已完成：`config.diff` 只有 `+MEMFD_ASHMEM_SHIM y`，`out/arch/arm64/boot/Image` 和 `android-image.sha256` 已在 2026-11-30 00:29:38–00:29:47（Asia/Shanghai）生成，`System.map` 中有 `memfd_ashmem_shim_ioctl`。未发现会阻断本次编译、或按现有配置阻断桌面启动／LSM ioctl 检查的补丁缺陷。最需要在真机上验证的是：新 Zygote 进程里 `sys.use_memfd=true`，以及探针与 `ApplicationSharedMemory.create` 是否一起过关。

**3. 下一轮怎么验、要不要改切 ACK 分支？**  
把“内核探针通过”和“Android 启动通过”分成两套验收，见下方判定表。当前应继续 076 的小范围回移，**没有证据值得提前切独立的 ACK 6.18 分支**。本项目是 Linux stable 6.18.64，有效配置没有 `CONFIG_RUST=y` 也没有 `CONFIG_ASHMEM`；官方钉扎树的兼容层依赖 Rust ashmem。为这一处 ioctl 去切 ACK，范围远大于 076。

---

## 挡上机

**没有必须先改补丁再上机的问题。** 依据如下。

### 构建已完成，编译不是阻塞项

`los23-build-memfd-ashmem.sh` 先把 073 源码 hardlink 到独立目录，覆盖被改文件后打补丁，复制 `.config` 并 `--enable MEMFD_ASHMEM_SHIM`，要求 `diffconfig` 只出现 `+MEMFD_ASHMEM_SHIM y`，再编译 `mm/memfd.o`、`mm/memfd-ashmem-shim.o`、`mm/shmem.o` 和 `Image`。审计时：

- 无匹配 `kernel-memfd-ashmem` / `los23-build-memfd` 的进程。
- `/var/tmp/tb371fc-los23-local-20261128/kernel-memfd-ashmem-r1/config.diff` 内容就是 `+MEMFD_ASHMEM_SHIM y`。
- 076 `out/.config` 有 `CONFIG_MEMFD_ASHMEM_SHIM=y`（约第 1072 行），同时保留 `CONFIG_MEMFD_CREATE=y`、`CONFIG_TMPFS=y`、`CONFIG_SHMEM=y`、`CONFIG_COMPAT=y`、`CONFIG_SECURITY=y`。
- `out/mm/memfd-ashmem-shim.o`、`memfd.o`、`shmem.o` 已生成。
- `grep -w memfd_ashmem_shim_ioctl out/System.map` 输出：`ffff80008040ca60 T memfd_ashmem_shim_ioctl`。
- `out/android-image.sha256`：

```
79cd25e8262b825e342e542fd8aa2bb7a8c7527bee2d8b80a634d7ecd215c886  .config
33d8e027534187117990263e02d8c390c6f5895549ebdb0abe6b0a1985a983c5  arch/arm64/boot/Image
```

`Image` 大小 48101384 字节，mtime 2026-11-30 00:29:38 Asia/Shanghai。脚本末尾才会写该 sha256，说明这次独立构建已经走完，而不是停在半截。本审计只读、未启动或干扰编译。

073／076 有效配置中均为 `CONFIG_RUSTC_VERSION=0`，没有 `CONFIG_RUST=y`，也没有 `CONFIG_ASHMEM`。这与“用 C shim、而不是官方 Rust ashmem”的选择一致。

### 逐项对照：官方必须保留的约束，076 已经具备

| 约束 | 官方钉扎树 `531718cea1e32…` | 076 已应用源码 | 结论 |
| --- | --- | --- | --- |
| 只对真正的 memfd 生效 | `mm/memfd.c` `alloc_file()` 第 479–480 行：非 `MFD_HUGETLB` 时置 `SHMEM_FL_MEMFD`。`mm/shmem.c` `shmem_ashmem_ioctl()` 第 5298–5302 行：无该标志则 `-ENOTTY`，否则调用 `ashmem_memfd_ioctl()` | `mm/memfd.c` 第 477–478 行：仅在 `CONFIG_MEMFD_ASHMEM_SHIM` 且非 `MFD_HUGETLB` 时置位。`memfd_ashmem_shim_ioctl()`／`memfd_ashmem_shim_compat_ioctl()` 第 112–113、192–193 行：无标志则 `-ENOTTY` | 通过。标记只在 `memfd_create()` 的 shmem 创建路径设置 |
| 普通 tmpfs 拒绝 | 同上，缺少 `SHMEM_FL_MEMFD` 即 `ENOTTY` | 同上；ioctl 挂在 `shmem_file_operations`（第 5301–5306 行，且位于 `CONFIG_TMPFS` 内），但入口先查标志 | 通过。与探针“期望 errno=25（ENOTTY）”一致 |
| `GET_NAME` 长度与 NUL | `ashmem.rs` `ashmem_memfd_ioctl_inner()` 第 594–609 行：`DentryNameSnapshot`，去掉 `memfd:` 前缀，只写入名称加 NUL（`write_slice(&local_name[..=len])`） | `get_name()` 第 25–41 行：`take_dentry_name_snapshot()`，去掉前缀，仅在 `strlen+1 <= ASHMEM_NAME_LEN` 时 `copy_to_user` 实际长度 | 通过。探针用 `0xa5` 填充并检查名称后一字节未被覆盖，与这种“只写实际名称+NUL”的实现相符 |
| 32 位 `GET_FILE_ID` 宽度 | `drivers/staging/android/ashmem.h` 第 31 行定义 `COMPAT_ASHMEM_GET_FILE_ID`（`compat_uptr_t`，4 字节）。`ashmem.rs` 第 560–568 行把 inode 写成 `u32` | 内部头用 `compat_ulong_t` 定义同一 ioctl 编号（同为 4 字节）。`memfd_ashmem_shim_compat_ioctl()` 第 194–197 行：`put_user` 写入 `compat_ulong_t`，不是 64 位 `unsigned long` | 通过。原生 64 位路径写 `sizeof(unsigned long)`（第 177–182 行），与探针的 `unsigned long file_id` 一致 |
| `SET_PROT_MASK` 只收紧写权限 | `ashmem.rs` 第 619–643 行：强制保留 `PROT_READ\|PROT_EXEC`；不能把写权限加回去；去掉写权限时只加 `F_SEAL_FUTURE_WRITE` | `set_prot_mask()` 第 59–92 行：同样强制保留读写/执行中的读和执行，`(curr_prot & prot) != prot` 则 `-EINVAL`，去写时只加 `F_SEAL_FUTURE_WRITE` | 通过 |
| 未知 ioctl 返回 `ENOTTY` | 后续修正 `20bf5f5313ad005e56ef3b1f81ac4e24c93499dc` 明确要求；钉扎树 `ashmem.rs` 第 683 行 `_ => Err(ENOTTY)` | `memfd_ashmem_shim_ioctl()` 第 109 行 `ret = -ENOTTY`，`switch` 无匹配则保持该值 | 通过 |
| ioctl 仍走现有 LSM | Rust 处理函数同样经 `shmem_file_operations` 进入 | 073 源码 `fs/ioctl.c` 在派发 `unlocked_ioctl`／`compat_ioctl` 之前先调用 `security_file_ioctl()`（约第 591 行）和 `security_file_ioctl_compat()`（约第 647 行）。076 只是给已有 fops 增加处理函数，没有另开入口 | 通过 |

`GET_SIZE` 对 memfd 返回 `i_size_read()`（076 第 141–142 行；官方 `ashmem.rs` 第 611–617 行）。这正是 libcutils 检测所需的接口，也是 075 失败点。

### 075 已经证明：缺的就是这层 ioctl，不是 memfd 本身

设备 logcat 时间未同步壁钟，以下为日志内时间。

`local-test-075-zygote-fd-host/framework-targeted.txt`：

```
01-01 00:01:47.447  I SystemServer: Entered the Android system server!
01-01 00:01:48.258  E AndroidRuntime: *** FATAL EXCEPTION IN SYSTEM PROCESS: main
01-01 00:01:48.258  E AndroidRuntime: java.lang.RuntimeException: Failed to create ashmem: No such file or directory
01-01 00:01:48.258    at com.android.internal.os.ApplicationSharedMemory.nativeCreate(Native Method)
01-01 00:01:48.258    at com.android.internal.os.ApplicationSharedMemory.create(ApplicationSharedMemory.java:92)
```

交接文档 `docs/PORTING/41-2026-11-30-LOS23-TEST-075-ZYGOTE-FD.md` 记载：Zygote 已能派生 `system_server`，随后在创建共享内存时退出；`sys.boot_completed` 为空。开启 `sys.use_memfd=true` 并重启 Zygote 后，`memfd-ashmem-ioctl.txt` 仍为：

```
01-01 00:06:20.883  E ashmem  : ioctl(ASHMEM_GET_SIZE): -1 != buf_size: 4096 , no ashmem-memfd compat support
01-01 00:06:20.884  E ashmem  : Unable to open ashmem device: No such file or directory
```

同机探针 `ashmem-probe-result.txt`：

```
memfd size=-1 expected=4096
memfd name ioctl=-1 exact_nul_termination=0
memfd file ID ioctl=-1 matches_inode=0
memfd protection old=-1 set=-1 new=-1 seal=0
ordinary tmpfs size ioctl=-1 errno=25 expected=25
probe_status=1
```

这说明：普通 tmpfs 在 075 内核上已是 `ENOTTY`；memfd 的 `memfd_create`／封口／`ftruncate` 能用（否则 libcutils 会先打出 `memfd_create failed` 或 `fcntl(F_ADD_SEALS) failed`）；缺的就是 ashmem ioctl 兼容层。076 正是补这一层。默认属性为 false 时，libcutils 根本不会发 ioctl，直接打开不存在的 ashmem 设备，于是出现 `Failed to create ashmem: No such file or directory`。属性改为 true 后，检测才走到 ioctl，然后仍回退到同一设备路径。

---

## 上机后复核

这些不是挡上机的补丁缺陷，但会决定 076 能不能被判成“启动通过”，以及后续 enforcing 时要看什么。

1. **必须在新的 Zygote／system_server 进程里让 `sys.use_memfd=true`。**  
   Android 16 `ashmem-dev.cpp` 的 `has_memfd_support()`（第 154–156 行）用 `static bool memfd_supported = __has_memfd_support()` 做一次性缓存。只改属性、不重启已缓存结果的进程，检测不会重跑。属性名是 `sys.use_memfd`，不是 `persist.sys.use_memfd`。默认值为 false（第 68–75、109–114 行）。建议：刷入 076 后先跑内核探针；Android 侧在 Zygote 启动前或重启 Zygote／整机后确认该属性为 true，再看 framework 日志。

2. **内核探针通过 ≠ Android 启动通过。**  
   libcutils 检测只要求 `ASHMEM_GET_SIZE` 返回页大小。即便这项过了，`system_server` 仍可能在后续服务上失败。`sys.boot_completed=1`、activity／window 服务和桌面仍要单独看。075 已确认 Mesa Freedreno FD650、关闭 minigbm UBWC 后启动动画正常，但桌面未验证。

3. **32 位 `GET_FILE_ID` 在本 GSI 上可能走不到。**  
   有效配置有 `CONFIG_COMPAT=y`，补丁也实现了 32 位写入宽度。但 075 的 `memfd-framework-log.txt` 中 Zygote 选项为 `--cpu-abilist=arm64-v8a`。当前用户态很可能没有 32 位进程。若以后出现 32 位程序，再专门打 `COMPAT_ASHMEM_GET_FILE_ID`。076 用 `compat_ulong_t` 定义该命令，官方钉扎树用 `compat_uptr_t`；在 arm64 compat 上二者都是 4 字节，ioctl 编号按 size 计算应相同，仍建议在出现 32 位进程时复核，不要当成已经在本机 GSI 上测过。

4. **`GET_NAME` 对超长名称的处理略有差别。**  
   官方 Rust 实现把名称截到 `ASHMEM_NAME_LEN-1`（`ashmem.rs` 第 600 行）。076 在 `len > ASHMEM_NAME_LEN` 时返回 `-EINVAL`（第 36–38 行）。真正的 memfd 名称上限是 `MFD_NAME_MAX_LEN`（`NAME_MAX - len("memfd:")`，073 `mm/memfd.c` 第 339–341 行一带），去掉前缀后加 NUL 仍 ≤ 256，这条差异不应被真实 memfd 打中。探针已按“只写实际名称+NUL”验收，保持该判据即可。

5. **`SHMEM_FL_MEMFD` 的位值与 `VM_NOHUGEPAGE` 相同，但用在不同对象上。**  
   076／官方都把 `SHMEM_FL_MEMFD` 定义为 `0x40000000`（076 `include/linux/shmem_fs.h` 第 51 行；官方同宏在第 55–56 行）。073 `include/linux/mm.h` 第 328 行：`#define VM_NOHUGEPAGE 0x40000000`。`shmem_inode_info.flags` 在 073 `mm/shmem.c` 里只用于 `VM_NORESERVE`（第 3129 行初始化）和 `VM_LOCKED`（第 1603、2977–2985 行）；`VM_HUGEPAGE` 出现在 VMA 的 `vm_flags` 上，而不是 `info->flags`。官方 `shmem.c` 用法相同。因此当前不是功能冲突，但以后若有代码用 `info->flags & VM_NOHUGEPAGE` 做 inode 判断，需要一起看。不必为此挡 076。

6. **后续 SELinux enforcing。**  
   073／076 `.config`：`CONFIG_SECURITY_SELINUX=y`，但 `# CONFIG_DEFAULT_SECURITY_SELINUX is not set`、`CONFIG_DEFAULT_SECURITY_DAC=y`，`CONFIG_LSM="landlock,lockdown,yama,loadpin,safesetid,ipe,bpf"`。当前默认 LSM 列表里没有 selinux。ioctl 仍会走 `security_file_ioctl()`。等以后把 selinux 放进 LSM 并切 enforcing，再核对 memfd／tmpfs 上的 ashmem ioctl 是否需要策略，不要提前扩大 076 范围。

7. **compat 路径未对 PIN／UNPIN 的用户指针做 `compat_ptr()`。**  
   076 只对 `GET_NAME` 和 `GET_FILE_ID` 做了指针转换。官方 Rust 的 memfd 路径对 PIN 同样没有单独的 compat 指针处理。libcutils 在 memfd 路径上把 pin 做成空操作，不再发这些 ioctl（`ashmem-dev.cpp` `do_pin()` 第 365–366 行）。风险低，不挡上机。

---

## 迁移 ACK 时处理

**现在不要切独立的 ACK 6.18 分支。** 若将来整体迁移，再处理下面这些差异，而不是把它们提前带进 076。

1. **钉扎树上的实现是 Rust，不是 C shim。**  
   `531718cea1e32dd7cc6c91731f0f6a07c8aae153` 是 `android17-6.18` 的钉扎点（公开 Lore 记录也曾把它写作该分支 head），提交说明本身与 ashmem 无关。该树中：

   - `drivers/staging/android/Kconfig` 第 2–4 行：`config ASHMEM` 依赖 `SHMEM && RUST`。
   - `drivers/staging/android/Makefile` 第 4 行：`obj-$(CONFIG_ASHMEM) += ashmem.o ashmem_exports.o`。
   - `mm/shmem.c` 第 95–97、5297–5324 行在 `CONFIG_ASHMEM` 下挂 `shmem_ashmem_ioctl` → `ashmem_memfd_ioctl`。
   - `mm/memfd-ashmem-shim.c`／`.h` 不存在。

   当前 stable 6.18.64 树没有可用的 `CONFIG_ASHMEM`／`CONFIG_RUST=y`。切 ACK 等于引入 Rust 工具链、staging ashmem 和大量 ACK 差额，远超出“让 libcutils 的 `ASHMEM_GET_SIZE` 探针通过”。

2. **把 C shim 与 Rust 实现分开。**  
   `adf38f38c84d55ceca37410417b7e0a72b47d08f` 的说明是 Revert `36f28f93dabdfb0fc8f0e256ed849ff732390871`（“Remove the C version memfd-ashmem shim layer”）。原因是 `CONFIG_KASAN_SW_TAGS` 禁用 `CONFIG_RUST`，从而禁用 `CONFIG_ASHMEM`，需要 C 回退。076 采用 C 实现是合理的，但不要把 `531718cea1e32…` 误写成 C shim 的实现提交；该钉扎点上 C 文件已经不在树中。076 补丁标题写“C compatibility implementation from … adf38f38c84d”并“use dentry snapshots and compat-sized file IDs as in … 531718cea1e32”作为约束来源，这个区分是对的。

3. **钉扎树里的后续修正（Rust 路径，约束已反映在 076）。**  
   - `9b41e79f48c3`：`ANDROID: ashmem_rust: add memfd ioctls`（被下面一条 Fixes）。  
   - `194e7ecd0d4a3da3c2aefa906740e8af4083d2c1`：`ANDROID: ashmem: use dentry name snapshot in ASHMEM_GET_NAME`。说明里写明：非 memfd 的 tmpfs 不应进入该路径；为防御改用 dentry 快照。Bug: 498445098。  
   - `20bf5f5313ad005e56ef3b1f81ac4e24c93499dc`：`ANDROID: ashmem: Handle ASHMEM_GET_FILE_ID from 32-bit userspace programs`，并要求未知 memfd ioctl 返回 `ENOTTY`。Bug: 502308977。

   完整的 `android17-6.18` 文件级 `git log` 在本次官方 Gitiles 查询中多次返回 429，未能逐条枚举钉扎点之后是否还有更新的 C／Rust 修正。就已取到的提交和钉扎树源码看，076 已覆盖这几条必须保留的约束。若迁移 ACK，应以当时分支头的 Rust（或再次出现的 C 回退）为准，而不是继续叠加这份回移补丁。

4. **官方 `mm/Makefile` 仍有一行 `obj-$(CONFIG_MEMFD_ASHMEM_SHIM) += memfd-ashmem-shim.o`（约第 147 行），但同树 `mm/Kconfig` 中没有 `MEMFD_ASHMEM_SHIM`，对应 `.c` 也不存在。**  
   这是钉扎树上的残留，不是 076 的问题。若开启一个已不存在的 Kconfig 选项，官方树可能编不过。迁移时要清掉或恢复成一致状态。

5. **官方给所有非 hugetlb 的 memfd 无条件打 `SHMEM_FL_MEMFD`；076 仅在打开 shim 时打。**  
   对当前“可选回移、不引入 `/dev/ashmem`”的目标，076 更合适。切 ACK 后应改回官方的无条件标记，并让检查发生在 `shmem_ashmem_ioctl()` 包装函数里。

---

## 官方 libcutils 检测顺序（解释为什么只改属性不够）

来源：`android16-release` 的 `libcutils/ashmem-dev.cpp`。

`__has_memfd_support()`（第 100–151 行）顺序是：

1. `check_vendor_memfd_allowed()`：要求 `ro.treble.enabled` 为 true（第 91–96、101–103 行）。
2. `sys.use_memfd` 必须为 true，否则直接返回 false（第 109–114 行）。注释写明该属性在 Android 中默认 false（第 68–75 行）。
3. `memfd_create("test_android_memfd", MFD_CLOEXEC | MFD_ALLOW_SEALING)`。
4. `fcntl(F_ADD_SEALS, F_SEAL_FUTURE_WRITE)`。
5. `ftruncate(fd, getpagesize())`。
6. `ioctl(fd, ASHMEM_GET_SIZE, 0)` 的返回值必须等于页大小。否则打出 075 已经出现的错误串，并返回 false（第 140–148 行）：`ioctl(ASHMEM_GET_SIZE): %d != buf_size: %zd , no ashmem-memfd compat support`。
7. 结果被 `has_memfd_support()` 缓存（第 154–156 行）。

失败后，`ashmem_create_region()`（第 319 行起）走 `__ashmem_open()`，打开 `/dev/ashmem` + `boot_id`（第 159–168、171–181 行），失败日志为 `Unable to open ashmem device: %m`。这与 075 在设置属性并重启 Zygote 之后的两行日志完全一致。因此：属性只是开关；没有内核 ioctl 兼容层，检测仍会失败并回退到本机不存在的 ashmem 设备。用户态保持不变，076 只要让第 6 步返回 4096（本机页大小），libcutils 就会改走 memfd。

---

## 下一轮验收判定表

### A. 内核探针通过（先做，用已有 `los23-memfd-ashmem-probe.c`）

| 项 | 通过标准 | 075 基线（未通过） |
| --- | --- | --- |
| memfd `ASHMEM_GET_SIZE` | 返回值等于页大小（本机日志为 4096） | `memfd size=-1 expected=4096` |
| memfd `ASHMEM_GET_NAME` | ioctl 返回 0；写入的名称与创建名完全一致，含结尾 NUL；名称后一字节仍为填充值（只写实际名称+NUL，不整缓冲覆盖） | `name ioctl=-1 exact_nul_termination=0` |
| memfd `ASHMEM_GET_FILE_ID` | 返回 0，且与 `fstat().st_ino` 相等 | `file ID ioctl=-1 matches_inode=0` |
| 写保护 | `GET_PROT_MASK` 初始含 `PROT_WRITE`；`SET_PROT_MASK(PROT_READ)` 成功；之后不再含写权限；`F_GET_SEALS` 含 `F_SEAL_FUTURE_WRITE` | `protection old=-1 set=-1 new=-1 seal=0` |
| 普通 tmpfs 拒绝 | 对 `/dev` 上 `O_TMPFILE` 的普通 tmpfs 文件发 `ASHMEM_GET_SIZE`，返回 -1 且 `errno==ENOTTY`（25） | 075 已满足：`ordinary tmpfs size ioctl=-1 errno=25 expected=25`；076 必须继续保持 |
| 探针汇总 | 进程退出码 0（当前 `probe_status=1` 为失败） | `probe_status=1` |
| 32 位兼容 | 若本 GSI 无 32 位进程，本项记“本轮不适用”，不挡 Android 启动验收。若出现 32 位调用方：`COMPAT_ASHMEM_GET_FILE_ID` 成功且只写 32 位 inode | 未测 |

### B. Android 启动通过（探针通过后再做；用户态仍是 Android 16）

| 项 | 通过标准 | 075 基线 |
| --- | --- | --- |
| 检测开关 | 新的 Zygote 进程里 `sys.use_memfd=true`（必要时重启 Zygote 或整机，避免 `has_memfd_support()` 缓存） | 属性改 true 并重启 Zygote 后，仍因 ioctl 失败而回退 |
| libcutils 兼容检测 | 不再出现 `ioctl(ASHMEM_GET_SIZE): -1 != buf_size: 4096 , no ashmem-memfd compat support`，也不再出现 `Unable to open ashmem device` | `memfd-ashmem-ioctl.txt` 两行均在 |
| Zygote | 继续成功派生 `system_server`（075 已具备，076 不得回退） | 已通过 |
| `system_server` 越过共享内存初始化 | 进入 `Entered the Android system server!` 之后，不再在 `ApplicationSharedMemory.create`／`nativeCreate` 处以 `Failed to create ashmem: No such file or directory` 致命退出 | framework-targeted / memfd-system-server 反复出现该 FATAL |
| activity / window 服务 | `Service activity`、`Service window` 可查询，不再是 `not found` | `memfd-test.txt`、`memfd-later.txt`：`Service activity: not found`、`Service window: not found` |
| `sys.boot_completed` | 值为 `1` | `boot_completed=` 为空 |
| 桌面 | 现场可见桌面（启动动画在 075 关 UBWC 后已正常，桌面仍待验） | 待验证 |

A 全过而 B 中 `ASHMEM_GET_SIZE` 日志仍在，应先查属性是否进入了新进程，而不是先改补丁。A、B 中检测与 `ApplicationSharedMemory.create` 都过后，才把 076 视为近期可继续往前的内核基线；此后若卡在桌面或其它服务，算下一阶段问题，不再算“缺 ashmem-memfd compat”。

---

## 选择建议

继续 076 的小范围回移。它已经按官方钉扎树上必须保留的约束实现了 C 兼容层，独立构建完成，且直接针对 075 已核实的阻塞点。提前切 ACK 6.18 没有相应证据：官方现行实现依赖 Rust ashmem，与当前 stable 6.18.64 有效配置不符，迁移成本与本次要回答的问题不匹配。

---

076 现在可以测，不必先改补丁。最大风险是 sys.use_memfd 默认为 false、检测按进程缓存；属性未进入新 Zygote 会回退到缺失 ashmem。下一条定性证据：探针全过，新 Zygote 在 sys.use_memfd=true 下不再报 compat 失败与 Failed to create ashmem，越过 ApplicationSharedMemory.create。
