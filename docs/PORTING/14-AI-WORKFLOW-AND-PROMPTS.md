# AI 协同工作流、实操规范与可复用提示词

本文档把本机多人/多 AI 会话协作沉淀下来的**工程纪律、高频踩坑细节、以及可直接复制使用的无日期提示词**固化下来，方便任意协作者在任意新会话无缝接力推进。

---

## 一、必须遵守的项目实操细节与防踩坑清单

### 1. 文件系统、工具链与构建纪律
- **编译目录必须在 WSL 原生 ext4**：Linux 6.18、AOSP 16、Mesa 编译与 `O=` 输出目录严禁放在 `/mnt/d`（NTFS），统一放在 WSL 内部目录（如 `/work/`、`/home/<HOSTUSER>/` 或单独挂载的 ext4 虚拟盘）。
- **工具链严格对齐**：使用 `env/setup-wsl-env.sh` 配置的 **Clang 21.1.8 + GNU binutils 2.42**。如需回编对比 4.19 R108 基线：
  - 必须显式导出 `PATH=/usr/lib/llvm-21/bin:$PATH`；
  - 必须提供从 stock vendor 验证过的真品 `tfa98xx_QS.cnt`（`26,245` 字节，SHA256 `a3f64160...`），严禁造假空固件或篡改配置占位；
  - 编译 R108 时不要漏掉 `DYNAMIC_SINGLE_CHIP=qca6390`（`baseline-r108` / `K19` 已实证漏掉此变量会导致配置/产物失配）。
- **始终用独立 `O=` 输出树**：不污染源码目录，每次正式对比都用全新输出目录并记录 `Image`、`DTB`、`.config` 的 SHA256。

### 2. PowerShell / WSL / UTF-8 / Shell 脚本卫生
- **UTF-8 中文传递防乱码**：在 Windows PowerShell 5.1 下，直接管道传输或混用 `git show` 中文输出极易被 CP936 (GBK) 污染成乱码。多行 Python/Bash 脚本建议先 Base64 编码后传入，或直接写出文件再由 WSL/Python 原生二进制/UTF-8 读取。
- **PowerShell 下运行 Git 务必防误中断**：PowerShell 将部分 `git` 正常 stderr 进度提示当作非终止错误；遇到 `$ErrorActionPreference = 'Stop'` 会误报失败。统一先设 `$ErrorActionPreference = 'Continue'` 再显式判断 `$LASTEXITCODE -ne 0`。
- **Shell 脚本必须保持 Unix LF (`\n`)**：所有 `.sh` 文件提交前务必确保无 `\r\n` 并通过 `bash -n` 语法检查。

### 3. 诚实验证与真机安全红线（Fail-Closed）
- **区分四个验证等级，严禁混淆**：
  1. `HOST_UNIT_TEST` / `BUILD_ONLY`（宿主机单测或单个 `.o`/DTB 编译）≠ 完整可用内核；
  2. 完整 `Image` 编译 ≠ 设备可启动；
  3. 4.19 `kexec` 跳转成功 ≠ 6.18 驱动工作；
  4. **真机带日志复现验证** 才是功能通过的唯一判据。
- **分区操作红线**：
  - 由于 TB371FC bootloader 对 `fastboot boot` 返回 `unknown command`，目前通过刷入 `recovery_a`（保留原 TWRP 镜像随时回刷）→ `kexec` 拉起 6.18；
  - 未经操作者明确授权，**严禁修改 `boot_a`/`super`/`persist`/`modemst*` 等主系统或基带分区，严禁双槽同时改写，严禁清除用户锁屏密码与生物特征模板**；
  - `adb` / `fastboot` 直连建议全部在 Windows 侧使用 `platform-tools` 执行，规避 WSL USB 透传断连。
- **严禁把敏感信息、私钥、大体积固件/镜像推入 Git**：
  - 本仓库历史中部分分析目录曾包含签名密钥（`.pk8`/`.pem`）、APK 和固件二进制——向任何 Git 仓库提交前必须过滤，`.img`/`Image` 大文件走 GitHub Release 或离线网盘。

