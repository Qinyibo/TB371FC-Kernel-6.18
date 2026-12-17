# Linux 6.18 USB2、显示与触控组合设备树

**验证级别为 `BUILD_ONLY`。** BOE 与 Tianma 各有 USB2 加显示对照，以及在相同配置上打开 SPI 触控的变体。四份 DTB 编译后反编译检查，均保留 USB2 peripheral、双 DSI 同步、相应面板和背光参数，UFS 继续关闭。原生显示和 USB2 共用一份 PM8150 S5A 声明，`regulator-name = "vreg_s5a"` 在每棵树只出现一次。触控变体保留 SPI14、9.6 MHz、GPIO 56 复位和 GPIO 68 中断，以 `firmware-name` 选择对应的文件。

同型号历史 ColorOS 实机日志支持首测 Tianma。该板型的面板与固件线索、DPU 压缩时钟修正见[板级显示实验](2026-11-20-tb371fc-native-display-board.md)。两种匹配的固件需要从既有 R5 材料获取并校验。[固件哈希](../android/2026-11-20-prototype-inputs.md)

移植已有 6.12 分支的触控探针修复，在 6.18.64 独立输出中链接 AArch64 `nt36523_ts.ko`。驱动在固件及坐标验证成功后注册输入节点并启用 IRQ。随后将它内建到完整的组合内核。触控数据和休眠恢复仍待实测。[输入驱动补丁](../../patches/touch/0001-input-tb371fc-port-hardened-novatek-spi-to-linux618.patch)

| 构建产物 | SHA256 |
| --- | --- |
| `sm8250-lenovo-tb371fc-usb2-display-tianma.dtb` | `4fa9a56efa54bdc98ba57dd0abb404a5753a9704aeafdcccc2c4abecaed33d42` |
| `sm8250-lenovo-tb371fc-usb2-display-tianma-touch.dtb` | `37dec9ebe18529ab7b524ab94ae9ec5cfe4d4913e33d498d0df6f2a88be71595` |
| `sm8250-lenovo-tb371fc-usb2-display-boe.dtb` | `d185628aefbda0fea0eeb1325b32143f174fe90122f52adf5f495e4c5e5cc8fc` |
| `sm8250-lenovo-tb371fc-usb2-display-boe-touch.dtb` | `69d897ac86d5d8cd542bafe45917f7dbe2b7c63abe0e90971fe93e860809640a` |
| `nt36523_ts.ko`（独立 6.18 ARM64 模块构建） | `2d267467ad396f68d5964d005036093ce90df7bd8c1a821dc1e116925086d05b` |

在 Linux `6.18.64@fd7cfd39c88596fec816639ad83cbf3e9d316372` 上按序应用 `patches/platform`、`patches/display`、`patches/touch` 和 `patches/prototype`，从 `defconfig` 合并 `configs/tb371fc-native-display.config`。该 DTB 组合补丁包含板级 USB2 描述，可在单独工作树中重放。

```bash
for variant in tianma boe; do
    make -C "$source" O="$out" ARCH=arm64 LLVM=-21 \
        "qcom/sm8250-lenovo-tb371fc-usb2-display-$variant.dtb" \
        "qcom/sm8250-lenovo-tb371fc-usb2-display-$variant-touch.dtb"
done
```

独立模块复现使用已有 `Module.symvers` 的 6.18.64 ARM64 参考输出，将 `drivers/input/touchscreen/nt36523/` 下的源码复制到单独目录，设 `obj-m := nt36523_ts.o` 和 `nt36523_ts-y := nt36xxx.o nt36xxx_fw_update.o`，运行 `make -C "$source" O="$reference_out" M="$module_dir" ARCH=arm64 LLVM=-21 modules`。通过 `readelf -h` 检查 ELF64/AArch64。

## 完整内核与可测试载荷

在同一源码与补丁顺序上，先用 arm64 `defconfig` 合并 `configs/tb371fc-native-display.config`，再合并 [`tb371fc-linux618-display-touch.config`](../../configs/tb371fc-linux618-display-touch.config)。运行 `olddefconfig`，以上述 DTB 目标和 `Image` 同时构建。使用 Clang/LLD 21.1.8，`LOCALVERSION=`、`KBUILD_BUILD_USER=tb371fc`、`KBUILD_BUILD_HOST=linux618`、`KBUILD_BUILD_VERSION=1`，构建时间取源码提交时间。产物版本为 `6.18.64-tb371fc-display`。配置 SHA256 `cadc83d53a1c438885cc6b11c2242367ae246b864353f43735ffa7ef645d6c52`。在 `System.map` 检出面板、DPU、Novatek、CDC ACM、QCOM cpufreq 和 TSENS 的内建符号。

| 天马面板载荷 | `Image` SHA256 | `initramfs.cpio.gz` SHA256 |
| --- | --- | --- |
| USB2 + 显示对照 | `ad9b1ef1278e38c72da4462408fb99c3345d871be4da33e37290e6ba4cbce73c` | `7849e569fcec54090234d652ee47aaa5f6154747bd4ee7df3cfb804184b40ccc` |
| USB2 + 显示 + Novatek | 同一 `Image` | `0b84f5ac1e861c18a65570782d6fa60c3535aedaacb587c3b44e46cd4c799e54` |

两份 `.config` 和 Tianma DTB 在独立的配置目录复编一致。两份载荷使用上表对应的 DTB，分别在不同目录封装两次，结果逐字节一致。独立解包复核 BusyBox、USB 诊断脚本、观察脚本、色条与固件。缺失固件或给天马载荷提供 BOE 固件时，打包在生成文件前停止。宿主模拟覆盖 framebuffer 匹配、sysfs 晚于节点出现、stride 不匹配、正确读取一个 ARM64 evdev 记录，以及多个同名输入节点时停止采样。[载荷哈希](2026-11-20-tb371fc-linux618-display-payload.sha256) · [构建记录](2026-11-20-tb371fc-linux618-display-payload.log)

```bash
bash "$project/scripts/build-tb371fc-linux618-display-payload.sh" \
    "$out/arch/arm64/boot/Image" "$board_dtb" "$busybox" \
    "$out/usr/gen_init_cpio" "$payload_dir" ${firmware:+"$firmware"}
```

`$board_dtb` 已区分板型和有无触控。对应型号的固件文件仅在触控变体中传入。这个目录是 recovery/kexec 的第二阶段输入。首屏观察为屏幕两半都能显示 2944×1840 彩条，USB 串口同时采集 `USB gadget report`。载荷仅在 MSM framebuffer 名称、分辨率、32 bpp 及 stride 11776 全部匹配时写入图案。触控变体验收时在串口出现 `Novatek input ready` 后点按，再查看 15 秒窗口里的 evdev 事件。能写 framebuffer 或能枚举输入节点均需结合屏幕画面和触控动作一起验收。
