> **仅供参考：** 这些只是离线资料，由 Grok 整理/执行，仅供参考。不代表真机验收结论，也不是 Codex 的执行结果，不能当作已在平板上核实的结论。

# test-076 真机验收交接



本文件是给 Codex 的执行交接，不是再写一遍审计。审计结论见同目录 `ACK-ASHMEM-AUDIT.md`，本轮重新核对后仍然成立：076 可以测，不必先改补丁，继续小范围回移，不要提前切 ACK 6.18。未发现需要更正的审计事实错误。未操作平板、ADB、Fastboot、串口或 USB，未改主工作区，未启动或占用编译，未做 git 提交或推送。时间均为 Asia/Shanghai（CST）。

---

## 开头结论

**可以交给 Codex 上机。** 076 内核 Image 已齐，本轮现场复核 SHA 与审计一致，构建树无正在运行的 make。探针源码和一份已编好的 aarch64 静态探针都在。

**还缺的一件最小事项：** 还没有 076 可刷包。`/var/tmp/tb371fc-los23-local-20261128/local-test-076-memfd-ashmem/` 本轮不存在；outputs 里也没有 `local-test-076-memfd-ashmem` 打包目录，只有构建日志和探针二进制。官方 076 说明已写明「Recovery 封装和 076 真机验收待执行」。

**第一件事（由 Codex 执行，不要重编内核）：** 沿用 075 已成功的同一组 `TB371FC_SESSION_ROOT` / `TB371FC_ROLLBACK` 环境，运行打包器对照 `sd-memfd-ashmem`，得到 `tb371fc-android16-firststage.img` 后再按 075 流程只刷同机 `recovery_a`。

不要把 072/073 的刷写步骤抄过来当命令；075 文档自己写的就是「只刷同机 `recovery_a`」。不要改 Android 16 用户态源码。不要提前切 ACK 6.18。

---

## 1. 产物核对表

本轮（2026-11-30 08:19:41 CST）只读复核，无匹配 `make` / `los23-build-memfd` / `kernel-memfd-ashmem` 的进程。`sha256sum -c android-image.sha256` 为 `.config: OK` 与 `arch/arm64/boot/Image: OK`。

