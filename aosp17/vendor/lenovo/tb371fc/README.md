# TB371FC 原生 A17 Vendor 输入

A17 的 AIDL 服务在 `device/lenovo/tb371fc/bootctrl`。这里用 Soong 将高通 GPT / UFS 后端从源码静态链接到该服务。构建此服务不需要原机分区镜像、旧的 libboot_control_qti.so 或 librecovery_updater.so。

## 首次准备

从 AOSP 根目录运行。使用 Linux 的 LF 检出，先放好本项目的 device 与 vendor 两个目录，并按板级 power/INTEGRATION.md 准备 Power 依赖。CAF_CHECKOUT 指向独立的上游 Git 仓库，放在 AOSP 树外。已有对应提交可省去 clone。

```bash
set -eo pipefail
git clone --branch lineage-23.2-caf --single-branch \
  https://github.com/LineageOS/android_hardware_qcom_bootctrl.git "$CAF_CHECKOUT"
board_vendor=vendor/lenovo/tb371fc
bash "$board_vendor/import-bootctrl.sh" "$CAF_CHECKOUT"
```

导入器只读取提交 `846dfb0652cc142e1783cbe085783527bbe4a190` 的 6 份源码和 NOTICE。应用固定版本的板级差异后，七项 SHA-256 必须全部匹配。保留上游 BSD 声明。导入拒绝覆盖已有 caf 目录。

## 同一内核构建的 Vendor 模块

在 lunch 前准备 Vendor 模块（含内核 PD Mapper 和负责 ADSP、SLPI 的 PAS）。以本项目 `aosp17/kernel/unified` 下的 `vendor.list` 为唯一列表。KERNEL_TOOLS 指向本项目 aosp17/kernel，MODULES 指向该版本 stage.py 的完整输出，包含 boot、vendor 和 sources.tsv。统一构建要求同一套配置、内核、符号及模块。使用 unified/README.md 指定的 LLVM，确保 llvm-strip、llvm-objcopy、depmod 在 PATH。已有经核验的 MODULES 可直接进入下方准备步骤。若从已完成的独立内核构建 WORK 开始，可指定尚不存在的 MODULES 路径执行以下步骤，保留与该批 boot 配套的完整输出。

```bash
set -euo pipefail
u="$KERNEL_TOOLS/unified"
(cd "$WORK" && sha256sum --strict -c build.sha256 && sha256sum --quiet --strict -c modules.sha256)
cmp "$WORK/source.current" "$u/src.id"
python3 -B "$u/stage.py" "$WORK" "$MODULES"
```

在 AOSP 根目录准备输入。

```bash
set -euo pipefail
u="$KERNEL_TOOLS/unified"
kernel=vendor/lenovo/tb371fc/kernel
python3 -B "$u/codecheck.py" "$MODULES"
(cd "$MODULES" && awk -F '\t' 'NR>1 {print $4 "  " $1}' sources.tsv | sha256sum -c --strict --quiet -)
diff -u "$u/vendor.list" <(awk -F '\t' '$1 ~ /^vendor\// {sub(/^vendor\//, "", $1); print $1}' "$MODULES/sources.tsv")
mkdir "$kernel"
mapfile -t items < "$u/vendor.list"
cp "${items[@]/#/$MODULES/vendor/}" "$kernel/"
cp "$u/vendor.list" "$kernel/"
```

首次安装使用空目录。用于测试的内核与模块须来自同一批构建。切换批次时重新准备独立的输入目录，验收时比对全部模块。不要将旧 Vendor 的 18 个模块全量搬入，6 个同名模块已在 boot 侧。统一内核已经完成调试符号处理，设置 BOARD_DO_NOT_STRIP_VENDOR_MODULES 保留字节。BOARD_VENDOR_KERNEL_MODULES_LOAD=false 由 A17 build/make/core/Makefile 解析为空列表。保留板级 init 对带参数音频模块的加载顺序。安装到分区不会自动完成所有外设初始化。

## 传感器及图形输入

原厂组件只能在本地提取。BOARD 是 AOSP 树中的 device/lenovo/tb371fc，INPUTS 是尚不存在的本机输出目录。提取器对两个分区的每个输入检查路径和散列，Soong 仅安装有消费者的文件。不要提交提取出的二进制。传感器的 QTI mapper 库只供 sensors.ssc 使用，不安装对应显示服务。

本轮 17 个传感器 ELF 对应联想 TB371FC 国内版 ZUI 16.0.474（TB371FC_CN_OPEN_USER_Q00028.1_U_ZUI_16.0.474_ST_241129）。按 proprietary-files.txt 中的 vendor 相对路径与 SHA-256 核对。其余固件和配置按各自的散列提取。原厂分发包下载和从干净包完整重建仍待独立验证。

