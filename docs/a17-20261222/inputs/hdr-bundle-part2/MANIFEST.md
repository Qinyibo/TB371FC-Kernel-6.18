# TB371FC · #23 HDR 第二批源码核对

2026-12-20 · 原生 A17 QPR2 · UG35 及其后续 Vendor

本次能确认的是一份完整、已带项目 P010 修改的 minigbm 源码副本。它来自项目检查工作区，缺少将整份文件绑定到实装产物的构建散列。已将它单独放在 `patch-matched-copy`，可供离线查阅。不能把它当作已经核实的生产构建输入。未找到对应版本的项目保留空目录。未编译、未连接设备、未改原件，未访问故障盘、WSL 虚拟磁盘或第一批目录。

## 文件与校验

共 1 个源码文件，12,576 字节，另有本清单。按原始字节复制并回读，索引不含清单自身。路径中的 `%USERPROFILE%` 和 `%LOCALAPPDATA%` 按本机账户展开。

| 相对路径 | 原始路径 | 字节 | SHA-256 | 来源状态 |
|---|---|---:|---|---|
| [minigbm/patch-matched-copy/msm.c](minigbm/patch-matched-copy/msm.c) | `%USERPROFILE%\Documents\Codex\deepseek-bridge\workspaces\tb371fc-1215-ubwc-minigbm-r1\msm.c` | 12576 | `19e0ef63e3cbcf3e9b9b1bff61114ce5d44f99d7f925bce8cbec2001c975f9ac` | TB371FC 12 月 15 日 UBWC 复核副本，387 行。P010 改动精确匹配，当前编译输入身份待证。 |

## 缺失项

| 范围 | 条目 | 结果 | 依据 |
|---|---|---|---|
| hwc | HwcDisplay.h、HwcDisplay.cpp | NOT_FOUND | A17 显示记录提及 HwcDisplay.cpp，未找到当前完整源文件。 |
| hwc | DrmConnector.h、DrmConnector.cpp | NOT_FOUND | 可读的 A17 工程和存档中未找到对应完整实现。 |
| hwc | DrmAtomicStateManager.h、DrmAtomicStateManager.cpp | NOT_FOUND | 构建脚本与局部差异可核实，缺少完整编译输入。 |
| hwc | CompositionPlanner.h、CompositionPlanner.cpp | NOT_FOUND | 仅核实头文件补丁。没有证据说明该版本另有对应的 .cpp。 |
| hwc | 其他引用 supportedHdrTypes、ColorMode、HDR_OUTPUT_METADATA、Colorspace、GAMMA_LUT、CTM、DEGAMMA_LUT 的 HWC 源文件 | NOT_FOUND | 找到部分字段的补丁或记录，缺少 A17 实际编译的 HWC 源码树。未混入相机、旧平台或内核同名字段。 |
| hwc | drm_hwcomposer 仓库 HEAD、分支及完整本地修改集 | NOT_FOUND | 可核实 A17 QPR2 工作路径、板级补丁及板级仓库提交，不能反推外部仓库 HEAD。 |
| minigbm | 当前实际编译的 msm.c 全文件身份、上游仓库 HEAD、分支 | NOT_FOUND | 本包内的复核副本与已知补丁匹配，但未找到构建目录原件或可验证整文件 SHA-256 的编译记录。 |
| panel | 当前实装版 drivers/gpu/drm/panel/panel-novatek-nt36523.c 和完整补丁对应关系 | NOT_FOUND | 找到已含天马和 BOE 初始化代码的早期补丁验证树，缺少后续 144 Hz 模式。其余命中为未移植基线或 6.12 参考，均未收录。 |
| zui-logs | 原厂 ZUI dumpsys display 包括 supportedHdrTypes、ColorMode、亮度与 luminance | NOT_FOUND | 能定位的相关原始显示输出带 ColorOS 或 Oplus 标记。另有 A17 记录和 ZUI 设备树参数，均不能作为原厂系统服务输出。 |

## 源码版本和本地补丁

以下为版本依据，指向本机既有原件，没有重复打包补丁、脚本、镜像或其他版本源码。

