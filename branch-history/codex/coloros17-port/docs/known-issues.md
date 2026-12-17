# 已知问题与状态边界

| 项目 | 状态 | 证据或下一步 |
| --- | --- | --- |
| LOS v3 | `DEVICE_VERIFIED`（限定范围） | [冻结报告](validation/2026-12-12-los-v2.md)。未覆盖外设全矩阵、长稳及峰值性能。 |
| ICC 与原厂服务 | `PARTIAL` | ICC debugfs 两条警告。nvram_cc 启动异常，wfdvndservice 一次崩溃后恢复，投屏未验。 |
| 早期候选 d216aa2d | `BLOCKED` | 黑屏循环重启，不能标记为可用基准。见 `docs/PORTING/2026-12-12-FINAL-ACCEPTANCE-RECOVERY.md`。 |
| `fastboot boot` | `BLOCKED` | 实机返回 `FAILED (remote: 'unknown command')`。使用已授权的 A 槽刷写路径。 |
| 完整 Venus 固件 | `DEVICE_VERIFIED` | LOS v2 硬解 8 组 288 帧与参考一致，长 HEVC 240 帧 EOS。 |
| QS 音频树外依赖 | `DEVICE_VERIFIED` | v3 四功放两轮校准检查与同步开声通过，用户确认暂停重播正常。 |
| ColorOS 17 | `UNKNOWN` | 已进入适配准备阶段，尚无 ColorOS 实机验收。 |
| AOSP | `UNKNOWN` | 已建立接口骨架和 C2-V4L2 共用层，尚无完整系统镜像。 |
| OriginOS | `UNKNOWN` | 已建立接口骨架，尚无实现和实机验收。 |

历史 `DEVICE_VERIFIED` 记录只对记录中的镜像、配置、固件和设备轮次有效。编译、模块加载、HAL 枚举不能替代实机验收。