全局保持 `PRODUCT_MAX_PAGE_SIZE_SUPPORTED := 16384` 和 `PRODUCT_CHECK_PREBUILT_MAX_PAGE_SIZE := true`。仅在当前 4 KiB 页内核上，以下已核准的原厂输入逐模块设置 `ignore_max_page_size`。保留架构、SONAME、依赖和符号检查。源码编译的服务不享有例外。

- 原有 17 项 SSC 传感器依赖。
- 7 项安全服务依赖为 qseecomd、libQSEEComAPI、libdrmfs、librpmb、libssd、libqisl 和 libspl。现机 Gatekeeper 直接使用 QSEEComAPI，qseecomd 加载其余监听库。
- 2 项指纹依赖为 libgoodixhwfingerprint 和 libvendor.goodix.hardware.biometrics.fingerprint@2.1。后者由原厂库直接链接，没有另外启动 HIDL 服务。系统对外仍由板级 AIDL 服务注册。

libgf_ca、libgf_hal 和原厂 fingerprint.default.so 的 LOAD 对齐均为 65536。这三项继续执行正常检查。原厂入口的 SONAME 为 libfingerprint.default.so，使用独立的 Soong 模块名 fingerprint.goodix.tb371fc 防止选中系统示例。由 install_symlink 在同一目录提供 libhardware 查询所需的 fingerprint.default.so 名称。

用匹配的源码和本次 RELEASE 运行 `aosp17/kernel/unified/check-vendor.py`。它要求实际配置报告中 ARM64_4K_PAGES 匹配，按 proprietary-files.txt 核对每个例外，并对排序后的 `vendor/路径|SHA-256` 行（含 LF）校验整组摘要。更换、移除或增加文件均需核对差异。改由源码构建或已有合规版本时，应撤销对应例外。切换 16 KiB 页内核前须消除全部例外。

```bash
python3 -B "$BOARD/tools/extract-inputs.py" "$RAMDISK" "$PHYSICAL_VENDOR" --output "$INPUTS"
test ! -e "$board_vendor/proprietary"
cp -a "$INPUTS/vendor" "$board_vendor/proprietary"
cp -a "$INPUTS/ramdisk/lib/firmware/ath11k" "$board_vendor/proprietary/firmware/"
cp -a "$INPUTS/ramdisk/lib/firmware/qcom/tb371fc" "$board_vendor/proprietary/firmware/qcom/"
```

QCA6390 在第一阶段探测，唤醒时 MHI 仍需从 `/vendor/firmware` 读取固件。Venus 的子系统重启也需要 `/vendor/firmware/qcom/tb371fc/venus.mdt` 及 b02 至 b10、b19。两阶段共用 `migration/first-stage/firmware.sha256` 的同一组输入。保留 DT 指定的相对路径，不混入其他型号或另一目录下的同名文件。镜像验收时应逐项校验这 11 个文件，随后验证解码服务的真实消费者。

HEXAGONRPC 为 linux-msm/hexagonrpc 的本地检出，PATCHES 为研究仓库的 patches/sensors。只导出 守护进程、库和头文件，使用 Bionic 的 misc/fastrpc.h。上游旧 Android.bp 所列接口源文件与此版本不符。

```bash
set -euo pipefail
dest="$board_vendor/sensors/hexagonrpc"
mkdir "$dest"
git -C "$HEXAGONRPC" archive 3702396f3ef64a9e56af3aabc4d926f7007dd7ea COPYING include hexagonrpcd libhexagonrpc |
  tar -x --exclude='Android.bp' --exclude='meson.build' --exclude='*.1' -C "$dest"
for patch in "$PATCHES"/000{1,2}-hexagonrpcd*.patch; do
  tr -d '\r' < "$patch" | patch --batch --forward --fuzz=0 -p1 -d "$dest"
done
(cd "$dest" && sha256sum --strict -c ../hexagonrpc.sha256)
```

Mesa 的 GLESv2、Gallium 与 EGL 对象均取自同一次 Mesa 25.2.8 arm64 构建，NDK r30、API 36、MSM Freedreno，EGL 与 GLES 后缀均为 _mesa。EGL 最终链接时，使用本目标 A17 的 Vendor LL-NDK 接口库代替 NDK 的 `-lnativewindow`，保留 `--no-undefined`、`-z max-page-size=16384` 和 `--strip-debug`，不写入临时 RPATH。此接口库仅用于链接，不能装进镜像。Turnip 由 A17 的 external/mesa3d 源码模块 vulkan.freedreno:64 直接安装。安装目录散列仅用于复核本次输入，干净源码的逐字节复现尚待验证。

### Turnip 与 Android HWUI