### 4. 大镜像与硬件固件获取方式（均已在库/Release，无需额外互传）
1. **6.18 全部核心芯片硬件微码已直接随仓库托管（`git pull` 即得）**：
   - [`private-blobs/firmware/`](../../private-blobs/firmware) 已收齐并校验：TFA98xx 音频配置（`tfa98xx_QS.cnt`、`tfa98xx_YC.cnt`）、Adreno 650（`a650_gmu.bin`/`a650_sqe.fw`/`a650_zap.*`）、Novatek NT36532 BOE/天马触控固件、IPA 微码、ADSP/CDSP/SLPI/Venus、QCA6390 Wi-Fi (`qca6390/`) 与 QCA 蓝牙固件 (`qca/`)。完整校验命令：`cd private-blobs && sha256sum -c SHA256SUMS.txt`。
2. **已发布的 kexec / 6.18 阶段大镜像（无需线下传）**：
   - 已全部上传至本仓库 GitHub Release [`artifacts-2026-11-21-kexec-handoff`](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/releases/tag/artifacts-2026-11-21-kexec-handoff)，接受邀请后可直接下载，并用 `host-work/ARTIFACTS-SHA256.txt` 校验。
3. **救砖包与单机隐私分区**：由各协作者按各自设备习惯自备（本仓库刻意排除 `persist` / `modemst*` / `widevine` 等单机私有数据与签名私钥）。

### 5. 全仓库分工地图（防止 push 错分支）
- **`Qinyibo/TB371FC-Kernel-Evolution`**（**主战场：Linux 6.18 + 原生 Android 16**）：
  - `exp/native-display-6.18`：当前 6.18 主工作分支（kexec、6.18 驱动、环境脚本、硬件档案、全开源 HAL 路线都在此）
  - `exp/android16-6.12`：Android 16 ACK 6.12 参考实验（另一 worktree）
  - `main`：早期 UFS 基线（不要把新工作推到旧 `main`）
- **`Qinyibo/TB371FC-Kernel-Modernization`**（**4.19 权威参考与对照基线**）：
  - `baseline-r108`：只读可信 4.19.325 #50 基线（严禁覆盖修改）
  - `modernization/dev`：4.19 手术级上游回移植（K1–K19，Draft PR #1）
  - `experiment/bp009-mglru-419-abi`：MGLRU + vendor `.ko` `__versions` CRC 审计工具
  - `evidence/20261119-originos-k0`：S1–S6/V8 144Hz + WALT/RTG 调度证据与补丁
- **`Qinyibo/rom-`**（OriginOS 6 ROM 移植独立仓库，不要混入 6.18 内核代码）

---

## 二、直接复制使用的 AI 协同提示词（无日期版）

### A. 新阶段总控开局提示词（适合刚配好环境，或新开长任务会话时使用）

