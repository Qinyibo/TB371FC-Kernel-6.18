# test-081 C 线 · 构建与集成验证（第一版）

时间：2026-11-30 20:24–20:42（Asia/Shanghai） · 执行：构器 · **全程离线，未碰设备**
被检对象：`tb371fc-graphics-vendor/images/vendor-graphics-v2.raw`
`sha256 = 621a5f3ed935d25d75a5e76c816de0ed1b1adaef8fcb9350469080f6372f069c`（537,067,520 B）

验证方式：不采信 A 线报告，把镜像用 `fsck.erofs --extract` 解包到 `/var/tmp/tb371fc-minigbm-a16/extract-v2/` 后**独立重算**。
脚本：`build/verify-081-release.sh`（一条命令重跑），运行结果见 `build/verify-081-release.log`。

## 0. 结论总表

| # | 检查项 | 结论 | 一句话 |
|---|---|---|---|
| 1 | 五件图形组件 SHA-256 | **PASS** | 逐件与已验证值一致（5/5） |
| 2 | ELF 依赖 + AIDL 版本 | **PASS**（附风险 R1） | allocator 不再引用 `thread_store_*`；私有 libcutils 覆盖其全部 cutils 需求 |
| 3 | init 服务定义与启动顺序 | **PASS** | `post-fs-data` exec 早于 `zygote-start`；`class_start hal` 早于 `class_start core` |
| 4 | RAM overlay 位置与命名空间 | **PASS（本方案不用 RAM overlay）** | 图形五件在镜像内；运行期只有 3 处单文件 bind，全在 init 默认命名空间 |
| 5 | PDB / Lights / Audio 依赖顺序 | **PASS（条件项见正文）** | 全部在 `class_start hal` 之前完成 |
| 6 | recovery 镜像容量 | **PASS** | 80,596,992 / 104,857,600 B（76.9%），余量 24.3 MB |
| 7 | 实体 UFS 只读 / Fastboot 回退 | **PASS** | 只写 TF + `fastboot flash recovery_a`，回退路径完整 |

`verify-081-release.sh` 实跑：**RESULT: PASS (0 fail)**。

## 1. 五件图形组件 SHA-256 · PASS

| 组件 | 路径（镜像内） | 大小 | SHA-256 | 判定 |
|---|---|---|---|---|
| allocator | `bin/hw/android.hardware.graphics.allocator-service.minigbm` | 599,016 B | `87ff17f3…3ff50e` | PASS |
| mapper | `lib64/hw/mapper.minigbm.so` | 839,112 B | `7087d95f…5267cb0` | PASS |
| libEGL_mesa | `lib64/egl/libEGL_mesa.so` | 340,736 B | `c5463cf7…3835eefd` | PASS |
| libGLESv2_mesa | `lib64/egl/libGLESv2_mesa.so` | 205,264 B | `789db2ee…524f5d348` | PASS |
| libgallium_dri | `lib64/egl/libgallium_dri.so` | 18,278,432 B | `b820d0bd…ed257404` | PASS |

证据：`build/c081-verify.log` §1。注意 `libgallium_dri.so` 在 `egl/` 而不是 `dri/`，脚本按实际路径取。

## 2. ELF 动态依赖与 AIDL · PASS（风险 R1）

**allocator**（ELF 64-bit PIE, ARM aarch64, BuildID `8e4a176d…`，未定义符号 144）

```
NEEDED: android.hardware.graphics.allocator-V2-ndk.so  libgralloctypes.so  libui.so
        libdrm.so  libbase.so  libcutils.so  libhidlbase.so  liblog.so
        libsync.so  libbinder_ndk.so  libc++.so  libc.so
```

- **旧崩溃根因已消失**：allocator 对 `thread_store_get/set` 的引用数 = **0**（`c081-closure.log`）。
- **`libcutils.so` 遮挡实算**：服务带 `setenv LD_LIBRARY_PATH /vendor/lib64/tb371fc-graphics`，
  该目录内有一份 101,792 B 的 `libcutils.so`（导出 119 个符号，**不含** `thread_store_get`）。
  allocator 真正用到的 cutils 符号只有 `native_handle_{init,create,clone,close,delete}` 与 `property_get`，
  **全部存在** → 当前产物不会被遮挡；若将来重编引入新 libcutils API，这份私有副本会再次遮挡，必须重跑本脚本。
