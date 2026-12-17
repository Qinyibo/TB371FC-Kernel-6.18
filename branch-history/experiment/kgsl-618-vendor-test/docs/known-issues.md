# 已知问题与状态边界

| 项目 | 状态 | 证据或下一步 |
| --- | --- | --- |
| 2026-12-12 新候选 | `BLOCKED` | 黑屏循环重启，不能标记为可用基准。见 `docs/PORTING/2026-12-12-FINAL-ACCEPTANCE-RECOVERY.md`。 |
| `fastboot boot` | `BLOCKED` | 实机返回 `FAILED (remote: 'unknown command')`。使用已授权的 A 槽刷写路径。 |
| 完整 Venus 固件 | `BLOCKED` | 当前资源恢复清单仍缺少完整 `venus.mdt` 输入。 |
| QS 音频树外依赖 | `UNKNOWN` | 功放补丁和历史实测证据保留，用户空间依赖需单独恢复。 |
| ColorOS 17 | `UNKNOWN` | 已建立接口骨架，尚无实机验收。 |
| AOSP | `UNKNOWN` | 已建立接口骨架和 C2-V4L2 共用层，尚无完整系统镜像。 |
| OriginOS | `UNKNOWN` | 已建立接口骨架，尚无实现和实机验收。 |

历史 `DEVICE_VERIFIED` 记录只对记录中的镜像、配置、固件和设备轮次有效。编译、模块加载、HAL 枚举不能替代实机验收。
