# 历史分支审计（2026-12-12）

本日第一次同步执行了 `git fetch --all --prune`。下表记录远端分支最新提交，历史源码、脚本、设备树、配置、HAL、资源和证据均以提交树为审计范围。

| 分支 | 最新提交 | 审计结论 |
| --- | --- | --- |
| `release/6.18-preview-v1` | `a75795364cfd16a9b9201669aa54932de712f7df` | 早期 ACK 6.18 发布源码和补丁来源，含大量历史源码树和私有资源变化。 |
| `collab/ack618-usb-bugfix` | `979d8de22826dbc33b22b85828ae4cda54898ce5` | 当前硬件验收和 USB/UFS 交接基线。 |
| `collab/integrate-618-batch1` | `c489a69b56d274b3c482ad4e2f425899d017b449` | 相机、充电、传感器和工具源码批次。 |
| `collab/integrate-618-batch2` | `bff9ec2d6ae1bec2df63774ec3f2e5eee6bb452c` | QS 音频、WCD938x、USB Audio 和 fuse 适配批次。 |
| `collab/integrate-618-batch3` | `b8ad652cc34fa69c8871e4264a6b0cfdd0085760` | QSEECom、相机、gralloc 和传感器补充批次。 |
| `collab/integrated-qs` | `46845ab511487f725d2a8be821d2245372f2d4aa` | QS 音频树外补丁和诊断工具，默认不启用。 |
| `collab/camera-native` | `179b12525521e56a197096eeeee05d6dd178e07f` | 相机原生 bring-up 历史，需按功能文档复用。 |
| `collab/ufs-native-281` | `c6b4d86c89fda4d81d2d1d294c65951499b69c72` | UFS 原生启动和四扬声器实机证据。 |
| `exp/native-display-6.18` | `9ae8564d2bb961dc32ed95da5c4d776c1bf8749f` | 显示、背光和 144 Hz 实验分支，保留为来源记录。 |

`camera-native`、`ufs-native-281` 和 `exp/native-display-6.18` 与当前分支无法建立共同祖先，不能直接用三点 diff 判断完整性。已通过分支提交树、路径清单和已有 `docs/PORTING/`、`evidence/` 记录登记其有效内容。后续转换补丁必须写明原始提交和来源分支。

## LOS 收尾复核

本轮执行 `git fetch --all --prune`。远端新增 audit 分支，experiment/kgsl-618-vendor-test 从 47b8c8bcb 强制更新至 65d3032fb。下表为相对 388d815aa 的路径差异，按禁用重命名检测的 A/M/D/T 分类统计。保留历史分支，不合并实验改动。

| origin 分支 | 提交 | 树 | 差异 |
| --- | --- | --- | --- |
| codex/third-party-os-base | 388d815aa49bd785e9b6b5f4fb7717d02b2cfbf5 | c01a6d5820f90bee98bae7e120cd5964cd582971 | 一致 |
| main | d2b9cf8b2591499fd60ac0eb83978164b3caf458 | f9abf3ab92a9e34d65d6d37fd9162aee5456c8e2 | {'D': 648, 'M': 1, 'A': 27} |
| release/6.18-preview-v1 | a75795364cfd16a9b9201669aa54932de712f7df | 911a99d71a9cc3cab0ff9d6242ab1d47830e3ffe | {'M': 4, 'A': 91997, 'D': 198} |
| collab/ack618-usb-bugfix | 979d8de22826dbc33b22b85828ae4cda54898ce5 | 75e1dad5e96fb0f112edb091819ff1428158928e | {'M': 3, 'D': 127} |
| collab/integrate-618-batch1 | c489a69b56d274b3c482ad4e2f425899d017b449 | 8dc63bb2370c64f70b76bfd11cdf72d0248a237f | {'A': 2257, 'M': 19, 'D': 299} |
| collab/integrate-618-batch2 | bff9ec2d6ae1bec2df63774ec3f2e5eee6bb452c | dcd340bb110ed5708acc60a693107bb898ba8e68 | {'A': 2257, 'M': 17, 'D': 294} |
| collab/integrate-618-batch3 | b8ad652cc34fa69c8871e4264a6b0cfdd0085760 | 6bf3e0153566a02c9acd462655bccce16516ea5c | {'A': 2257, 'M': 12, 'D': 171} |
| collab/camera-native | 179b12525521e56a197096eeeee05d6dd178e07f | 781039bf16dc7ec499f6677f2e966d8defc2c124 | {'A': 2199, 'M': 4, 'D': 456} |
| collab/ufs-native-281 | c6b4d86c89fda4d81d2d1d294c65951499b69c72 | df0ecfb3ad793eaee99eb10eeb149295081e0981 | {'A': 2192, 'M': 2, 'D': 472} |
| audit/r5-618-compat-20261212 | b7c12db7e8d8ad7c27b493be7463de8bfed20361 | a44fe9f9c0bfa7065395378e5ce45bbcc013e5fd | {'A': 2260, 'M': 12, 'D': 171} |
| experiment/kgsl-618-vendor-test | 65d3032fb7215ffd20cdb3c5c9898bf5428d2bf1 | b8f61f7c6bd516262208498be39534a6a0044722 | {'M': 1, 'A': 6} |