- **AIDL 版本**：`etc/vintf/manifest/allocator-minigbm.xml` = `format="aidl"`、`version 2`、`IAllocator/default`；
  rc 里 `interface aidl android.hardware.graphics.allocator.IAllocator/default`。

**mapper**（ELF 64-bit shared object, SONAME `mapper.minigbm.so`，未定义 107）

```
NEEDED: libdrm.so  libhidlbase.so  libcutils.so  liblog.so  libsync.so  libc++.so  libc.so
导出:   AIMapper_loadIMapper (T)
```

VINTF：`<hal format="native"><name>mapper</name><version>5.0</version><fqcn>@5.0/minigbm</fqcn>`。

### 风险 R1（高）· mapper 实例名 vs GSI 的加载器
GSI 的 sphal loader 按实例名拼 `mapper.<name>.so` 并只搜 `/vendor/lib64/hw`（`config/` 已取证）。
本镜像文件名 `mapper.minigbm.so` 与实例名 `minigbm` 自洽，**但同一镜像里原厂 HIDL mapper 4.0 的 VINTF 仍在**
（`android.hardware.graphics.mapper-impl-qti-display.xml`）。GSI 可能优先用 HIDL 4.0 而不是 native 5.0，
那样 minigbm allocator 分配的 handle 会交给 qti mapper 去 map，大概率 `BAD_BUFFER`。
**替代方案**（二选一，上机前定）：
1. 改成默认实例：文件改名 `mapper.default.so` + VINTF 改 `@5.0/default`，并移除 qti mapper 的 VINTF 声明；
2. 保留现状，但必须先在真机 `lshal`/`logcat | grep mapper` 确认实际加载的是 `mapper.minigbm.so` 再放行。

## 3. init 服务定义与启动顺序 · PASS

- `etc/init/tb371fc-autoconfig.rc`：`on post-fs-data → exec -- /system/bin/sh /vendor/bin/tb371fc-autoconfig.sh apply`。
  `exec` 阻塞 init 动作队列；GSI `init.rc` 的 `late-init` 链里 `post-fs-data` 在 `zygote-start` 之前
  （A 线证据 `03-init-order-and-props.txt`），因此 Zygote 不可能抢跑。`on boot` 另跑一次只读 `verify`。
- `class_start hal`（init.rc:1266）早于 `class_start core`（:1268），而 SurfaceFlinger 是 `class core animation`
  → allocator/composer（`class hal animation`、`oneshot`、`interface aidl`）一定先于 SF 启动。
- 图形属性固化在镜像 `build.prop`：`ro.hardware.egl=mesa`、`vendor.minigbm.debug=nocompression`
  → SF 首启读到的就是最终值，不依赖 setprop 时序。

## 4. RAM overlay 位置与命名空间 · PASS（本方案不用 RAM overlay）

A 线选的是"077 图形 vendor + Stage-2 自动配置"，**图形五件在镜像内**，运行期没有对 `/vendor` 的图形 bind。
运行期仅 3 处单文件/目录 bind，全部在 `post-fs-data`、由 init 在自己的默认挂载命名空间执行：

| bind | 源 → 目标 | 生效对象 |
|---|---|---|
| audio | `/vendor/lib/hw/audio.primary.default.so` → `.../audio.primary.kona.so` | `class hal` 的 audio HAL（同命名空间） |
| lights | `/data/local/tmp/tb371fc-lights` → `/sys/class/backlight` | lights HAL |
| fingerprint | `/vendor/etc/permissions/tb371fc-no-fingerprint.xml` → `.../android.hardware.fingerprint.xml` | system_server 的 SystemConfig |

`/vendor` 是 EROFS 只读，但 bind 覆盖单个已存在文件是可行的（挂载点存在，脚本已验证）。
init 默认命名空间 = 服务默认命名空间（未声明 `namespace` 的服务），SF/audio/lights 都能看到这些挂载。

## 5. PDB / Lights / Audio 依赖顺序 · PASS（条件项已注明）

三者都在 `post-fs-data` 完成，早于 `class_start hal`（`on boot`）：

- **PDB**：`build.prop` 已固化 `ro.frp.pst=/dev/block/bootdevice/by-name/frp`（脚本的前提断言成立）。
  脚本再断言 `/dev/block/bootdevice` 不存在或已是自己的符号链接，然后 `losetup -f -s` 建 512 KiB 回环、
  校验 `loop/backing_file` 与 `size==1024`、`chown 0:1000` `chmod 0660`、最后建 `by-name/frp` 符号链接。
