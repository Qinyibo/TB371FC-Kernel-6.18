# 主机侧 6.18 工作脚本与原始产物索引

本目录来自 2026-11-20 / 2026-11-21 在 Windows 上用 Codex 推进 TB371FC Linux 6.18 时，放在仓库旁边的主机脚本、导出片段和原始日志。仓库根目录的 `scripts/`、`patches/`、`configs/`、`evidence/` 仍是整理后的主线；这里补上当时实际用来生成那些补丁和镜像的配方，方便协作者复现构建并继续 kexec / 6.18 工作。

## 目录

- `scripts/`：主机侧构建、核对、导出和本地测试脚本。
- `staged/`：当时写入内核树前的 DTS / 背光 / 触控中间稿。
- `evidence-json/`：离线 DTB / DTBO / init-HAL 对照结果。
- `outputs-raw/`：各次封装目录里的 SHA256、cmdline、board.dtb、串口/Fastboot 原始日志。不含 `.img` / `Image` / `initramfs.cpio.gz`（体积大，见下方哈希）。
- `ARTIFACTS-SHA256.txt`：全部可刷镜像和 kexec 载荷的 SHA256 与本机路径。

## 如何复现

1. 克隆本仓库并检出 `exp/native-display-6.18`（不要只用默认的 `main`，`main` 停在 UFS 早期配置，没有 kexec 记录）。
2. 按 [docs/PORTING/02-SOURCE-MANIFEST.md](../docs/PORTING/02-SOURCE-MANIFEST.md) 自行取得 Linux 6.18.64、ACK、同型号参考树。这些上游源码体积大，不进本仓库。
3. 4.19 基线与项目状态在私有仓库 [TB371FC-Kernel-Modernization](https://github.com/Qinyibo/TB371FC-Kernel-Modernization) 的 `baseline-r108` / `modernization/dev`。
4. 在 Linux 或 WSL 中，用仓库根目录 `scripts/` 封装 recovery / kexec 载荷；`host-work/scripts/` 里是当时生成 DTS 补丁和参考内核的原始配方，路径可能仍写着本机 `references/linux-6.18` 等目录，需按自己的源码位置改。
5. 真机刷写只应动 `recovery_a` 等文档写明的分区，并准备好原 TWRP 回退。详见 `evidence/build/2026-11-21-tb371fc-r108-kexec-handoff.md`。

## 大文件不入库

GitHub 单文件硬限制 100 MB。约 36–85 MB 的 recovery / 诊断镜像和 42–71 MB 的 `Image` 不提交到 git。已作为 GitHub Release 发布：

- Release 页面：https://github.com/Qinyibo/TB371FC-Kernel-Evolution/releases/tag/artifacts-2026-11-21-kexec-handoff
- 下载前缀：https://github.com/Qinyibo/TB371FC-Kernel-Evolution/releases/download/artifacts-2026-11-21-kexec-handoff/
- 校验清单：`ARTIFACTS-SHA256.txt`

本机原始文件仍在 `<HOST-HOME>\Documents\Codex\2026-11-20\new-chat-6\outputs\`。

`tianma-display/Image`、`tianma-display-touch/Image` 与 `adreno/Image` 内容相同，Release 中只上传一次，文件名为 `tb371fc-linux618-shared-display-adreno-Image`。

## 尚未做出的下一步（仅计划，没有 v4 镜像）

第三轮 `watchdog_v2.enable=0` 后，4.19 不再复位，但 6.18 仍未出 USB 串口。原计划下一版诊断载荷 / 第一阶段加载器加入：`VA_BITS=48`、关闭 `RANDOMIZE_BASE` 和 EFI、`FB_SIMPLE`、ramoops `0x9e380000`、simple-fb `0x9c000000`。这些改动还没有做成镜像或补丁。
