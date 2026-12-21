# TB371FC #23 内屏 HDR 离线材料

2026-12-20 · 仅供源码和既有证据对照。未连接设备、未挂载镜像、未启动构建或 WSL、未下载源码。只读打开本地离线构建树，目录中不含镜像、模块、密钥、用户内容、旧聊天或可执行程序。面板节点保留完整命令数组，不带其他设备树分支。原文中开源许可证和公开署名照录。

## 优先阅读

1. 从 `stock-panel/zui-panel.txt` 的 index 2、`stock-panel/panel-selection.txt`、`stock-panel/stock-twrp-live.nt36532.dts` 和 `stock-panel/dtbo/port-dtbo.02.nt36532.dts` 开始。原厂日志、stock/TWRP 树、板级 DTBO 反编译和后期 ACK 启动树各自保留来源。未将不同版本的 DTBO 认作同一文件。
2. 只认 `qcom,mdss_dsi_panel_spinel_tianma_nt36532_dsc_3k_video` 为这台平板的选择证据。旧启动参数给出 Tianma 与 dtbo_idx=2，ACK 节点及 #23 既有读数也为 Tianma。BOE 用于同机型另一屏体对照。部分树另有名称为 BOE NT36532 的历史别名节点 `mdss_dsi_sharp_4k_dsc_video`，单独保留其原名，不能把它当作已选屏。
3. ZUI 既有提取记录和两种 Spinel 节点都给出 `mdss-dsi-bpp=0x18`、DSC 每分量 8 位、压缩后每像素 8 位、HDR 开关和色度信息。峰值原始字段 `0x401640` 即 4200000，黑位 `0xc9e` 即 3230，未换算单位。这三个位深口径互不等同。静态 HDR 参数不能证明面板物理位深、抖动方式或原厂系统实际扫描格式。
4. `live-logs/23-bpc.log` 记录上限 8，`23-sf.log` 记录 NATIVE 和 HDR 类型为空。DSI-1 的 7 个连接器属性中没有 max bpc、HDR_OUTPUT_METADATA 与 Colorspace。`23-drm-live.log` 中三项 0 表示属性不存在，P010 4/8、RGB10 8/8 是全卡平面计数。M3 记录 60、120、144 Hz 均为 SDR。解码或合成输入格式不能证明内屏输出。未取得面板、DPU、DSI、DRM 和 HWC 全链路证据前不要宣布支持 10 位 HDR。
5. 优先查看 `kernel-ack/drivers/gpu/drm/msm/disp/dpu1/` 下的 dpu_hw_dspp、dpu_hw_intf、dpu_hw_dsc、dpu_encoder_phys_vid 与 catalog/dpu_6_0_sm8250.h，再对照 DSI host 及下列缺项。HWC 目录只保留能核实的板级补丁。

## 原始位置与版本键

| 代号 | 本地根和来源 |
|---|---|
| R | `E:\TB371FC-Repair-1219` |
| AR | `%LOCALAPPDATA%\Temp\opencode\archive-check-20261217`，仓库 `exp/a17-qpr2-batch3`，归档提交 `8a955ec8c354476c7721967bcf28fd2118ff7614`。按文件校对 Git blob，允许工作树换行差异。该提交只说明归档位置。 |
| B | `R/TB371FC-Kernel-Evolution`，`exp/a17-qpr2-batch3`，提交 `c5756ff22647b729bb4711f99bfaf4c638087f1a`。板级补丁的提交不等于 HWC 或 minigbm 上游提交。 |
| K | 本机 `TB371FC-Rescue-1219` 中的 `/root/ack-net.A9YKhA/build/src`。本次以只读文件句柄读取停止状态的本地文件系统，不启动发行版。 |
| K0 | AOSP kernel/common 6.18.65，项目记录分支 `android17-6.18-lts`，归档提交 `c22205f6c5bc5c483d45ffd8d39340a505976a2a`。构建树由快照展开，无 .git。分支据 AR/docs/PORTING/44-2026-12-01-TEST-119-TO-128-FREEZE-ISOLATION.md 第 5 行，提交据 R/round1/ack-61865.tar.gz 的 PAX comment 及 R/build-01a291a2-r2/stage.sh。归档 SHA-256 为 `7dc06cfc05654c57f1ad02494ca8403d29a052c7fe689dfbef88fce2f1dbc366`。44 份共有文件的原始参照与归档逐字节一致。 |
| K1 | 同一 ACK 基线上的板级构建树增量，源码已按实际内容复制。实际编译目录和实装模块之间的差异见下文。无单独 Git 提交。 |
| L | 原项目在机取证或本地构建比对，2026-12-20。日志不对应新提交，采集时点单独保留。P1V04、M3 是更早的 A17 实验，非本次重采。 |

## 已确认的改动与待核实边界