- **Audio**：`/vendor/lib/hw/` 里 `audio.primary.default.so`(9,248 B) 与 `audio.primary.kona.so`(525,768 B) 都存在；
  **audio HAL 服务二进制是 32 位**（`bin/hw/android.hardware.audio.service` = ELF 32-bit ARM），
  所以只 bind `lib/hw` 是**正确**的；`lib64/hw` 的副本不会被这个 32 位 HAL 用到。
  → 条件项：若将来切成 64 位 audio HAL，必须补 `lib64/hw` 的 bind。
- **Lights**：依赖 `/sys/class/backlight/5-0011` 在 `post-fs-data` 时已被 probe（initramfs 已加载面板模块）；
  脚本先 `readlink -f` 校验注册路径，失败即 `STEP lights FAIL`，不会挂死。

## 6. recovery 镜像容量 · PASS

| 项 | 值 |
|---|---|
| 上限 | `0x6400000` = 104,857,600 B（100 MiB） |
| 077 recovery | 80,596,992 B（76.9%），余量 **24,260,608 B** |
| 078 recovery | 80,625,664 B（76.9%） |
| 081 增量 | vendor v2 是**外部载荷**（stage-2 通过 `/tb371fc-image-list` + 传输通道接收），不进 initramfs；recovery 只多一行 image-list 元数据（~100 B） |

`initramfs` 里只有 `/tb371fc-image-list`（名字/压缩后大小/sha256）、固件、内核与 busybox（`los23-pack-local.sh:181-220`）。
→ 容量不是本轮的约束。

## 7. 实体 UFS 只读 / Fastboot 回退 · PASS

- 部署脚本只做两件事：把 `vendor-graphics-v2.raw` 拷到 TF 卡 `TB371FC-LOS23\`（读回校验哈希），
  以及 `fastboot flash recovery_a <firststage.img>`。**不写任何 UFS 分区、不碰固件分区、不写其他槽位。**
- 已有 `vendor-graphics-v2.raw` 时脚本拒绝覆盖（要求人工删除），避免误覆盖上一次的现场。
- 回退素材齐全：TF 上保留 `vendor-074.raw` 与 `vendor-graphics-v1.raw`；回退 = 重刷 076 recovery + 选 `vendor-074.raw`。
- 未验证项（需设备侧，不在本轮范围）：TF 卡剩余空间是否够放 v2 的 `.gz`（~400 MB 量级）。

## 8. 集成风险清单（按优先级）

| # | 风险 | 判据 / 替代 |
|---|---|---|
| R1 | mapper 实例名与 HIDL mapper 并存（见 §2） | 上机前定：改默认实例或真机确认加载的是 `mapper.minigbm.so` |
| R2 | `sys.use_memfd` / `pm.dexopt.first-boot` 是 system 属性，vendor_init 在 **enforcing** 下会被拒 | 081 用 `androidboot.selinux=permissive`（`TB371FC_ANDROID_DEBUG=1`），可过；enforcing 需 GSI 侧策略 |
| R3 | audio 只 bind 32 位路径 | 当前 HAL 是 32 位，正确；切 64 位需补 lib64 bind |
| R4 | `exec` 阻塞 init 最长 90 s（脚本预算） | 所有 wait 有硬超时；`losetup`/`mount` 属内核调用无超时，风险低但存在 |
| R5 | 077 vendor 本体尚未真机验收，本轮"图形正确性 + 配置自动化"两个变量同时上机 | 若要单变量，先用 076 vendor + 脚本里的 `TB371FC_GFX_OVERLAY` 分支（默认关） |

## 9. 复跑

```bash
bash build/verify-081-release.sh [vendor.raw] [recovery.img]
# 输出逐项 PASS/FAIL，末行 RESULT；任一 FAIL 退出码 1
```

证据文件：`build/c081-verify.log`（五件+ELF+rc+prop）、`build/c081-verify2.log`（PDB/Audio/权限/并存）、
`build/c081-verify3.log`（libcutils 遮挡实算 + audio 位数）、`build/c081-closure.log`（闭包与 thread_store）、
`build/verify-081-release.log`（脚本实跑）。
