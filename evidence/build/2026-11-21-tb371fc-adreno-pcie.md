# TB371FC 6.18 Adreno 650 和 QCA6390 PCIe 对照载荷

**验证级别为 `BUILD_ONLY`。** 分别在相同的 USB2 + 天马显示对照上启用 GPU 或 WLAN PCIe。保留显示和串口用于观测，两份 DTB 均关闭 UFS，触控仍用已有独立变体测试。

## Adreno 650

设备树由原天马显示对照派生，只启用 SM8250 的 GPU/GMU 并指定 `qcom/sm8250/lenovo/tb371fc/a650_zap.mdt`。GPU 节点继续用原 SMMU、GPUCC、QFPROM speed bin 和 ZAP 保留区。完整 `Image` 复用已链接的 `6.18.64-tb371fc-display`，其中有 `adreno_load_gpu`、`a6xx_gpu_init`、`a6xx_gmu_init` 和 `adreno_zap_shader_load`。[6.18.64 GPU 固件加载源码](https://git.kernel.org/pub/scm/linux/kernel/git/stable/linux.git/tree/drivers/gpu/drm/msm/adreno/adreno_gpu.c?h=v6.18.64)

R5 的 SQE 与 GMU 固件放在 `qcom/`，ZAP 原始 `.mdt` 和 `.b00`–`.b02` 保持同目录。三份分片长度分别为 148、6712、1676 B，对应 ELF32 program headers。唯一的 `PT_LOAD` 标为 `0x08000007`，可重定位，地址范围 `0x5000` 起且向 4 KiB 对齐后占 4096 B，低于 `gpu_mem` 的 8192 B。QCOM SCM 认证结果仍需真机日志。[R5 固件校验表](../../configs/tb371fc-r5-adreno.sha256) · [MDT loader](https://git.kernel.org/pub/scm/linux/kernel/git/stable/linux.git/tree/drivers/soc/qcom/mdt_loader.c?h=v6.18.64)

启动后探针等待唯一 `/dev/dri/renderD*`，尝试打开以触发 MSM 的延迟 GPU 初始化，然后通过 USB 串口报告节点和 Adreno/GMU 日志。打开 render 节点只作为初始化观测。独立的 GLES 工具通过指定 DRM 节点创建 GBM/EGL context，核验 `GL_RENDERER` 为 Adreno 650，再执行 16×8 离屏渲染并读回对侧红、绿像素。工具已在 x86_64 通过严格编译和无节点错误路径检查，并链接成 ARM64 ELF。真实渲染需要在带 Mesa Freedreno 的 ARM64 Linux 用户空间运行。[GLES 工具](../../scripts/check-tb371fc-adreno-render.c) · [Mesa Freedreno](https://docs.mesa3d.org/drivers/freedreno.html)

```bash
cc -std=c11 -Wall -Wextra -Werror "$project/scripts/check-tb371fc-adreno-render.c" \
    $(pkg-config --cflags --libs egl glesv2 gbm) -o check-adreno650
./check-adreno650 /dev/dri/renderD128
```

## QCA6390 PCIe

将 R5 的 Kona v2.1 DTB 分别应用存档 DTBO 2、7。两份均声明 `qcom,wlan-rc-num=0`，QCA6390 在 `0x01c00000` 的 RC0。WLAN 使能为 GPIO20，PERST 为 GPIO79，WAKE 为 GPIO81。R5 的 QCA6390 输入供电资源为 PM8150 S6/S4/S5 和 `smpc8`，RC0 PHY 使用 L5 与 L9。候选沿用这些轨与 6.18 SM8250 自带的 RC0 时钟、复位和 IOMMU。电源时序与 `pci17cb,1101` endpoint LDO 描述采用内核 Elish 的同芯片范式。保留 RC1 停用，GPIO20 由电源时序驱动控制，未增加蓝牙或校准配置。[Linux 6.18.64 Elish DTS](https://git.kernel.org/pub/scm/linux/kernel/git/stable/linux.git/tree/arch/arm64/boot/dts/qcom/sm8250-xiaomi-elish-common.dtsi?h=v6.18.64)

`6.18.64-tb371fc-pcie-wlan` 内建 QMP PCIe PHY、QCOM host 和 WCN 电源时序。内核的 `PCI_PWRCTRL_PWRSEQ` 由无线驱动 Kconfig 选择，因此把同一内核构建的 `pci-pwrctrl-pwrseq.ko` 单独放入 initramfs。模块的 `depends=` 为空，封装时检查 AArch64 与 `vermagic`，用之前的显示 `Image` 作为错误输入时封装停止。载荷只装这个 PCIe 模块，记录域 `0000` 的 QCA6390 及 PCI 子系统 ID；下一阶段用实测 ID 匹配 `board-2.bin` 和固件，再加载 ath11k 实测扫描、连接和传输。[PCIe 枚举配置](../../configs/tb371fc-linux618-pcie-wlan.config) · [ath11k 文档](https://wireless.docs.kernel.org/en/latest/en/users/drivers/ath11k.html)

## 复现与验证

继续使用 `Linux 6.18.64@fd7cfd39c88596fec816639ad83cbf3e9d316372` 和 Clang 21.1.8。依次应用 `patches/platform`、`patches/display`、`patches/touch`、`patches/prototype`，沿用[天马显示完整配置](../display/2026-11-20-tb371fc-linux618-display-touch.md#完整内核与可测试载荷)。GPU 版只需构建相应 DTB 并使用原显示 `Image`。PCIe 版再合并 `configs/tb371fc-linux618-pcie-wlan.config`，运行 `olddefconfig` 并构建 `Image`、对应 DTB，以及 `drivers/pci/pwrctrl/pci-pwrctrl-pwrseq.ko`。

```bash
bash "$project/scripts/build-tb371fc-linux618-display-payload.sh" \
    "$image" "$dtb" "$busybox" "$out/usr/gen_init_cpio" "$payload_dir" "$additional_input"
```

GPU 版的 `$additional_input` 为含六项校验固件的 R5 本地目录。PCIe 版传与 `Image` 对应的 `pci-pwrctrl-pwrseq.ko`。两份载荷均两次独立封装逐字节一致，解包复核附加输入及探针。旧显示和触控载荷也重封装并比对一致。宿主模拟覆盖有/无/多个 render 节点、PCIe 正确域/错误域/无设备。GPU 认证、GLES 硬件像素读回和 WLAN 枚举仍待真机。[构建记录](2026-11-21-tb371fc-adreno-pcie.log) · [产物 SHA256](2026-11-21-tb371fc-adreno-pcie.sha256)
