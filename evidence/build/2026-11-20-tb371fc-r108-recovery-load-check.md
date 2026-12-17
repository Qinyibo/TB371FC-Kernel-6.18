# TB371FC recovery 第一阶段构建与 kexec 加载检查

**已验证真机启动 recovery 第一阶段和 6.18 载荷的内存加载、卸载。** Recovery 运行 R108 构建的 4.19，USB 串口记录了 `/sys/kernel/kexec_loaded` 的两次状态。下一阶段单独验证从 4.19 切换至 6.18。

## 回退材料

本机 2026-09-20 的 `recovery_a.img` 为 104,857,600 B，SHA256 `2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7`。原清单与现有文件一致。ramdisk 内有 `system/bin/twrp` 和 `twres/ui.xml`，这是历史 TWRP 备份。归档 `vbmeta_a.img`、`vbmeta_system_a.img`、`dtbo_a.img` 分别与本地 R5 对应副本一致。

独立解包 `recovery_a.img` 后，内核 SHA256 `0bcb84a841e3b31770e62f2cb1ad13052c786118887a766bd9b951fa0514273d` 与 9 月保存并用于配置提取的内核一致。对应提取配置未启用 `CONFIG_KEXEC`。R5 正常 boot 的 #50 内核也未启用该项。同型号 R226 实测支持独立 recovery 第一阶段，自己的 recovery 镜像和分区状态须分别确认。[同设备启动参考](https://github.com/oproskyrin/TB371FC-6.12/blob/d157b92721fbeeab823f56a677b3593babf3afe6/docs/INSTALL_CURRENT.md)

