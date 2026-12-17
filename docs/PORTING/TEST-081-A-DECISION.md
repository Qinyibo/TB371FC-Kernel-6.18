# test-081 A 线 · 启动配置固化（方向 + 证据 + 风险）

生成：2026-11-30 20:2x (Asia/Shanghai) · 执行者：封包
状态：**方向已定，脚本骨架已落地**；离线构建未跑完（本轮只交方向与骨架，构建结果下一轮给）

---

## 1. 结论先行：选方案 A（复用 077 图形 vendor + Stage-2 自动配置）

| 方案 | 改动量 | 可靠性 | 回退 |
| --- | --- | --- | --- |
| **A：077 图形 vendor + Stage-2 自动配置**（选它） | 图形五件与两个属性已在镜像里，运行期只剩 7 项非图形配置的自动应用；新增 vendor 三小文件（rc + 脚本 + 指纹 xml） | 图形栈在 SurfaceFlinger 起来**之前**就已经是最终形态，不依赖任何 setprop / bind mount 时序 | 换回 076 recovery + `vendor-074.raw`，与原流程一致 |
| B：076 vendor + Stage-2 实施 RAM overlay | 运行期要 bind 5 个文件（allocator、mapper、三个 Mesa）+ 设 `persist.graphics.egl`，还要保证这些在 SF 启动前完成 | 多 3 个 bind mount + 2 个属性，任何一步失败都会退化成黑屏且失败点在 SF 之后才暴露；`persist.*` 还落在 /data，与"干净数据"冲突 | 同样要换 recovery |

**为什么不选 B**：B 的图形正确性依赖"运行期回放"的时序，而这正是 078/080 已经在踩的坑；A 把图形从"回放项"降级为"镜像固有属性"，只剩非图形项需要运行期处理。B 的唯一优势是不动 vendor 镜像，但代价是把最关键的图形栈重新变成时序依赖，违背本轮"第一次起图形服务就是对的"的目标。

## 2. 启动顺序的硬事实（决定钩子位置）

从 GSI `/system/etc/init/hw/init.rc` 实读（`evidence` 里 `init-order.log`）：

```
on late-init
    trigger early-fs → fs → post-fs → late-fs → post-fs-data
    trigger load-bpf-programs → bpf-progs-loaded
    trigger zygote-start          ← Zygote 在这里起步（class main）
    trigger firmware_mounts_complete
    trigger early-boot
    trigger boot                  ← class_start hal / class_start core（surfaceflinger 是 class core）
```

**关键结论：`zygote-start` 早于 `early-boot`。** 所以"在 early-boot 挂配置再让 init 阻塞"是错的，Zygote 已经起来了。
正确钩子：**`on post-fs-data` 里 `exec`**——它排在 `zygote-start` 之前，且此时 `/data` 已挂载（PDB 需要 /data）、property service 已就绪（setprop 可用）。`exec` 会让 init 的动作队列阻塞到脚本返回，**Zygote 因此不可能抢跑**。

`surfaceflinger` 是 `class core`，在 `on boot` 才 `class_start core`，比我们的钩子晚，所以 `ro.hardware.egl=mesa`（077 已写进 build.prop）一定能被 SF 读到。

## 3. 每一项配置放在哪一层

| 配置 | 层 | 机制 | 为什么在这层 |
| --- | --- | --- | --- |
| 修正版 allocator / mapper | **镜像内** | 077 vendor 已含，`enabled + oneshot` | 无需运行期动作 |
| Mesa EGL/GLES/Gallium | **镜像内** | `/vendor/lib64/egl/` 三件 + `ro.hardware.egl=mesa` | SF 启动前就是最终形态 |
| DRM Composer | **镜像内** | 已完成 auto-start | 同上 |
| `vendor.minigbm.debug=nocompression` | **镜像内** | build.prop + allocator rc `setenv` | 必须早于首次分配；运行期 setprop 太晚且 mapper 在 SF 进程里 |
| `sys.use_memfd=true` | post-fs-data | `setprop` | system 属性，镜像 build.prop 无权设置；post-fs-data 早于 zygote |
| `pm.dexopt.first-boot=skip` | post-fs-data | `setprop` | PackageManager 在 system_server 里读，post-fs-data 前设好即可 |
| Audio primary 替代 | post-fs-data | `mount --bind default.so → kona.so` | 在 `class_start hal`（on boot）之前完成，HAL 首启即加载 stub，**不再需要 `ctl.restart vendor.audio-hal`** |
| Lights 路径与权限 | post-fs-data | 合成 `/sys/class/backlight` 视图 + bind，`chown 0:1000`/`chmod 0664` | 在 `class_start hal` 之前，lights HAL 首启即可用 |
| PDB RAM fixture | post-fs-data | `/data/local/tmp` 建 512 KiB 文件 → losetup → `chown 0:1000 0660` → `/dev/block/bootdevice/by-name/frp` 符号链接 | 要等 /data 挂载；system_server 读 `ro.frp.pst` 前完成 |
| 指纹 unavailable-feature | post-fs-data | bind `/vendor/etc/permissions/tb371fc-no-fingerprint.xml → android.hardware.fingerprint.xml` | SystemConfig 在 system_server 启动时解析 permissions，必须之前换好 |
| 控制台级别 | Stage-2 initramfs + post-fs-data 双保险 | `dmesg -n 4` | 越早越好，但重复执行无害 |

