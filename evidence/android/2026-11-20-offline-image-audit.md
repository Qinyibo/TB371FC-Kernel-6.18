# 离线镜像对照 · 2026-11-20

## 样本与来源

- **R5** 为本机 `tb371fc-last-20261116` 保存的 ColorOS 16 v27 + R108 / KB50 #50。2026-11-15 历史采样显示 Android 16 / SDK 36、vendor Android 11 / SDK 30。该次采样的 product device 为 `OP615EL1`，设备物理身份按 Lenovo 板级出处核实。整包清单的 `device_runtime_verified=false` 与单次已启动记录分别保留。
- **ColorOS KEEP** 为 2026-11-07 的 KEEP + 鲸鲮候选。本轮比较其 boot 镜像。
- **OriginOS iter35** 为 `originos-super-32m` 本机清单中标记的诊断启动样本。这里的 vendor/odm 哈希来自该清单。其他 OriginOS 实验和运行记录独立归档。

## Boot 二进制核对

三个样本均为 Android boot header v2、4096 字节页、header OS 11.0.0，并包含以 FDT magic `d00dfeed` 开头的 DTB 区。以 header 中的长度和页对齐切分 kernel、ramdisk 与 DTB，逐区求 SHA256。OS 字段记录 boot 头的版本值，R5 Android 用户空间的版本来自历史 `getprop`。

| 样本 | 完整 boot SHA256 | kernel SHA256 | ramdisk SHA256 | DTB 区 SHA256 |
| --- | --- | --- | --- | --- |
| R5 | `9cce59f34b1c67cfbfbd0fbc4b8947788d9520e35580f50ca9bfd4fb6e341a21` | `36ecd89712bc20b0b86da94909447d401f6ad441efe4212cbfdfd8629d0faa03` | `07cda2282d9902bed712aa7d78de20038667a20e5a02606a47e9dcfc532a533e` | `ddc85af65ee39321a6f67b76ad2255551e005e1cba769990f6bc4c4fe70bc3fb` |
| ColorOS KEEP | `5b4acefcc109ece2d3b84ce646b3496de6dfe2dc4b33d459bd2557d4d9a38b3a` | `acc123ce440dd4f578e1fe7005e56daf783abfe97998d89730d9b8acd566f64e` | `07cda2282d9902bed712aa7d78de20038667a20e5a02606a47e9dcfc532a533e` | `f33c24db2bbd74161f1a134ddc45f4022eab3384fedcaecffb0011d1f9d2ace3` |
| OriginOS iter35 | `f9c0bc5709d9c4d2c9a09b03e923d0e3d4e2aaec72d71793b6e42c4a0139987d` | `36ecd89712bc20b0b86da94909447d401f6ad441efe4212cbfdfd8629d0faa03` | `1d0a314889e0b5107e5e601bf5b3e588fd2ad865aa05eea38a2cdc3fd6317242` | `ddc85af65ee39321a6f67b76ad2255551e005e1cba769990f6bc4c4fe70bc3fb` |

R5 与 OriginOS iter35 的本地独立 DTBO 文件哈希一致，`d82c51b5b85c8a9c7d8a163d4fc24e61f7abbd93f5728a7235dcfb809e3b8b17`。DT table v0，有 14 项，表内总长度 4,299,963 B。R5 的 DTBO 来自历史分区对照，R5 整包保留原 DTBO。R5 与 OriginOS iter35 的 kernel 和 DTB 区逐字节一致，ramdisk、system、vendor、odm 不同。ColorOS KEEP 与 R5 的 ramdisk 相同，kernel 和 DTB 不同。

## Vendor 与 ODM

| 样本 | vendor SHA256 | odm SHA256 | 证据 |
| --- | --- | --- | --- |
| R5 | `ae4b291db68eda3ed1155aa2b32a019c30983c7c8379f5f83faa8bc8eac2168f` | `eec06da5d0fbab6808028cc7341a495ed810de30b7f931db988ca664a9525a17` | 对独立分区镜像实算，与 R5 清单相符 |
| OriginOS iter35 | `907fd0b430ee6d01957746913d6f18d0013de6e31b0ebc646ca60ef0a71ae490` | `5e4b6ea228c4f1c7c867981e2c42237177c6f2789581495b990ae44e6518d2e2` | 对 vendor 镜像实算并与清单匹配，odm 哈希取自清单 |

