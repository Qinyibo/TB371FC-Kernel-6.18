# TB371FC 开发环境完全复现指南（Windows + WSL2 Ubuntu 24.04）

本文档记录主机侧经过验证的完整编译与调试环境，用于让协作者一比一复现相同的 **Linux 6.18 主线内核 + 原生 Android 16 全开源 HAL + R108 4.19 对照基线** 构建环境。

---

## 1. 宿主机与 WSL2 规格要求

| 组件 | 实测基线 | 说明 |
|---|---|---|
| 操作系统 | Windows 10/11 + **WSL2** | 确保 BIOS 虚拟化已开启，且 Windows `bcdedit /set "{current}" hypervisorlaunchtype auto` |
| WSL 发行版 | **Ubuntu 24.04 LTS (Noble Numbat)** (`x86_64`) | 与 `TB371FC-Kernel-Modernization` 及本仓库配方完全一致 |
| 内存与交换空间 | 仅内核：`24–32 GB RAM + 8 GB swap`<br>全编 AOSP 16 / Mesa：**`48 GB RAM + 16 GB swap`** | 参考 `env/wslconfig.example` 复制到 `%USERPROFILE%\.wslconfig`，修改后需在 PowerShell 执行 `wsl --shutdown` 重启生效 |
| 磁盘位置铁律 | **严禁在 `/mnt/d`（NTFS / 9p）下编译内核或 AOSP** | 大小写敏感、文件锁、symlink 权限和 I/O 性能都会出问题；所有源码树和输出目录必须放在 WSL 原生 **ext4**（如 `/work/`、`/home/<HOSTUSER>/` 或单独挂载一块 ext4 `.vhdx` 虚拟盘）。编全量 AOSP 16 + Linux 6.18 建议预留 **500–700 GB ext4 空间** |

---

## 2. WSL2 核心工具链版本清单（与主机对齐）

以下为当前主机实测在用且经 R108 / 6.18 验证通过的关键工具版本：

| 工具 / 包 | 实测版本 / 来源 | 用途 |
|---|---|---|
| `clang-21` / `llvm-21` / `lld-21` | **Clang 21.1.8**（来自 `http://apt.llvm.org/noble/ llvm-toolchain-noble-21 main`） | 编译 Linux 6.18 与 R108 4.19 严格复现基线（K0/R108 强校验 Clang 21.1.8） |
| `binutils-aarch64-linux-gnu` | **GNU assembler / ld 2.42** | ARM64 交叉汇编与链接（R108 强校验 GNU binutils 2.42） |
| `gcc` | **GCC 13.3.0**（Ubuntu 24.04 默认） | 宿主机 C 辅助工具、UBSan/ASan 单测与 Kbuild hostprogs |
| `openjdk-17-jre-headless` | **OpenJDK 17** | `apktool`、`avbtool`/签名工具及 Android 工具链 |
| `python3` | **Python 3.12.3** | 镜像检查、DTS 生成、ABI 校验与构建脚本 |
| 内核/镜像基础包 | `build-essential`、`bc`、`bison`、`flex`、`cpio`、`libelf-dev`、`libssl-dev`、`libncurses-dev`、`zstd` (`1.5.5`)、`lz4`、`device-tree-compiler` (`dtc`)、`erofs-utils`、`f2fs-tools`、`android-sdk-libsparse-utils` | 6.18 内核/DTB/modules 编译、ramdisk/boot/super 打包解包 |
| AOSP 16 / Mesa 扩展包（`--with-aosp`） | `git-lfs`、`gcc-aarch64-linux-gnu`、`ninja-build`、`cmake`、`meson`、`python3-mako`、`xmlstarlet`、`zip`、`fontconfig`、`ccache`、`rsync`、`repo` | 原生 Android 16（AOSP / LineageOS 23.x）与 Mesa / `drm_hwcomposer` / `minigbm` 构建 |

---

## 3. Windows 侧配套工具

用于刷机、kexec 调试与真机抓取日志（建议放在 `D:\TB371FC\platform-tools\` 并加入 `PATH`）：
- **Android Platform Tools**：`adb.exe`、`fastboot.exe`（Windows 下直连平板 USB 调试 / bootloader / recovery 更快更稳，避免 WSL USBIP 透传掉线）；
- **Android SDK Build-Tools r36**（如 `aapt2`、`apksigner`、`zipalign`）与 **JADX**（仅排查上层 HAL/framework 时用到）。

> 注意：在 PowerShell 中调用 Windows `adb`/`fastboot`/`git` 时，如同时混合 `wsl` 调用，请始终显式区分 `/mnt/d/...`（WSL 路径）与 `D:\...`（Windows 路径），不要在 Git Bash/MSYS 里混传裸 `/mnt/d` 路径（MSYS 会错误改写前缀）。

---

## 4. 一键部署与环境自检

在 WSL2 Ubuntu 24.04 内执行：

```bash
# 1. 仅安装 6.18 / 4.19 内核编译与镜像解包打包工具
sudo bash env/setup-wsl-env.sh

# 2. 如果准备同步并全编原生 Android 16 + Mesa 全开源 HAL 栈，追加 --with-aosp
sudo bash env/setup-wsl-env.sh --with-aosp

# 3. 校验全部工具版本、内存/swap 与磁盘文件系统
bash env/check-env.sh

# 4. （可选）如已取得原厂纯固件目录，同步校验 tfa98xx_QS.cnt 的大小与 SHA256
bash env/check-env.sh /work/tb371fc-firmware
```

若 `repo` 命令尚未安装（仅 `--with-aosp` 拉取 AOSP 源码时需要）：

```bash
mkdir -p ~/.local/bin
curl -sSL https://storage.googleapis.com/git-repo-downloads/repo -o ~/.local/bin/repo
chmod +x ~/.local/bin/repo
```
