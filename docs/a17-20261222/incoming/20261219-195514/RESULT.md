# TB371FC 资料补收结果（原 Windows 台式机）

- 执行时间：2026-12-19 19:55（本机时间）
- 主机身份：`<HOSTNAME>`，账户 `<HOSTNAME>\<HOSTUSER>`
- 结果目录：`E:\TB371FC-Repair-1219\incoming-desktop\20261219-195514\`
- 清单文件：同目录 `MANIFEST.tsv`（275 行数据；逐行记录来源相对路径、目的相对路径、字节数、源 SHA-256、目标 SHA-256、状态、备注）
- 写入前确认：`E:\TB371FC-Repair-1219\round1\power-test.py` 存在；`E:\TB371FC-Repair-1219\GET-FROM-DESKTOP.txt` 存在（`START.txt` 不存在）；E 盘共享名 `DesktopE` 指向 `E:\`（共享给 HONOR 笔记本作为其 E:）。
- 本目录之外未修改任何已有文件、队列、任务卡或脚本；未启动 WSL、未启动编译、未接管真机、未连接 ADB、未刷机、未操作键鼠、未访问/枚举/修复 D 盘、未执行任何旧计划任务或材料中的命令。

## 一、来源与归档选择

- 第一优先：`<HOST_HOME>\AppData\Local\Temp\opencode\archive-check-20261217\archive-20261216`（存在，内容较全）
- 第二优先：`<HOST_HOME>\AppData\Local\Temp\opencode\clone-check\archive-20261216`（存在，内容为前者的子集，缺 `project/V3.8.md`、`capture-text/TB371FC-20261217-FS48` 等）
- 本次实际选取的候选全部在 archive-check 归档中存在，未需要从 clone-check 取任何文件；两处均未找到的 P0 缺口只有 1 个（见下）。
- 未联网、未推 Git、未下载私有仓任何内容。

## 二、MANIFEST 状态汇总（共 275 行）

| 状态 | 数量 | 说明 |
|---|---:|---|
| 已复制 | 265 | 原始字节复制，保留相对路径；复制后从目标重新读回校验 SHA-256 通过 |
| 已脱敏 | 4 | 文档中设备单元标识 `TB371FC-UNIT-A` 替换为 `TB371FC-UNIT-<REDACTED>`；源哈希登记在 src_sha256，脱敏副本哈希登记在 dst_sha256 |
| 原有同哈希 | 5 | 按 SHA-256 去重，未重复复制（详见下） |
| 缺失 | 1 | `capture-text/TB371FC-20261215-P0/USB3/DockWR02/proof/dp/boot.load`（两个本地归档均无） |

- 本次实际写入目标目录的文件：**269 个**（265 原始复制 + 4 脱敏副本），共 **2,441,906 字节（约 2.33 MiB）**；加上 `MANIFEST.tsv` 和本 `RESULT.md` 后的目录内容以磁盘为准。`Charger-Resources01`（10 个）、`USB3/Link01/typec`（22 个）和三个离线审计目录的 `hub-update.py`（3 个）共 35 个补充文本/脚本已纳入本清单。
- 单文件均未超过 10 MiB，总计远低于 150 MiB。

### 已脱敏文件（4 个，均仅文档类）

1. `project/V3.8.md`
2. `capture-text/TB371FC-20261215-P0/TB371FC-A17-LONG-RUN-V3.8-UNATTENDED-20261216.md`
3. `capture-text/TB371FC-20261216-OpenCode/04-qmp/candidate-result.md`
4. `capture-text/TB371FC-20261216-OpenCode/04-qmp/gemini-review-final.txt`

脱敏方式：仅将设备单元标识 `TB371FC-UNIT-A` 替换为 `TB371FC-UNIT-<REDACTED>`；保持原编码、换行和其余文本不变。原始哈希与脱敏副本哈希分别记录在 MANIFEST.tsv。已复查脱敏后目标文件，4 个文件不再包含该标识。

### 原有同哈希（去重未复制，5 个）

- `capture-text/TB371FC-20261215-P0/PPS-Feedback01/new.c`：与本批次已复制的 `.../PPS-Feedback01/check/pps/tb371fc_smb1396_pps.c` 同哈希。
- `capture-text/TB371FC-20261216-OpenCode/01-usb/boot-lpm02/work/cand.dts`：与本批次已复制的 `.../boot-lpm02/work/cand-check.dts` 同哈希。
- `capture-text/TB371FC-20261216-OpenCode/10-charge/patch_work/tb371fc_smb1396_pps.c.orig`：与本批次已复制的 `.../PPS-Feedback01/check/pps/tb371fc_smb1396_pps.c` 同哈希。
- `capture-text/TB371FC-20261216-OpenCode/10-charge/tb371fc_smb1396_pps.c.v2.candidate`：与 E 盘已有 `TB371FC-Repair-1219/round1/pps/tb371fc_smb1396_pps.c` 同哈希（未重复复制）。
- `capture-text/TB371FC-20261217-FS48/clean-auto.log`：与本批次已复制的 `.../FS48/bad_only-auto.log` 同哈希。

## 三、P0 缺口

- **缺失（两个本地归档均无）**：`capture-text/TB371FC-20261215-P0/USB3/DockWR02/proof/dp/boot.load`
  - 可从私有仓 `Qinyibo/TB371FC-A17-ACK-Archive-20261216` 读取的同相对路径：`capture-text/TB371FC-20261215-P0/USB3/DockWR02/proof/dp/boot.load`
  - 本次仅登记缺口，未联网访问该仓、未下载整仓。
- 除该文件外，任务中列出的 P0 规则文档、FS48 验收文本、Gemini Review、Crosscheck receipt/response、PPS/充电、P1 多媒体和 USB 相关指定项均已找到并处理。
- 原厂 TB371FC 专用且有来源的电芯、JEITA、SMB1396 保护、PM8150B、快充协议资料：在所查归档中**未发现原厂规格/数据手册原件**；仅有项目自己写的分析/源码引用，例如：
  - `capture-text/TB371FC-20261215-P0/Gemini-05-11/06-PD-PPS-Charging.md`（项目侧分析）
  - `capture-text/TB371FC-20261216-OpenCode/10-charge/battery-and-protection-audit.md`（项目侧审计）
  - `capture-text/TB371FC-20261215-P0/PPS-Feedback01/` 下 `new.c`/`original.c`/`pps-feedback.patch` 等驱动源码（项目自有/同机代码）
  - 上述均非原厂电芯或协议规格书，来源为项目归档自身；没有拿到任何其他机型规格来替代。

## 四、严格边界与排除清单

- 仅取 UTF-8 或带 BOM 的 UTF-16 技术文本；所有实际复制/脱敏文件均已通过编码校验。未发现敏感源码/补丁需要跳过（`敏感跳过` 0 个）。
- 敏感扫描覆盖 275 个候选文件：未发现本地用户名/用户目录路径、配置邮箱/账户、Token/私钥/API Key、内网 IPv4、MAC、真实 Wi-Fi SSID/密码等敏感值。
  - `36-hdmi/garble-03-70-130.txt`（2,052 字节）含 NUL 二进制内容，不是可识别 UTF-8/UTF-16 文本，已跳过、未复制。
  - `03-dwc3/gadget.c.candidate` 与 `gadget.c.orig` 中仅含 Linux 上游源码版权头的公开作者邮箱（如 `balbi@ti.com`），属于公开上游代码版权信息，不属于私人账户/凭据；为保持源码原字节与可编译性，未修改、未脱敏。其余“email/IPv4/token”匹配均为误报：`fsconfig-pno01-charger.txt`/`vendor-chg02.img.log` 中 `@` 来自 Android 库文件名（如 `allocator@2.0.so`）及 `passwd` 路径词；FS48 日志中 `6.18.58.1-microsoft-standard-WSL2` 是 WSL 内核版本号；`P1V05-Gemini.md` 等中的 `TB371FC-20261215-P0` 是归档目录/批次名，不是设备序列号。
- 按要求排除、未复制到结果目录的二进制/对象/图片/非文本（共 9 个：5 个编译对象/内核模块 + 3 个截图 + 1 个非文本）：
  - `capture-text/TB371FC-20261216-OpenCode/03-dwc3/gadget.o.candidate`（编译对象，599,120 B）
  - `capture-text/TB371FC-20261216-OpenCode/10-charge/tb371fc_smb1396_pps.ko.candidate`（.ko 内核模块，419,712 B）
  - `capture-text/TB371FC-20261216-OpenCode/10-charge/tb371fc_smb1396_pps.ko.v2.candidate`（.ko，423,904 B）
  - `capture-text/TB371FC-20261216-OpenCode/36-hdmi/dp_ctrl.o.candidate`（编译对象，472,456 B）
  - `capture-text/TB371FC-20261216-OpenCode/36-hdmi/dp_ctrl.o.v2.candidate`（编译对象，472,504 B）
  - `capture-text/TB371FC-20261216-OpenCode/09-charger/png-check/battery_fail.png`、`battery_overheat.png`、`battery_scale.png`（截图/图片）
  - `capture-text/TB371FC-20261216-OpenCode/36-hdmi/garble-03-70-130.txt`（非文本）
- 未复制 `.img`、`.raw`、`.ko`、userdata、真机原始日志、截图/剪贴板原始转储、历史锁、设备快照、整条 HISTORY 链；未复制归档中未被点名的目录（如 `project/HISTORY`、`candidates-20261216`、`images`、其他 `capture-text` 日期目录等）。
- 另补入 P0 `Charger-Resources01` 的脚本/校验结果、`USB3\Link01\typec` 的 Type-C 状态文本，以及 `11-17-ui-graphics`、`19-24-media`、`25-36-peripherals` 三个指定目录中的 `hub-update.py` 源码脚本（均通过 UTF-8 校验与敏感扫描，未命中任何敏感值）。\n- 源文件均保留在归档原位；结果目录使用独立新路径，未覆盖任何同名已有文件；相对路径与归档保持一致。
- 未触碰 `.android`、`.ssh`、`.codex` 会话、`opencode.db`、Token、userdata、metadata、密钥、私密日志或个人媒体；未访问用户私有备份，未上传云端，未推 Git，未改系统设置。
- 与 E 盘已有件去重仅在明确工程目录进行（`TB371FC-Repair-1219` 排除 `wsl` 与 `incoming-desktop`、`TB371FC-Public-Release`、`TB371FC-Recovered-20261217`、`TB371FC_Codex_Local_Start_Pack`，共哈希 770 个小文件/726 个唯一哈希）；未做全盘扫描。E 盘现有 `round1/ack-61865.tar.gz`、`TB371FC-Kernel-Evolution` 内核源码、`wsl`、FS48、PNO01、QMP01、MEDIA32 与 ACK 稀疏仓均未重复复制。

## 五、WSL、运行中进程与工具链盘点（仅查询，未启动/未结束任何东西）

### WSL 状态（仅执行 `wsl.exe --list --verbose` 与注册表查询）

- `Ubuntu-24.04`：Stopped，WSL 版本 2
- `ai-host-build`：Stopped，WSL 版本 2
- `TB371FC-Rescue-1219`：**Running**，WSL 版本 2
- 注册表 `TB371FC-Rescue-1219` 信息：`DistributionName=TB371FC-Rescue-1219`、`Version=2`、`BasePath=<PROJECT_ROOT>/wsl`、`DefaultUid=0`、`Flags=15`、`State=1`。
- 本次未启动任何发行版，未复制运行中的 `ext4.vhdx`。

### 查询时与本任务相关的运行中进程（只列出，未结束）

- WSL 相关：`wsl.exe`（10980、16556、16672、28484、32452、36664）、`vmmemWSL`（34616）、`vmwp.exe`（27872）、`wslhost.exe`（12832、13088、24020、31652、32092）、`wslrelay.exe`（26832）、`wslservice.exe`（5408）。
- 设备/采集/传输相关：`adb.exe`（34564，路径 `<HOST_HOME>\Documents\Codex\2026-11-28\new-chat-4\work\fs48-local-1219\adb.exe server nodaemon`）、`python.exe`（7364 `deepseek-bridge\v4\bridge.py`、12200 `wireless_events.py`、21172 `adb-local.py`）。
- 也可见 ChatGPT/Codex 进程（如 `ChatGPT.exe` 多条、`codex.exe` 32960/36380 等）及 OpenCode 进程（`opencode-cli.exe` 12540、`opencode-desktop.exe` 27352、`opencode-pty.exe` 9676），均保持运行未干预。

### 主机工具链/可用路径盘点（只交清单，未复制大件）

- PATH 可用：`git.exe`（`C:\Program Files\Git\cmd\git.exe`）、`python.exe`（`<HOST_HOME>\AppData\Local\Programs\Python\Python312\python.exe`）、`wsl.exe`（`C:\Windows\system32\wsl.exe`）。
- PATH 中不可用：`adb.exe`、`fastboot.exe`、`clang.exe`、`pahole.exe`。
- ADB/fastboot 可用路径：`E:\android-sdk\platform-tools\adb.exe`、`E:\android-sdk\platform-tools\fastboot.exe`（存在）；另外当前运行的 adb 来自工作目录内的 `adb.exe`。
- `E:\android-sdk` 顶层包含 `build-tools`、`cmdline-tools`、`platform-tools`、`platforms`、`gradle` 等；无 `ndk` 目录。
- 在 C 盘检查的明确路径（`C:\Android`、`C:\android-sdk`、`C:\platform-tools`、`C:\aosp17`、`C:\aosp`、`C:\Android\Sdk`、`<HOST_HOME>\AppData\Local\Android\Sdk`、`...\Sdk\ndk`、`C:\Program Files\LLVM`、`<HOST_HOME>\.cache\codex-runtimes` 等）中：未发现 `clang-r596125`、`pahole 1.22`、AOSP 17 host bin、Soong 图、NDK r30、vendor 模块 `Module.symvers`、Kbuild 输出；这些大件如存在于 WSL 发行版内部，因禁止启动 WSL 未能检查，也未搬运；旧 D 盘上的内容不可达（D 盘已确认故障，全程未访问 D 盘）。

## 六、哪些只在台式机能用

- 正在运行的 `TB371FC-Rescue-1219` WSL 环境及其被占用的 `<PROJECT_ROOT>/wsl/ext4.vhdx`（内部工具链/工作目录只能在台式机当前 WSL 内使用，未导出/未复制）。
- 当前连接在台式机上的测试平板/串口/USB 与正在运行的 `adb.exe` 服务（PID 34564、`wireless_events.py`、`adb-local.py` 等采集进程）；这些真机与运行态资源只在台式机上可用。
- `E:\android-sdk` 的 `adb.exe`/`fastboot.exe`（E 盘已通过 SMB 映射给笔记本，但 USB 设备本身只接在台式机上）。
- 旧 D 盘（已物理故障）上的 `D:\TB371FC`、`D:\capture` 等历史资料：两台机器目前都不可用；未尝试访问或修复。

## 七、下一台电脑应优先读的 3 个文件（均在本次结果目录内）

1. `project/V3.8.md`（已脱敏参考：规则/契约主文档）
2. `project/VISION.md`（目标与验收愿景原文）
3. `capture-text/TB371FC-20261215-P0/TB371FC-A17-LONG-RUN-V3.8-UNATTENDED-20261216.md`（已脱敏参考：长跑无人值守执行契约）

（补充：验收与构建证据可接着读 `project/HANDOFF.md`、`capture-text/TB371FC-20261217-FS48/FS48.md`、`capture-text/TB371FC-20261216-Gemini-Review/00-INDEX.md`。）

---

本次资料补收已完成并停止；未自动上机、未接手后续开发、未修改任何现有工程状态。