对 R5 `vendor.img` 使用 `debugfs -R` 只读读取 `/build.prop`、`/etc/vintf/manifest.xml` 和 `/lib/modules/modules.load`。结果为 Android 11 / SDK 30，FCM 和 kernel target level 均为 5。模块加载清单有 8 个条目。使用 `readelf -p .modinfo` 检查离线提取的 `lcd.ko`，得到 `vermagic=4.19.325-perf+ SMP preempt mod_unload modversions aarch64`。暂未比较每个模块的符号 CRC。

R5 图形库的离线字符串显示 `libGLESv2_adreno.so` 引用 `libgsl.so`，后者含 `ioctl_kgsl_device_getproperty` 等接口名称。vendor 镜像还含 `gralloc.kona.so`、`vulkan.adreno.so`、`audio.primary.kona.so` 和 `camera.qcom.so`。这些是 Android 图形与 HAL 耦合的静态证据，运行行为仍需按组合验证。

## 原有模块和 ramdisk 的逐项比对

对 OriginOS iter35 的 `relabel-v2/vendor.img` 实算 SHA256，与其清单一致。从两个 vendor 镜像各自读取 `build.prop`、VINTF 和 `modules.load`。两侧 vendor 都是 Android 11 / SDK 30，FCM 和 kernel target level 都为 5。两个 `modules.load` 的 8 项清单相同。逐一通过 `debugfs` 提取，使用 `readelf` 读取模块元数据。每对模块的 SHA256 相同，均有 `__versions` 节及 `4.19.325-perf+ SMP preempt mod_unload modversions aarch64`。

| 文件 | 两个样本共享 SHA256 |
| --- | --- |
| `usf_dlkm.ko` | `346073caf4512319f1ddbaedb0f63188cd2b7c72e4a50247aa70c1ee6fcad8fc` |
| `wil6210.ko` | `6c851c24896a282ac799b3994dee411bc65990b6d13698fb9f7d70e4ba411e62` |
| `msm_11ad_proxy.ko` | `eedc4898231dec2174d07a0c94a3614e216fb0881feeaada24213762904c5968` |
| `lcd.ko` | `2772dfaa7ed3c8325524020e7d31b67199bf3cee300271299164a5127933f0a7` |
| `llcc_perfmon.ko` | `38ea8e7d5b0b4c44d0f98eaeb9d5198d03338f8e674f82c4e7725e6396f988aa` |
| `mpq-adapter.ko` | `9f53edeb427bfd4d7c43851910858f51f9affad30e3eb0e7208adc7b8d12d750` |
| `mpq-dmx-hw-plugin.ko` | `f674e3b744499b854001040635d96e8c80ca04a9c342e4968abe6c491f74c3f0` |
| `rdbg.ko` | `5524bca346275cfb52f50814db9b938926bbcb74ffc2064a168a44185f33d96e` |

从 boot v2 按页对齐提取 ramdisk，两侧均为 gzip 压缩的 cpio。读取其中的 `fstab.qcom` 和 `init` 并求哈希。

| 文件 | R5 SHA256 | OriginOS iter35 SHA256 |
| --- | --- | --- |
| `fstab.qcom` | `ef90833a01ebb5ca8d1c03d047a6f957f14e51ff4278bd06cd653dc29cf1960e` | `ef90833a01ebb5ca8d1c03d047a6f957f14e51ff4278bd06cd653dc29cf1960e` |
| `init` | `c0c7cc1c8e1afb92bff602164f6aa1bb4103f5028d076216d8bef48496e2f4dc` | `1cf6efb91e66080635a735d5f3b2708e16d7e5a8c42c330306492994fba52b7a` |

这组样本共享 4.19 kernel、板级 DTB、独立 DTBO、8 个已声明加载的 vendor 模块和 ramdisk 的 `fstab.qcom`。本轮在 ramdisk 里确认 `init` 不同，两个 vendor 分区整体哈希也不同。后续重点是 init 的启动路径、vendor/odm 的 HAL 和 SELinux。其余 ramdisk 与 vendor 文件尚待逐项归因。

## OriginOS iter35 的 system

`relabel-v2/system.img` 是 ext4 系列镜像。通过 `debugfs -R` 读取 `/system/build.prop`，确认 Android 16 / SDK 36，系统声明的安全补丁日期为 2026-05-01。

同一镜像的 `/system/etc/vintf/compatibility_matrix.5.xml` 声明 framework level 5，列有 4.14.180、4.19.110、5.4.61 三种 kernel 版本条目及相应配置。镜像也包含更高等级的矩阵。待确定候选内核后，通过各分区合并后的 VINTF 清单和实编内核配置运行 `checkvintf`；本轮只核对了 XML 中的声明。
