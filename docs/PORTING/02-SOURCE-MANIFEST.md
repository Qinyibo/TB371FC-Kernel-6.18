# 源码锁定清单

2026-11-20 通过远端引用核对后，本地已取得下列 Git 提交。公开参考为浅层快照，按需取得文件内容。后续引用源码时同时记录完整提交和文件路径。

| 来源 | 引用 | Git commit | 用途 |
| --- | --- | --- | --- |
| [TB371FC Linux 6.12](https://github.com/oproskyrin/TB371FC-6.12/tree/d157b92721fbeeab823f56a677b3593babf3afe6) | `main` | `d157b92721fbeeab823f56a677b3593babf3afe6` | 同型号 DTS、驱动、R226/R241 |
| [Dagu](https://github.com/Huabin1010/dagu-mainline-linux/tree/b18d4a1cd7abc8ad3a62ca3220c175da2d0172a7) | `main` | `b18d4a1cd7abc8ad3a62ca3220c175da2d0172a7` | SM8250、DPU/DSI、供电 |
| [Liuqin](https://github.com/yzddmr6/xiaomipad-6pro-mainline/tree/24d5ccd89d46240e385611d8b81b07d96e849477) | `main` | `24d5ccd89d46240e385611d8b81b07d96e849477` | NT36532、背光、触控变体 |
| [MatePad 11](https://github.com/svesnav/linux-dby-w09/tree/116cb1fe06110543ce03217e8bd8f35c12ca89c3) | `main` | `116cb1fe06110543ce03217e8bd8f35c12ca89c3` | SM8250 音频、USB、多媒体 |
| [TB371FC 4.19](https://github.com/smith-dog/kernel-tb371fc/tree/c3df39c507c11eebb124224bd34e3ab701b6d1f3) | `main` | `c3df39c507c11eebb124224bd34e3ab701b6d1f3` | TB371FC 厂商驱动和配置参考 |
| [TB371FC 4.19 辅助](https://github.com/bampudding/linux_kernel_lenovo_tb371fc/tree/b1d4656796d72d75b0daf716d15e8ecfd671c3e0) | `main` | `b1d4656796d72d75b0daf716d15e8ecfd671c3e0` | KGSL、图形、配置差异 |
| [Linux Stable](https://git.kernel.org/pub/scm/linux/kernel/git/stable/linux.git/tag/?h=v6.18.64) | `v6.18.64` | `fd7cfd39c88596fec816639ad83cbf3e9d316372` | 6.18 硬件线 |
| [AOSP ACK 16](https://android.googlesource.com/kernel/common/+/14d40582269013a9bc6df12b2479da18f27e3d33) | `android16-6.12` | `14d40582269013a9bc6df12b2479da18f27e3d33` | Android 16 组合候选 |
| [AOSP ACK 17](https://android.googlesource.com/kernel/common/+/2f7358ff0815e14b5f83bbdd3b61df98289930fe) | `android17-6.18` | `2f7358ff0815e14b5f83bbdd3b61df98289930fe` | Android 17 组合候选 |
| [AOSP ACK 18](https://android.googlesource.com/kernel/common/+/c8157a596a8a3513bc569fd77e2d9ab5230395b2) | `android18-7.3` | `c8157a596a8a3513bc569fd77e2d9ab5230395b2` | Android 18 基线候选（Linux 7.3.2，2026-12-18 观察；见 [85 号审计](85-2026-12-18-ANDROID18-ACK73-BASELINE-AUDIT.md)） |

Android 16 的 [官方构建输入](../../evidence/android/2026-11-20-ack-build-inputs-boot-storage.md)已固定 50 个项目，包括 `common`、Kleaf 和 Clang。见 [Repo 锁定清单](../../manifests/android16-6.12.lock.xml)。

## 旧私有仓库只读核对

| 分支 | 观察到的 HEAD |
| --- | --- |
| `baseline-r108`（默认分支） | `ce77dff2d8c71667e0dad4e5bef5656c88d16842` |
| `evidence/20261119-originos-k0` | `997084b42e5bce5e4d46d307f1255d6761fce9b8` |
| `experiment/bp009-mglru-419-abi` | `a54d3f62a236acdc8e4c9e35b6bc601061948589` |
| `modernization/dev` | `25e50b9c42601ae42d0e8e7cc6669d91274a3ba3` |

已读取 [PROJECT-STATUS.md](https://github.com/Qinyibo/TB371FC-Kernel-Modernization/blob/25e50b9c42601ae42d0e8e7cc6669d91274a3ba3/PROJECT-STATUS.md)、[BACKPORT-PLAN.md](https://github.com/Qinyibo/TB371FC-Kernel-Modernization/blob/25e50b9c42601ae42d0e8e7cc6669d91274a3ba3/BACKPORT-PLAN.md) 和上述基线、开发分支最新提交。旧项目的 4.19 回移植和已有运行证据保留原有验证范围。