在 Soong 生成构建图前，将 `aosp17/patches/mesa-0001-include-turnip-static-drirc.patch` 应用到 `external/mesa3d`（验证版本 `3881e3b53fbc3c8ffe3cc2e595f89014a8dca17d`）。该版本只把 Turnip 默认配置交给选项校验器，静态规则生成器缺少这个输入。补丁接入原厂 Mesa 配置文件，让 Android 框架专属规则创建第二个逻辑队列，共享内核提交队列。其他引擎仍按各自配置运行。

核对生成的 `src/util/driconf_static.h` 同时包含 turnip、android framework 和 tu_emulate_second_queue。实际验收需对照普通引擎与 Android 框架，检查队列数、提交和 fence，再看应用的 gfxinfo 和崩溃日志。仅看全局 vkjson 仍会看到一条图形队列。

TU01 单变量验证使用当前 Android.bp 指定的官方生成器显式加入同一输入，增量 Ninja 重建 6 步。生成的 `vulkan.freedreno.so` SHA-256 为 `6d0f659073ab85599a95b020cb4e1a49d889373ce348f2bd40485fe2b57cb850`，16 KiB 对齐，依赖不变。包 `vendor-tu01.raw` 为 109223936 字节，回读 SHA-256 为 `bfdc3e4a1d3c25ea4dc36807138126fdaad63db24b96f7ba052c300e19da28f1`。普通引擎 1 条、框架 2 条队列提交及 fence 均通过。设置页从缺队列 SIGABRT 到 Skia Vulkan 可用。此项只验驱动，默认渲染器另测。新 Android.bp 的完整 Soong 重放待验证。

```bash
dest="$board_vendor/graphics/mesa"
mkdir "$dest"
cp "$MESA_LIB64"/lib{GLESv2_mesa,gallium_dri}.so "$dest/"
cp "$MESA_A17_EGL/libEGL_mesa.so" "$dest/"
(cd "$dest" && sha256sum --strict -c ../mesa.sha256)
```

按板级 venus/README.md 从指定的干净 v4l2_codec2 提交应用 a17-v4l2.patch。原生产品直接链接平台的 Vendor 变体，旧 C208 的私有库打包步骤不适用。

### P1 图形栈修复清单（P0B01，2026-12-15）

当前有 64 位硬件加速。OpenGL ES 3.2 / Freedreno FD650 的 GLSL 3.20 离屏绘制 192 次，三次回读共 3,145,728 像素零错误。Turnip Vulkan 1.3.359 的计算测试提交 256 次，四批共 1,048,576 个数值与 CPU 一致。Vulkan 临时探针从 /dev 启动时须显式指定现有 Vendor 库搜索目录，不能据此断言普通应用可见性。以下三项独立验收。

- [x] **系统能力声明（P1G01）**。Vendor 的 `ro.opengles.version=196610` 使 PackageManager 报告 GLES 3.2。A17 标准 XML 声明 Vulkan 1.3、硬件等级 1、计算等级 0。按 PackageManager.java 校验了 ETC2、等级 1 的 11 项特性、variablePointers、存储缓冲数量、AHB、YCbCr 和 SYNC_FD 进出口。真机 `pm has-feature` 在版本 4206592、等级 1、计算等级 0 均为 true，各自加 1 均为 false。Launcher3 和 Jelly 的 app_process64 加载 Vulkan 驱动并用 Skia Vulkan 出帧。没有更改驱动或搜索路径。
- [ ] **应用兼容性**。第三方应用内能力查询、独立 GLES/Vulkan 游戏呈现、商店兼容性和 `os_same_file_description` 告警仍待验证。不得虚标 AEP 或 dEQP 等级。
- [ ] **驱动完整性**。记录应用侧查询与 `cmd gpu vkjson`、`cmd gpu vkprofiles` 的差异。P0B01 通过 Android 2021/2022 基线，未通过 Android 15、16、17 及 2025 Vulkan Profile。A17 要求档的 API 为 1.4.335。核对外部格式解析、呈现时间、流水线二进制、受保护内容等缺口并追踪上游 Mesa。区分硬件限制、编译缺项和实现缺陷。不得伪造版本或将 Android 17 新设备要求当作本旧设备正常运行的前提。
- [ ] **持续性能与兼容性**。与同一台平板原厂系统已有记录对照，缺少可比基线就标待测。确保应用版本、分辨率、画质、API、亮度、温度和供电一致，分别验证 OpenGL ES 和 Vulkan 游戏。报告稳态 FPS、1% low、帧时间分布、功耗、温升、降频、花屏与崩溃。峰值 670 MHz 和短测不等同于原厂持续性能。不得为此擅自换系统、调整保护阈值或降画质。

## 构建与增量验证

同一个 OUT_DIR 始终使用传统 Ninja。指定 SOONG_NINJA=ninja 后再运行 lunch 和 m，保留原生安装清理检查。混用 Siso 和 Ninja 可能丢失 .ninja_log 中的命令历史。首次生成完整图的时间与增量编译时间分别统计。

