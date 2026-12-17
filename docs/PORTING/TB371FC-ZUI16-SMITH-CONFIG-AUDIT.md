# TB371FC 原厂 ZUI / smith-dog v2.2 内核配置审计

日期：2026-12-05。读取本地归档和上游发布镜像；未刷机，未改配置。为协作开发提供参考，不是可直接套用的 defconfig。

## 样本与方法

- **原厂对照**：同机 2026-09-20 归档的 `live_config.gz`，解压后 SHA-256 `23d3db565be3cd6cfc07bb90541d971dc70e6a6ce3516360155b8fd15590e726`。与同批 `boot_a.img` 的 kernel payload 解出的 IKCONFIG **逐字节相同**；boot SHA-256 `8cd7983cb3ea7436a41a900aa48760527bd5ece3b9c2702108b49d274b103f58`，内核横幅 `4.19.157-perf+ #1`，构建日期 2024-11-29。另有本机 ZUI16 配置归档与之相同。
- **smith-dog**：[v2.2 发布页](https://github.com/smith-dog/kernel-tb371fc/releases/tag/v2.2)的 `boot-v2.2-pure-flash.img`，boot SHA-256 `620919361e9e0825889703c932d210e1684b7a9a626db8868090623212197a2b`，内核 `4.19.325-perf++ #789`。其 IKCONFIG SHA-256 `83c2af88f1cf74af33d04fbb5dd3dd1f61dfffcd284ff4e793e97c89c9a48241`，与固定提交的 [config-v2.2.txt](https://github.com/smith-dog/kernel-tb371fc/blob/c3df39c507c11eebb124224bd34e3ab701b6d1f3/tb371fc/config-v2.2.txt) **逐字节相同**，没有拿 v1.x 的 n86 配置冒充当前镜像。
- 以符号为键比较，忽略排序与注释，区分 `n`（明确关闭）和 `absent`（本份配置没有该符号）。原厂记录 5,236 项，v2.2 记录 5,314 项，并集有 **169 项不同**。其中 49 项是未出现→内建、21 项是关闭→内建、1 项是模块→内建；另外有 56 项只在 v2.2 出现但仍关闭。版本、编译器、Kconfig 依赖和通用功能均会产生差异，169 不是误开的硬件数量。[逐项差异 TSV](tb371fc-zui16-vs-smith-v2.2.tsv)保留全部 169 个符号，字符串值不入库。

## 原厂与 v2.2 的重点差异

| 符号 | ZUI16 实机 | smith-dog v2.2 | 如何解读 |
|---|---|---|---|
| `USB_REDRIVER_NB7VPQ904M` | n | y | 确实从关闭变为内建；需另查 DT 及 I2C 绑定，不能直接当本机标配。 |
| `USB_REDRIVER_PS5169` | y | absent | v2.2 未出现，不等于显式 `n`；不能用 NB7 的配置替代板级证据。 |
| `TOUCHSCREEN_GOODIX_BRL`、`GOODIX_BRL_I2C` | absent | y | 多编了 Goodix Berlin/I2C；不能凭此把本机面板触控认成 Goodix，也不要混同原厂 Goodix 指纹。 |
| `TOUCHSCREEN_NT36532` | y | y | 诺瓦触控在两份配置均内建；分辨绑定仍看设备树和日志。 |
| `CNSS_QCA6390` | n | y | Wi-Fi 配置变化；原厂符号为 `n`不代表板上没有 QCA6390，也不表示新版配置错误。 |
| `KSU` | absent | m | 这是编译选项。v2.2 的 pure 与改过 ramdisk 的包不是同一启动方式，配置为模块不代表模块实际已加载。 |

**关于 TB-Q706F／Paladin：** [smith-dog 自述的源码基线](https://github.com/smith-dog/kernel-tb371fc/blob/c3df39c507c11eebb124224bd34e3ab701b6d1f3/README.md)确实是 TB-Q706F/Z（Paladin）。但原厂和 v2.2 的配置均未出现命名包含 `PALADIN` 或 `Q706` 的符号。现在能坐实的是：存在一批额外启用的选项，且 NB7、Goodix Berlin 最值得核对；**不能仅凭这次 diff 给它们逐项认定 Paladin 来源或板上实际使用**。逐项归因须对照最早引入该符号值的提交、原厂树与发布版实际合并后的 FDT，再看驱动绑定。不要整份照搬到 281。

**证据标签更正：** 先前参考中的 test-246 是项目封存的 4.19 对照，内核横幅实为定制 `4.19.325-perf+ #53`，并非未经修改的 ZUI 内核。它的 FDT 与事件仍可作同机对照；其 IKCONFIG 不作原厂证据。本次原厂 `/proc/config.gz` 独立确认 NB7 `n` / PS5169 `y`，原判断可保留，来源应以本页为准。test-246 和 v2.2 的配置另比仅 19 项不同，不能拿来替代真正原厂对照。