- `kernel-ack/patches/msm/` 包含 0003 的 DSI PHY、0011 的 dsi_manager 和 dpu_crtc、0014 的 SM8250 带宽、01-dpu 的启动扫描输出交接、03-dsi 的传输时钟和运行时电源管理。逐一核实差异路径和每条非空新增行在 K 中存在。相对 K0，MSM 内共 8 份源码变化。另附 K1 的 KTZ8866 背光源码。
- `patches/reference/0007-drm-msm-dpu-round-up-compressed-dsi-width.patch` 仅作对照。当前 dpu_encoder_phys_vid.c 与这份 ACK 基线一致，已有向上取整，无法据此认定额外应用过 0007。
- `patches/panel-history/` 包含面板 0002 两种屏、0004 的 60 Hz 对照、0007 的 120/60 Hz 和 0010 的 144 Hz。历史验收记录 AR/docs/PORTING/59-2026-12-05-TIANMA-144HZ-DEVICE.md 第 7 行明确提到 0010、0011。0004 是历史对照，不应盲目按编号顺序叠加。仅有历史补丁，无法证明所装面板模块的完整补丁顺序。
- K 中 `panel-novatek-nt36523.c` 仍与 K0 相同，未含 TB371FC 条目，原件隔离放在 `kernel-ack/build-tree-only/`，仅用于对照补丁基底。L 的函数比对显示 `tb371fc_boe_init_sequence`、`tb371fc_nt36532_init_sequence`、`tb371fc_tianma_init_sequence` 仅出现在实装模块。不可直接用此基底替代实装面板驱动。
- `hwc/` 中两份补丁涉及 DrmDisplayPipeline、DrmAtomicStateManager、CompositionPlanner 和 hwc3-drm.rc。minigbm 补丁含 msm.c 中 P010 linear 的用途变更。不能借用历史 LOS 或其他平台源树冒充当前版本。

## NOT_FOUND 与原因

检索范围为本机项目、已知 TB371FC 本地归档、板级源码与可用的离线构建目录。仅列当前缺证的内容。

| 组 | 状态 | 请求项与缺失原因 |
|---|---|---|
| 1 | NOT_FOUND | 原厂 ZUI 完整 `dsi-panel-*.dtsi` 与原厂面板驱动源文件。找到的是 ZUI 参数记录、stock/TWRP 与板级反编译节点，不能据此还原带注释的原始文件。 |
| 2 | NOT_FOUND | 可确认来自 ZUI 系统的 `dumpsys display`、`supportedHdrTypes` 和物理峰值实测。已有 DTBO 峰值字段，已有 A17 服务记录，不能混用。 |
| 3 | NOT_FOUND | 与当前实装模块一致且包含 TB371FC 初始化函数的完整 `panel-novatek-nt36523.c` 和精确补丁序列。已有基底、历史补丁、实装差异证据，未人工拼接成实装源码。 |
| 4 | NOT_FOUND | 当前 Vendor 对应的 drm_hwcomposer 全量 `HwcDisplay.*`、`DrmConnector.*`、`DrmCrtc.*`、`DrmPlane.*`、`DrmDevice.*`、`DrmDisplayCompositor.*` 或对应完整实现、`Android.bp` 和上游提交 SHA。仅有板级修改片段，旧版本提交不作替代。 |
| 5 | NOT_FOUND | 当前 minigbm 完整 `msm.c`、modifier 处理源码和上游提交 SHA。已有 P010 的局部补丁。 |
| 6 | NOT_FOUND | 可核实的 `modetest -M msm` 原始日志。已有独立只读 DRM 查询源码和现场结果。 |

## 文件索引

路径前缀按上表展开。行号从 1 开始，连续范围含首尾。DTS 仅拼接所列同一文件内的完整面板节点，不是独立可编译的主设备树。保留原始行，未导出整行启动参数。大小和 SHA-256 按交付的字节计算。清单不自列哈希。

共 86 份材料，合计 1,196,063 字节。另有本清单 1 份。

### stock-panel（17）