**没有任何一项被放进 initramfs 的 setprop 里**（属性服务此时还不存在），也没有任何一项留到 ADB 上线后。

## 4. 等待策略：取消 230 秒固定等待

脚本内所有等待都是**状态轮询 + 硬超时 + 明确失败标记**，总预算 90 秒：

| 等待对象 | 判据 | 超时 |
| --- | --- | --- |
| 属性服务 | `getprop sys.boot_completed` 可调用（返回 0 而非无响应）＋ `/dev/__properties__` 存在 | 20 s |
| `/data` | `/proc/mounts` 里 `/data` 为 rw | 20 s |
| 背光设备 | `/sys/class/backlight/5-0011/max_brightness` 可读 | 15 s |
| lights HAL | `getprop init.svc_debug_pid.vendor.light-qti` 非空 | 15 s |
| 每步失败 | 打印 `TB371FC_AUTOCONFIG_FAIL <step>`，继续跑完剩余项，最后汇总 | — |

跑完必定输出：
```
TB371FC_AUTOCONFIG_START <>
TB371FC_AUTOCONFIG_STEP <name> OK|FAIL <详情>
TB371FC_AUTOCONFIG_DONE ok=<n> fail=<m> elapsed=<s>
```
主机侧只 grep `TB371FC_AUTOCONFIG_` 即可判断，不再靠 `sleep 230`。

## 5. 交付物（本轮已落骨架）

| 文件 | 作用 |
| --- | --- |
| `scripts/tb371fc-autoconfig.sh` | 设备侧自动配置主脚本（post-fs-data 执行，幂等、带超时与失败汇总） |
| `scripts/tb371fc-autoconfig.rc` | vendor init rc：`on post-fs-data` → `exec` 主脚本（阻塞 init，Zygote 不可能抢跑） |
| `scripts/tb371fc-no-fingerprint.xml` | 指纹 unavailable-feature 覆盖文件 |
| `scripts/build-vendor-v2.sh` | 以 077 镜像为基线追加三个文件、重打 EROFS、读回复核 |
| `scripts/los23-test-081-pack.sh` | 用 `los23-pack-local.sh` 重打 recovery（内核/DTB/cmdline 全不动），镜像清单指向 vendor v2 |
| `scripts/los23-deploy-081.ps1` | 一条命令的部署入口（校验哈希→写 TF→给出/执行 fastboot 命令） |

## 6. 风险与待确认（上机前必须回答）

1. **SELinux 上下文**：vendor rc 里的 `exec` 由 init 执行，命令运行在 `vendor_init`（或 `init`）域。`vendor.minigbm.debug` 属 vendor 命名空间没问题；`sys.use_memfd` / `pm.dexopt.first-boot` 是 system 侧属性，**enforcing 下可能被拒**。诊断轮 cmdline 带 `androidboot.selinux=permissive`（078 实证），本轮沿用；脚本会 `getprop` 回读校验，被拒会打 `FAIL` 而不是静默通过。若将来要 enforcing，唯一正解是 GSI 侧重编策略，不属本线。
2. **PDB 的 `/dev/block/bootdevice` 前提**：fixture 要求该路径不存在（ramdisk 里没建）。077/078 已验证该前提成立；脚本保留同样断言，不成立则 FAIL。
3. **lights 依赖 backlight 设备在 post-fs-data 时已 probe**：initramfs 已加载 ktz8866/panel 模块（076 起的流程），若某轮模块加载推迟，脚本会等到 15 s 超时并 FAIL，不会挂死。
4. **077 vendor 本身尚未真机验收**（043 文档只到离线校验）。本轮把它作为基线，等于把"图形 vendor 正确性"和"配置自动化"两个变量绑在一起上机。若 Chief 想要单变量，可以先用 076 vendor + 本脚本的图形回放分支（脚本里保留 `TB371FC_GFX_OVERLAY` 开关，默认关）。
5. recovery 重打尚未跑（需要完整的 `TB371FC_SESSION_ROOT` / `TB371FC_ROLLBACK` / transport 环境）。vendor v2 已构建并读回复核，recovery 的 SHA-256 下一轮补。

## 7. 已完成的构建（vendor v2）

| 项 | 值 |
| --- | --- |
| 基线 | `vendor-graphics-v1.raw`（test-077）`b87183fc…0aa0`，537,059,328 B |
| 产物 | `images/vendor-graphics-v2.raw`，**537,067,520 B**，**SHA-256 `621a5f3ed935d25d75a5e76c816de0ed1b1adaef8fcb9350469080f6372f069c`** |
| 整树差异 | 新增 3 / 修改 0 / 删除 0（2787 → 2790 条），`fsck.erofs` 干净 |
| 五件图形哈希 | 逐件 `PASS`：allocator `87ff17f3…`、mapper `7087d95f…`、libEGL `c5463cf7…`、libGLESv2 `789db2ee…`、gallium `b820d0bd…` |
| 新增文件 | `etc/init/tb371fc-autoconfig.rc`(0644, `vendor_configs_file`)、`bin/tb371fc-autoconfig.sh`(0755, `vendor_file`)、`etc/permissions/tb371fc-no-fingerprint.xml`(0644, `vendor_configs_file`) |
| 新 UUID/label | `…00a2` / `TB371FC_GFX_V2` |
| 证据 | `evidence/<ts>-v2/`（build-v2.log、target-files.tsv、image-diff.txt、fsck.log） |

`images/vendor-graphics-v2.sha256` 已生成，部署脚本会用它校验。
