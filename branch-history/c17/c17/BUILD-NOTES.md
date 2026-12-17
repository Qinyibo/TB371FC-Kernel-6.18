# 2026-12-17 离线核对

## A

未动原目录，使用 #41 的源码副本、原配置、固件及 SukiSU 链接冷编。原脚本只编 Image.gz，本轮同时生成历史 DTB 和 modules。比较时仅从 Module.symvers 选择 vmlinux 导出。第一次显式传入时间和版本改变了 init/version.o 的弱定义。保留原源码，使用 temp-meta.mk 恢复临时占位，增量重链，最终版本仍为 #41。以下结果来自这两步，尚未在第三个空目录做全套二次冷编。

| 比较对象 | 结论 |
| --- | --- |
| .config | 6a430d9c3fec042ffe7ec4b397abc9bc20c049b779b122bc431420a5b5162d79 一致 |
| 生成头文件、历史 DTB | 两个 generated 目录的头文件逐项相同，DTB 为 1c7b7f7d6bc1e4ef712070883c6a37a4bfbf67c1b6769d2baa8c9c8d1eb842a7 |
| 16,207 行内核导出 | 6af2a62674738081957a3a244e40390de759603701fc27f5b2671d8a05589f88 完全一致，含 4 个零 CRC |
| 原 Image.gz | d3e6bbbe63797af1453c54ac2041c34ca1f0479d7dfa7bd38b15f6c16a8bd932 |
| 本次 Image.gz | c73674c2acdd22aea04ffbff27051a684950ce028c67cc3fd41b7d2d39b02eab |
| 原始 Image | 两份均为 50,391,048 字节。72 字节不同，全部在 vDSO、vDSO32、vmlinux 的 GNU Build ID 与预置 dev、dev/console、root 三项的 newc mtime。原 CPIO 时间早于最终链接两天。保留各自 ID，不宣称哈希相同 |
| 原存 thermal-generic-adc.ko | .text 相同。剔除调试信息和 Build ID 后比较副本一致。没有更改装机文件 |

运行 `python3 compare41.py 原始Image.gz 新Image.gz` 严查预定字段外的全部字节。调试路径、工具及构建目录可能影响 Build ID。A 的历史 DTB、裸模块不能复原完整 RC3。原系统是混合来源的 110 个 boot 和 13 个 vendor 模块。在核对的 113 个同名树内模块中仅 20 个 .text 相同。

## B1R

以原始 ACK 归档展开并重放本目录补丁后，与独立准备树做全量比对。使用 A 对象目录的隔离副本，移除旧的 hi1339-raw.ko 构建残留，仅重编发生变化的依赖，验证同源装机清单。build.sh 提供新目录构建入口。未使用原版工具和缺件替代哈希推断 B0 通过。

* #42 的生成配置相对 #41 只有 UHID 从未启用改为内建。RC3 DTB 哈希为 0e3c25cbfaa5d98ec1d30c194b03d64ae7e666cd091cd6e7cdc803ca75c8d229。
* 内核导出差异仅为 cpufreq_frequency_table_verify、inet_rcv_saddr_equal、inet_sk_get_local_port_range、inet_csk_get_port 从零变为有效 CRC。0001 排除了 genksyms 不能解析的私有跟踪头。cfg80211 需成套重编。
* 109 个 boot、13 个 vendor 模块，7,146 项导入与所属符号表核对。须使用相应版本的整套模块，镜像层核验和实机启动另行判定。
* UFS 诊断与实验依据见 [ufs](ufs/README.md)。候选以 B1R 为共同对照。不能用版本号、编译成功或 encrypted 状态认定性能提升、密钥兼容或存储长稳。

## 三组输出

| 目标 | Image.gz SHA-256 | 与 B1R 的差异 |
| --- | --- | --- |
| B1R · #42 | `f8d5749c036d1fd4f001a3c2feb6314757bf630216d5069acf1db4fef3898cd8` | 未动上游 UFS、F2FS、块层及 fscrypt |
| U1 · #43 | `515be54703bf1c01bfb119e512af1cf42bc54adf1e78d7f1b3ebffc732222b2a` | 只改本板 UFS 升档阈值 70 → 55，配置、导出表和全部装机模块相同 |
| ICE · #44 | `f5b779315b4aa613683750be21935364f99f961c2cbd1005746a5ee50c44d23c` | 已撤回 04。增加 05 和独立 ICE 设备树，启用 SCSI_UFS_CRYPTO，并由 Kconfig 选入 SCSI_UFS_VARIABLE_SG_ENTRY_SIZE 与 QCOM_INLINE_CRYPTO_ENGINE。sg.ko 随符号变化，不能混用 |

每组均使用相应内核和模块的构建副本，通过 122 个装机模块、7,146 条导入、依赖先后、文件名、强引用、Build ID、非零 CRC 和统一 vermagic 核对。打包前后分别核验。U1 与 B1R 可共用相同模块集。ICE 只保留内核、DTB 和配套模块，没有制作可用于现有数据卷的启动组合。编号是本次构建标签，哈希用于定位实际构建，其他工作目录或调试信息可能改变 Build ID。

## B0 仍缺的输入

从归档和本地同源工程已匹配 BOARD 53/56、处理后的 OOT 68/71、固件 9/9 和 Venus 4/4。原始 host.sha256 的五项没有匹配。使用 Slate 源码和 Ubuntu 工具生成的供体配置对照是 `0b78d8d4663aee016be149407e7eb02a1ebb2aa14dddfdfcd8ddb2a5f0ede22c`，未命中原 config.sha256。此配置中保留的 KSU 是 Slate 集成，不能据此判断供体原构建。原工具链、带板级补丁和 Venus 0012 的 SRC 尚未复核，原始符号表未复现。

如果有人保存旧工作区，优先提供 [三份原始 BOARD 文件](b0-missing.sha256) 和可以复原 SRC 的源码快照或补丁顺序。无需设备镜像、设备身份、密钥和日志。若均已丢失，可继续以 B1R 的 Slate Goodix、NT36523、QS 实现维护独立分支，保留原锁文件供后续核对。使用 recover.py 时需要完整 Git 对象，构建 B1R 无需运行缺件恢复程序。

## Slate 镜像层的离线检查

B1R 和 U1 的 boot v2 副本沿用原命令行和 RC3 DTB，内建 UHID 后去掉对应的外置模块和一条加载记录。实际 init 顺序中 109 项均存在，5,923 条内核引用及 1,223 条模块间引用均匹配。13 份 vendor 模块中 11 个 .text 与旧件不同，无法保留原 super 混装。共同 vendor 副本仅替换这 13 个模块，2,746 个其他文件和符号链接内容一致，2,967 个节点标签齐全，34 份 VINTF 文件未改，严格策略编译返回 0 且摘要与 RC3 相同。离线 super 逻辑分区回读 12/12，仅 vendor_a 变化。未验证运行时 VINTF、真实硬件、音频、写入可靠性、性能或能效。所有私有镜像与设备证据仅留在本机。
