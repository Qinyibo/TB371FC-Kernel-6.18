# TB371FC A17 · 同源内核、启动镜像和 Vendor 模块

此目录生成 boot 和同源模块。A17 产品负责生成 vendor.img。保留旧 C208 重组方法的最后一版是 3246eb4bb，旧镜像仅用于回退和历史对照。

## 复现

运行环境是 Ubuntu 24.04 的 ext4，使用 bash、Python 3.12、GNU make、LLVM r596125、pahole 1.22、kmod、patch、util-linux、gzip。构建端不读取设备。打包端须有独立 mount namespace 和只读挂载 EROFS 的权限。单独设置 AOSP_HOST_BIN，避免把 Android 主机工具夹入 Kbuild 的 PATH。

以下命令在本目录执行，所有输出目录必须是新路径。shell 中的 SRC、BOARD、BASE_BOOT、LIVE_IDS、VENUS_PATCHES 和 AOSP_HOST_BIN 均为绝对路径。不要在原基线目录中编译。

```sh
set -euo pipefail
export VENUS_PATCHES AOSP_HOST_BIN
bash build.sh clean "$SRC" "$BOARD" "$WORK"
bash release.sh "$WORK" "$BASE_BOOT" "$LIVE_IDS" "$RELEASE"
(cd "$RELEASE" && sha256sum -c SHA256SUMS)
```

- SRC 为 c22205f6 系列已打板级补丁的 ACK 6.18.65 快照，含 Venus 0012。src.id 针对应用本目录补丁后的私有源码副本。现有内核配置固定了 9 个嵌入固件的查找路径，见 ../config-audit/firmware.sha256 和 tb371fc_defconfig。
- BOARD 是按 sources.sha256 排布的 56 份板级源文件和头文件。旧的 Kbuild、.ko 和编译产物不能作为输入。oot/ 声明 15 个模块，oot.sha256 同时固定严格编译修订与 Kbuild。功放没有改变参数、MTP 保护或音量曲线。
- VENUS_PATCHES 为 4019707736ea0c38e976afc4776bd7fda6ca2275 的 patches/ack-61865，四份补丁见 venus.sha256。对应实机修复还包括 M1 电量计通知、Type-C 拔线和磁吸键盘上下线。KTZ 按现机的无缓存实现复现，新缓存策略暂不混入。
- 主机工具来自 AOSP 17 的 out/host/linux-x86/bin，五个工具的精确版本由 host.sha256 约束。BASE_BOOT 提供 pack-boot.py 锁定的封装、DTB 与 ramdisk。LIVE_IDS 是 config-audit 采集的上一轮已加载模块名和 build ID，仅用于核对覆盖范围。
- 板级 `ramdisk/etc/ramdisk/build.prop` 由 AOSP `mkbootfs` 写入启动包的 `system/etc/ramdisk/build.prop`。第一阶段 init 在挂载 system 前将它复制到 `/second_stage_resources`，第二阶段在 Zygote 启动前读取。设备首发 API 为 33，内核没有 `/dev/ashmem`，所以在这里统一选择 memfd。检查启动后的 `getprop sys.use_memfd`，还需确认系统服务没有共享内存创建错误。 同一文件包含 8 GiB 板型的 ART 堆参数。RC9 的 system 不提供板级堆配置，需在首个 Zygote 创建虚拟机前加载。用 `getprop dalvik.vm.heapgrowthlimit` 和 `getprop dalvik.vm.heapsize` 分别核对 384m 和 768m。
- 同目录复核用 `bash build.sh incremental "$SRC" "$BOARD" "$WORK"`。增量模式读 WORK 内的源码，不自动同步外部改动。新版本要显式审核新补丁和锁定值。code.sha256 校验实际交付的完整模块，包含重定位表、版本和 Build ID。对有意更改的驱动先比较两份独立输出，禁止为消除报错盲目刷新清单。历史 boot 依赖顺序见 boot.load，vendor.list 是安装清单，加载顺序由现有 rc 决定。
- AOSP system、原始 ACK 及板级快照、固件和原始镜像未随本目录分发。这里实现内核和模块同源构建与镜像重组，尚不能从空机器独立生成完整 ROM。

## 跨目录复编

