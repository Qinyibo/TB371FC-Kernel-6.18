# 83 · Venus Codec2 迁回旧构建机

2026-12-08 北京时间。后续从旧构建机的 `/hy-tmp/tb371fc-venus-handoff-20261208` 接手。新构建机的实测版本已迁入这个独立目录，旧机现有的 Soong 工作树仍在 `/hy-tmp/tb371fc-soong-23.0/matched`。

| 旧机交接目录下的路径 | 内容 |
| --- | --- |
| `source/v4l2_codec2` | 新机构建实测 APEX 时的 Codec2 源码快照。旧机工作树的 `V4L2Decoder.cpp` 和 `V4L2ComponentStore.cpp` 与此版本不同 |
| `codec2/` | Soong APEX、带调试符号的组件库、从实测 vendor 取回的 `vendor-payload/`、运行态探针 JAR |
| `build/` | Soong manifests、Ninja 构建入口和压缩命令清单、Codec2 补丁、原生 UFS vendor 打包与 super 生成脚本、探针源码 |
| `host-tools/`、`source/erofs-utils` | 已运行验证的 EROFS 1.8.3 工具及对应源码，Android Rust 1.83.0-dev x86_64 构建子集 |
| `kernel/`、`images/` | #15 有效配置、ramdisk 导入符号和诊断重建用符号表、累计媒体补丁、实测 Venus 诊断 `boot_a` |
| `tests/`、`logs/`、`evidence/` | AVC/HEVC 小样片、构建与元数据对照日志、实机证据 |

主体交接包传输约 94 MB。Rust 按 Codec2 构建命令保留 x86_64 编译器、Clippy、宿主库、标准库源码和加载所需的 `lib64`，传输约 121 MB。已有的 ACK 源码、内核 Image、测试样片和 vendor 基线直接复用。完整 Soong 工作树、构建缓存及磁盘镜像保留在原处。

## 实测候选与校验

`SHA256SUMS` 按文件校验主体交接包的 277 项；`SOURCE-SHA256SUMS` 对照新机导出的原始文件。Rust 归档另按 `host-tools/rust-transfer.sha256` 校验过，解包后 `rustc -Vv` 和 `clippy-driver --version` 均通过。旧机的大样片和基线单独核对如下。

| 旧机已有文件或迁入产物 | SHA-256 |
| --- | --- |
| `codec2/com.android.hardware.media.c2.v4l2.apex` | `587f6f1a10e4878a0d580af28772c73ff906c5fcf19f13d935aeacd6f8e1f21c` |
| `codec2/vendor-payload/lib64/libv4l2_codec2_components.so` | `cc24b1ddddf02ce989b14f6925a2c5f8a1c3b66fcda35cf662c2a3dd818b90c9` |
| `source/v4l2_codec2/components/V4L2Decoder.cpp` | `d59685d9500ebac6b28e085dd642558dbac05e950020974393fd2915e6564a2b` |
| `images/boot_a-venus-diagnostic.img` | `3cee07455ab398a729ca5bb9e4d3f7d79c4c3bfd45f30b509a72ccc99a5bd4c0` |
| `/hy-tmp/ack-61865-planA/out/arch/arm64/boot/Image.gz` | `821901b9b2150675294f1a47d16072d332cbf0318d7b740d8ccb81315215877b` |
| `/hy-tmp/ack-61865-planA/ufs-pack/run-20261207-165636/transfer/vendor-ufs.raw` | `eff225ee88b105b41b2fb7438fb95cc19572d18eac942cf890cd17698455058a` |
| `/hy-tmp/tb371fc-soong-23.0/test-clips/avc-1080p.h264` | `526d16c8116efb68481afa4f3723827bea4cca3fe59d2cadce32b4685b830ab9` |
| `/hy-tmp/tb371fc-soong-23.0/test-clips/hevc-2160p.hevc` | `2fca1cabba3c6be3a44af502050e0ad87a159363187071cd3521c069d8143467` |

## 接手入口

如需部署已验收载荷，旧机可从已有 vendor 基线重建。

```bash
handoff=/hy-tmp/tb371fc-venus-handoff-20261208
base=/hy-tmp/ack-61865-planA/ufs-pack/run-20261207-165636/transfer/vendor-ufs.raw
output=$(mktemp -d /hy-tmp/venus-repack.XXXXXX)
"$handoff/host-tools/fsck.erofs" --xattrs --extract="$output/vendor" "$base"
bash "$handoff/build/pack-ack618-ufs-cloud.sh" --stage-venus-vendor \
    "$output/vendor" "$handoff/codec2/vendor-payload"
"$handoff/host-tools/mkfs.erofs" -zlz4hc -T 1230768000 \
    "$output/vendor-dmaheap.raw" "$output/vendor"
"$handoff/host-tools/fsck.erofs" "$output/vendor-dmaheap.raw"
```

上述命令已在旧机构建并回读验证。旧机输出镜像 SHA-256 为 `17893d016d178f477fa3f94180ec7812b3b42e8c0a83d761ae02ae34e08f559c`，此前实机镜像为 `5290a0550075d820437b08b15c64de9bb822d461e512de96814c0beae7508f1f`。两份镜像各解出 2943 项，逐项比较路径、文件内容或链接目标、文件类型和权限、属主、设备号及 xattrs，结果一致。迁移期间的验证覆盖归档校验和旧机 vendor 重打包，4K HEVC 稳定性仍沿用实机报告 82 的结果。

如需修改并重编 Codec2，使用交接中的源码快照、固定 manifests 和产品 `lineage_arm64_bvN4-bp2a-userdebug`。旧机原有 Ninja 图曾报 Rust 路径缺失及其他重复规则。Rust 和 EROFS 源码已集中存放，恢复构建时在独立工作树按 Android 原目录布局接入这两项，依 [Soong 复现报告](77-2026-12-07-VENUS-SOONG-BRINGUP.md) 重新生成对应目标图，再核对依赖范围。旧机的完整 APEX 编译尚未复验。编内核诊断模块时用实机有效配置核对 ABI，`kernel/repro-media.Module.symvers` 属于诊断重建输出。

当前实机卡点仍为 4K HEVC 的偶发停滞和少帧。实机复现与取证流程见 [Venus 交接](../../HANDOFF-2026-12-08-VENUS-DMAHEAP.md)和[报告 82](82-2026-12-08-VENUS-DMAHEAP-PERSISTENCE.md)。
