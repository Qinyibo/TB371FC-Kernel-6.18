# 78 · Venus Codec2 APEX 实机首帧 IOVA 故障

## 当前状态

`PARTIAL / BLOCKED`。Android 16 Soong 已构建候选 V4L2 Codec2 APEX。服务在 TB371FC 上注册成功，MediaCodec 分别枚举并选择 AVC 与 HEVC 硬件组件。两个格式各自启动后，首个压缩输入缓冲均触发 OUTPUT `VIDIOC_DQBUF` `errno=5 (EIO)`，随后 Venus 与 SMMU 报告相同 IOVA `0xfe800000` 的访问故障。没有收到解码帧或 EOS。

设备在独立 HEVC 测试后离开 ADB 并进入 fastboot。读回 `product: spinel`、`current-slot: a`、`unlocked: yes`。执行一次 `fastboot reboot` 返回 `Rebooting OKAY`，末次观察仍为 fastboot。未写入任何分区，也未访问 `recovery_a`。完整脱敏证据及哈希见[实机记录](../../evidence/2026-12-08-venus-soong/device-runtime-decode.txt)。

## 候选归因

- 工作区提交 `3e12f78`，LineageOS 23.0 / Android 16 SDK 36，产品 `lineage_arm64_bvN4`。
- Codec2 源码基线 `eb594b7f46997c7d5f3fe8bf36011b507b0746dc`，按报告 76 的补丁顺序集成未知尺寸、短样片和 DMA-BUF 生命周期改动，并加入 HEVC 组件声明。
- 候选 APEX SHA-256：`3a37baeaa65f751f96d40a055d6284cc8ce3a1723ffefb73d8b09c76fca767b0`。
- 候选 `libv4l2_codec2_components.so` SHA-256：`bab42e38420f9a9959d37ee3a1ff2dc9ed2370a3976a247b72680e526955404a`。
- 临时挂载候选 APEX、VINTF 声明和测试 codec XML 后重启 Android `media` 服务。默认系统组件选择属性保留 AIDL。测试结束后临时服务和挂载清除；第一次 AVC 故障后设备重启，独立 HEVC 测试的故障后设备落入 fastboot。

## 实机结果

| 项目 | AVC 1920×1080 | HEVC 3840×2160 |
| --- | --- | --- |
| 硬件组件被枚举 | 通过 | 通过 |
| MediaCodec 启动组件 | `c2.v4l2.avc.decoder` | `c2.v4l2.hevc.decoder` |
| OUTPUT DQBUF | 首次调用 `EIO`，queued=1 | 首次调用 `EIO`，queued=1 |
| 解码帧 / EOS | 0 / 未到达 | 0 / 未到达 |
| Venus IRQ | 3 → 8 | 4 → 9 |
| 内核故障 | SMMU SID `0x2100`、CB 8、IOVA `0xfe800000`；Venus HFI 恢复失败 | 相同 SID、CB 和 IOVA；Venus `VCODEC access fault` |

HEVC 的独立轮次在干净的新启动中执行，因此复现了自身首帧故障，不受之前 AVC 会话的固件错误影响。两个 codec 使用同一组 V4L2 组件库和 Venus 设备节点，公共 DMA-BUF 输入路径成为当前调查重点。现有日志不足以判断错误 DMA-BUF 的拥有者或映射何时失效。

## 下一步

设备恢复 Android ADB 后，先在 Codec2 的 OUTPUT `VIDIOC_QBUF` 路径记录 V4L2 buffer index、plane fd、plane length、`bytesused` 与 `data_offset`，并记录输入 C2 DMA-BUF 的 fd 身份与大小。将该记录与内核端 `dma_buf` attach/map/unmap、Venus IOMMU fault 对齐，确认 IOVA `0xfe800000` 属于哪个缓冲及其生命周期。优先用较短 AVC 样片复现首个故障。未确认映射和所有权前，保留本报告的两个失败记录，避免再次运行相同输入。