- 内核与外置驱动的编译和链接使用 12 个任务。源代码、汇编和兼容 vDSO 的调试路径统一映射到 /tb371fc，保留真实 Build ID。外置模块的内核头文件路径与 Kbuild 的相对写法一致，避免绝对路径通过 ACK 的 FILE_LINE 进入 genksyms。
- 仅将 pahole 1.22 的 BTF 类型收集设为单任务。并行收集可能改变 BTF 排序和长度，从而影响内核 .text 及 Build ID。留意该版本对 DW_TAG_label 的诊断，另行检查生成的 BTF 函数原型。
- 在不同深度的两个新目录分别构建后，比较完整的 Image.gz、模块导出表、模块本体和 boot.img。只有前后输入一致且两次产物完全相同才能登记新哈希。

### 2026-12-15 树内 TCPM 复核

以 `src.id` 的 `75d6fdf49bdd` 版本和 Venus01 封装为输入。在隔离树只保留电源系列的 0002 时，TCPM 重现旧值 `fc6688affc55`。恢复 0003 至 0009 后，定向构建与两次不同目录深度的干净构建均得到 `code.sha256` 中的 `0df36908d751`。第一次干净构建在旧清单下只拒绝 TCPM，更新这一行后再放入旧 TCPM 仍被拒绝。没有改变驱动或降低校验要求。

两次 `release.sh` 用 SD02 的 116 个运行模块名核对覆盖范围。Image、Image.gz、两份 Module.symvers、116 个模块和 boot.img 逐字节一致。boot.img 为 31608832 B，SHA-256 为 `be6f50d892a50d084a5d5c54c8d65dbfbd895d46f0fb65c780d92bfb42ec27bf`。清单 119 行含镜像及两份 TSV，模块为 101 boot + 15 vendor，6710 项导入无 CRC 冲突。配置检查 290 项中 47 项待审，零阻断。

此结果只覆盖仓库的统一内核基线。用 SS03 在机清单检查会因缺少 aux_bridge、phy_qcom_qmp_combo 和 ps5169 而拒绝，另有 typec、TCPM、Goodix、前摄、CCI 五处 Build ID 不同。不得将此输出作为 SS03 回退包。TCPM 的指令、重定位反汇编、只读数据和导入版本对比相符也不能替代模块全文件校验。实测记录在本机 `D:/capture/TB371FC-20261215-P0/Align01/`。

### SS03 实验分支的增量复现

从 `25fe0c024` 导出统一构建输入，单独应用本机 `USB3/SS03/SS03.patch`（SHA-256 `def54a95b4f02167a50eb6521c6f2cd6254323b1942ef99568822e7a4c9d2ce1`）。在上述两个独立构建目录的私有副本中，按修改后的 board-series 给已有源码补 0011，再运行 incremental 和 release.sh。使用 `ss03live.tsv` 核对模块范围。不要在已经合入 0011 的树重复应用。此实验未改变正式产品清单。

两份输出的 boot.img 相同（31649792 B，SHA-256 `8bcb0377989e3da01779c785ff15edc1728dc16aef55dc420a0bedee0940a0e8`），与同机回读的 SS03 `36c35f0136ed` 不同。两边的 Image.gz、DTB 和加载顺序逐字节相同。解包后 194 项 ramdisk 路径一致，内容差异仅 TCPM 和 Goodix 两个模块。另有四项 CPIO inode 编号不同。禁止把此重放包当作实机回退包。

对照 SS03 + UG01 的实际交付文件，boot 102/104、vendor 13/15 逐字节一致。除上面两项外，差异还有前摄 HI1339 和 CCI。重放版本 6829 项导入，实机 6832 项，差额来自 Goodix 的 GPIO 接口和 HI1339 的控件、runtime PM 接口。两边 CRC 各自匹配，不能据此推定行为等价。配置 290 项中 45 项待审。证据见本机 `D:/capture/TB371FC-20261215-P0/Align01/SS03-Replay/`。

## M3 配置与模块契约

- 正式配置使用本目录 tb371fc_defconfig。olddefconfig 展开后必须与 config.sha256 一致。历史 C208 只参与差异审计。
- symvers.sha256 固定本批内核和树外模块的完整导出表，包括所有 CRC、提供方、可见性与命名空间。release.sh 同时校验构建记录、驱动代码和实际交付模块的导入。出现差异先定位源码或工具链变更，禁止按失败产物直接刷新锁定值。
- M3 的 module_layout 与 Boot 20 的交付模块不兼容。以 boot.load 和 vendor.list 为准，两份清单的模块必须来自同一 RELEASE。不要将新内核与旧 Vendor 混用。
- 完成打包前，需手工检查 DTB、应用处理器 ELF、两级固件清单、权限与 VINTF。打包通过不表示实机验收通过。

