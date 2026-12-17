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