为复现同一批 Vendor，显式指定同一 BUILD_DATETIME、BUILD_USERNAME、BUILD_HOSTNAME 和版本号。BoardConfig.mk 启用 AOSP 的 USE_FIXED_TIMESTAMP_IMG_FILES。该设置仅固定文件系统时间，不替代 build.prop 时间、签名和所有输入版本的一致性检查。

先核验已导入的源码。

```bash
(cd "$board_vendor/caf" && sha256sum -c ../caf.sha256)
export OUT_DIR=out SOONG_NINJA=ninja
source build/envsetup.sh
lunch tb371fc trunk_staging userdebug
m -j4 android.hardware.boot-service.tb371fc
target=out/target/product/tb371fc/vendor/bin/hw/android.hardware.boot-service.tb371fc
python3 -B "$board_vendor/verify-backend.py" "$target"
```

仅在同一产品、工具链、构建图及依赖定义不变时，修改已有 C++ 文件可直接增量构建。更改 Android.bp、产品定义、新增输入或切换产品后重新用 m 生成构建图。直接调用 Ninja 时，给构建进程传入 AOSP 的工具目录。libchrome 的头文件生成器通过 `/usr/bin/env python` 查找解释器。JDK 直接读取本次 Soong 选择的版本，避免 Kotlin 调起主机旧版 Java。

```bash
jdk=$(python3 -c 'import json; print(json.load(open("out/soong/soong.environment.available"))["entries"]["ANDROID_JAVA_HOME"])')
JAVA_HOME="$PWD/$jdk" PATH="$PWD/$jdk/bin:$PWD/prebuilts/build-tools/linux-x86/bin:$PWD/prebuilts/build-tools/path/linux-x86:$PATH" \
prebuilts/build-tools/linux-x86/bin/ninja -j4 -d keepdepfile -d keeprsp -f out/combined-tb371fc.ninja "$target"
python3 -B "$board_vendor/verify-backend.py" "$target"
```

保留依赖记录和响应文件，避免每次重建 HIDL 生成头。复测同一目标应输出 `ninja: no work to do.`。用 `-n -d explain` 查看重复构建原因。不要修改生成文件或跳过依赖查询。

生成构建图后，以下命令从 AOSP 根目录验证驱动安装。对发布还须检查内核与模块的版本和符号、固件来源、设备标签、各 HAL 及真实加载路径。

```bash
set -euo pipefail
v=out/target/product/tb371fc/vendor
mapfile -t ko < "$u/vendor.list"
jdk=$(python3 -c 'import json; print(json.load(open("out/soong/soong.environment.available"))["entries"]["ANDROID_JAVA_HOME"])')
JAVA_HOME="$PWD/$jdk" PATH="$PWD/$jdk/bin:$PWD/prebuilts/build-tools/linux-x86/bin:$PWD/prebuilts/build-tools/path/linux-x86:$PATH" \
prebuilts/build-tools/linux-x86/bin/ninja -j4 -d keepdepfile -d keeprsp -f out/combined-tb371fc.ninja \
  "${ko[@]/#/$v/lib/modules/}" "$v"/lib/modules/modules.{dep,alias,softdep,load}
diff -u "$u/vendor.list" <(find "$v/lib/modules" -maxdepth 1 -name '*.ko' -printf '%f\n' | LC_ALL=C sort)
for f in "${ko[@]}"; do cmp "$MODULES/vendor/$f" "$v/lib/modules/$f"; done
test -f "$v/lib/modules/modules.load"
test -z "$(awk 'NF {print}' "$v/lib/modules/modules.load")"
```

## 检查范围

校验器要求 AArch64 动态可执行文件、PT_LOAD 至少 16 KiB 对齐、无上述两份旧库与 HIDL Boot 动态依赖。检查 ELF 中 39 项的 A/B 表。恢复更新专用函数可能被静态链接器裁掉，另用主机 C++17 编译同一版本的头文件，验证两张有序分区名表和 GPT 标志位。固定记录宽度 72 字节。以下为已核准 C208 参考文件的 SHA-256、文件偏移及条目数，复核时须先对整库哈希。

- libboot_control_qti.so `017c26d0b43476e9391c9a756644243c133cbb2961192569791d46de0d12924f`，0x8842，39 条。
- librecovery_updater.so `d27c126c6fe62216abbef8623f7090e77179061dc9afaeeb1c47d6fb547e6b8d`，0x62fb，33 条。

未适配的上游表在本机还会匹配 featenabler、recovery、uefisecapp 和 vbmeta_system 四组分区。移植到别的设备必须重新核对。表匹配不能证明写入语义、OTA、掉电恢复或运行时行为。两份旧库仅用于历史核验，已从提取清单移除。禁止随包分发未授权文件。