```markdown
你现在协同推进 **TB371FC（联想小新 Pad Pro 12.7 / 代号 `spinel` / 高通 SM8250）** 的 **Linux 6.18 主线内核 + 原生 Android 16 全开源 AIDL HAL 栈（Android Mainline 路线）** 移植工程。

请首先只读核对当前仓库 `Qinyibo/TB371FC-Kernel-Evolution`（分支 `exp/native-display-6.18`）里的以下文件，获取真实基线与最新断点（不要预设固定工期，也不要重复已完成步骤）：
1. `docs/PORTING/10-PROGRESS.md` 与 `docs/PORTING/12-COLLABORATOR-SETUP.md`
2. `docs/PORTING/13-ANDROID16-MAINLINE-OPEN-HAL-PLAN.md`
3. `docs/PORTING/02-SOURCE-MANIFEST.md`、`03-HARDWARE-INVENTORY.md`、`05-DRIVER-PORTING-MATRIX.md`
4. `host-work/README.md` 与 `host-work/board-reference/README.md`

## 核心工程约束
- **最终形态**：Linux 6.18 主线内核 + 原生 Android 16（AOSP 16 / LineageOS 23.x），采用全开源 AIDL HAL 栈（Mesa Freedreno/Turnip + `minigbm_msm` + `drm_hwcomposer` + `v4l2_codec2` + QDSP6/TinyALSA Audio AIDL + `ath11k_pci` Wi-Fi AIDL + `hci_qca` BT AIDL + `i2c-hid 0x6175` 键盘 + 通用系统 AIDL + 软件 KeyMint），彻底放弃高通 A11 闭源 HAL（只保留原机提取的纯微码固件）。
- **先 Linux 后 Android**：所有 6.18 硬件与驱动必须先在轻量 Linux rootfs（initramfs / microSD）下打通验证并抓到日志，严禁在内核未稳时直接拿 Android 启动流排错。
- **启动链现状**：TB371FC bootloader 不支持 `fastboot boot`，实机采用 **Stage-1 4.19 recovery → `kexec -e`（带 `watchdog_v2.enable=0`）→ Linux 6.18**。当前首要断点是做出含 `VA_BITS=48`、关 `RANDOMIZE_BASE`/EFI、`FB_SIMPLE`、`ramoops 0x9e380000`、`simple-fb 0x9c000000` 的 kexec v4 诊断载荷，拿下 6.18 首批早期日志与亮屏，随后逐个攻坚面板 DSC/双 KTZ8866、NT36532 触控、Adreno 650、QCA6390、四扬声器 TFA9894、i2c-hid 键盘、电源与深睡，最后进入原生 Android 16 M3a/M3b/M3c。
- **环境红线**：全部内核/AOSP 源码与编译输出必须放在 WSL 原生 ext4 目录（严禁在 `/mnt/d` 编译），提交前用 `env/check-env.sh` 核对工具链；参考 `TB371FC-Kernel-Modernization`（`baseline-r108`）与本地 `/work/r108-src` 时保持严格只读，严禁修改。
- **真机安全红线**：未经我明确许可，严禁刷写 `boot_a`/`super`/`persist`/`modemst*` 等分区或双槽同改，严禁清除用户数据/密码/生物特征；需要我执行 `fastboot`/按键/`adb`/真机观察时，暂停并给出清晰的一步式命令。
- **诚实与止损**：严禁伪造固件、严禁拿 `BUILD_ONLY` 冒充真机通过。如果某一硬骨头在尝试 2–3 个明确假设后仍被硬件阻塞，立即停止盲试，将精确现象、排除过的假设、原始日志路径、最小复现步骤与备选方案更新到 `docs/PORTING/09-BLOCKERS.md` 与 `docs/PORTING/10-PROGRESS.md` 后向我汇报。

请先汇报你确认的当前精确断点、环境自检结果，并给出本轮要攻克的唯一目标与第一步行动方案。
```

---

### B. 短会话 / 额度重置续跑提示词（日常接力用）

```markdown
继续推进 TB371FC（`spinel` / SM8250）的 Linux 6.18 + 原生 Android 16 全开源 HAL 移植工作。

先只读查看仓库 `exp/native-display-6.18` 分支的 `docs/PORTING/10-PROGRESS.md`、`docs/PORTING/09-BLOCKERS.md`、`docs/PORTING/13-ANDROID16-MAINLINE-OPEN-HAL-PLAN.md` 以及最近 5 条 Git 提交，然后：
1. 用 3–5 行汇总当前精确进度、已通过实机验证的子系统与当前唯一阻塞点；
2. 严禁重复已完成步骤，严禁修改 4.19 基线或未经批准刷写分区，所有编译必须在 WSL ext4 目录进行；
3. 如果上次停在阻塞点，先给出最有针对性的排障假设或只读/编译级验证；否则直接围绕当前最难啃的下一环继续推进，并在本轮结束时把最新实证与新断点更新提交到 `docs/PORTING/`。
```
