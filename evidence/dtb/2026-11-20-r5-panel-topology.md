# TB371FC 存档设备树与显示参数 · 2026-11-20

输入为 [R5 存档](../android/2026-11-20-offline-image-audit.md)的 boot v2 与独立 DTBO，均已核对镜像哈希。按 boot 页对齐读取 DTB 区，以 FDT 头的大小遍历拼接项。DTBO 用大端 v0 DT table 偏移索引。条目以下从 0 编号。

- boot 内有 3 个 `qcom,kona` DTB，分别标为 Kona v1、v2、v2.1。三者的 msm-id 分别是 <0x164 0x10000>、<0x164 0x20000>、<0x164 0x20001>，board-id 均为 <0 0>，serial0 都指向 /soc/qcom,qup_uart@988000。三者还有 `qcom,cnss-qca6390` 及四个 `tfa,tfa98xx` 节点，地址后缀为 `34` 至 `37`。功放具体料号仍结合[同型号源码](../../docs/PORTING/05-DRIVER-PORTING-MATRIX.md)核对。
- DTBO 有 14 项。第 2 项、7 项同时含 BOE/Tianma NT36532 以及 Novatek SPI、双 KTZ8866、MM8013 属性。其 `qcom,board-id` 分别为 `<11 0>` 和 `<65567 1>`。两项各自含两种面板描述，未确认实体运行选中的 overlay 或面板变体。
- 这两个条目的 BOE/Tianma `timing@0` 属性一致。表中使用 DTBO 明示值，物理刷新率仍须验证。

| 项 | DTBO 值 |
| --- | --- |
| 活动宽度 × 高度 | 1472 × 1840，6.12 双 DSI 参考驱动据此组装 2944 × 1840 |
| 水平前沿 / 同步 / 后沿 | 201 / 12 / 60 |
| 垂直前沿 / 同步 / 后沿 | 26 / 2 / 182 |
| 模式、默认 `timing@0` | DSI video，120 Hz |
| 动态帧率列表 | `<120 144 60 30>`，BOE 和 Tianma 均声明 |
| DSI lane | 0、1、2、3 |
| DSC 版本、slice | `0x11`，736 × 20 |
| DSC 数据 | 1 slice/packet，8 bpc，8 bpp |
| Qualcomm display topology | `<2 2 2>` |
| Novatek SPI / 板级供电组件 | `novatek,NVT-ts-spi`，片选 0，9.6 MHz；两处 KTZ8866 均为 `0x11`，MM8013 为 `0x55` |

同型号参考的 `TB371FC_MODE(120, 26)` 与上述活动区和 porch 数值相符，驱动配置 `slice_width=736`、`slice_height=20`。同型号参考驱动和存档 DTBO 都声明 144 Hz，实际运行与 6.18 的链路余量仍待验证。Linux 6.18.64 的 `drivers/gpu/drm/msm/dsi/dsi_host.c` 支持默认每包一 slice，并将 `dsc->slice_count` 用作每个接口的 slice 数。下一步核对双接口下两个 slice/接口的完整 PPS 和 DPU 分配，再做板级 DTS 构建。

来源：[6.12 同型号面板驱动](https://github.com/oproskyrin/TB371FC-6.12/blob/d157b92721fbeeab823f56a677b3593babf3afe6/mainline-port/backports/linux-6.12/panel-novatek-nt36523.c)、[6.18.64 MSM DSI 源码](https://git.kernel.org/pub/scm/linux/kernel/git/stable/linux.git/tree/drivers/gpu/drm/msm/dsi/dsi_host.c?h=v6.18.64)。