## 与 A17 产品衔接

按 aosp17/vendor/lenovo/tb371fc/README.md 将本次 RELEASE/modules 下的 vendor 输入交给 Soong。由 qcom_pd_mapper.ko 提供服务域映射，Vendor 的 early-init 在它之后加载 qcom_q6v5_pas.ko。ADSP 的 20 份文件与 SLPI 的 22 份文件只在 Vendor 提供，避免固件加载跨越根文件系统切换。声卡由平台驱动随 DAI 就绪重新探测，初次加载需配套刷入这两个分区。用实际挂载的新镜像复核标签、模块身份和 rc 覆盖。

Vendor 校验使用 pyelftools（本机 0.30）。当前配置清单在原 290 项上增加 ARM64_4K_PAGES 这一项。请用所选产品的源码重新生成 gate/check.tsv，不沿用缺少页大小的旧报告。boot.load、交付的 modules/boot/modules.load 及 gate/modules.tsv 必须一致。SS03 的 104 个 boot 模块不能用正式基线的 101 项加载顺序代验。

```sh
python3 -B check-vendor.py "$MOUNTED_VENDOR" "$RELEASE"
```

## 旧 C208 历史对照（3246eb4bb，不用于生成新 Vendor）

1. C208 的 21726 项导出中，仅四个缺失的 CRC 变为非零。两处修复文件的 .text 不变。cfg80211 重新携带 inet_csk_get_port 的版本。模块筛选只读 Kbuild 的 modules.order，按装机名称去重，检查依赖、强导入 CRC、BTF、223 个保留项及 .text。现机模块曾有八个 .text 与第一版不同，即使 ABI 检查通过仍会漏功能。
2. 最终按 101 个 boot 和 12 个 vendor 模块打包。vendor 原有的六个同名副本不再入包。对重新挂载的 vendor 比对内容、属主、权限、扩展属性和链接目标。移除的只有 led-class-flash、leds-qcom-flash、sg、qcom_q6v5_pas、tb371fc_goodix_fp、tb371fc_qseecom_compat 的 vendor 副本。
3. 现机对照的 113 个模块有 112 个 .text 一致。snd-soc-tfa98xx 有 13 处打印行号变化。此对照不覆盖数据段、运行时探测或声音听感。两轮增量打包哈希一致，未证明任意目录全冷编字节一致。
4. **单独验跨版本组合**。release04 的 boot 搭原 C208 vendor 会在 led-class-flash 遇到九个导出版本冲突。只改变编译目录也能复现。ACK 的 asm/tlbbatch.h 经 android_kabi.h 把 FILE_LINE 写入 genksyms 的类型展开。外置模块现通过 -fmacro-prefix-map 固定 C208 内核头文件的路径拼写，编译仍读取本次源码。没有修补 CRC 或改动 modversions。此路径只约束 C208 过渡期。
5. release05 和 release06 的 SHA256SUMS 相同。release.sh 先用原 vendor 的 18 个模块核对过渡组合，再移除六份重复模块。vendor/transition/modules.tsv 和 gate/modules.tsv 分别覆盖 6718 和 6445 项导入。同名模块要求导出集合与版本完全相同，多个不同模块不得提供同一个符号。对任一组合可用下面的命令复核。以 release04 和原 C208 输入应报 conflicting exports。release05 的 1902 个模块导出仍有 Venus 55 项、I2C HID 4 项与旧版本不同，未验证任意混用或实际冷启。

```sh
bash ../config-audit/gate.sh "$WORK/out" "$RELEASE/modules/boot" "$EXTRACTED_C208/lib/modules" "$LIVE_IDS" "$NEW_REPORT_DIR"
```

6. **系统兼容性单列**。在实机按 `checkvintf --dump-file-list` 提取存在的路径，另收集 /apex/apex-info-list.xml 与活跃 APEX 的 etc/vintf。保留 system、system_ext、product、vendor、odm、apex 的目录结构。运行 `bash check-c208-vintf.sh "$METADATA_ROOT" "$RUNNING_CONFIG"`。这台设备的 A17 框架和 C208 清单返回 65 / INCOMPATIBLE。设备 SELinux 策略版本 30.0 不满足要求，另有 48 个未列入框架矩阵的实例。旧服务声明和实际在用接口须分别处理，不得只改版本号、批量放宽矩阵或把接口数量当成故障数量。
