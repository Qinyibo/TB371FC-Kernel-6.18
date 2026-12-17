# 77 · Venus Codec2 的 LineageOS 23.0 Soong 构建接力

## 当前状态

**本报告的 Soong 构建阶段已完成。后续实机首帧验证记录见[报告 78](78-2026-12-08-VENUS-CODEC2-IOVA-FAULT.md)，当前状态为 `PARTIAL / BLOCKED`。** 平板运行 MisterZtr 的 [2026-01-09 Vanilla EXT4 GSI](https://github.com/MisterZtr/LineageOS_gsi/releases/tag/v2026.01.09-lineage23.0)，Android 16 QPR0、SDK 36，`BP2A.250805.005`，`lineage_arm64_bvN4`。日用设备仍使用默认软解。本轮只临时上传测试输入和探针，未更改镜像。 [平板运行时标识和依赖库哈希](../../evidence/2026-12-07-venus-soong/device-runtime.txt)

## 云端工作树

`/hy-tmp/tb371fc-soong-23.0/matched` 已初始化 Repo，使用发布时间之前的 LineageOS 23.0 manifest 提交 `ce1eaae520dadac5f7e53c6b64cc8bc71846fd0f` 和 GSI 发布标签 `a27d4ee6c2b6c5051f27608e498b484563e2b328`。已准备 Soong、Blueprint、frameworks/av、frameworks/native、bionic 等核心源码，并在 `external/v4l2_codec2` 放入报告 76 指定的三份补丁。GSI 发布标签与设备匹配，尚未拿到发布方的逐项目锁定清单，完整媒体 ABI 仍须用设备库检查。[报告 76](76-2026-12-07-VENUS-CODEC2-BUFFER-LIFETIME.md) · [源码提交及构建失败记录](../../evidence/2026-12-07-venus-soong/soong-checkpoint.txt)

云机恢复后，用 `CGO_ENABLED=0 go list -export -json std` 将同版本 Go 的 299 个标准库归档放入 `pkg/linux_amd64`，验证 microfactory 能继续处理 Soong 的源码依赖。随后换回 Android 16 r1 对应的 Go 1.23.4 和 build-tools。Google 源站连接超时的项目通过 GitHub 的 AOSP 镜像按相同标签同步。GitHub 分支项目可按 GSI 发布日期之前的提交补齐，保留实际解析到的 commit。 [镜像同步脚本](../../scripts/los23/native/sync-venus-soong-mirror.py)

补齐 VNDK 预编译库和 AFDO 配置后，`lunch lineage_arm64_bvN4-bp2a-userdebug` 已通过。构建输出确认 Android 16、`BP2A.250805.005`、arm64，随后 `m -j8 com.android.hardware.media.c2.v4l2` 进入 Blueprint。补入 `go-cmp` 后，使用 Android Go 和独立输出目录重新构建，Blueprint 继续到 VINTF 兼容矩阵依赖的 `kernel-config-soong-rules`。主机配置使用 Ubuntu 自带 OpenJDK 21，源码树从发布日前后的公开提交重建。 [复连后的构建证据](../../evidence/2026-12-07-venus-soong/soong-resume.txt)

补齐 `kernel/configs`、LLVM、XML 和兼容性测试的模块定义后，Soong 开始生成产品的 Ninja 依赖图。将 `frameworks/native`、`system/sepolicy` 和 `frameworks/base` 锁定到机上构建时间 2026-01-09 07:55:47 UTC 之前的分支提交，并应用 GSI 发布标签的对应补丁。完整 SDK 下载期间，独立诊断输出目录临时加载了经 Git blob 校验的 ICU API 文件。该次诊断通过了 ICU 校验，随后停在 ART 历史 API 缺失。 [依赖图检查记录](../../evidence/2026-12-07-venus-soong/soong-graph.txt) · [按提交校验下载归档的工具](../../scripts/los23/native/stage-venus-soong-archive.sh)

清华的 AOSP 和 LineageOS 镜像已批量补齐 31 个源码树。完整 Android 16 SDK、`r547379` Clang 20.0.0 和 Android JDK 21.0.4 均已就位。ART 测试引用的 `okhttp` 和 `apache-harmony` 已用同标签归档补齐。Codec2 目标诊断临时从依赖图排除 Virtualization 项目，越过 Microdroid 镜像签名规则的空输入后，继续到 CTS 的 `external/error_prone` 依赖。诊断构建退出后恢复产品配置。 [镜像批量同步与工具链校验](../../evidence/2026-12-07-venus-soong/soong-mirrors.txt) · [目标依赖诊断脚本](../../scripts/los23/native/diagnose-venus-soong.sh)

2026-12-08 更换云机后，从空白的 50 GiB 工作盘按原提交恢复。SDK 归档哈希与旧机记录一致，Android Clang、LLD、Go、JDK 及 Rust 已在新机运行验证。Clang 已生成 AArch64 对象，Soong 已通过 `lineage_arm64_bvN4` 产品配置并编译主机工具。源码归档暂存目录移至 Soong 源码树之外，避免扫描到未完成解包的 `Android.bp`。 [新机复现记录](../../evidence/2026-12-08-venus-soong/restore.txt) · [LineageOS 源码固定提交](../../evidence/2026-12-08-venus-soong/lineage-pins.txt)

12 月 8 日 10:37，修过的 `V4L2Decoder.cpp` 已编成 ARM64 vendor APEX 的目标对象。Codec2 APEX 打包首次执行时缺少 `mkfs.erofs`，已补入同版本源码。后续 Soong 构建完成并产出 APEX。候选在设备上注册成功，但 AVC 与 HEVC 均在首个输入缓冲处触发相同的 IOVA fault，详见[报告 78](78-2026-12-08-VENUS-CODEC2-IOVA-FAULT.md)。软件 Codec2 仍为日用默认。 [编译证据与对象哈希](../../evidence/2026-12-08-venus-soong/restore.txt) · [实机日志与候选哈希](../../evidence/2026-12-08-venus-soong/device-runtime-decode.txt)

## 实机测试输入

已生成两份 8 秒、30 fps、240 帧的合成样片，FFmpeg 4.4.2 用 `testsrc2` 生成 1920×1080 AVC（libx264、veryfast、CRF 20、GOP 60）和 3840×2160 HEVC（libx265、ultrafast、CRF 24、GOP 60）。将 MP4 分别通过 `h264_mp4toannexb` 和 `hevc_mp4toannexb` 无重编码导出。用 ffprobe 对照每个原容器包的 PTS 与对应 Annex B 包的字节长度及连续偏移，写为 `长度 0 PTS微秒`。码流和元数据保存在同一云端目录的 `test-clips/`，以及本地 `artifacts/2026-12-07/venus-source/test-tools/`。

| 文件 | SHA-256 |
|---|---|
| `avc-1080p.h264` | `526d16c8116efb68481afa4f3723827bea4cca3fe59d2cadce32b4685b830ab9` |
| `avc-1080p.h264.info` | `c6a8689f8ae47018ef3ea341305a3970903cfdb712040203dab52032f907838a` |
| `hevc-2160p.hevc` | `2fca1cabba3c6be3a44af502050e0ad87a159363187071cd3521c069d8143467` |
| `hevc-2160p.hevc.info` | `4003359fc03389cefa02f34fff21f015fa256290ffec14ce3445eaa5122c7161` |
| `venus-mediacodec-probe.jar` | `d4266f23368281a106ae98f231c82b535211078bd005d56e4158ba3f5d243342` |

[MediaCodec 探针](../../scripts/los23/host/VenusMediaCodecProbe.java) 以 SDK 36 编译。新增 `--elementary 文件 宽 高 帧数` 支持显式选择硬件组件，并检查组件属性、输出帧数与 EOS。`--elementary-software` 只用于软解对照。1080p AVC 软解 240/240 + EOS，4K HEVC 软解控制在 60 秒时已输出 152 帧，未跑完。候选服务还未构建，没有新的硬解实机结果。[软解对照日志](../../evidence/2026-12-07-venus-soong/software-control.txt)

候选构建完成后，先检查服务和两份运行库的 `DT_NEEDED`、AIDL 接口及运行时符号，再以临时服务和明确的组件名开展真机测试。以同一 boot ID 下的帧数、EOS 和 Venus 日志确认结果，测试后撤下候选服务。
