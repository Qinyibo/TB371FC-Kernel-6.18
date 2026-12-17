# 79 · Venus Codec2 小样片仍触发 IOVA 故障

## 状态

`BLOCKED`。新编译的 Codec2 APEX 在 TB371FC A 槽 ACK 6.18.65 `#15` 上运行时，176×144 AVC 仍在首个输入缓冲提交后发生 OUTPUT `VIDIOC_DQBUF` `EIO`，随后 Venus/SMMU 访问 IOVA `0xfe800000` 失败。没有输出帧或 EOS。设备自动重启并回到 Android。没有写入分区，临时服务已清理。详见[实机证据](../../evidence/2026-12-08-venus-soong/dmabuf-identity-small-avc.txt)。

## 新证据

- 候选源码基线为 `eb594b7f46997c7d5f3fe8bf36011b507b0746dc`，本轮加入 DMA-BUF fd 身份日志。Signed APEX 哈希为 `587f6f1a10e4878a0d580af28772c73ff906c5fcf19f13d935aeacd6f8e1f21c`，组件库哈希为 `cc24b1ddddf02ce989b14f6925a2c5f8a1c3b66fcda35cf662c2a3dd818b90c9`。
- 176×144 AVC 的首个输入 DMA-BUF 为 fd 11、inode 231、大小 1 MiB。首包 `bytesused=28`，与样片元数据一致。该 Annex-B 包只有 H.264 SPS NAL type 7。
- 首次误运行的 1920×1080 轮也记录了 28 字节首包并命中同一 IOVA 故障。该轮的运行脚本修改未生效，后续已停止该高分辨率输入。
- 176×144 轮使用修正后的脚本。分辨率降低没有改变首个 DQBUF EIO 与 SMMU 故障结果，故障并非只在 1080p/4K 出现。
- 另将 SPS、PPS 和第一个视频访问单元合并为 4818 字节的单个首包，仍复现 EIO 和相同 IOVA。分离提交 CSD 不是唯一触发条件。该轮 Venus 报告 `isr_status=0x20`。

## 下一步

已定位首个 Codec2 输入缓冲的 fd 身份，但还没有把 IOVA `0xfe800000` 与某个 DMA-BUF 对应起来。分离 CSD 和合并 SPS/PPS/首帧两种输入都失败，当前重点转为检查输入、CAPTURE 输出和 Venus 固件缓冲的映射。源码基线、运行配置和 DMA 映射路径核对结果见[报告 80](80-2026-12-08-VENUS-DMABUF-IOVA-TRACE.md)。下一步恢复与 #15 配置记录一致的工具链和构建输出，再编译 DMA-BUF attach/map/unmap 追踪候选。