| 相对路径 | 原始路径及位置 | 版本键 | 字节 | SHA-256 |
|---|---|---|---:|---|
| [stock-panel/dtbo/port-dtbo.00.nt36532.dts](./stock-panel/dtbo/port-dtbo.00.nt36532.dts) | `AR/host-work/board-reference/dtbo-dts/port-dtbo.0.dts L2090–2172,4785–4870,4879–4964` | AR · 板级 DTBO | 15778 | `6c2fc5964b80cd27183fc361e8da52c70c50d39cc5d6415725e911c74e859a92` |
| [stock-panel/dtbo/port-dtbo.01.nt36532.dts](./stock-panel/dtbo/port-dtbo.01.nt36532.dts) | `AR/host-work/board-reference/dtbo-dts/port-dtbo.1.dts L2270–2358,5056–5141,5150–5235` | AR · 板级 DTBO | 16075 | `f7e53f0a734776a508cd144d5d9e18321dd0ab7dca6283f7f1a25ae6e758b7ae` |
| [stock-panel/dtbo/port-dtbo.02.nt36532.dts](./stock-panel/dtbo/port-dtbo.02.nt36532.dts) | `AR/host-work/board-reference/dtbo-dts/port-dtbo.2.dts L2291–2380,5005–5097,5106–5198` | AR · 板级 DTBO | 16810 | `22000112be9944dcd7724f3d15ec0470227a98885878d0f75cba07c8e9f7c0b5` |
| [stock-panel/dtbo/port-dtbo.03.nt36532.dts](./stock-panel/dtbo/port-dtbo.03.nt36532.dts) | `AR/host-work/board-reference/dtbo-dts/port-dtbo.3.dts L2277–2370,5118–5203,5212–5297` | AR · 板级 DTBO | 16339 | `6178107308705a895fa313876d6d53358b044f86a40de7984ae999044fc54674` |
| [stock-panel/dtbo/port-dtbo.04.nt36532.dts](./stock-panel/dtbo/port-dtbo.04.nt36532.dts) | `AR/host-work/board-reference/dtbo-dts/port-dtbo.4.dts L2271–2353,4995–5080,5089–5174` | AR · 板级 DTBO | 15778 | `e52951c499479cfb28646bb0540de38d8ef35d966fadf3b0935edf79758abb27` |
| [stock-panel/dtbo/port-dtbo.05.nt36532.dts](./stock-panel/dtbo/port-dtbo.05.nt36532.dts) | `AR/host-work/board-reference/dtbo-dts/port-dtbo.5.dts L2281–2363,5013–5098,5107–5192` | AR · 板级 DTBO | 15778 | `93ce52ed23385636e1d957548ac257057210ba4b12ee94f28e2dae41235e3ba7` |
| [stock-panel/dtbo/port-dtbo.06.nt36532.dts](./stock-panel/dtbo/port-dtbo.06.nt36532.dts) | `AR/host-work/board-reference/dtbo-dts/port-dtbo.6.dts L2297–2379,5031–5116,5125–5210` | AR · 板级 DTBO | 15778 | `749a3c82866177ce6bbaa786402e26b2b29c283131806e7ffdfa72751299a79c` |
| [stock-panel/dtbo/port-dtbo.07.nt36532.dts](./stock-panel/dtbo/port-dtbo.07.nt36532.dts) | `AR/host-work/board-reference/dtbo-dts/port-dtbo.7.dts L2291–2380,5005–5097,5106–5198` | AR · 板级 DTBO | 16810 | `1432b057efc90153ebfdde70058bcd69f5cfeeeb9bd90bde10e942657a68fc9e` |
| [stock-panel/dtbo/port-dtbo.08.nt36532.dts](./stock-panel/dtbo/port-dtbo.08.nt36532.dts) | `AR/host-work/board-reference/dtbo-dts/port-dtbo.8.dts L2281–2363,5013–5098,5107–5192` | AR · 板级 DTBO | 15778 | `babaa5997e22d3a6be8e7c893ebe0f01faad18893a3c5606b1560dc2faf25b3b` |
| [stock-panel/dtbo/port-dtbo.09.nt36532.dts](./stock-panel/dtbo/port-dtbo.09.nt36532.dts) | `AR/host-work/board-reference/dtbo-dts/port-dtbo.9.dts L2271–2353,4995–5080,5089–5174` | AR · 板级 DTBO | 15778 | `e52951c499479cfb28646bb0540de38d8ef35d966fadf3b0935edf79758abb27` |
| [stock-panel/dtbo/port-dtbo.10.nt36532.dts](./stock-panel/dtbo/port-dtbo.10.nt36532.dts) | `AR/host-work/board-reference/dtbo-dts/port-dtbo.10.dts L2274–2356,4978–5063,5072–5157` | AR · 板级 DTBO | 15778 | `4b4925935a16a9a5b1318edbff8e72f95fff23d112ef0f18a75525cefd0d844b` |
| [stock-panel/dtbo/port-dtbo.11.nt36532.dts](./stock-panel/dtbo/port-dtbo.11.nt36532.dts) | `AR/host-work/board-reference/dtbo-dts/port-dtbo.11.dts L2282–2364,5023–5108,5117–5202` | AR · 板级 DTBO | 15778 | `6a4ae57e62ec4938d0d9415d0dd88d27a57a9e0164b265d8500e4861ffa8118e` |
| [stock-panel/dtbo/port-dtbo.12.nt36532.dts](./stock-panel/dtbo/port-dtbo.12.nt36532.dts) | `AR/host-work/board-reference/dtbo-dts/port-dtbo.12.dts L2271–2353,4995–5080,5089–5174` | AR · 板级 DTBO | 15778 | `e52951c499479cfb28646bb0540de38d8ef35d966fadf3b0935edf79758abb27` |
| [stock-panel/dtbo/port-dtbo.13.nt36532.dts](./stock-panel/dtbo/port-dtbo.13.nt36532.dts) | `AR/host-work/board-reference/dtbo-dts/port-dtbo.13.dts L2277–2370,5118–5203,5212–5297` | AR · 板级 DTBO | 16339 | `6178107308705a895fa313876d6d53358b044f86a40de7984ae999044fc54674` |
| [stock-panel/panel-selection.txt](./stock-panel/panel-selection.txt) | `AR/archive-20261216/capture-text/test-241-smb5-board-audit/stock-twrp-live.dts L32604 仅显示选择与索引` | AR · stock/TWRP | 100 | `b24f25b11feaab394325f2468077ef100eeef1afd653847eed86d4a8e6d76eb8` |
| [stock-panel/stock-twrp-live.nt36532.dts](./stock-panel/stock-twrp-live.nt36532.dts) | `AR/archive-20261216/capture-text/test-241-smb5-board-audit/stock-twrp-live.dts L21828–21917,24381–24473,24475–24567` | AR · stock/TWRP | 16780 | `674bf7d1e7dd5b1aee646f7988daea780cf90bdfdd233ebb83ff524741401c71` |
| [stock-panel/zui-panel.txt](./stock-panel/zui-panel.txt) | `AR/archive-20261216/capture-text/TB371FC-20261215-P0/P1V03/zui-panel.txt` | AR · ZUI DTBO | 16631 | `2f374f22ee7b6d39aab8dd3b966abdeb9c7fa3b58cda4aa81cff9db11f45276e` |