- `R` 为 `E:\TB371FC-Repair-1219`。板级工程为 `R\TB371FC-Kernel-Evolution`，分支 `exp/a17-qpr2-batch3`，HEAD 为 `c5756ff22647b729bb4711f99bfaf4c638087f1a`。
- `AR` 为 `%LOCALAPPDATA%\Temp\opencode\archive-check-20261217`，归档提交 `8a955ec8c354476c7721967bcf28fd2118ff7614`。核查了两个仓库及原 A17 工作区内三份同名补丁的 Git 文件对象内容，换行归一化后相符。板级工程提交和归档提交并非 drm_hwcomposer 或 minigbm 上游提交。
- `AR\archive-20261216\capture-text\TB371FC-20261215-VENUS10\build_venus10_01.sh` 的 SHA-256 为 `616924868b0638f35b49f866cdd5439ee5c82514d899da7ed23ced4c61e5d7c9`。第 4、13、19–25、100–109、239–252、279–294 行记录了源目录、补丁生成、编译时文件映射与目标。脚本仅作文本取证。
- 脚本所指的原树为 `/mnt/aosp17/aosp17-qpr2-work/external/drm_hwcomposer/` 与 `/mnt/aosp17/aosp17-qpr2-work/external/minigbm/`。编译覆盖文件目录为 `/mnt/aosp17/tb371fc-m3-23.P5Q9BtRP/venus10_01/hwc_patch/` 和 `mgbm_patch/`。这些是历史记录中的地址，本次没有打开这些挂载点。
- `R\build-01a291a2-r2\vendor35.log` 记载 UG35 对 FS48 的 696 项核对只发现 USB Gadget 服务、对应 rc、Vendor 策略三处差异。后续 `R\native35-01a291a2-r3\cam26\vendor-tree.log` 与 `photo26\vendor-tree.log` 也未显示图形文件替换。上述记录能说明图形实现沿用，但不提供外部源码仓库版本。

### 补丁位置

表内路径相对 `R\TB371FC-Kernel-Evolution\aosp17\patches\`。哈希为本机文件原始字节的 SHA-256。

| 文件 | SHA-256 | 可核实的修改 |
|---|---|---|
| `drm_hwcomposer-0001-dedup-cursor-and-ignore-default-colorspace.patch` | `52b31dd5638cee1e29c881d988fa1750211c0eb34cc37be10ae098c4a423a0a4` | DrmDisplayPipeline.cpp 对重复光标层警告去重，DrmAtomicStateManager.cpp 对缺少可选 GAMMA_LUT 的日志去重，CompositionPlanner.h 在比较实际色彩空间时跳过默认值。 |
| `drm_hwcomposer-0002-tb371fc-display-cpuset.patch` | `52089aeec2cfaec60839bdea28e0b232b26bfe16ea523d460560683a031b18ca` | hwc3/hwc3-drm.rc 的 task_profiles 从 ServiceCapacityLow 改为 TB371FCDisplay。 |
| `minigbm-0001-sm8250-p010-linear.patch` | `ca1e15e6896d246c6923088cc19cb97c663f2b840c358093243a659177b3c244` | msm.c 移除 P010 线性组合的 SC_7280 条件，加入硬件视频解码和纹理用途，保留扫描输出与硬件编码。复制件第 269–277 行与补丁修改后的整个上下文逐行一致，文件中只匹配一次。 |

### 面板版本排除依据

`%USERPROFILE%\Documents\Codex\2026-11-28\new-chat-4\work\offline\wt-e-ack\host-work\tmp\ack-patchcheck\display\tree\drivers\gpu\drm\panel\panel-novatek-nt36523.c` 及同批 combined 树含两种面板兼容串和三个 TB371FC 初始化函数，属于历史补丁验证结果。原树记录见同级 `ack-patchcheck\patches.csv`。它们缺少后续 `R\TB371FC-Kernel-Evolution\patches\ack-61865\0010-drm-panel-nt36523-add-tb371fc-144hz-mode.patch` 第 21 行中的 1030248 kHz 模式。未拼接源码，也未用历史文件顶替实装版本。
