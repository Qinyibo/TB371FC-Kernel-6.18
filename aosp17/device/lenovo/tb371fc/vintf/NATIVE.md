# A17 原生 Vendor 的板级清单

适用于新产品树。不得复制到物理 C208。后者仍使用 FCM 5、策略 30.0，实机证据见 README.md。

## 来源与版本

- 以本地 CP4A.261205.010 / trunk_staging 的 AOSP 开发分支为准。build/soong/android/vintf_data.go 在没有 DeviceManifestFiles 时不产出主清单，当前 BoardConfig.mk 显式指定 vintf/manifest.xml。Soong 用 BoardSepolicyVers 写入策略版本，板级文件不写死策略版本。
- 本分支面向新 Vendor 的目标是 202704。核对 hardware/interfaces/compatibility_matrices/Android.bp 中的 kernel_config_c_6.18、202704 矩阵的 Wi-Fi V4 和 Supplicant V6 以及本次 Soong 生成的 202704 策略。202604 的 Supplicant 声明止于 V5。FCM 是新实现的要求，不能改写现机旧 Vendor 的目标级别。
- 七个必需 AIDL 接口由安装模块各自携带 fragment 和 init 服务。保留当前 HIDL 消费者使用的 hwservicemanager。去除旧矩阵 5/6 与 30.0 映射的七个拷贝入口及 BUILD_BROKEN_VINTF_PRODUCT_COPY_FILES。旧配置引用的 inject 目录未随 Git 分发。
- 旧产品还引用未入库的平板 overlay。只保留两项有 A17 资源定义的相机兼容布尔值。原模板中的 zRAM 写回选项与 memory.mk 显式禁止写回冲突，不带入新树。

## 复核

预先按 power/INTEGRATION.md 和 vendor/lenovo/tb371fc/README.md 准备输入。使用隔离的空 out，禁止并行启动多个 Ninja。以下从 AOSP 根目录执行。REPORT 是新建的独立输出目录，META 仅含上一轮提取的框架元数据，CONFIG 为同机运行配置，KERNEL_TOOLS 指向本工程 aosp17/kernel。

```bash
set -eo pipefail
export OUT_DIR=out
source build/envsetup.sh
lunch tb371fc trunk_staging userdebug
m -j4 nothing
board=device/lenovo/tb371fc
build/soong/soong_ui.bash --dumpvars-mode \
  --vars="TARGET_PRODUCT TARGET_BUILD_VARIANT DEVICE_MANIFEST_FILE BOARD_SEPOLICY_VERS PRODUCT_SHIPPING_API_LEVEL BOARD_VENDORIMAGE_PARTITION_SIZE PRODUCT_PACKAGES PRODUCT_COPY_FILES BOARD_VENDOR_SEPOLICY_DIRS DEVICE_MATRIX_FILE BUILD_BROKEN_VINTF_PRODUCT_COPY_FILES" > "$REPORT/product.vars"
m -j4 assemble_vintf checkvintf
v=out/target/product/tb371fc/vendor
# Ensure modules make it into staging even if they were built explicitly.
LC_ALL=C grep -a -m1 "^build ${v%/vendor}/obj/PACKAGING/vendor_intermediates/staging_dir.stamp:" \
  out/build-tb371fc.ninja > "$REPORT/vendor.rule"
tr ' ' '\n' < "$REPORT/vendor.rule" | sed -n "s%^$v/%%p" > "$REPORT/vendor.plan"
for f in etc/vintf/{manifest,compatibility_matrix}.xml etc/{group,passwd} \
  etc/selinux/{plat_pub_versioned.cil,plat_sepolicy_vers.txt,vendor_sepolicy.cil,vendor_file_contexts}; do
    grep -Fx "$f" "$REPORT/vendor.plan"
done
grep -Fx bin/hw/android.hardware.boot-service.tb371fc "$REPORT/vendor.plan"
grep -E '^(etc/(selinux/|vintf/|group$|passwd$|init/)|bin/hw/|lib64/libwifi-hal\.so$)' \
  "$REPORT/vendor.plan" > "$REPORT/targets"
mapfile -t targets < "$REPORT/targets"
prebuilts/build-tools/linux-x86/bin/ninja -j4 -d keepdepfile -d keeprsp -f out/combined-tb371fc.ninja \
  "${targets[@]/#/$v/}"
python3 -B vendor/lenovo/tb371fc/verify-backend.py "$v/bin/hw/android.hardware.boot-service.tb371fc"
python3 -B "$board/vintf/check-board.py" installed "$REPORT/product.vars" "$v"
export AOSP_HOST_BIN="$PWD/out/host/linux-x86/bin"
bash "$board/vintf/preview-native.sh" "$REPORT/product.vars" "$v" "$META" "$CONFIG" \
  "$REPORT/subset" "$KERNEL_TOOLS/unified/check-c208-vintf.sh"
```

preview-native.sh 读取传入的 Soong 产物中整个 etc/vintf 目录，与真实框架元数据交叉检查。这里选择 7 个必需服务、8 个片段、主清单、矩阵及相关策略文件和配置。USB 音频是第 8 个片段。它不会产生可刷包，不判定依赖、权限、完整 Vendor、OTA 或 VTS。实测去掉 Thermal 后 checkvintf 依然返回成功，因此缺项必须另查。核对主清单与各服务片段时，允许 assemble_vintf 省略默认的 AIDL V1 版本标签。

在实际完整镜像的只读解包目录另跑以下验收。VENDOR 为含 bin、etc 的分区根目录。FULL_META 必须重新从同批完整镜像提取，不能用上述 subset 代替。

```bash
python3 -B "$board/vintf/check-board.py" installed "$REPORT/product.vars" "$VENDOR"
bash "$KERNEL_TOOLS/unified/check-c208-vintf.sh" "$FULL_META" "$CONFIG"
```

还需另验 ELF 依赖、标签和真实注册，独立检查版本降级、重复服务、跨分区重复声明及设备能力。当前未指定 PRODUCT_SHIPPING_API_LEVEL，build/make/core/product_config.mk 将其设为 10000。C208 实测 ro.product.first_api_level=33，ro.board.first_api_level=30。后续核实首发 API 时要显式保持 PRODUCT_CHECK_PREBUILT_MAX_PAGE_SIZE=true。build/make/core/config.mk 会按首发 API 是否达到 36 自动切换该检查，不能借降低 API 绕过旧库对齐问题。禁止把通过部分接口检查当成完整实机通过。