### kernel-ack（56）

| 相对路径 | 原始路径及位置 | 版本键 | 字节 | SHA-256 |
|---|---|---|---:|---|
| [kernel-ack/build-tree-only/drivers/gpu/drm/panel/panel-novatek-nt36523.c](./kernel-ack/build-tree-only/drivers/gpu/drm/panel/panel-novatek-nt36523.c) | `K/drivers/gpu/drm/panel/panel-novatek-nt36523.c` | K0 · 仅本地基底 | 61698 | `7b0530545e835d72e45eb14709a404f65b56d7a12b5386f29754b5b6fbf3889c` |
| [kernel-ack/diagnostics/23-drm.c](./kernel-ack/diagnostics/23-drm.c) | `R/native35-01a291a2-r3/23-drm.c` | L · 查询器源码 | 2834 | `15fed7c0b8b4ab16ce88f3a748da473194b7032e21ac6750e6e1437e7b5b3f87` |
| [kernel-ack/drivers/gpu/drm/display/drm_dsc_helper.c](./kernel-ack/drivers/gpu/drm/display/drm_dsc_helper.c) | `K/drivers/gpu/drm/display/drm_dsc_helper.c` | K0 | 50036 | `a4d0df3f61fff2846a94f95928e2267e76f3b2c4c6cd57d2920f7b0dc7367fef` |
| [kernel-ack/drivers/gpu/drm/drm_mipi_dsi.c](./kernel-ack/drivers/gpu/drm/drm_mipi_dsi.c) | `K/drivers/gpu/drm/drm_mipi_dsi.c` | K0 | 54313 | `8bbce5c97563049df46adba1b7018aac13f9187bd19835483532ef58d9608f7a` |
| [kernel-ack/drivers/gpu/drm/msm/disp/dpu1/catalog/dpu_6_0_sm8250.h](./kernel-ack/drivers/gpu/drm/msm/disp/dpu1/catalog/dpu_6_0_sm8250.h) | `K/drivers/gpu/drm/msm/disp/dpu1/catalog/dpu_6_0_sm8250.h` | K1 | 10662 | `c61392f6b3481acfb4545cfb97ebd21ff630c3016bd274067f7fe13f97f70d41` |
| [kernel-ack/drivers/gpu/drm/msm/disp/dpu1/dpu_core_perf.c](./kernel-ack/drivers/gpu/drm/msm/disp/dpu1/dpu_core_perf.c) | `K/drivers/gpu/drm/msm/disp/dpu1/dpu_core_perf.c` | K0 | 13963 | `4e6dde3fae4a4a7891f17139d120679802322f88a82882d5f9a4a570ed32ca58` |
| [kernel-ack/drivers/gpu/drm/msm/disp/dpu1/dpu_core_perf.h](./kernel-ack/drivers/gpu/drm/msm/disp/dpu1/dpu_core_perf.h) | `K/drivers/gpu/drm/msm/disp/dpu1/dpu_core_perf.h` | K0 | 2130 | `e8c9a53544f5811ef9094f59802fa5b339585fd0a0539e8c4b0fdf58b3e85fa5` |
| [kernel-ack/drivers/gpu/drm/msm/disp/dpu1/dpu_crtc.c](./kernel-ack/drivers/gpu/drm/msm/disp/dpu1/dpu_crtc.c) | `K/drivers/gpu/drm/msm/disp/dpu1/dpu_crtc.c` | K1 | 52453 | `9e8200ac8592388d0e2eac1dd1fa7b4511afec7b0cc0d12c4f4bd14f0ceb1b14` |
| [kernel-ack/drivers/gpu/drm/msm/disp/dpu1/dpu_crtc.h](./kernel-ack/drivers/gpu/drm/msm/disp/dpu1/dpu_crtc.h) | `K/drivers/gpu/drm/msm/disp/dpu1/dpu_crtc.h` | K0 | 8467 | `51f60883964280a5b68694fe7f950442c8e474049eca4748e4ff14c7fd3a27b9` |
| [kernel-ack/drivers/gpu/drm/msm/disp/dpu1/dpu_encoder.c](./kernel-ack/drivers/gpu/drm/msm/disp/dpu1/dpu_encoder.c) | `K/drivers/gpu/drm/msm/disp/dpu1/dpu_encoder.c` | K0 | 84704 | `86b928932ac86223e830a8ac57049c21761bea6d7c950d38584b402b9c254e2c` |
| [kernel-ack/drivers/gpu/drm/msm/disp/dpu1/dpu_encoder.h](./kernel-ack/drivers/gpu/drm/msm/disp/dpu1/dpu_encoder.h) | `K/drivers/gpu/drm/msm/disp/dpu1/dpu_encoder.h` | K0 | 3418 | `6eeff90ac029ef71094625327f7668b21994457b1d592d6a9dedd18d0978b8dd` |
| [kernel-ack/drivers/gpu/drm/msm/disp/dpu1/dpu_encoder_phys.h](./kernel-ack/drivers/gpu/drm/msm/disp/dpu1/dpu_encoder_phys.h) | `K/drivers/gpu/drm/msm/disp/dpu1/dpu_encoder_phys.h` | K0 | 13450 | `70466e212c4e7fae6e20f5b04948779e4ceb0df78eab5ff0df1fa2d824070329` |
| [kernel-ack/drivers/gpu/drm/msm/disp/dpu1/dpu_encoder_phys_vid.c](./kernel-ack/drivers/gpu/drm/msm/disp/dpu1/dpu_encoder_phys_vid.c) | `K/drivers/gpu/drm/msm/disp/dpu1/dpu_encoder_phys_vid.c` | K0 | 24702 | `96a76b9817e0711408ae69e17e72874164f9ebcf8d3e40cf3bde67a608ffd760` |
| [kernel-ack/drivers/gpu/drm/msm/disp/dpu1/dpu_formats.c](./kernel-ack/drivers/gpu/drm/msm/disp/dpu1/dpu_formats.c) | `K/drivers/gpu/drm/msm/disp/dpu1/dpu_formats.c` | K0 | 11712 | `3a50f868c29bad1204630b1ee49951eb9eb38e8548683d3c0859998d8defe691` |
| [kernel-ack/drivers/gpu/drm/msm/disp/dpu1/dpu_formats.h](./kernel-ack/drivers/gpu/drm/msm/disp/dpu1/dpu_formats.h) | `K/drivers/gpu/drm/msm/disp/dpu1/dpu_formats.h` | K0 | 992 | `807962c0618a6f41b13293759b89fc63ac3dae653eaacad034795adc2ceded61` |
| [kernel-ack/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_catalog.c](./kernel-ack/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_catalog.c) | `K/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_catalog.c` | K0 | 19713 | `890fc6cf602bbc6f493dbf2b0ebeb36ac1db21a8bd62c8852cd00eb1b59a142f` |
| [kernel-ack/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_catalog.h](./kernel-ack/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_catalog.h) | `K/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_catalog.h` | K0 | 22872 | `a906cdfd55c90f7015e190b7e671d4855129840bf928faaf64667e90e5d741ca` |
| [kernel-ack/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_dsc.c](./kernel-ack/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_dsc.c) | `K/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_dsc.c` | K0 | 5883 | `c0bf3b62f41e24b9c45a4ce91d52447dea4377e776ccc31559ec9dc099420881` |
| [kernel-ack/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_dsc.h](./kernel-ack/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_dsc.h) | `K/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_dsc.h` | K0 | 2008 | `ec35103776b06420fe7aee54afd905fd40811a7af0a2c374fff4c69abe2166ae` |
| [kernel-ack/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_dsc_1_2.c](./kernel-ack/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_dsc_1_2.c) | `K/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_dsc_1_2.c` | K0 | 11662 | `59b2a3b59de21d74d64832ca1b08ce35ce0b3ecd441c00bd4735d0d0b125ea42` |
| [kernel-ack/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_dspp.c](./kernel-ack/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_dspp.c) | `K/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_dspp.c` | K0 | 2377 | `1a5b41e2ad15d6aa0781b322692ec9deb932c233f88f60f752b3a155a1b557e2` |
| [kernel-ack/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_dspp.h](./kernel-ack/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_dspp.h) | `K/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_dspp.h` | K0 | 1980 | `4ddfcc3e1085dbe4e4bd01830cdcc06521977c7b7e069d2b3ef6fb23a8456746` |
| [kernel-ack/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_intf.c](./kernel-ack/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_intf.c) | `K/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_intf.c` | K0 | 18988 | `b6631cc96bcba9742e6743f36e1cc992b3af0907b5526b4573e4fda38b45d756` |
| [kernel-ack/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_intf.h](./kernel-ack/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_intf.h) | `K/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_intf.h` | K0 | 4630 | `bc0d0716a11065908348711c7f1c0cac5980ff4f104a4ac698fd9161546b5fc9` |
| [kernel-ack/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_mdss.h](./kernel-ack/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_mdss.h) | `K/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_mdss.h` | K0 | 8478 | `d4efdde0e16be536950306bbd07ed209d5097d8485d01ede59d0e07614e16a3e` |
| [kernel-ack/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_pingpong.c](./kernel-ack/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_pingpong.c) | `K/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_pingpong.c` | K0 | 8717 | `8e030212a4a199a898cbf8bb1434754c5bf79165b9ea5a1ab93396a96390a651` |
| [kernel-ack/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_pingpong.h](./kernel-ack/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_pingpong.h) | `K/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_pingpong.h` | K0 | 3182 | `6b3f7d4cf1472583ddf8aeca96425c2e8a4675faca3a12e14e1baf0ea2a268bb` |
| [kernel-ack/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_sspp.c](./kernel-ack/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_sspp.c) | `K/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_sspp.c` | K0 | 21695 | `aea15087abd6de3ec38bb721b6240a34c73c4e33ef4001beb72e753484dc0998` |
| [kernel-ack/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_sspp.h](./kernel-ack/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_sspp.h) | `K/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_sspp.h` | K0 | 8428 | `1542bec2bc8443cf3072b18c403184a2acfac3b3e71ad8cba86ec7348cf34035` |
| [kernel-ack/drivers/gpu/drm/msm/disp/dpu1/dpu_kms.c](./kernel-ack/drivers/gpu/drm/msm/disp/dpu1/dpu_kms.c) | `K/drivers/gpu/drm/msm/disp/dpu1/dpu_kms.c` | K1 | 43535 | `65398d23b69f93e0cda9f7e50796254447a1c09766ce41645dd21713c8119043` |
| [kernel-ack/drivers/gpu/drm/msm/disp/dpu1/dpu_kms.h](./kernel-ack/drivers/gpu/drm/msm/disp/dpu1/dpu_kms.h) | `K/drivers/gpu/drm/msm/disp/dpu1/dpu_kms.h` | K0 | 4560 | `f3e2e446ad1e7b91fe868b2a3bfb2a41e33543fa711c5142d89ad6e8917cba7d` |
| [kernel-ack/drivers/gpu/drm/msm/disp/dpu1/dpu_plane.c](./kernel-ack/drivers/gpu/drm/msm/disp/dpu1/dpu_plane.c) | `K/drivers/gpu/drm/msm/disp/dpu1/dpu_plane.c` | K0 | 54660 | `4013eb370fcfedff092ad2279a319d85f9da4de705e955c55f680bba57a6c577` |
| [kernel-ack/drivers/gpu/drm/msm/disp/dpu1/dpu_plane.h](./kernel-ack/drivers/gpu/drm/msm/disp/dpu1/dpu_plane.h) | `K/drivers/gpu/drm/msm/disp/dpu1/dpu_plane.h` | K0 | 2465 | `24e37b89191dca768e4be3a0452557f52a6cd064882bc59b6c5fe21b17a78884` |
| [kernel-ack/drivers/gpu/drm/msm/dsi/dsi.c](./kernel-ack/drivers/gpu/drm/msm/dsi/dsi.c) | `K/drivers/gpu/drm/msm/dsi/dsi.c` | K0 | 5772 | `75185cede4567fd6baddf406189f108b380927f7b4ef94bf5567587b270b883f` |
| [kernel-ack/drivers/gpu/drm/msm/dsi/dsi.h](./kernel-ack/drivers/gpu/drm/msm/dsi/dsi.h) | `K/drivers/gpu/drm/msm/dsi/dsi.h` | K0 | 5902 | `4907c5b7aed7662fc53f9bd6863befb56c5aca07ba8610779910bd50290753c5` |
| [kernel-ack/drivers/gpu/drm/msm/dsi/dsi_cfg.c](./kernel-ack/drivers/gpu/drm/msm/dsi/dsi_cfg.c) | `K/drivers/gpu/drm/msm/dsi/dsi_cfg.c` | K0 | 11743 | `9587075601cc059720128e7316090925a13fdd05e677071c45b225aabff1d79c` |
| [kernel-ack/drivers/gpu/drm/msm/dsi/dsi_cfg.h](./kernel-ack/drivers/gpu/drm/msm/dsi/dsi_cfg.h) | `K/drivers/gpu/drm/msm/dsi/dsi_cfg.h` | K0 | 2495 | `cca7d5e98a0c7357f644d72e009882de1d47370ec520f063766e933e953749e3` |
| [kernel-ack/drivers/gpu/drm/msm/dsi/dsi_host.c](./kernel-ack/drivers/gpu/drm/msm/dsi/dsi_host.c) | `K/drivers/gpu/drm/msm/dsi/dsi_host.c` | K1 | 72038 | `3c475283af82153765ab10db0cb2d520cca902e9f1aed7da2b992a7c55218c45` |
| [kernel-ack/drivers/gpu/drm/msm/dsi/dsi_manager.c](./kernel-ack/drivers/gpu/drm/msm/dsi/dsi_manager.c) | `K/drivers/gpu/drm/msm/dsi/dsi_manager.c` | K1 | 18466 | `dfbfd1d3581784d4e03ee666a716e934e0f233dca94df734f79a798cd2eb89a7` |
| [kernel-ack/drivers/gpu/drm/msm/dsi/phy/dsi_phy.c](./kernel-ack/drivers/gpu/drm/msm/dsi/phy/dsi_phy.c) | `K/drivers/gpu/drm/msm/dsi/phy/dsi_phy.c` | K1 | 25750 | `81fb1481a50b54689f32ad46e871b0b5634b39aba7c9568d5d2bc17be49d0e65` |
| [kernel-ack/drivers/gpu/drm/msm/dsi/phy/dsi_phy.h](./kernel-ack/drivers/gpu/drm/msm/dsi/phy/dsi_phy.h) | `K/drivers/gpu/drm/msm/dsi/phy/dsi_phy.h` | K1 | 4284 | `9a9ccb696c24626b88ddba2d9cda76859ac5e8cca41b4cc1c0b9a7fb5bc49966` |
| [kernel-ack/drivers/gpu/drm/msm/dsi/phy/dsi_phy_7nm.c](./kernel-ack/drivers/gpu/drm/msm/dsi/phy/dsi_phy_7nm.c) | `K/drivers/gpu/drm/msm/dsi/phy/dsi_phy_7nm.c` | K1 | 47241 | `a651a4480a80367eb0addd04f8de053c86965ca94036434e246b09c98f841728` |
| [kernel-ack/drivers/video/backlight/tb371fc-ktz8866.c](./kernel-ack/drivers/video/backlight/tb371fc-ktz8866.c) | `K/drivers/video/backlight/tb371fc-ktz8866.c` | K1 | 6178 | `e7565a29b929670c8ac2016fefb9bd0bcd81a5f28c5e9f4ee5d09473e2c05f31` |
| [kernel-ack/include/drm/display/drm_dsc.h](./kernel-ack/include/drm/display/drm_dsc.h) | `K/include/drm/display/drm_dsc.h` | K0 | 16225 | `f57cf45be321cdf4def25491ef54e2adfef9627c18cebc53bd9e2acd0fd2a394` |
| [kernel-ack/include/drm/display/drm_dsc_helper.h](./kernel-ack/include/drm/display/drm_dsc_helper.h) | `K/include/drm/display/drm_dsc_helper.h` | K0 | 1262 | `dd0a8f30ee0c78d5ff61081f7dd928e85fd58436f6f41367e8d927ed36014f08` |
| [kernel-ack/include/drm/drm_mipi_dsi.h](./kernel-ack/include/drm/drm_mipi_dsi.h) | `K/include/drm/drm_mipi_dsi.h` | K0 | 21404 | `0ee268fc5a7c746ce39a3ac45b2bdb5faab2a1c4cc26f425cf5a006ad3ebc95f` |
| [kernel-ack/patches/msm/0003-drm-msm-dsi-add-tb371fc-phy.patch](./kernel-ack/patches/msm/0003-drm-msm-dsi-add-tb371fc-phy.patch) | `AR/patches/display/0003-drm-msm-dsi-add-tb371fc-phy.patch` | AR · msm | 3361 | `93fd3a077ecd160396bc04b1b21b4c5b7ea27e23f9835964d6e45f5a3631719b` |
| [kernel-ack/patches/msm/0011-drm-msm-dsi-set-tb371fc-panel-refresh-rate.patch](./kernel-ack/patches/msm/0011-drm-msm-dsi-set-tb371fc-panel-refresh-rate.patch) | `AR/patches/ack-61865/0011-drm-msm-dsi-set-tb371fc-panel-refresh-rate.patch` | AR · msm | 5945 | `f7289961e51766019e02796b54d9f5f7e4ccaf5505a83fe468774101e161759e` |
| [kernel-ack/patches/msm/0014-drm-msm-dpu-raise-sm8250-max-bw-high-for-144hz.patch](./kernel-ack/patches/msm/0014-drm-msm-dpu-raise-sm8250-max-bw-high-for-144hz.patch) | `AR/patches/tb371fc/0014-drm-msm-dpu-raise-sm8250-max-bw-high-for-144hz.patch` | AR · msm | 1370 | `0c8e54e93046c869209cc76d83c77bca491deb8cbd512ec8a47a84c164d2315a` |
| [kernel-ack/patches/msm/01-dpu.patch](./kernel-ack/patches/msm/01-dpu.patch) | `R/native35-01a291a2-r3/01-dpu.patch` | K1 · 项目增量 | 2484 | `15ab4b96a7de0463873455a27d5cc0256bae3dc16a33d34716fdd7ee3176e0bd` |
| [kernel-ack/patches/msm/03-dsi.patch](./kernel-ack/patches/msm/03-dsi.patch) | `R/native35-01a291a2-r3/03-dsi.patch` | K1 · 项目增量 | 1144 | `24d1190df1b7392926cc7e59dbed9d2b874ccd7fbc3d1edeac6f1ab228c71879` |
| [kernel-ack/patches/panel-history/0002-drm-panel-nt36523-add-tb371fc-variants.patch](./kernel-ack/patches/panel-history/0002-drm-panel-nt36523-add-tb371fc-variants.patch) | `AR/patches/display/0002-drm-panel-nt36523-add-tb371fc-variants.patch` | AR · panel-history | 15005 | `5ad9dc1348c7ae5103b47fb75d0cb3bfcd6fafea45eb06f40f16cf7a86810d8b` |
| [kernel-ack/patches/panel-history/0004-panel-nt36523-60hz-vfp-control-123.patch](./kernel-ack/patches/panel-history/0004-panel-nt36523-60hz-vfp-control-123.patch) | `AR/patches/ack-61865/0004-panel-nt36523-60hz-vfp-control-123.patch` | AR · panel-history | 468 | `2acda94f16dae92b8ecca131a7dd878704409a36a6b6e1242ef0de20fdb1334e` |
| [kernel-ack/patches/panel-history/0007-drm-panel-nt36523-tb371fc-120hz-and-60hz-modes.patch](./kernel-ack/patches/panel-history/0007-drm-panel-nt36523-tb371fc-120hz-and-60hz-modes.patch) | `AR/patches/ack-61865/0007-drm-panel-nt36523-tb371fc-120hz-and-60hz-modes.patch` | AR · panel-history | 1403 | `6d6bc23cf2e601578f74d33215cc090dada61f2602b548eafabb905b6d8584ba` |
| [kernel-ack/patches/panel-history/0010-drm-panel-nt36523-add-tb371fc-144hz-mode.patch](./kernel-ack/patches/panel-history/0010-drm-panel-nt36523-add-tb371fc-144hz-mode.patch) | `AR/patches/ack-61865/0010-drm-panel-nt36523-add-tb371fc-144hz-mode.patch` | AR · panel-history | 2038 | `8fb5409df42d9b78414c9a60008c8fad8c9d076c99da5f5e7a8aaa86c9300d52` |
| [kernel-ack/patches/reference/0007-drm-msm-dpu-round-up-compressed-dsi-width.patch](./kernel-ack/patches/reference/0007-drm-msm-dpu-round-up-compressed-dsi-width.patch) | `AR/patches/display/0007-drm-msm-dpu-round-up-compressed-dsi-width.patch` | AR · reference | 845 | `63a544e7aacd56a24d36189d5f6f1408e3387b24486bdb187583a990e3dda849` |