| 项 | 绝对路径 | 关键事实 |
| --- | --- | --- |
| 076 内核 Image | `/var/tmp/tb371fc-los23-local-20261128/kernel-memfd-ashmem-r1/out/arch/arm64/boot/Image` | 48,101,384 字节；mtime 2026-11-30 00:29:38 CST；本轮再算 SHA-256 `33d8e027534187117990263e02d8c390c6f5895549ebdb0abe6b0a1985a983c5`，与 `android-image.sha256`、审计和 `42-2026-11-30-LOS23-TEST-076-MEMFD-ASHMEM.md` 一致 |
| 镜像清单 | `/var/tmp/tb371fc-los23-local-20261128/kernel-memfd-ashmem-r1/out/android-image.sha256` | mtime 2026-11-30 00:29:47 CST。内容：`79cd25e8262b825e342e542fd8aa2bb7a8c7527bee2d8b80a634d7ecd215c886  .config` 以及 `33d8e027534187117990263e02d8c390c6f5895549ebdb0abe6b0a1985a983c5  arch/arm64/boot/Image` |
| 模块清单 | `/var/tmp/tb371fc-los23-local-20261128/kernel-memfd-ashmem-r1/out/android-modules.sha256` | mtime 2026-11-30 00:29:47 CST。`sdhci-msm.ko` `ad7ff8c8d50f0e16e7d2f8abcb3d9af721bba216c7a1b14379301529f3794e2c`；`tb371fc-ktz8866.ko` `790964f02a406767b7eb9ca1b73bbd060003cab04f9c660529423206af5bd2eb`；`panel-novatek-nt36523.ko` `f59be75711a4dc44cdc35fecbcf364b39b966a2a0948120b763695b194facdac`；`Module.symvers` `00265156d45f1ea7bcf79efa6a2e75ce592ca08a4fd35003ea098b72b2631cc0`（076 说明：与 073 一致） |
| 配置差 | `/var/tmp/tb371fc-los23-local-20261128/kernel-memfd-ashmem-r1/config.diff` | mtime 2026-11-30 00:19:57 CST；全文只有一行 `+MEMFD_ASHMEM_SHIM y` |
| System.map | `/var/tmp/tb371fc-los23-local-20261128/kernel-memfd-ashmem-r1/out/System.map` | mtime 2026-11-30 00:29:36 CST；本轮：`ffff80008040ca60 T memfd_ashmem_shim_ioctl` |
| 构建脚本 | `C:\Users\Administrator\Documents\Codex\2026-11-28\new-chat-4\work\TB371FC-continue\host-work\session-helpers\2026-11-28-codex\los23-local\los23-build-memfd-ashmem.sh` | 已跑完，不要再跑 |
| 补丁 | 同目录 `los23-ack-memfd-ashmem.patch` | 已打进上述独立树，不必先改 |
| 探针源码 | 同目录 `los23-memfd-ashmem-probe.c` | 已齐；检查 memfd 大小 / 名称+NUL / 文件 ID / 写保护，以及普通 tmpfs 必须 `ENOTTY`（errno 25）；进程退出码 0 为通过。源码本身不打印 `probe_status=` |
| 已编译探针 | `C:\Users\Administrator\Documents\Codex\2026-11-28\new-chat-4\outputs\tb371fc-linux618-android16\los23-memfd-ashmem-probe` | 已齐。mtime 2026-11-30 00:20:29 CST；aarch64 静态 ELF（`file` 输出：ELF 64-bit LSB executable, ARM aarch64, statically linked, not stripped）；本轮 SHA-256 `11ae0728ad417f95f790ad848ca1bd490d5eec559331b37d1d277b896db59780`。符号里含 `los23-memfd-ashmem-probe.c`。**编译这条二进制的完整 gcc 命令行本轮未找到，标待确认**；优先复用这份二进制，不要为了探针去重编内核 |
| 076 可刷包 | `/var/tmp/tb371fc-los23-local-20261128/local-test-076-memfd-ashmem/` 以及 `C:\Users\Administrator\Documents\Codex\2026-11-28\new-chat-4\outputs\tb371fc-linux618-android16\local-test-076-memfd-ashmem\` | **没有。** 本轮 `ls` 前者为 `NO_076_PACK_DIR`；outputs 仅有 `local-test-076-memfd-ashmem-build.log`（mtime 2026-11-30 00:29:47 CST）和探针二进制，没有 firststage 镜像目录 |
| 075 可刷包（对照，不要再刷） | `/var/tmp/tb371fc-los23-local-20261128/local-test-075-zygote-fd/tb371fc-android16-firststage.img`；Windows 副本：`C:\Users\Administrator\Documents\Codex\2026-11-28\new-chat-4\outputs\tb371fc-linux618-android16\local-test-075-zygote-fd\tb371fc-android16-firststage.img` | 80,596,992 字节；本轮再算 SHA-256 `926520b0798e907d2b354f9505777a6ee40f22b274f010c68ae164f376664b4e`，与 075 文档、`recovery.sha256`、flash preflight 一致 |
| 075 第二阶段 Image（将被 076 替换） | 075 `stage2.sha256` | `6d38eb07b8efdfbb1f080670d0aa3774c12f8c51c42d9b083ee1d9ce918f938e  Image`。打包器要求 076 新 Image 必须与这份不同，且等于 `kernel-memfd-ashmem-r1/out/arch/arm64/boot/Image` |
| 审计与 076 说明 | `C:\Users\Administrator\Documents\Codex\deepseek-bridge\workspaces\tb371fc-grok-ack-ashmem\ACK-ASHMEM-AUDIT.md`；`C:\Users\Administrator\Documents\Codex\2026-11-28\new-chat-4\work\TB371FC-continue\docs\PORTING\42-2026-11-30-LOS23-TEST-076-MEMFD-ASHMEM.md` | 只读引用，不要改审计原文 |
| 构建证据 | `C:\Users\Administrator\Documents\Codex\2026-11-28\new-chat-4\work\TB371FC-continue\evidence\los23\local-test-076-memfd-ashmem\` | 有 `build.sha256`、`config.diff`、`modules.sha256`、`build-excerpt.txt`、`SHA256SUMS`，没有 firststage 镜像 |

---

## 2. 刷入范围

依据：`AGENTS.md`；`docs/PORTING/41-2026-11-30-LOS23-TEST-075-ZYGOTE-FD.md`（「只刷同机 `recovery_a`」）；075 `preflight.json`、`flash.log`、`reboot-recovery.log`、`returned-fastboot.json`；076 说明「使用打包器的 `sd-memfd-ashmem` 对照，沿用 075 的 DTB、命令行和 074 TF 卡载荷」。

**只换：** 把新的两阶段 boot v2 recovery 候选写入 **同机 A 槽的 `recovery_a`**。包装后的文件名沿用现有打包器：`tb371fc-android16-firststage.img`。075 记录目标分区容量 104,857,600 字节；075 镜像 80,596,992 字节，076 打包后大小会因内核 Image 变化而不同，但仍必须小于该容量。

**不要动：**

- 不要 EDL。
- 不要写 `_b` 槽，也不要改槽位。
- 不要碰 bootloader 固件。
- 不要写 `boot`、`dtbo`、`vendor_boot` 或其它分区。`AGENTS.md` 写明：其它分区写入须单独获授权。同一文件还写明本机 bootloader 对 `fastboot boot` 返回 `FAILED (remote: 'unknown command')`，不要走这条路。
- 不要重写 TF 卡。075 开机预检是 `/TB371FC-LOS23/vendor-074.raw`；076 打包对照不改 `changed_image`，复制 075 的 `sd-samples`，沿用 074 TF 卡载荷。卡留在平板即可。
- 本轮固定对照是 TF 卡路径，不要改切无卡 NBD 路径。
- 不要把 075 那份 SHA `926520b0…` 的镜像再刷回去，除非用户明确要求回退。

**写前必须核对外观与 075 `preflight.json` 一致：**

```text
product: spinel
serialno: HA1W0JA3
current-slot: a
is-userspace: no
unlocked: yes
recovery_a_size: 104857600
```

再写入新候选的 SHA。075 当次 `candidate_sha256` 是当时那份 firststage 的 SHA；076 要换成新包的 SHA。

**075 已发生的刷入与开机动作（输出，不是臆造的新路径）：**

- `flash.log`：`Sending 'recovery_a' (78708 KB) OKAY`，`Writing 'recovery_a' OKAY`。
- `reboot-recovery.log`：`Rebooting into recovery OKAY`。
- 随后走现有 R108 交接触发和 CDC 观察；075 主机日志在刷入成功后打开 COM3/COM4 并读到 6.18 内核命令行，含 `androidboot.slot_suffix=_a`、`androidboot.selinux=permissive`、`androidboot.tb371fc_usb_adb=1`。
- 测试结束 075 已回到同机 A 槽 Fastboot（`returned-fastboot.json` 仍是 `spinel` / `HA1W0JA3` / `current-slot: a` / `unlocked: yes` / `recovery_a_size: 104857600`）。

完整 `fastboot` argv（工具路径、是否带 `-s HA1W0JA3`）没有写进 075 的 flash.log，标 **待确认**。由 Codex 沿用 075 当次成功刷入的同一套命令，只把镜像路径换成 076 新包。不要另写刷写路径。一次打包、一次只刷 `recovery_a`、一次开机验收。

---

## 3. 最小打包步骤（由 Codex 执行）

不要重编 `kernel-memfd-ashmem-r1`，不要再跑 `los23-build-memfd-ashmem.sh`。打包脚本会核对已有 `android-modules.sha256`，把 076 Image 打进新的 firststage，并要求 cmdline 与 075 相同（`delta` 为空）。

现有打包器：

`C:\Users\Administrator\Documents\Codex\2026-11-28\new-chat-4\work\TB371FC-continue\host-work\session-helpers\2026-11-28-codex\los23-local\los23-pack-cmdline-contrast.sh`

对照名：`sd-memfd-ashmem`（约第 330–340 行）。它会：

- `previous=/var/tmp/tb371fc-los23-local-20261128/local-test-075-zygote-fd`
- `tag=local-test-076-memfd-ashmem`
- `transport=/var/tmp/tb371fc-los23-local-20261128/minigbm-transport`
- `kernel=/var/tmp/tb371fc-los23-local-20261128/kernel-memfd-ashmem-r1/out`
- `TB371FC_ANDROID_BOARD_DTB` 指向 075 的 `readback/board.dtb`
- `TB371FC_ANDROID_IMAGE_ORDER='data system vendor'`
- 然后调用 `los23-pack-local.sh local-test-076-memfd-ashmem pack`

`los23-pack-local.sh` 必填环境变量：

- `TB371FC_SESSION_ROOT`：本测试工作区的 WSL 路径，其下须有 `work/TB371FC-continue`、`work/TB371FC-android-continue`、`outputs/tb371fc-linux618-android16/`。075 产物已写在 `C:\Users\Administrator\Documents\Codex\2026-11-28\new-chat-4\outputs\tb371fc-linux618-android16\local-test-075-zygote-fd\`，对应 WSL 路径为 `/mnt/c/Users/Administrator/Documents/Codex/2026-11-28/new-chat-4`。075 pack log 没有保存完整 `export` 行；若 Codex 已有成功打包 075 的 shell 环境，**优先原样复用**。
- `TB371FC_ROLLBACK`：已校验的同机 OEM recovery 备份 WSL 路径。本轮在仓库脚本里找不到赋值，标 **待确认**；必须沿用 075 打包时的同一个备份，不要换一份。

在 WSL 中（沿用 075 环境）：

```bash
# 先复用 075 已成功的 TB371FC_SESSION_ROOT 与 TB371FC_ROLLBACK，再执行：
bash "$TB371FC_SESSION_ROOT/work/TB371FC-continue/host-work/session-helpers/2026-11-28-codex/los23-local/los23-pack-cmdline-contrast.sh" sd-memfd-ashmem
```

打包成功后至少核对：

- 出现 `/var/tmp/tb371fc-los23-local-20261128/local-test-076-memfd-ashmem/tb371fc-android16-firststage.img`
- 以及 `$TB371FC_SESSION_ROOT/outputs/tb371fc-linux618-android16/local-test-076-memfd-ashmem/` 下的镜像与 sha256
- `sha256sum` 写入交接记录后再刷
- 脚本自身会 `cmp`：新包内 Image 等于 076 内核 Image，且不等于 075 Image；cmdline 与 075 一致

---

## 4. 上机顺序

1. 完成上一节打包并记录新包 SHA。
2. Fastboot 预检（`spinel` / `HA1W0JA3` / 槽位 `a` / 已解锁 / `recovery_a` 容量）通过后，只刷 `recovery_a`，再 `reboot recovery`。
3. 沿用 075 同一套 R108 交接触发与 CDC 观察，不要改触发串。
4. 等认证 ADB 起来（见下一节）。
5. **先做 A：内核探针。** 不要用 075 残留进程里已经缓存的 `has_memfd_support()` 做结论。
6. A 通过后，再做 B：在**新的** Zygote / `system_server` 里让 `sys.use_memfd=true`，看 Android 启动。
7. 图形对照重放 075 已验证的线性配置（075 `linear-display-activation.txt` 记录 `nocompression`）。不要把显示或桌面问题重新算成 ashmem 缺口。
8. 验收结束后，沿用现有认证 ADB 回到同机 A 槽 Fastboot。075 已这样回来。

---

## 5. 属性与 Zygote

- 属性名是 `sys.use_memfd`，**不是** `persist.sys.use_memfd`。
- 默认 false。Android 16 libcutils 在属性为 true 之后，仍要 `ASHMEM_GET_SIZE` 返回页大小，失败就会按进程缓存并回退到不存在的 `/dev/ashmem`。
- `has_memfd_support()` 是进程内一次性缓存。只改属性、不启动新的 Zygote / `system_server`，检测不会重跑。075 改过属性并重启 Zygote，仍因内核 ioctl 失败而回退；076 补的是内核层，但属性仍必须进入**新进程**。
- 建议：刷入并完成 A 之后，在 Zygote 启动前设置该属性，或设置后再重启 Zygote / 整机；然后再看 framework 日志。整机重启后属性会回到默认 false，需要再设。

**ADB 连接（沿用已有记录，不要编新路径）：**

- 设备名：`TB371FC-LINUX618-DIAG`（067 与 2026-11-29 evening handoff）。
- evening handoff / 067：Windows 原生后端看不到设备，须 `$env:ADB_LIBUSB='1'`，独立端口 `adb -P 5038 start-server`。
- 075 文档只写「Windows 端重启专用 ADB 服务后成功枚举」，没有保存当次 start-server 的完整 argv。若 5038 枚举失败，对照 072 曾因 5038 缺 libusb 改用 5039 的记录排查，**不要另开未经证实的 ADB 端口方案**。
- Shell 身份在 067 为 `uid=0(root)`。075 预检：内核 `6.18.64-tb371fc-android16-firststage`，SDK 36。076 内核发布名应仍带该 firststage 后缀（打包后在预检里确认）。

**属性命令：** 075 `memfd-test.txt` 先记录 `false` 再记录 `true`，随后出现新的 `ZygoteInit`。仓库里没有保存完整的 `adb … setprop` / 重启 Zygote argv，标 **待确认**。由 Codex 沿用 075 当次同一套认证 ADB，在设备 shell 中执行：

```text
getprop sys.use_memfd
setprop sys.use_memfd true
getprop sys.use_memfd
```

后者必须读到 `true`。重启 Zygote 的具体命令（`ctl.restart`、`stop`/`start` 或整机重启）以 075 当次使新 `ZygoteInit` 出现的做法为准，不要另写一套。确认新 Zygote / 新 `system_server` 里属性仍为 true 后再看 B 的日志。

---

## 6. 两套判定表

### A. 内核探针通过（先做）

源码：`los23-memfd-ashmem-probe.c`。优先推送并运行已有静态二进制 `los23-memfd-ashmem-probe`（SHA 见上表）。推送路径和包装命令本轮未在脚本里找到，标 **待确认**；沿用 075 生成 `ashmem-probe-result.txt` 的同一做法。075 结果在源码打印之后多了一行 `probe_status=1`（失败时退出码 1）；通过应为退出码 0，若沿用该包装则 `probe_status=0`。

075 基线（未通过，普通 tmpfs 已正确拒绝）：

```text
memfd size=-1 expected=4096
memfd name ioctl=-1 exact_nul_termination=0
memfd file ID ioctl=-1 matches_inode=0
memfd protection old=-1 set=-1 new=-1 seal=0
ordinary tmpfs size ioctl=-1 errno=25 expected=25
probe_status=1
```

| 项 | 通过标准 |
| --- | --- |
| memfd `ASHMEM_GET_SIZE` | 返回值等于页大小（075 日志为 4096） |
| memfd `ASHMEM_GET_NAME` | ioctl 返回 0；写入名称与 `tb371fc-memfd-probe` 完全一致且含结尾 NUL；名称后一字节仍为填充值 `0xa5` |
| memfd `ASHMEM_GET_FILE_ID` | 返回 0，且等于 `fstat().st_ino` |
| 写保护 | `GET_PROT_MASK` 初始含写权限；`SET_PROT_MASK(PROT_READ)` 成功；之后不再含写权限；`F_GET_SEALS` 含 `F_SEAL_FUTURE_WRITE` |
| 普通 tmpfs 拒绝 | 对 `/dev` 上 `O_TMPFILE` 的普通 tmpfs 发 `ASHMEM_GET_SIZE`，返回 -1 且 `errno==ENOTTY`（25）。076 必须继续保持 |
| 汇总 | 进程退出码 0 |

### B. Android 启动通过（A 通过后再做；用户态仍是 Android 16）

先不要用 075 残留进程的 `has_memfd_support()` 缓存做结论。

| 项 | 通过标准 | 075 基线 |
| --- | --- | --- |
| 检测开关 | 新的 Zygote / `system_server` 里 `sys.use_memfd=true` | 改 true 并重启 Zygote 后，仍因 ioctl 失败回退 |
| libcutils 兼容检测 | 不再出现 `ioctl(ASHMEM_GET_SIZE): -1 != buf_size: 4096 , no ashmem-memfd compat support`，也不再出现 `Unable to open ashmem device` 或 `Failed to create ashmem` | `memfd-ashmem-ioctl.txt` 前两行均在 |
| Zygote | 继续成功派生 `system_server`（075 已具备，076 不得回退） | 已通过 |
| `system_server` 越过共享内存初始化 | 进入 `Entered the Android system server!` 之后，不再在 `ApplicationSharedMemory.create` / `nativeCreate` 处以 `Failed to create ashmem: No such file or directory` 致命退出 | 075 反复出现该 FATAL |
| activity / window | `Service activity`、`Service window` 可查询，不再是 `not found` | 075 `memfd-test.txt`：`Service activity: not found`、`Service window: not found` |
| `sys.boot_completed` | 值为 `1` | 075 为空 |
| 桌面 | 现场可见桌面。075 关 UBWC 后启动动画已正常，桌面仍待验；动画正常但桌面未出，不算 ashmem 失败 | 待验证 |

A 全过而 B 仍出现 `ASHMEM_GET_SIZE` 失败或 `Failed to create ashmem`：先查属性是否进入了**新**进程、是否在用旧缓存，而不是先改补丁。

---

## 7. 本轮不适用项

本 GSI 在 075 `memfd-framework-log.txt` 第 64 行：`option[47]=--cpu-abilist=arm64-v8a`。32 位 `COMPAT_ASHMEM_GET_FILE_ID` **不挡本轮启动验收**。若以后出现 32 位调用方，再单独测。enforcing 策略同样留待以后，本轮仍是 permissive（075 cmdline 含 `androidboot.selinux=permissive`）。

---

## 8. 失败分流

**A 失败（探针退出码非 0，或 memfd ioctl 仍为 -1）：**

1. 先确认实际运行的是 076 Image：新包 SHA、包内 Image 是否等于 `33d8e027534187117990263e02d8c390c6f5895549ebdb0abe6b0a1985a983c5`，是否仍误刷了 075（075 第二阶段 Image 为 `6d38eb07…`）。
2. 确认预检内核发布名、以及运行中的内核是否带上这次构建。
3. 普通 tmpfs 若不再返回 `ENOTTY`，这是回归，不要当普通失败忽略。
4. 不要先去改用户态，也不要因此改切 ACK 6.18。

**A 通过、B 失败：**

1. 先查 `sys.use_memfd` 是否在**新的** Zygote / `system_server` 里为 true。
2. 先排除 075 残留进程的 `has_memfd_support()` 缓存。
3. 再查是否仍出现 compat 失败字符串或 `Failed to create ashmem`。
4. 不要先改补丁。
5. 若兼容检测和 `ApplicationSharedMemory.create` 都过了，却卡在桌面或其它服务：算下一阶段，不再算「缺 ashmem-memfd compat」。075 已确认关闭 minigbm UBWC 后启动动画正常。

**显示问题：** 需要时重放 075 的 `vendor.minigbm.debug=nocompression` 线性对照。不要把竖纹或桌面未出重新算成 076 补丁缺口。

---

## 9. 不要做的事

- 不要提前切独立的 ACK 6.18 分支。
- 不要改 Android 16 用户态源码；`sys.use_memfd` 只作为运行时属性设置。
- 不要把无关脏文件提交进官方仓库，不要 git add / commit / push / amend。
- 不要改主工作区、不要 checkout / 切分支；不要动 `C:\Users\Administrator\Documents\Codex\2026-11-20\new-chat-6\work\TB371FC-Kernel-Evolution`。
- 不要重编 076 内核，不要占用或启动 `/var/tmp/tb371fc-los23-local-20261128/kernel-memfd-ashmem-r1` 上的 make。
- 不要 EDL、不要写 `_b`、不要碰 bootloader 固件、不要写 `recovery_a` 以外的分区。
- 不要重写 TF 卡，不要本轮改切无卡 NBD 路径。

---

## 10. 本轮待确认（不阻塞把打包和刷机交给 Codex）

1. `TB371FC_ROLLBACK` 的具体 WSL 路径：沿用 075 打包环境。
2. 075 当次完整 `fastboot` argv（工具路径、是否 `-s HA1W0JA3`）：沿用当次成功刷入，只换 076 镜像路径。
3. 075 当次专用 ADB 服务的完整 start-server argv：先按 `ADB_LIBUSB=1` + `adb -P 5038`；失败时对照 072 的 5039 记录。
4. 重启 Zygote 的完整命令：沿用 075 使新 `ZygoteInit` 出现的做法。
5. 探针的完整编译命令、以及 075 把二进制推到设备并加上 `probe_status=` 的包装命令：优先复用已有静态探针和 075 同一推送/运行方式。
