# TB371FC 双 DSI 与双 KTZ8866 板级显示实验

**结果为 `BUILD_ONLY`。** Linux 6.18.64 的 ARM64 内核已链接，内建面板、DSI PHY 和配对背光。BOE 与天马的 120 Hz 实验 DTB 分别在独立目录复编，字节一致。两路 DSI 使用同步双链路与板专用 PHY，DSI1 的 byte、pixel clock 取自 DSI0 PHY。两份编译产物均通过远端 endpoint 双向连接、四 lane、电源 phandle、GPIO 69 reset 和外置背光引用的检查。 [面板与 PHY 构建](2026-11-20-linux-6.18.64-nt36532.md) [本轮哈希](2026-11-20-tb371fc-native-display-board.sha256) [核验日志](2026-11-20-tb371fc-native-display-board.log)

## 背光与 LCD bias

- 两份存档中 I²C5 和 I²C11 都各有一个地址为 `0x11` 的 KTZ8866。板专用驱动在第一路注册唯一背光设备，在第二路创建由同一驱动拥有的 I²C 客户端。失败、解除绑定和驱动卸载时走同一清理路径。
- 两路同步亮度并使用原厂寄存器值 `0x4f` 启用四路电流输出。BOE 和天马各自使用 `0xda`、`0xdb`。第二颗芯片控制 LCD bias，导入原厂 `0x9c → 0x9e` 的顺序及 5 ms 间隔。探针初始化后保持背光关闭，面板 DRM enable 后以低亮度起步。 [原厂主背光](https://github.com/smith-dog/kernel-tb371fc/blob/c3df39c507c11eebb124224bd34e3ab701b6d1f3/drivers/video/backlight/ktz8866a.c) [原厂偏压背光](https://github.com/smith-dog/kernel-tb371fc/blob/c3df39c507c11eebb124224bd34e3ab701b6d1f3/drivers/video/backlight/ktz8866b.c)
- 使能使用存档活动态的四个 GPIO 33、54、77、78，面板 VDDIO 使用 PM8150 L14A。开发阶段将 LCD bias 保持至驱动解绑，日常挂起时灭背光。冷启动时序和长时间休眠仍待单独实测。
- 用实际驱动函数做宿主模拟，验证亮度拆分、四路启用、第二颗 I²C 芯片失败时两侧灭灯、GPIO 部分启用失败和寄存器写失败后的清理。

## 构建与首次观察

在锁定的 Linux 6.18.64 应用平台补丁 `0001–0006` 和显示补丁 `0001–0006`。从 arm64 `defconfig` 合并 [原生显示配置](../../configs/tb371fc-native-display.config)，内建 MSM DRM、NT36532、配对背光、I²C GENI 与其时钟和互连。

```sh
make O="$out" ARCH=arm64 LLVM=-21 defconfig
(
    cd "$out"
    "$source/scripts/kconfig/merge_config.sh" -m -O "$out" \
        "$out/.config" "$project/configs/tb371fc-native-display.config"
)
make O="$out" ARCH=arm64 LLVM=-21 olddefconfig
make O="$out" ARCH=arm64 LLVM=-21 -j14 Image.gz \
    qcom/sm8250-lenovo-tb371fc-display-boe.dtb \
    qcom/sm8250-lenovo-tb371fc-display-tianma.dtb
python3 "$project/scripts/test-tb371fc-backlight.py" \
    drivers/video/backlight/tb371fc-ktz8866.c
```

## 首屏候选核对

- 本机 2026-11-06 ColorOS 历史 `dmesg` 中，`dsi_display_bind` 实际绑定 `qcom,mdss_dsi_panel_spinel_tianma_nt36532_dsc_3k_video`，随后 ueventd 加载 `novatek_ts_tm_fw_6.bin`。11 月 11 日的 R108 唤醒日志也反复请求同名触控固件。首屏优先构建 Tianma，保留 BOE 作为另一板型。首次 6.18 验收要检查两路 DSI/DSC、左右背光和完整色块。
- 每路 1472 px，8 bpp、8 bpc。6.18.64 的 DSI host 将每行压缩宽度向上取整为 491 个时钟，DPU 原有整数除法得到 490。[显示补丁 0007](../../patches/display/0007-drm-msm-dpu-round-up-compressed-dsi-width.patch)让 DPU 使用与 DSI 相同的取整。Clang 21 实编 `dpu_encoder_phys_vid.o` 为 AArch64，SHA256 `19e62361868dd0f3741e7e02c98612416bc05365a9562a7f544a9032de7e7a58`。该哈希对应修复后的驱动对象，上方原始镜像哈希对应初始板级实验。[同型号 6.12 计数修复](https://github.com/oproskyrin/TB371FC-6.12/blob/d157b92721fbeeab823f56a677b3593babf3afe6/mainline-port/backports/linux-6.12/0011-dpu-dsc-intf-width-round-up.patch)
- 6.18.64 已保留双 DSI 的 `num_intf`。SM8250 是 DPU 6.x，这版资源管理器为两个接口分配一个支持 ACTIVE 寄存器的 CTL，`dpu_hw_ctl_intf_cfg_v1()` 会把两个接口和 DSC 位累加到同一 CTL。首屏候选沿用此拓扑，采集左右两个接口的状态和 FIFO 错误后再判断是否需要改变 CTL 分配。[Linux 6.18.64 DPU 源码](https://git.kernel.org/pub/scm/linux/kernel/git/stable/linux.git/tree/drivers/gpu/drm/msm/disp/dpu1?h=v6.18.64)