### hwc（3）

| 相对路径 | 原始路径及位置 | 版本键 | 字节 | SHA-256 |
|---|---|---|---:|---|
| [hwc/drm_hwcomposer/drm_hwcomposer-0001-dedup-cursor-and-ignore-default-colorspace.patch](./hwc/drm_hwcomposer/drm_hwcomposer-0001-dedup-cursor-and-ignore-default-colorspace.patch) | `R/TB371FC-Kernel-Evolution/aosp17/patches/drm_hwcomposer-0001-dedup-cursor-and-ignore-default-colorspace.patch` | B · 项目补丁 | 1970 | `52b31dd5638cee1e29c881d988fa1750211c0eb34cc37be10ae098c4a423a0a4` |
| [hwc/drm_hwcomposer/drm_hwcomposer-0002-tb371fc-display-cpuset.patch](./hwc/drm_hwcomposer/drm_hwcomposer-0002-tb371fc-display-cpuset.patch) | `R/TB371FC-Kernel-Evolution/aosp17/patches/drm_hwcomposer-0002-tb371fc-display-cpuset.patch` | B · 项目补丁 | 226 | `52089aeec2cfaec60839bdea28e0b232b26bfe16ea523d460560683a031b18ca` |
| [hwc/minigbm/minigbm-0001-sm8250-p010-linear.patch](./hwc/minigbm/minigbm-0001-sm8250-p010-linear.patch) | `R/TB371FC-Kernel-Evolution/aosp17/patches/minigbm-0001-sm8250-p010-linear.patch` | B · 项目补丁 | 459 | `ca1e15e6896d246c6923088cc19cb97c663f2b840c358093243a659177b3c244` |

