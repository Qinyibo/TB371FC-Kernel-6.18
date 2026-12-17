# TB371FC / ACK 6.18.65 · 配置与模块交付核对

2026-12-13 的参照是 Venus01 内核和 C208 vendor。c208_defconfig 仅用于历史回放，候选配置从 ../unified/tb371fc_defconfig 读取，展开后的哈希与正式构建共用。保留现有本地版本后缀，避免混用另一套模块。旧的 0001-sm8250-memory.config.patch 是早期实验，其中组级 UCLAMP 关闭且 buckets 为 5。不要把它叠在下面的候选上。

## 复现配置

在 Linux 原生文件系统执行。SRC 必须是已经打入板级驱动及 ACK 补丁的 6.18.65 源码树。OUT 须不存在。准备 Android clang-r596125 22.0.2、pahole 1.22、Python 3.10+、make、flex、bison、kmod、libbpf.so.1，确保 clang、llvm-nm、llvm-readelf、modinfo 和 modprobe 在 PATH 中。pahole 的配套库放在对应环境的 LD_LIBRARY_PATH。这里不下载驱动或固件。

```sh
set -euo pipefail
cd aosp17/kernel/config-audit
bash review.sh "$SRC" "$OUT"
bash probe.sh "$SRC" "$OUT"
(cd /var/tmp/tb371fc-sync-full-build/fw-embedded && sha256sum -c "$OLDPWD/firmware.sha256")
make -C "$SRC" O="$OUT/merged" ARCH=arm64 LLVM=1 -j12 KCFLAGS=-Werror Image.gz modules
python3 -B ../cpustats/check-vmlinux-btf.py "$OUT/merged/vmlinux"
```

- c208_defconfig 是从实机配置运行 savedefconfig 得到的 1824 行快照。三份展开配置均有固定哈希，换源码、编译器、固件路径时须审阅漂移。9 个嵌入固件只登记哈希。此步骤验证配置和构建，不承诺 boot、模块签名或系统镜像字节复现。
- review.sh 用同树 scripts/kconfig 的原生对象读取 arm64 Kconfig。report/symbols.tsv 列实机、GKI、候选的有效值、可见性、依赖和定义位置。隐藏不代表缺失，能选也不保证改变后不会被其他约束选回。GKI 是参考。不要照搬 defconfig 覆盖板级驱动。
- probe.sh 只展开四套隔离对照。拓扑、BPF LSM、外设接口和其他 SoC 裁剪互不叠加。不把实验写回板级配置。

## 每次更换内核或模块

在经授权的同机 Android A 槽采集。ADB 收集只读取当前配置和模块标识。BOOT_MODS、VENDOR_MODS 分别指向解包后的实际 .ko 目录，KOUT 是与待检查包对应的完整构建输出。检查目录均须为空缺路径。

```sh
python3 -B collect.py "$SERIAL" "$CAPTURE" --adb "$ADB"
bash gate.sh "$KOUT" "$BOOT_MODS" "$VENDOR_MODS" "$CAPTURE/live-buildids.tsv" "$CHECK"
```

- 要求 M3 配置时给 gate.sh 追加 --require-m3。board.rules 的 keep 是现有能力约束，m3 是待验组合，review 是人工评估问题。@ 项检查实际发货的模块名。变更内建或模块形式、删除旧模块时应同步更新相应证据和规则。
- 先看 modules.tsv 的来源、Build ID 和 CRC，再看 check.tsv。实际采集的旧机 Build ID 仅作核对，不应要求新包与旧包 ID 相同。旧包对新内核做负向比较用下面的命令。modules.py 生成比较表，check.py 返回拦截状态。
- 对照同包依赖，不把 modules.order 当作已交付清单。缺少强导入 CRC、错误版本和缺模块均应处理。门禁不覆盖模块探测时序、DT 绑定、硬件功能、HAL 生命周期和 CTS/VTS。默认不执行打包、刷写、加载、重启或音频测试。

```sh
python3 -B modules.py "$KOUT" "$OUT/merged" "$BOOT_MODS" "$VENDOR_MODS" "$CAPTURE/live-buildids.tsv" "$COMPARE"
python3 -B regression.py "$OUT/merged/.config" "$M3_CHECK/modules.tsv"
python3 -B check.py "$OUT/merged/.config" "$COMPARE/modules.tsv" "$COMPARE/m3.tsv" --abi trial --require-m3
```

M3_CHECK 是用新内核、同批模块和 --require-m3 生成的 gate.sh 输出。regression.py 从真实通过的模块清单出发，单独构造缺失 Wi-Fi 模块、缺少 inet_csk_get_port 版本、重复模块、错误 ABI 和配置缺项等反例。COMPARE 只用于跨代比较，最后一条 check.py 命令在旧模块和新 ABI 不兼容时必须返回非零。不得关闭 MODVERSIONS 或强制加载。
