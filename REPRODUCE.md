# 复刻开发环境与构建条件（REPRODUCE）

## W16 内核与 RC2

普通用户请先看[五语安装教程](docs/install/zh.md)。开发者可从 [RC2 预发行版](https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/tag/v0.3.0-rc2) 下载 [W16 内核资料包](https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/download/v0.3.0-rc2/TB371FC_W16_Kernel_Kit.zip) 和 [SHA-256](https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/download/v0.3.0-rc2/TB371FC_W16_Kernel_Kit.zip.sha256)。

在 Linux 解压外层 ZIP 后进入资料包目录，用 `sh build.sh verify` 检查文件。内核源码保留在内层 tar.gz，构建脚本会先校验再依序应用三份 USB 补丁。详见[资料包说明](docs/W16-KERNEL-KIT.md)。

资料包含 W16 完整配置、构建时的符号表、设备树、已核对的外置模块源码和独立的 OverlayFS 模块。全部 121 个模块的版本记录已核对，尚未逐一从源码重建所有外置模块，也未完成完整 Android 系统的空环境构建。

## 旧版开发环境说明

以下是 Android 16 和 Android 17 各分支历史开发环境的参考记录。复建 W16 时请以本页上方的资料包为准。

## 1. 环境要求

- 一台 Windows 10/11 主机或独立 Linux 主机；推荐 **WSL2 Ubuntu 24.04**（WSL 内部原生 ext4 目录，不要在 `/mnt/*` NTFS 上编译）。
- 内核构建：建议 16 GB+ 内存；完整 AOSP/ROM 构建建议 48 GB+ 内存与 300–500 GB 空闲磁盘。
- 网络：可访问 Android Open Source Project / GitHub；首次需拉取 ACK 内核源码与工具链，约数 GB～数十 GB（非完整 AOSP 时不需要数百 GB）。
- 目标设备：TB371FC（spinel）A 槽、已解锁 bootloader；请自备 USB 数据线与合法取得的原厂固件。

## 2. 基本环境

```bash
# 在 WSL2 Ubuntu 24.04 中，从仓库根目录执行
sudo bash env/setup-wsl-env.sh             # 内核/打包/镜像工具
# 如需完整原生 Android 16 + Mesa：sudo bash env/setup-wsl-env.sh --with-aosp
bash env/check-env.sh                      # 核对工具版本
```

详细版本规格见 `env/DEV-ENVIRONMENT.md` 与 `env/wslconfig.example`。

## 3. 选择与阅读分支

| 分支 | 适用内容 | 入口文档 |
| --- | --- | --- |
| `linux-6.18` | Linux 6.18 纯内核硬件 bring-up | `README.md`、`docs/PORTING/`、`ACK-KNOWLEDGE.md` |
| `android-16` | ACK 6.18.65 + Android 16 / LineageOS 23 | `HANDOFF-2026-12-05-ACK618-UFS.md`、`HANDOFF-2026-12-06-ACK618-UFS.md`、`docs/PORTING/` |
| `android-17` | AOSP 17 QPR2 + ACK 6.18.65 主线 | `archive-20261216` 索引见归档仓；本分支文档/补丁/配置 |

## 4. 获取上游与固定版本

源码版本以 `docs/PORTING/02-SOURCE-MANIFEST.md` 与 `ACK-KNOWLEDGE.md` 为准，关键锁定信息包括：

- **ACK 6.18.65 内核树**：AOSP `kernel/common`（`android17-6.18` 线）；历史构建实际使用的 `kernel_common` 提交为
  `c22205f6c5bc5c483d45ffd8d39340a505976a2a`（见 `ACK-KNOWLEDGE.md` 第 1 节）；公开参考提交与说明见 `docs/PORTING/02-SOURCE-MANIFEST.md`。
- **工具链**：Android Clang r596125（LLVM 22.0.2，提交 `de03d430485c884861198b25459851f429cbdbad`）；环境脚本参考 `env/setup-wsl-env.sh`。
- **配置**：`configs/tb371fc-ack61865-planA-full.config`（以及 `configs/` 下按目标选用的片段）。
- **补丁**：`patches/ack-61865/`、`patches/display/`、`patches/touch/`、`patches/peripherals/`、`patches/platform/`、`patches/sensors/`、`patches/tb371fc/`、`patches/diagnostic/`、`aosp17/kernel/`、`aosp17/patches/` 等，按各专题文档的顺序应用。

## 5. 内核构建（最小复现路径）

```bash
# 示例：在 WSL ext4 的 /work 目录中准备 ACK 源码树和构建输出
export ARCH=arm64 LLVM=1 LLVM_IAS=1
export PATH=/path/to/clang-r596125/bin:$PATH
cp /path/to/repo/configs/tb371fc-ack61865-planA-full.config /work/ack-61865/.config
make -C /work/ack-61865 O=/work/out olddefconfig
make -C /work/ack-61865 O=/work/out -j"$(nproc)" Image
```

- 产物内核版本串应为 `6.18.65-tb371fc-android16-firststage`；
- 修改单个模块时参考专题文档中的模块编译命令：`make -C <kernel_src> O=<out> M=<module_dir> ARCH=arm64 LLVM=1 LLVM_IAS=1 modules`；
- 构建前后请按本仓库 `docs/PORTING/` 的记录核对 `Image`、`Module.symvers`、`vermagic`、`__versions` CRC（ABI 对齐是硬门槛，不一致不可刷入）。

## 6. 打包 boot / vendor / 设备镜像

- boot 打包与重打工具：`scripts/`、`tools/ack-workflow/`、`aosp17/kernel/` 下各 `build-*.sh` / `repack-*.sh`，以及 `scripts/los23/native/pack-ack618-ufs-cloud.sh`、`scripts/los23/host/make_super_and_vbmeta.py`。
- 完整操作流程、失败留档与回退命令见 `docs/PORTING/` 和归档仓 `archive-20261216/01-upgrade-process/FLASH-AND-ROLLBACK.md`。
- **原厂闭源固件与设备镜像二进制不在公开仓库**：请从自己合法持有的设备/官方固件中提取，并按 `private-blobs/SHA256SUMS.txt` 及 `EXCLUDED-BINARY-ASSETS.csv` 校验；不同设备/来源的固件不要混用。

## 7. 验证标准（至少检查）

- `sys.boot_completed=1`、`ro.boot.slot_suffix=_a`、`ro.zygote=zygote64`
- `zygote64` / `system_server` / `mediaserver64` 正常启动，`init.svc.bootanim=stopped`
- 模块 `vermagic` 与内核版本一致、无符号 CRC 不匹配错误
- `/data` 挂载为 `f2fs` 且 `debugfs` 状态 `CP: Good`（正常启动时）
- 具体硬件功能按对应题号文档逐项验证（USB/ADB、显示/触控、Wi-Fi、音频、电源等）

> 只读原始证据、完整问题列表与验证记录见归档仓 `TB371FC-A17-ACK-Archive` 的 `archive-20261216/` 目录。脱敏仅替换隐私占位符，不改变命令、补丁、哈希和构建参数。

## 8. 安全边界

- 不要动 B 槽、bootloader、GPT、misc 与用户数据；刷入前保留回退镜像与精确回退命令。
- 带坞、合盖、息屏、充电泵升压等高风险测试需按文档条件执行；本机默认静默、不自动解锁、不采集隐私。
