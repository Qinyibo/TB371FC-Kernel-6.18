# 天马、Adreno 与 QCA6390 组合实测

2026-11-28 北京时间，device01 / spinel / A 槽。基于 `bdaa0f114c4954f06e68b9ff9af4363a03129b43` 的 WLAN 里程碑和已验证的 Tianma Adreno 源码构建。保留 Image 和模块，增量编译组合 DTB。DTB 两次编译、R108 boot v2 recovery 两次打包分别字节一致。解包核对两级载荷、GPIO28–31、PDC、完整 RAM、UFS、USB2、双 DSI、GMU/ZAP、PCIe0 及同机板级数据。

- 镜像 `tb371fc-m2-integrated.img` 为 87,068,672 字节，SHA-256 为 `8e2d88a05b34568f2994fc7145223d5501b01539df60ae807bdfbfacc6a5db31`。
- DTB SHA-256 为 `bd59f0daffcba294be585326146eac26b8794e7593e79c3cfcb26453afe1a9b6`。复用的 Image SHA-256 为 `95f9f4b96828de103f603ecffe7dc330055f9b6c269d20d1b01bae06770ff219`。
- 两次独立启动均核对 8 核、6 个 UFS LUN、7,702,966,272 字节 RAM、硬件看门狗及 `boot_a` 前 4 KiB 只读哈希。第二次复用已刷镜像，两个轮次均经 CDC 回到 A 槽 bootloader Fastboot。
- 同一启动中依次检查 2944×1840 @ 120 Hz 模式、全屏彩条的帧缓冲哈希、两颗 KTZ8866 随亮度请求 511 → 1535 → 128 的寄存器变化、QCA6390 双频扫描，最后由 Adreno 650 执行 GLES 红绿像素回读。两个轮次的 Wi-Fi 分别发现 28 和 29 个 BSS。现场目视亮屏和亮度、Wi-Fi 关联与传输仍待验收。
- 镜像和完整日志留在本机任务的 `outputs/tb371fc-m2-integrated/`。日志目录为 `run-integrated` 和 `run-integrated-repeat`。[脱敏摘录](../../evidence/qca6390/2026-11-28-integrated-smoke.txt)

## 从正式入口复现

对已有的锁定 Linux 6.18.64、运行时 DTB 和内存图使用 `TB371FC_SOURCE_PROFILE=full TB371FC_SOURCE_M2=1 TB371FC_SOURCE_DISPLAY=tianma TB371FC_SOURCE_ADRENO=1 TB371FC_SOURCE_WLAN=1 TB371FC_PON_BOOTLOADER=1` 运行 `scripts/build-tb371fc-linux618-source.sh`。按 [Adreno 交接](26-2026-11-28-ADRENO650-HANDOFF.md) 和 [Wi-Fi 交接](28-2026-11-28-QCA6390-SCAN.md) 取得外部输入。打包时同时传 `TB371FC_SOURCE_DISPLAY=tianma`、`TB371FC_ADRENO_FIRMWARE`、`TB371FC_ADRENO_RUNTIME`、`TB371FC_WLAN_RUNTIME`。

将同次构建的 `pci-pwrctrl-pwrseq.ko`、`tb371fc-ktz8866.ko`、`panel-novatek-nt36523.ko` 和 `modules.sha256` 放在候选旁。按输出目录中既有的 Tianma R5 内存图核对路径启动，下列命令复用已确认写入的镜像。

```sh
python host-work/session-helpers/2026-11-28-codex/qca-device.py \
  "$candidate" 8e2d88a05b34568f2994fc7145223d5501b01539df60ae807bdfbfacc6a5db31 \
  "$new_run_dir" --wlan --scan --display-gpu --reuse
```