### live-logs（10）

| 相对路径 | 原始路径及位置 | 版本键 | 字节 | SHA-256 |
|---|---|---|---:|---|
| [live-logs/23-bpc.log](./live-logs/23-bpc.log) | `R/native35-01a291a2-r3/23-bpc.log` | L · 2026-12-20 | 82 | `1a9fad17a562c563db9bda059546a2b01c261106bd8961a21a62c9a211ed3c22` |
| [live-logs/23-core.log](./live-logs/23-core.log) | `R/native35-01a291a2-r3/23-core.log` | L · 2026-12-20 | 285 | `e349a963eb99b9ebdda6a5f33dd492b40b1ce273c943f7762c885109130c5fbf` |
| [live-logs/23-drm-live.log](./live-logs/23-drm-live.log) | `R/native35-01a291a2-r3/23-drm-live.log` | L · 2026-12-20 | 325 | `3e86c005b2e93744e89aab55ccba50d63756eaad1a030f8509731dbca4cfc173` |
| [live-logs/23-sf.log](./live-logs/23-sf.log) | `R/native35-01a291a2-r3/23-sf.log` | L · 2026-12-20 | 337 | `0d1ec523b0187355f2b3f25932f8dea87aa95bb0786098bc647d6d9b1744aa60` |
| [live-logs/M3-display-and-sf.log](./live-logs/M3-display-and-sf.log) | `AR/archive-20261216/capture-text/TB371FC-20261214-M3/display32/android.log L10–12,17–20` | AR · A17 M3 | 1065 | `7b41b2820b7d30072e59f68f5b57491eaa90b0532fa497a3808c63184877f3a4` |
| [live-logs/P1V04-sf-display.txt](./live-logs/P1V04-sf-display.txt) | `AR/archive-20261216/capture-text/TB371FC-20261215-P0/P1V04/hdr-display-output.txt L1–2,10 仅显示参数` | AR · P1V04 | 437 | `ba18ff4919d11dc7306a23391842b6ca829c39b48725831718bac8c816e3c90c` |
| [live-logs/ack-panel-node.dts](./live-logs/ack-panel-node.dts) | `R/native35-01a291a2-r3/torch26/base.dtb.dts L4611–4642` | L · 板级 DTB | 600 | `807b78b581e8274afc052bd568a5556a025ff5d50b8f12f27a881f4f4b821dbf` |
| [live-logs/live-panel.txt](./live-logs/live-panel.txt) | `AR/archive-20261216/capture-text/TB371FC-20261215-P0/P1V03/live-panel.txt` | AR · 旧实机 DTBO | 15353 | `73cd5978031f95e06c9f97182c8efd7596ed91468424cbee117dfc1346ac0e8e` |
| [live-logs/panel-code-compare.log](./live-logs/panel-code-compare.log) | `R/native35-01a291a2-r3/configuration/codecmp.log L5–6` | L · 函数比对 | 100 | `9b889b3d4d8361ee592f6f85cbf6597c688c5ea960dd3dcc4b7d4d3ae1b0b2e8` |
| [live-logs/panel-functions.csv](./live-logs/panel-functions.csv) | `R/native35-01a291a2-r3/configuration/function-delta.csv L1,712–726` | L · 函数比对 | 2748 | `6001cb82eb3d8cf4ea62bf5a69f65a50f11e132e828b5d1ab4f0aa06b2f475b0` |

