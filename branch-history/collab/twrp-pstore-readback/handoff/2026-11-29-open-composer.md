# 无 TF 卡 Composer v4 实机与迁移交接

2026-11-29 北京时间 23:50–23:56，device01，spinel A 槽，Linux 6.18.64-tb371fc-android16-firststage。状态为 **PARTIAL**。仅刷写 recovery_a，六个 UFS LUN 和 97 个实体块节点在 Android 候选中受只读保护。回退镜像使用同机完整 recovery_a 备份。

沿用天马与背光内建、主线 DRM 名称 msm、NBD 网络命名空间隔离。第二阶段 Image、DTB、cmdline 和 system、data 摘要与天马轮相同。vendor 改用 Composer v4，initramfs 更新了 NBD vendor 的长度和抽样摘要。内核固定基线为 `fd7cfd39c88596fec816639ad83cbf3e9d316372`，沿用[无卡交接的内核补丁和构建流程](2026-11-29-cloud-reproduction.md)。[完整配置、镜像摘要和实机证据](../evidence/2026-11-29/cloud-resume/device01-open-composer/)

84.224 秒完成 data 校验，85.232 和 86.238 秒分别通过 system、vendor 只读 NBD 抽样，86.245 秒开始 Android 首阶段，两项 BoringSSL APEX 自检均通过。101.002 秒 init 自动启动 Composer，102.362 秒查到其 VINTF 声明。认证 ADB 确认 Composer 已注册、PID 725 持续运行、DSI connected 和模式 2944×1840。AIDL Allocator 缺失，SurfaceFlinger 与 Zygote 多次重启，八次 `sys.boot_completed` 均为空。取证后返回同机 A 槽 Fastboot。

上游 TF 卡 test-073 已实测 system DMA-BUF 和 MSM PRIME 导入，Android 缓冲区分配仍失败。无卡路径已经跨过原厂 Composer 崩溃，到达同一类图形栈阻塞。下一轮接入适用于本机的配套 Allocator 与 Mapper，沿用上游的 Android 缓冲区分配探针，随后测 EGL 和启动完成属性。 [上游 test-073](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/blob/a9269287880af4b28d0010b612410c52c4733495/docs/PORTING/39-2026-11-29-LOS23-TEST-073-SYSTEM-DMA-HEAP.md)

## 构建与复现

- [Composer 构建](../scripts/los23/native/build-open-composer.sh) 固定 AOSP android-16.0.0_r3 的 DRM Composer 和 hardware/interfaces 提交，固定 AOSPless ARM64 和 SDK 36 ARM64 vendor 校验值。使用 Clang/LLD 21、Meson、Ninja。SDK 36 Linux Build Tools 来自 Google，发布清单的 SHA-1 为 `b0b6376977657e8ad9b969bacf4093601da2c6fb`。解包 aidl 及配套 lib64/libc++.so。AIDL 接口用冻结版本生成，ELF 动态依赖确认包含 Composer v4。实测 ELF 为 `604517317d20b557daea90036dbdcc9dae367637e99f50f8958884acd9099bd5`。按归档脚本在另一绝对路径重建成功，带调试信息的 ELF 摘要为 `440d0a32adbe363359fda5a56e0f7cf66a3edc92b03c7277a76479b916683e27`，实机结果归属于前一份产物。
- [vendor 注入](../scripts/los23/native/prepare-open-composer-vendor.py) 复用 test-072 的服务替换和私有 SDK 库方案，自动启动服务。使用 EROFS tools 1.8.10 和 debugfs 1.46.5，使用 xattr 捕获和 PAX tar 在无 loop mount 容器内构建。回读核对文件、所有者、权限、链接、标签及 24 个私有 SDK 库。输入 vendor 为上一轮的 sdk36-vendor，输出镜像摘要见证据。
- [NBD 打包](../scripts/los23/native/repack-configfs-ncm-cloud.sh) 使用 `TB371FC_NBD_IMAGES`、`TB371FC_NBD_ISOLATE_NET=1`、`TB371FC_WATCHDOG_OPEN_TIMEOUT=1120` 和 data-first。替换 transport 的 images.sha256 中 vendor 行。保留 data 的压缩清单和分块，system/vendor 的原始镜像由 [NBD 服务](../scripts/los23/host/serve-native-nbd.py) 分别校验。[主机采集器](../scripts/los23/host/test-native-los.py) 使用 `--ncm --nbd --boot-probe`。
- 迁移包放入本机 `artifacts/2026-11-29/migration/`。大小 125,779,524 字节，SHA-256 `59c59676948e0ff7740f4989195a682230bcf30494814f37f742f713df959b64`。包内有 SDK vendor、实测 Composer、固定工具包、最新内核和第二阶段基线载荷、R108 私有内核与打包依赖、历史有效补丁和配置。解包到新云端工作目录后，按 [云端构建环境记录](2026-11-29-cloud-reproduction.md) 重新安装工具链和检出项目。原始 system、两个 vendor、data 分块和本轮完整候选在本机 artifacts 中，回退镜像与厂商固件亦保留本地。完整镜像、受限输入和原始串口日志只在私有工作区处理。

## 2026-11-30 收尾

研究分支 `7f9ac2bb1c9171b760070020ee6b0a970183b90f` 新增 test-074，把 ARM64 minigbm Allocator 和 stable-C Mapper 加入 072 的 vendor。该提交记录离线镜像校验及 TF 卡读回。下一轮可复用其接口和打包流程，接到当前无卡 vendor，验证 Android 分配返回值、SurfaceFlinger、DSI 首帧及 `sys.boot_completed`。[上游 test-074](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/blob/7f9ac2bb1c9171b760070020ee6b0a970183b90f/docs/PORTING/40-2026-11-29-LOS23-TEST-074-MINIGBM.md)

旧云端项目目录从约 65 GiB 降至 120 MiB，只保留 `migration-ready` 中已校验的迁移主包。本地 artifacts 从约 30 GiB 降至 5.8 GiB。迁移主包已核对 SHA-256，使用本机 Zstandard 解码后列出的归档成员与云端一致。配套的 `packaging-source.tar.gz` 保存当时使用的 R108 打包脚本差异和旧 NCM 基线脚本，摘要在同目录 `supplemental.sha256`。实验 system、vendor 与候选分区镜像保留于本机 `artifacts/2026-11-29/resume/`，可写 data 的 gzip 和 19 个分块在 `open-composer-local/transport/`。

北京时间 00:05–00:08，在同一台 device01 的 A 槽恢复完整 recovery_a 备份。Fastboot 写入返回 OKAY，TWRP 读回 104,857,600 字节与备份 SHA-256 一致。经 TWRP 重启到系统，认证 ADB 读取 `OPD2413_15.0.1.801(CN01)`、`_a`、`4.19.325-perf++`、`sys.boot_completed=1`，C15 中再次读回 recovery_a 摘要一致。C15 恢复为 **DEVICE_VERIFIED**。[恢复记录](../evidence/2026-11-30/c15-restore/)
