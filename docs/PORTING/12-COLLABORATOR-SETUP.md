# 协作者本地环境

目标：clone 之后，按文档取得上游源码，即可继续 TB371FC 的 4.19 → 6.18 kexec 工作。

## 仓库与分支

| 仓库 | 可见性 | 要用的分支 | 说明 |
| --- | --- | --- | --- |
| [Qinyibo/TB371FC-Kernel-Evolution](https://github.com/Qinyibo/TB371FC-Kernel-Evolution) | 私有 | **`exp/native-display-6.18`** | 6.18 主工作分支。最新跳转记录到第三轮 `watchdog_v2.enable=0`。 |
| 同上 | 私有 | `exp/android16-6.12` | Android 16 ACK 实验，与 6.18 分支是同一仓库的另一 worktree。 |
| 同上 | 私有 | `main` | 默认分支，停在 2026-11-20 的 UFS 早期配置，**没有** kexec 文档。 |
| [Qinyibo/TB371FC-Kernel-Modernization](https://github.com/Qinyibo/TB371FC-Kernel-Modernization) | 私有 | `baseline-r108`、`modernization/dev` | ColorOS 16 R108 / 4.19.325 基线源码与回移植计划。 |

两个仓库目前都是私有，需要所有者把协作者加进 Collaborators。不要只用 `main`。

不要把 6.18 材料推进 [rom-](https://github.com/Qinyibo/rom-)；那是另一套 ROM 调试仓库。

## 建议步骤

```bash
git clone <EMAIL>:Qinyibo/TB371FC-Kernel-Evolution.git
cd TB371FC-Kernel-Evolution
git checkout exp/native-display-6.18
```

然后按 [02-SOURCE-MANIFEST.md](02-SOURCE-MANIFEST.md) 取得：

- Linux stable `v6.18.64`（`fd7cfd39c88596fec816639ad83cbf3e9d316372`）
- 如需 ACK：`android16-6.12` / `android17-6.18` 及 `manifests/android16-6.12.lock.xml`
- 同型号参考：TB371FC 6.12、Dagu、Liuqin 等表中列出的提交

官方封装与真机脚本在仓库根目录 `scripts/`。主机侧原始配方、导出 DTS 和原始串口日志在 [host-work/README.md](../../host-work/README.md)。

## 大镜像

`.img` 和内核 `Image` 不在 git 里。已发布：[https://github.com/Qinyibo/TB371FC-Kernel-Evolution/releases/tag/artifacts-2026-11-21-kexec-handoff](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/releases/tag/artifacts-2026-11-21-kexec-handoff)。哈希见 [host-work/ARTIFACTS-SHA256.txt](../../host-work/ARTIFACTS-SHA256.txt) 和 `evidence/build/*.sha256`。

## 当前真机结论（截至 2026-11-21）

- 第一阶段 4.19 recovery 已成功：`kexec_loaded=1`，`6.18 handoff armed`。
- 第一轮整机约 38 秒后重启，符合 4.19 apps 看门狗。
- 第二轮 sysfs 关看门狗被 TrustZone 拒绝，按设计取消跳转。
- 第三轮 `watchdog_v2.enable=0` 后不再复位，6.18 仍无 USB 串口。
- 设备已回到 ColorOS 16 R5，内核 `4.19.325-perf+ #50`。
- 下一步是给 6.18 加 ramoops 持久日志，尚未做出 v4 镜像。

## 一键复现开发机环境与 6.18 → 原生 Android 16 主线指引

为了保证不同协作者的本地工具链（Ubuntu 24.04 + Clang 21.1.8 + GNU binutils 2.42 + AOSP/Mesa 构建依赖）与本项目实操流程完全一致，仓库已补齐以下脚本与手册：

1. **开发环境安装与自检（必须在 WSL2 原生 ext4 目录编译，禁止在 `/mnt/d` 下直接编译）**：
   - [环境规格与内存/磁盘规范](../../env/DEV-ENVIRONMENT.md)
   - [`.wslconfig` 内存/交换空间模板](../../env/wslconfig.example)
   - 一键装包：`sudo bash env/setup-wsl-env.sh`（内核工具链）或追加 `--with-aosp`（全编原生 Android 16 + Mesa 全开源 HAL 附加包）
   - 环境自检：`bash env/check-env.sh private-blobs/firmware`
2. **仅限私有仓库协作者可见的闭源固件隔离区**：
   - [private-blobs/README.md](../../private-blobs/README.md)（已收录经核验的原厂 `tfa98xx_QS.cnt`，与开源代码物理隔离；未来公开前须剥离本目录）
3. **原生 Android 16 × Linux 6.18 全开源 HAL 栈总路线**：
   - [13-ANDROID16-MAINLINE-OPEN-HAL-PLAN.md](13-ANDROID16-MAINLINE-OPEN-HAL-PLAN.md)（对标 `device/linaro/dragonboard` RB5/SM8250 的全开源 AIDL HAL 架构、实锤硬件矩阵与从 kexec v4 到 A16 桌面的分阶段门禁）
4. **AI 协同实操细节、防踩坑清单与无日期接力提示词**：
   - [14-AI-WORKFLOW-AND-PROMPTS.md](14-AI-WORKFLOW-AND-PROMPTS.md)
5. **本地补充硬件参考档案与未入库驱动补丁**：
   - [host-work/board-reference/README.md](../../host-work/board-reference/README.md)（含实测板级器件清单 `R3_BOARD_DRIVER_GAPS.md`、14 份反编译 `dtbo-dts`、`ps5169` Type-C redriver 驱动及 WSL `ms`/`k0` 补丁脚本）
