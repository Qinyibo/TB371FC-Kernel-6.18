# 82 · Venus Codec2 DMA-heap 修复与重启验证

2026-12-08 北京时间。TB371FC 实机 `device-01`，A 槽，ACK 6.18.65 #15。验证范围为 Android 默认 MediaCodec 的非安全 AVC 和 HEVC Surface 解码，以及重启后 Codec2 服务自动注册。平板日志时钟显示 1 月 8 日。[脱敏实机证据](../../evidence/2026-12-08-venus-soong/venus-dmaheap-persistence.txt)

## 修复

旧路径检测到 `/dev/ion` 后选用 ION。DMA-BUF 追踪确认 AVC 的首包来自 `tb371fc_qseecom_compat`，该导出器将 TZ 缓冲的物理地址交给 Venus。Venus 访问其 SMMU 域里没有映射的 `0xfe800000` 时触发故障。设置 `debug.c2.use_dmabufheaps=1` 后，Codec2 改用 `/dev/dma_heap/system`，压缩数据缓冲获得可访问的 IOVA。

[原生 UFS 打包脚本](../../scripts/los23/native/pack-ack618-ufs-cloud.sh) 在启用 V4L2 Codec2 时写入 vendor 属性，并集成配套服务、VINTF 声明和 AVC/HEVC 解码器配置。原云端完整打包所需的内核输出和基础 payload 缺失，因此用同一脚本的 `--stage-venus-vendor VENDOR_TREE CODEC2_PAYLOAD` 入口处理与刷写前 `vendor_a` 同哈希的归档镜像。EROFS 使用 Android Soong 构建产出的 `fsck.erofs --xattrs --extract=目录` 解包和回读，以及 `mkfs.erofs -zlz4hc -T 1230768000` 重建。对解包结果比对文件内容、属主、权限和扩展属性，变化限于 Codec2 集成。用 [super 生成器](../../scripts/los23/host/make_super_and_vbmeta.py) 的 `make_super_sparse` 复用实机同哈希的 `system_a`。

| 项目 | SHA-256 或提交 |
| --- | --- |
| 工作区基线 | `4e761465a00e2ab46b10bf78f05844f2f5a0dfd7`，另含本地打包、探针与诊断变更 |
| 刷写前 `vendor_a` | `eff225ee88b105b41b2fb7438fb95cc19572d18eac942cf890cd17698455058a` |
| 新 `vendor_a` | `5290a0550075d820437b08b15c64de9bb822d461e512de96814c0beae7508f1f` |
| `super-dmaheap.img` | `99f1f99f23e138a07b887ca3a99bdb06ab51b60a5e6ce2e49bcba489177625b8` |
| `system_a` 回读 | `f37263963360851401b6f46f80bea9965aefc034175834c949206dc56f3ecb9d` |
| `boot_a` 整分区回读 | `a6608c69be746796b409a916253f4fee085d5b7bd0d9984253ed67db6baa0ae1`，为此前的媒体和相机模块诊断候选 |
| 已测试 Codec2 组件库 | `cc24b1ddddf02ce989b14f6925a2c5f8a1c3b66fcda35cf662c2a3dd818b90c9` |

## 实机结果

- Fastboot 核对 `spinel / a / unlocked: yes` 后只刷了 `super`。五段稀疏写入及重启均返回 `OKAY`。诊断版 `boot_a` 在本轮刷写前后回读一致。
- 首次启动后，分离 SPS/PPS 的 176×144 AVC 一次收到 EOS 但只有 59/60 帧。另一次 AVC 启动遇到 `VIDIOC_STREAMON` 失败。随后分离 SPS/PPS 的 AVC → HEVC → AVC 连续测试完整输出 60、300、60 帧。
- 一次普通重启落入 fastboot。当时 A 槽未标记成功，剩余重试次数为 0。同槽执行 `fastboot set_active a` 后重试次数恢复至 7，随后重启成功。Android Boot HAL 在恢复后仍报告 A 槽未标记成功。
- 恢复后的新启动中，`sys.boot_completed=1`，DMA-heap 属性为 1，V4L2 Codec2 自动注册。默认解码器完成 176×144 AVC 60/60 帧和 640×360 HEVC 300/300 帧，均收到 EOS，Venus IRQ 从 568 增至 1563。该轮未发现 Venus/SMMU 访问故障。

- 1920×1080 AVC 由默认 `c2.v4l2.avc.decoder` 完成 240/240 帧并收到 EOS，Venus IRQ 从 1563 增至 1948。
- 同一 3840×2160 HEVC 样片由默认 `c2.v4l2.hevc.decoder` 两次完成 240/240 帧并收到 EOS，其中一次启用 ioctl 跟踪，一次未启用。其余三轮分别在输出 2 帧、175 帧时超时，以及收到 EOS 时仅有 239 帧。样片 SHA-256 为 `2fca1cabba3c6be3a44af502050e0ad87a159363187071cd3521c069d8143467`。
- 成功运行中，内核报告 CAPTURE 最少需要 18 个缓冲，Codec2 申请并获批 25 个槽位，跟踪中实际用过槽位 0–10。此前 2 帧停滞的运行映射过 23 个 CAPTURE 缓冲，映射次数不能单独用来判断池是否耗尽。
- 239 帧那轮在 drain 时仍有 bitstream ID 117（PTS 4 秒）没有输出，Codec2 随后放弃该 work 并报告 EOS。同一帧在成功轮能从 CAPTURE 取回，仍需抓取失败轮的 V4L2 完成记录以定位丢失环节。

- 随后的实机复测在第 115 帧停滞，送入 121/240 个包。临时 ftrace 实例记录了 0 个事件，这一轮没有取得 V4L2 完成记录。

验证状态为 `PARTIAL`。默认 AVC、HEVC 硬解与配置持久化有实机证据。4K HEVC 还需验证重复运行的稳定性和实际屏幕画面。A 槽正常启动，Boot HAL 仍报告该槽未标记成功。本轮原始跟踪、完整镜像与分区回读存放在本地，提交所附证据为脱敏摘录。
