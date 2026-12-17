# TB371FC · Slate C17 ACK 6.18.65

仅用于离线开发。保数据迁移以现有 Slate V1.1 RC3 为对照。本目录不含 ROM、固件、设备日志或安装包，不执行刷写。不要把本分支的源码快照当成已经通过实机验证的版本。

B1R 和 U1 已在单台测试机保数据启动，U1 的六次空闲后写入有四次提前升档，亮屏预热写有回退。ICE 仅离线。详见 [构建差异、产物哈希和缺件清单](BUILD-NOTES.md) 及 [UFS 采样分析](ufs/README.md)。

## 输入与重建

Linux x86_64、GNU make、GNU patch、Python 3.10+、kmod、bc、bison、flex、libelf-dev、libssl-dev、Ubuntu LLVM/Clang/LLD 22.1.8。使用 Linux 区分大小写的文件系统，工作路径不要带空格。脚本在全新目录展开源码，拒绝已存在的输出目录。使用前核对以下输入。

* [Android common c22205f6](https://android.googlesource.com/kernel/common/+/c22205f6c5bc5c483d45ffd8d39340a505976a2a) 对应的无顶层目录 ack.tar.gz，SHA-256 为 `cdd5be57f97d90d00b8366de59aa527c4d49d5f6aff83fc08812e635e778c389`。脚本也接受包含该提交的本地 Git 仓库目录。两条路径都核对原始树，禁止对已打过补丁的源码重复应用。
* 9 份既有固件按 [firmware.sha256](../aosp17/kernel/config-audit/firmware.sha256) 布局。复核 #41 时使用配置内记录的固件路径，其他路径会改变内嵌配置。
* 本仓基点 `b7a3eb2920d92d58d276b18afd69285ced38a82b`，归档报告的 A17 开发提交是 `06eacc849679670a321371ac776ec5579a7845ea`，另有四项用户空间改动。统一基线 B0 保留原始校验。QMP01、PNO01、MEDIA32、SS03 均未作为构建输入。

如果没有原压缩包，可在联网环境准备一次 ACK 对象。已有该提交时直接将 ACK 指向本地仓库。构建脚本离线运行，使用 git archive 读取指定提交，忽略工作区改动。

```sh
git init --bare "$WORK/common.git"
git -C "$WORK/common.git" fetch --depth=1 https://android.googlesource.com/kernel/common c22205f6c5bc5c483d45ffd8d39340a505976a2a
ACK="$WORK/common.git"
```

Git 树为 `95c88279d9ec7b5951c0dabe8a4d654500258518`。独立导出的 91,912 个文件和链接与原压缩包解包树匹配。ack_tree.py 比较相对路径、文件内容、属主执行位及链接目标，摘要为 `4c5f6eecae9d5871a16adacdbb277097ab225c2effae6e17b18bbf0f23bc21a3`。请在 Linux 区分大小写的文件系统中执行，FW 指向已核验的九份固件的根目录，WORK 指向有足够空间的现存目录。

在本目录中执行，每个目标使用独立目录。为方便比对，A 使用 #41 的历史编译元数据，SukiSU 版本来自原始 vmlinux 的 30007 及源码计数偏移，禁用构建时的在线版本查询。

```sh
bash build.sh A   "$ACK" "$FW" "$WORK/A"
bash build.sh B1R "$ACK" "$FW" "$WORK/B1R"
bash build.sh U1  "$ACK" "$FW" "$WORK/U1"
bash build.sh U1D "$ACK" "$FW" "$WORK/U1D"
bash build.sh U2  "$ACK" "$FW" "$WORK/U2"
bash build.sh ICE "$ACK" "$FW" "$WORK/ICE"
```

| 目标 | 相对来源 | 核对范围 |
| --- | --- | --- |
| A | 01 恢复的 #41 源码、原配置、原 SukiSU 工程 | 比较 Image、符号、配置、编译信息。树内历史 DTB 不能替代 RC3 |
| B1R | A 加 02 的 RC3 触控、FastRPC、QC29 与 PPS，03 适配相机模块名，06 恢复功放写保护，07 重建 QS 主驱动，08 移入经校验的严格编译修复，09 恢复 Pogo 热插拔，unified 的 0001、0006、0008，内建 UHID | 供体输入不全时的 Slate 回移版。保留原调度、加密及 RC3 设备树。音频统一使用 0006 的结构布局 |
| U1 | B1R 加 04 | 仅 TB371FC 的 SM8250 UFS 使用 55/5 替代 70/5。60 ms 延迟采样、无请求挂起、OPP、ICC 投票均不变。存在漏升档 |
| U1D | U1 加 10 | 临时诊断内核。开机后 145 至 600 秒最多记录 512 个窗口，统计时间戳、控制器频率、忙时和总时长。日志开销会影响时序，不能计入基准。 |
| U2 | U1 加 11 | 仅在相邻两个 37.5 MHz 窗口都超过 35% 时补充升档。高档仍用 55/5，不含 U1D 日志。 |
| ICE | B1R 加 05、ice.dts 及 SCSI_UFS_CRYPTO | 单列的硬件资源实验。仅离线，禁用于存有数据的设备。未验证密钥类型、硬件请求、掉电恢复及兼容性 |

B1R 系列的目标设备树为 rc3.dtb，内核目录的历史 DTB 仅供对照。ICE 另产出 ice.dtb。gate.py 按 rc3.modules 检查预期装机路径、依赖、唯一性、Build ID、vermagic、强引用与 CRC。UHID 已内建的候选须在组装副本中同步移除 RC2 的外置模块和加载行。先核对原 vendor 中 13 个模块是否吻合，禁止制作新旧模块混装包。实际装机位置、加载顺序、VINTF、标签与策略还需在镜像层验证。

## B0 缺件复核

```sh
python3 recover.py "$WORK/A/k" "$WORK/board" > "$WORK/missing.sha256"
```

使用 Git 对象、#41 源码和归档生成方法，任何替换都必须匹配原 SHA-256。仅缺件时返回 2，清单见 [b0-missing.sha256](b0-missing.sha256)，附加来源可用 `--extra` 指向同布局目录。三项原输入为 CRLF，torch 头从已存模块中的设备树数据按 step12 格式重建。四项 Venus 放在 board/venus。要精确复现 B0 还需包含板级补丁和 Venus 0012 的 SRC，应用原系列后通过 [src.id](../aosp17/kernel/unified/src.id)，使用 r596125 和 pahole 1.22。封装工具、BASE_BOOT 和 LIVE_IDS 仅用于原版复核。禁止改原锁文件来接受近似输入。

用下面的命令复核部分 OOT 输入。只对存在的文件施加原始补丁，完全保留缺件与不匹配报告。它不替代原版 prepare-oot.sh，缺件即返回 2。

```sh
python3 check_oot.py "$WORK/board" "$WORK/partial"
```

06 按归档中的 build-tfa-ack618-offline.py 恢复 MTP 写保护和五份头文件末尾换行。07 根据归档中 QS、first-listen、DSP trace、组启动与时序补丁重建，接入四声道 48 kHz S16 接口，32 位槽。它与缺失的供体主驱动、RC3 在用的二进制均未证实等价。驱动默认仅探测，并检查工厂校准和组启动条件。RC3 的 vendor 初始化脚本显式设置 tb371fc_probe_only=0 和 qs_group=1，不能依靠驱动默认值保证静音。不要用它做外放验证或改写任何校准值。08 的四份 TFA 配套源码及 HI1339 均按原 OOT 结果核验。

09 来自 Slate 6.18 preview 系列的 13-pogo.patch。#41 内核源码没有在机 RC3 的三个 Pogo 热插拔诊断字符串，此补丁恢复相同状态机线索。与统一版 0003 二选一。声卡选用已命中 BOARD 哈希并具有在机 capture 回退信息的版本，暂不更换为强依赖所有采集端点的 0004。

## 实机门槛

归档 FS48 报告第 146 段 SIT 和 SSA 类型不一致，最初损坏来源未确定。保持现有 FBE、metadata、FRP 隔离、Enforcing 和原厂保护。不得自动修盘、初始化数据或切换密钥。任何 EIO、CP Error 或挂载异常应停止写入测试。在可恢复性和存储风险明确前保留 RC3。对照时分别记录亮屏与熄屏冷写、预热、随机读写、空闲降档、休眠和重启解锁。不能用模块通过静态检查或短时间启动代替长稳验收。