最初 Magisk 31.1 拒绝 ADB Shell。该版改为提前在超级用户页面手动添加授权。用户为 Shell 授权后，R5 A 槽的 `recovery_a`、`vbmeta_a` 和 `dtbo_a` 整分区 SHA256 与本地回退档案逐一匹配。[Magisk 31.1 官方发行说明](https://github.com/topjohnwu/Magisk/releases/tag/v31.1)

## R108 构建

从 `r108-src.tar.zst` 提取到隔离目录。原 `.config` 的 SHA256 必须为 `4dcaebca4ccca59c5172b4e6c573bea22ed5b039a1cb8eab0fa45ff39bc6bf52`。启用 `CONFIG_KEXEC` 后，4 参数内部软复位函数与厂商 2 参数声明发生编译冲突。[补丁](../../patches/recovery/0001-r108-arm64-separate-kexec-reset-helper.patch)只将 kexec 内部包装函数和对应调用一起改名，保留原有寄存器切换、重定位代码和厂商接口。

```bash
patch -d "$source" -p1 < "$project/patches/recovery/0001-r108-arm64-separate-kexec-reset-helper.patch"
mkdir -p "$out"
cp "$original_config" "$out/.config"
"$source/scripts/config" --file "$out/.config" --enable KEXEC --enable USB_CONFIGFS_ACM
export KBUILD_BUILD_USER=tb371fc KBUILD_BUILD_HOST=recovery-kexec KBUILD_BUILD_VERSION=1
export KBUILD_BUILD_TIMESTAMP='Tue Nov 10 2026 21:00:00 +0800'
args=(ARCH=arm64 CC=clang-21 CLANG_TRIPLE=aarch64-linux-gnu-
      CROSS_COMPILE=aarch64-linux-gnu- AS=aarch64-linux-gnu-as LOCALVERSION=-recovery-kexec)
flags="-Wno-error -Wno-error=strict-prototypes -Wno-error=implicit-int -Wno-error=incompatible-pointer-types -Wno-error=date-time -include $source/drivers/staging/fw-api/fw/p226_compat.h"
make -C "$source" O="$out" "${args[@]}" KCFLAGS="$flags" DYNAMIC_SINGLE_CHIP=qca6390 olddefconfig
make -C "$source" O="$out" "${args[@]}" KCFLAGS="$flags" DYNAMIC_SINGLE_CHIP=qca6390 -j"$(nproc)" Image
```

沿用 R108 构建记录的兼容编译参数。完整 ARM64 `Image` SHA256 `6ed87e9e98feb3d77eeb62ae16ebefd33642d748a2e61820dfcee45328d8efce`，最终 `.config` SHA256 `98c33e64259229f9608a373887ab1c9185041643d5a741084eb82bf4a434aa10`。`System.map` 中确认 `machine_kexec`、`__cpu_soft_restart`、`arm64_relocate_new_kernel`、`__arm64_sys_kexec_load` 和 `acm_alloc_instance` 均已链接。[R108 构建溯源](https://github.com/Qinyibo/TB371FC-Kernel-Modernization/blob/ce77dff2d8c71667e0dad4e5bef5656c88d16842/K0-PROVENANCE.md)

## 打包与验证

使用 Ubuntu Noble 签名索引核验 ARM64 `kexec-tools 1:2.0.28-0ubuntu3`、`libc6`、`zlib1g` 和 `libgcc-s1` 包的 SHA256，只解包到独立目录。`readelf` 显示 `/lib/ld-linux-aarch64.so.1`、`libz.so.1` 和 `libc.so.6`。打包器另外固定实际可执行文件、库文件、恢复备份和第二阶段原始输入的 SHA256。[Ubuntu Noble 工具包](https://packages.ubuntu.com/en/noble/admin/kexec-tools)

```bash
bash "$project/scripts/build-tb371fc-r108-recovery-load-check.sh" \
    "$out/arch/arm64/boot/Image" "$recovery_backup" "$busybox" \
    "$out/usr/gen_init_cpio" "$mkbootimg_checkout" "$kexec_sysroot" \
    "$usb2_payload_dir" "$output_img"
```

封装保留备份的 DTB 与 recovery DTBO、boot v2 页大小及地址字段，改用最小 initramfs。4.19 `gen_init_cpio` 会保留普通文件的修改时间，打包器统一这些时间后复编。生成的未签名 recovery 镜像 `tb371fc-r108-kexec-load-check.img` 大小 85,442,560 B，SHA256 `b4a0d88c204b2ed8bd98702d1400d12d3e35753ec2269dd57ab84f64b49251d6`。两次封装得到相同字节，独立解包验证了 R108 内核、原 DTB/DTBO、加载脚本、ARM64 `kexec` 和内置 6.18 载荷。[日志](2026-11-20-tb371fc-r108-recovery-load-check.log) · [SHA256](2026-11-20-tb371fc-r108-recovery-load-check.sha256)

宿主模拟覆盖正常加载及卸载、哈希错误、已有加载和底层加载失败。

## 2026-11-21 真机结果

按单次授权向已验证的 `recovery_a` 写入上述诊断镜像，Fastboot 返回 `OKAY`，并通过 `fastboot reboot recovery` 进入第一阶段。真机 USB 枚举为 `1d6b:0104`，Windows 使用 COM3。串口确认 4.19 的 CPU 0–7 在线，并记录 6.18 USB2 载荷的加载、卸载。

```text
TB371FC-R108-STAGE1
kernel: 4.19.325-perf+-recovery-kexec
online CPUs: 0-7
[    1.709482] TB371FC-R108-STAGE1: CDC ACM bound to a600000.dwc3
[    3.291543] TB371FC USB gadget report: 6.18 diagnostic kexec_loaded=1
[    3.300953] TB371FC USB gadget report: 6.18 diagnostic kexec_loaded=0 after unload. No handoff was executed.
TB371FC-R108-STAGE1 END
```

完整串口日志 SHA256 为 `3f89a6867c7aafb58b7097765101bd62ddee27d1534d422f901adcb4a6052a4d`。本次没有执行跳转，6.18 内核入口与硬件功能还需另一轮真机验证。

测试后用按键回到 bootloader Fastboot，刷回 SHA256 以 `2fb51812b462` 开头的完整原 TWRP。普通 `fastboot reboot` 随后启动了已恢复的 TWRP 3.7.1_12-0。在 TWRP 中读取三个分区的哈希，再用 TWRP 的系统重启命令返回 R5。ADB 确认 `sys.boot_completed=1`、`OPD2413_16.0.0.210(CN01)`、A 槽、原 4.19.325 #50 内核，重新读取的三个哈希与试验前逐项相同。[真机操作及回退日志](2026-11-21-tb371fc-r108-recovery-device.log) · [TWRP 重启命令](https://twrp.me/faq/openrecoveryscript.html)
