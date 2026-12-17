> **仅供参考：** 这些只是离线资料，由 Grok 整理/执行，仅供参考。不代表真机验收结论，也不是 Codex 的执行结果，不能当作已在平板上核实的结论。

# Venus / v4l2_codec2 交接（复核）

第一轮只看了 073 `.config` 与 `modules.sha256`，并用补丁**文件名**检索 `venus`，因而漏掉了：板级补丁里实际出现的 `firmware-name`、上游 SM8250 DT 里的 Venus 节点、驱动默认固件路径，以及 072 上已经在跑的 QTI C2 HIDL。本轮这些都补上了。结论仍然是：**现在不能把 `v4l2_codec2` 直接挂上**，但下一步该做什么已经具体得多。

## Kconfig 与 073 实际打包（配置 ≠ 已暴露接口）

- 073 `kernel.config` 第 5565 行：`CONFIG_VIDEO_QCOM_VENUS=m`（同段还有 CAMSS/IRIS）。`config.diff` 只改 DMA-BUF 堆，与 Venus 无关。
- 相关 defconfig/片段：`configs/tb371fc-linux618-android16-mainline.config` 没有视频符号；`tb371fc-linux618-m2-modules.config` 也没有 Venus。
- 073 `modules.sha256` 全文只有 `sdhci-msm.ko`、`tb371fc-ktz8866.ko`、`panel-novatek-nt36523.ko` 和 `Module.symvers`。**Venus 模块未打进当前 073 启动集。**
- 073 `device-nodes.txt` 只有 `/dev/dma_heap` 与 `/dev/dri`，没有 `/dev/video*` / `/dev/media*`。因此「当前 073 内核实际暴露的 V4L2 接口」是：**无**。Kconfig 允许编译模块，不等于这次启动已经注册 mem2mem 节点。

## DT：第一轮漏掉的 `firmware-name` 检索结果

对 `patches/*.patch`、`docs/PORTING/*.md`、`configs/*.config` 做内容检索后，`firmware-name` 只出现在：

- Adreno：`qcom/sm8250/lenovo/tb371fc/a650_zap.mdt`（`patches/diagnostic/0006`、`patches/prototype/0002`）
- 触控：`novatek_ts_tm_fw_6.bin` 等（`patches/diagnostic/0008`、`patches/prototype/0001`、触控驱动补丁）

**没有任何板级补丁启用 Venus，也没有给 Venus 写 `firmware-name`。** 硬件清单把视频列为 `INFERRED`（`03-HARDWARE-INVENTORY.md` 第 17 行）。

公开的 Linux 6.18 SoC 树 `arch/arm64/boot/dts/qcom/sm8250.dtsi`（`https://raw.githubusercontent.com/torvalds/linux/v6.18/arch/arm64/boot/dts/qcom/sm8250.dtsi`）在第 4313–4339 行有：

```
venus: video-codec@aa00000 {
    compatible = "qcom,sm8250-venus";
    ...
    memory-region = <&video_mem>;
    status = "disabled";
};
```

该节点 **默认关闭**，且 **没有 `firmware-name`**。`video_mem` 保留内存在同文件约第 827–830 行（`memory@86e00000`）。若板级 DT 不把 `status` 改为 `okay`，即使把模块打进镜像也不会探针成功。

## 固件清单与驱动默认路径不一致

- 仓库库存（只列名，未打开）：`private-blobs/firmware/qcom/sm8250/venus.mdt` 以及 `venus.b00`–`venus.b10`、`venus.b19`（SHA256SUMS 第 126–138 行）。这是分片 MDT 形式。
- Linux 6.18 驱动 `drivers/media/platform/qcom/venus/core.c` 中 `sm8250_res`（约第 1004 行）默认 `.fwname = "qcom/vpu-1.0/venus.mbn"`，另有 `.dec_nodename = "video-decoder"`、`.enc_nodename = "video-encoder"`。
- 规划文档写的是 `venus.mbn`（`13-ANDROID16-MAINLINE-OPEN-HAL-PLAN.md` 第 31 行），与驱动默认文件名一致，但与库存的 `qcom/sm8250/venus.mdt` **路径和后缀都不同**。下一轮必须先决定：把库存 MDT 按驱动默认放到 `lib/firmware/qcom/vpu-1.0/venus.mbn`（或驱动可加载的等价布局），还是在板级 DT 里显式写 `firmware-name`。本轮未打开固件，不能判断 MDT 与 `.mbn` 是否已是同一镜像。

## 072 上已经在跑的是 QTI C2，不是 v4l2_codec2

- `getprop.txt` 第 190 行：`init.svc.vendor-qti-media-c2-hal-1-0=running`
- vendor `etc/init/vendor.qti.media.c2@1.0-service.rc` 与 `etc/vintf/manifest/c2_manifest_vendor.xml`：HIDL `android.hardware.media.c2@1.0::IComponentStore` 的 `default` 与 `software` 实例
- `framework-and-egl.txt` 第 7 行可见的 AIDL 只有 `IComponentStore/software`

这只能说明旧的 Qualcomm C2 进程随 vendor 起来了。它面向的是原厂 vidc 栈，不是主线 Venus 的 V4L2 节点，**不能**当成 `v4l2_codec2` 已可接入。

## 对 Codex 下一步的含义（本轮不刷写）

`v4l2_codec2` 现在不能直接挂钩。若要在 6.18 上试主线 Venus，最小顺序是：

1. 板级 DT 将 `&venus` 设为 `okay`，并明确 `firmware-name` 或把库存固件放到驱动默认的 `qcom/vpu-1.0/venus.mbn`。
2. 把 `venus.ko`（`CONFIG_VIDEO_QCOM_VENUS=m`）打进与 073 同类的模块清单，再确认 `/dev/video*`（decoder/encoder）是否出现。
3. 节点稳定后，再评估 AOSP `v4l2_codec2`；同时不要指望正在跑的 `vendor.qti.media.c2` 在主线内核上能直接驱动这些节点。

**本报告结论：073 只是把 Venus 编进了配置，既未启用 DT，也未打包模块，固件路径还对不上驱动默认值。不要在下一轮把 `v4l2_codec2` 当作可直接挂上的硬件编码路径。**
