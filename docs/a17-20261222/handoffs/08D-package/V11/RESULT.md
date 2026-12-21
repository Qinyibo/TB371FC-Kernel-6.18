# TB371FC · V11 实装收尾

2026-12-21 北京时间。反重力会话 37487d7c-c346-4d02-af34-43bcbcd80cd7 已刷至 K2 + S03 + V11，最后一项探针构建因 shell 引号嵌套中断。本次用 Windows SDK 完成该探针并实测，无新增分区写入。三分区按实装长度回读，17 个服务、A 槽 successful、USB 与已配对 TLS 均通过。

## 普通应用编解码验收

系统常规 MediaCodecList 选择 c2.v4l2 编解码器。应用无权限、无网络，不开摄像头、不播放声音。使用 30 fps 时间戳的灰阶条，1080p 8 Mbps、2160p 20 Mbps。表中为无权限应用一次顺序切换的结果。

| 编码 | 分辨率 | 编码并回解的帧数 | Y/U/V 样本数 | 最大绝对差 |
|---|---|---:|---:|---:|
| hevc | 1920x1080 | 6 | 2304 | 0 |
| avc | 1920x1080 | 6 | 2304 | 1 |
| hevc | 3840x2160 | 4 | 1536 | 1 |
| avc | 3840x2160 | 4 | 1536 | 1 |
| hevc | 1920x1080 | 6 | 2304 | 0 |

每帧按裁切区和各平面行距、像素间距取样。共 9984 个样本，阈值 5，最大实际偏差 1。五组时间戳逐帧匹配，均有关键帧，编解码都收到 EOS。HEVC 有 VPS、SPS、PPS，AVC 有 SPS、PPS。8192×4320、1080p 90 fps、1080p 50 Mbps 三组分别查询，均未选到 HEVC 编码器。这里验的是格式发现边界。测试长度不足以评价长时间录像或高帧率连续性能。

独立复跑原 HevcEncProbe，1080p 两轮各 6 帧、4K 一轮 4 帧，返回 0。原 Check19 客户端的两档 HEVC Main 从 null 变为硬件编码器，AVC 原 4 帧回归通过。未增加崩溃记录、Venus 故障计数未增长，Codec2、HWC、SF 进程不变。临时应用与探针已移除，息屏，媒体音量 1，无播放。

## 同批变更

- V09 黑屏后已退回 V08，再装 V09B。默认与峰值资源均为 144。原会话记录正常渲染 48 → 144 Hz，峰值 60、120、恢复默认 144，省电时 48。V11 再核渲染率 144 Hz。应用持续帧率、特定动画和功耗仍需分别评估。
- S03 包含 SurfaceFlinger 虚拟显示 10 位目标修复。反重力留存的两种格式均能区分动态映射的 A/B 场景。物理面板亮度、色域与受保护视频另验。S04 的 HWUI 帧计时补丁因缺 host bindgen 未编成，未装。
- V10 的 EGL RGB10A2 配置从 0 增至 12，保留 8 位选择。原会话 FD650 离屏回读 (500,701,202,3)，无 GL 错误。V11 已核对 EGL 库未变。此结论不覆盖完整 Vulkan Profile。
- V11 对 V10 改动 3 个 Codec2 库和 media_codecs_c2.xml，698 项对比无未标记项。本次还补核了收据 extra 中未逐一列出的 common 和 components 库。正常销毁及重入通过，设备异常后的恢复未测试。

## 实装及回退索引

- K2 AB30-DITHER-GC，31666176 B，`df6d1f83b789e00a1acb04c98e7ee8366a2be8e8093ef48ca239661ac6be9594`，`live-1221-01a2965a-r6/ab30-dither-gc-pack/boot-ab30-dither-gc-01.img`
- V11 TU03-HWC02-DC-AUD02-HDR10PB-JDSP01-HZ144L-EGL10-HEVCENC，111747072 B，`7d86cd25c4ce3360706fab47b38637c5f6e5c6b32187c32ad87096a5fa529a0a`，`live-1221-01a2965a-r6/vendor-tu03-hwc02-dc-aud02-hdr10pb-jdsp01-hz144l-egl10-hevcenc/vendor-TU03-HWC02-DC-AUD02-HDR10PB-JDSP01-HZ144L-EGL10-HEVCENC-7d86cd25.img`
- S03 MEDIA32-HDR10P2-SF10，1329352704 B，`289781872df1b479f399ab9c67202085c951a7bc91f76b5f7bc6620890c37bb9`，`live-1221-01a2965a-r6/system-media32-hdr10p2-sf10/system-MEDIA32-HDR10P2-SF10-28978187.img`

V11 的直接 vendor 回退件是 V10，S03 的直接 system 回退件是 S02。更早的 V10、V09B、K2 分别对应 V09B、V08、K1。V09 为失败试验，保留原始记录。各条为历史单步关系，未验证任意跨版本组合。

- V10 TU03-HWC02-DC-AUD02-HDR10PB-JDSP01-HZ144L-EGL10，111738880 B，`7dc65a781aabb47ed5c95dec4158b120a18e9517787df59502f589c3e27a1e3e`，`live-1221-01a2965a-r6/vendor-tu03-hwc02-dc-aud02-hdr10pb-jdsp01-hz144l-egl10/vendor-TU03-HWC02-DC-AUD02-HDR10PB-JDSP01-HZ144L-EGL10-7dc65a78.img`
- V09B TU03-HWC02-DC-AUD02-HDR10PB-JDSP01-HZ144L，111742976 B，`67d04f1d3dd90ade7c9520c5f03f259766463df2ee465bdee268fc0db54f382b`，`live-1221-01a2965a-r6/vendor-tu03-hwc02-dc-aud02-hdr10pb-jdsp01-hz144l/vendor-TU03-HWC02-DC-AUD02-HDR10PB-JDSP01-HZ144L-67d04f1d.img`
- V08 TU03-HWC02-DC-AUD02-HDR10PB-JDSP01，111742976 B，`c5b196267e4dc54fbb8dc41bc15b1df584f9d18408b8f0e58de0e4b8022f6df2`，`live-1221-01a2965a-r6/vendor-tu03-hwc02-dc-aud02-hdr10pb-jdsp01/vendor-TU03-HWC02-DC-AUD02-HDR10PB-JDSP01-c5b19626.img`
- S02 MEDIA32-HDR10P2，1329352704 B，`ec6a9bbb9755619e3dc381c2dbf8bdbe5af7785f09b15775c4acd677510f2ec8`，`live-1221-01a2965a-r6/system-media32-hdr10p2/system-MEDIA32-HDR10P2-ec6a9bbb.img`
- K1 AB30-DITHER，31666176 B，`c61dd73ffcc29d32205818baac9de9b9d6c7752a678e4b4863a668bd76efecfd`，`live-1221-01a2965a-r6/ab30-dither-pack/boot-ab30-dither-01.img`

项目证据存于 `live-1221-01a2965a-r6/install-01/close-v11`。`site.json` 为本次现场核对，`checks.json` 为汇总，`app-client-*.json` 为普通应用结果，`ag-roundtrip-*.json` 和 `old-control-*.json` 为原测试结果。
