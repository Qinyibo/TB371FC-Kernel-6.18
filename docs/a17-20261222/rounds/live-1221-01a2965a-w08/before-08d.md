# TB371FC 最近实装 · K2 / S03 / V11

## 当前 · 2026-12-21T16:17:49+08:00 · V11，16:31 复核

- boot_a K2 AB30-DITHER-GC，31666176 B，`df6d1f83b789e00a1acb04c98e7ee8366a2be8e8093ef48ca239661ac6be9594`，`live-1221-01a2965a-r6/ab30-dither-gc-pack/boot-ab30-dither-gc-01.img`
- vendor_a V11 TU03-HWC02-DC-AUD02-HDR10PB-JDSP01-HZ144L-EGL10-HEVCENC，111747072 B，`7d86cd25c4ce3360706fab47b38637c5f6e5c6b32187c32ad87096a5fa529a0a`，`live-1221-01a2965a-r6/vendor-tu03-hwc02-dc-aud02-hdr10pb-jdsp01-hz144l-egl10-hevcenc/vendor-TU03-HWC02-DC-AUD02-HDR10PB-JDSP01-HZ144L-EGL10-HEVCENC-7d86cd25.img`
- system_a S03 MEDIA32-HDR10P2-SF10，1329352704 B，`289781872df1b479f399ab9c67202085c951a7bc91f76b5f7bc6620890c37bb9`，`live-1221-01a2965a-r6/system-media32-hdr10p2-sf10/system-MEDIA32-HDR10P2-SF10-28978187.img`
- 上一步仅变更 vendor_a。V11 直接回退件为 V10 TU03-HWC02-DC-AUD02-HDR10PB-JDSP01-HZ144L-EGL10，111738880 B，`7dc65a781aabb47ed5c95dec4158b120a18e9517787df59502f589c3e27a1e3e`，`live-1221-01a2965a-r6/vendor-tu03-hwc02-dc-aud02-hdr10pb-jdsp01-hz144l-egl10/vendor-TU03-HWC02-DC-AUD02-HDR10PB-JDSP01-HZ144L-EGL10-7dc65a78.img`。各步回退关系见 `live-1221-01a2965a-r6/install-01/close-v11/RESULT.md`。
- V09 首版黑屏后回退 V08。成功链为 V09B 默认 144 Hz → S03 虚拟屏 10 位 → V10 EGL 10 位 → V11 HEVC Main 硬编及释放重入。S04 因缺 host bindgen 未实装。
- 反重力已完成上述刷写。本次收尾未写分区。复核 A 槽 successful、双路 ADB、17 项服务、三分区精确回读、4 个 V11 变更文件。无权限客户端 HEVC 16/16、AVC 10/10，含 1080p 和 4K。证据见 `live-1221-01a2965a-r6/install-01/close-v11/` 及上级目录 v09b、s03、v10、v11 各步收据。
- 下方各条均为此前镜像及验收记录。新任务按最新基底和授权执行。

## 此前 · 2026-12-21T15:13:48+08:00 · s02
- boot_a AB30-DITHER-GC，31666176 B，df6d1f83b789e00a1acb04c98e7ee8366a2be8e8093ef48ca239661ac6be9594，live-1221-01a2965a-r6/ab30-dither-gc-pack/boot-ab30-dither-gc-01.img
- vendor_a TU03-HWC02-DC-AUD02-HDR10PB-JDSP01（V08），111742976 B，c5b196267e4dc54fbb8dc41bc15b1df584f9d18408b8f0e58de0e4b8022f6df2，live-1221-01a2965a-r6/vendor-tu03-hwc02-dc-aud02-hdr10pb-jdsp01/vendor-TU03-HWC02-DC-AUD02-HDR10PB-JDSP01-c5b19626.img
- system_a MEDIA32-HDR10P2，1329352704 B，ec6a9bbb9755619e3dc381c2dbf8bdbe5af7785f09b15775c4acd677510f2ec8，live-1221-01a2965a-r6/system-media32-hdr10p2/system-MEDIA32-HDR10P2-ec6a9bbb.img（EROFS -zlz4hc,12，UUID d392d8bb-6c67-58f7-b0b2-091ad46c5bc2，4415 条目、0 unlabeled，仅替换 system/bin/surfaceflinger 与 system/lib64/libgui.so）。
- 本步回退 system_a（MEDIA32-HDR10P），1329352704 B，2d2835b6e7ab115cfad0af357968c25f19329882db4e6828d4f622a3e264e37a，live-1221-01a2965a-r6/system-media32-hdr10p/system-MEDIA32-HDR10P-2d2835b6.img；完整原始回退 system_a（MEDIA32），1330266112 B，c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf，E:\TB371FC-Recovered-20261217\system_a.img。
- A 槽 active、successful（retries 6），双路 ADB、三分区精确回读、17 项服务、双份 GPT 全过，bootTag=3e5caac42c5f。已叠加实装：
  1. **开源 HDR10+（SMPTE ST 2094-40）全链路原生支持**：`system/bin/surfaceflinger`（dfe12acf88773f4d8010ad9f2793f65144e30262d3e01c335da5a3b9f5c4a332，NEEDED 一致、1403==1403 未解析符号零新增、16 KiB 对齐，`st2094-40-system.patch`）+ **`system/lib64/libgui.so`**（deaa951d94dc07e2f95dc8ca34d1ea8812236df88259d647e0512f1f68f564b8，NEEDED 一致、619==619 未解析符号零新增、16 KiB 对齐，`libgui-wb-hdr-metadata.patch`，修复 Android 17 QPR2 `WB_MEDIA_MIGRATION` 下 `Surface::queueBufferImpl` 漏拷贝 `maybeSurfaceInput->hdrMetadata`/`surfaceDamage`/`pictureProfileHandle` 的上游缺陷）。
  2. 实机 `libtonemap_test` 4/4 通过（含动态曲线区分、非法版本/截断回退、SDR/HLG 无回归）。
  3. 实机 SurfaceFlinger `VirtualDisplay` + `Presentation` + `SurfaceView` + `ImageReader`（`req=43 RGBA_1010102` 与 `req=1 RGBA_8888`，注：`VirtualDisplay` 不支持 `RGBA_F16=22`）对比 `MEDIA32` 基线：`stripped` 与原版逐点 `0.000000` 一致（`meanR=0.3347`）；`sceneA_only` 为 `0.4206`、`sceneB_only` 为 `0.2615`（`A vs B mad=0.15906 / p95=0.2941 / max=0.298`，全程 `desc=0`）；`dynamic` 帧 0–3 精确等于 `A`、4–7 精确等于 `B`、8–11 精确回退 `stripped`（全部 `0.000000` 偏差）；60 帧稳态 `37.78 ms`（基线 `37.83 ms`，0 掉帧、无新增 tombstone、无 SkSL 报错）。
  4. `vendor_a` 保留 V08：`c2.v4l2.hevc.decoder` 宣称并实测透传/清零 `Main10HDR10Plus`（ST 2094-40）+ 原生 AIDL `libjamesdspaidl.so`（UUID `f27317f4-c984-4de6-9a90-545759495bf2`）+ `<postprocess><stream type="music">` `DynamicsProcessing`（`session 65` 静音流实测双效果 `float 48 kHz stereo` 生效）。诚实关闭存根 `SpatializerSw`（`mHasSpatializerEffect:false`）。
- 证据在 live-1221-01a2965a-r6/install-01/s02.receipt.json 及 live-1221-01a2965a-r6/sys-hdr10p/（`st2094-40-system.patch`、`libgui-wb-hdr-metadata.patch`、`hdr10p_sf_baseline_media32.json`、`hdr10p_sf_media32_hdr10p.json`、`hdr10p_sf_media32_hdr10p2.json`）。

## 此前 · 2026-12-21T15:01:40+08:00 · s01
- system_a MEDIA32-HDR10P，1329352704 B，2d2835b6e7ab115cfad0af357968c25f19329882db4e6828d4f622a3e264e37a，live-1221-01a2965a-r6/system-media32-hdr10p/system-MEDIA32-HDR10P-2d2835b6.img（仅替换 `system/bin/surfaceflinger` dfe12acf...；boot_a=AB30-DITHER-GC，vendor_a=V08）。回退 system_a MEDIA32（c1861cbf...）。因上游 `libgui.so` `Surface::queueBufferImpl` 漏拷贝 `hdrMetadata`，实测 A/B 差异为 `0.00000`，据此在 s02 补齐。证据：install-01/s01.receipt.json、sys-hdr10p/hdr10p_sf_media32_hdr10p.json。

## 此前 · 2026-12-21T14:39:42+08:00 · v08
- vendor_a TU03-HWC02-DC-AUD02-HDR10PB-JDSP01，111742976 B，c5b196267e4dc54fbb8dc41bc15b1df584f9d18408b8f0e58de0e4b8022f6df2，live-1221-01a2965a-r6/vendor-tu03-hwc02-dc-aud02-hdr10pb-jdsp01/vendor-TU03-HWC02-DC-AUD02-HDR10PB-JDSP01-c5b19626.img（回退 v07 e39c8b71...）。在 `com.android.hardware.audio.apex` 内原生合入开源 `libjamesdspaidl.so`（e75c1dbc...，16 KiB 对齐），将 `dynamics_processing` 移至 `<postprocess><stream type="music">`，移除存根 `ro.audio.spatializer_enabled=true`。`EFFECT_COUNT=19`，`JAMESDSP_PROBE_PASS`，静音流 `session 65` 同时挂载 `DynamicsProcessing` 与 `James Audio DSP arm64`。证据：install-01/v08.receipt.json。

## 此前 · 2026-12-21T14:14:12+08:00 · v07
- vendor_a TU03-HWC02-DC-AUD02-HDR10PB，110551040 B，e39c8b713d2e6641d08a83c85d67adff8d808c52a314d4e174243b60e3dbdc64，live-1221-01a2965a-r6/vendor-tu03-hwc02-dc-aud02-hdr10pb/vendor-TU03-HWC02-DC-AUD02-HDR10PB-e39c8b71.img（回退 v06b 02375b0d...）。证据：install-01/v07.receipt.json。

## 此前 · 2026-12-21T14:08:46+08:00 · v06b
- vendor_a TU03-HWC02-DC-AUD01-HDR10PB，110551040 B，02375b0d006337306d619b635bc8eaeefa2018d462f97afa79050ef05cd0cc5d，live-1221-01a2965a-r6/vendor-tu03-hwc02-dc-aud01-hdr10pb/vendor-TU03-HWC02-DC-AUD01-HDR10PB-02375b0d.img（回退 v06 ad7459e1...）。Codec2 `external/v4l2_codec2` 透传 ST 2094-40，`c2.v4l2.hevc.decoder` 宣称 `8192/16777216 (Main10HDR10Plus/Main 6.2)`。证据：install-01/v06b.receipt.json。

## 此前 · 2026-12-21T14:03:26+08:00 · v06
- vendor_a TU03-HWC02-DC-AUD01-HDR10P，110551040 B，ad7459e181d49fbc45277ac7f1a69cea48d1dc9a8f19084cfc5d1c4ea754f54b，live-1221-01a2965a-r6/vendor-tu03-hwc02-dc-aud01-hdr10p/vendor-TU03-HWC02-DC-AUD01-HDR10P-ad7459e1.img（回退 v05 9a745932...）。证据：install-01/v06.receipt.json。

## 此前 · 2026-12-21T13:54:25+08:00 · v05
- vendor_a TU03-HWC02-DC-AUD01，110546944 B，9a745932e10045f8502bd69c27b4cb1e12229d28dcb5ef2f52c37472375a2209，live-1221-01a2965a-r6/vendor-tu03-hwc02-dc-aud01/vendor-TU03-HWC02-DC-AUD01-9a745932.img（回退 v04 66f98e9e...）。证据：install-01/v05.receipt.json。

## 此前 · 2026-12-21T13:24:57+08:00 · v04
- boot_a AB30-DITHER-GC，31666176 B，df6d1f83b789e00a1acb04c98e7ee8366a2be8e8093ef48ca239661ac6be9594，live-1221-01a2965a-r6/ab30-dither-gc-pack/boot-ab30-dither-gc-01.img
- vendor_a TU03-HWC02-DC，110546944 B，66f98e9eeed3820c55431ddd7ad7735d6abf6f7ef9e1011caa68bef5e33139ec，live-1221-01a2965a-r6/vendor-tu03-hwc02-dc/vendor-TU03-HWC02-DC-66f98e9e.img
- system_a MEDIA32，保持原值，1330266112 B，c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf。
- 本步回退 vendor_a，110546944 B，3e74589ffaabe4441d0c4b1151d480bb58e5eac4e506e7ca12245c65654f7a29，live-1221-01a2965a-r6/vendor-tu03-hwc02/vendor-TU03-HWC02-3e74589f.img。单变量、单分区，出现异常先核真实状态。
- A 槽 active、successful，双路 ADB、三分区精确回读、17 项服务通过。已叠加实装：AB30（8/8 平面）+ 8-bpc pingpong 空间抖动 + DSPP GC（CRTC 93/94/95 暴露 GAMMA_LUT_SIZE=1024）+ HWC02（全屏与混合 kDefault 叠加层 HDR 保持 AB30）+ vendor/etc/displayconfig/display_id_0.xml（KTZ8866 0xdb 线性 0.323..420.0 nits，displayBrightnessNits=sdrWhitePointNits=256.020020）。v04-kms 17 组 scan7 与 10 组 stock7（26/26 回读）全过，零 DPU/DSI/SMMU 报错。
- 证据在 live-1221-01a2965a-r6/install-01/，本步为 v04.receipt.json、v04-kms.json、finalscan-1797830712852457100.json 及 device.log。历史记录中的当前状态不再适用。

## 此前 · 2026-12-21T13:20:53+08:00 · v03
- boot_a AB30-DITHER-GC，31666176 B，df6d1f83b789e00a1acb04c98e7ee8366a2be8e8093ef48ca239661ac6be9594，live-1221-01a2965a-r6/ab30-dither-gc-pack/boot-ab30-dither-gc-01.img
- vendor_a TU03-HWC02，110546944 B，3e74589ffaabe4441d0c4b1151d480bb58e5eac4e506e7ca12245c65654f7a29，live-1221-01a2965a-r6/vendor-tu03-hwc02/vendor-TU03-HWC02-3e74589f.img
- system_a MEDIA32，保持原值，1330266112 B，c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf。
- 本步回退 vendor_a，110546944 B，2098e83b3f9aa11205d9c61ad6d85e66da57b6335bd12c6f6873487298ee2519，live-1221-01a2965a-r6/vendor-tu03-hwc/vendor-TU03-HWC01-2098e83b.img。单变量、单分区，出现异常先核真实状态。
- A 槽 active、successful，双路 ADB、三分区精确回读、17 项服务通过。HWC02（35d59191）已实装，仅改 GenericCompositionPlanner.cpp（!UseColorPipeline() 时含 PQ/HLG 即全客户端展平保持 AB30，防止 kDefault 叠加层掉回 AB24）。scan7 17 组全过。
- 证据在 live-1221-01a2965a-r6/install-01/，本步为 v03.receipt.json、finalscan-1797830471666547800.json 及 device.log。历史记录中的当前状态不再适用。

## 此前 · 2026-12-21T13:11:54+08:00 · k2
- boot_a AB30-DITHER-GC，31666176 B，df6d1f83b789e00a1acb04c98e7ee8366a2be8e8093ef48ca239661ac6be9594，live-1221-01a2965a-r6/ab30-dither-gc-pack/boot-ab30-dither-gc-01.img
- vendor_a TU03-HWC01，110546944 B，2098e83b3f9aa11205d9c61ad6d85e66da57b6335bd12c6f6873487298ee2519，live-1221-01a2965a-r6/vendor-tu03-hwc/vendor-TU03-HWC01-2098e83b.img
- system_a MEDIA32，保持原值，1330266112 B，c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf。
- 本步回退 boot_a，31666176 B，c61dd73ffcc29d32205818baac9de9b9d6c7752a678e4b4863a668bd76efecfd，live-1221-01a2965a-r6/ab30-dither-pack/boot-ab30-dither-01.img。单变量、单分区，出现异常先核真实状态。
- A 槽 active、successful，双路 ADB、三分区精确回读、17 项服务通过。内核 80a69259 已实装（AB30 + 8-bpc pingpong 空间抖动 + DSPP GC 1024 项 GAMMA_LUT），106+15 模块、6903 个 CRC 校验通过。CRTC 93/94/95 均暴露 GAMMA_LUT=0 / GAMMA_LUT_SIZE=1024。k2-kms 12 组全过，lm/encoder 连续 4 帧 MISR CRC 稳定，前后 dmesg 无 DPU/DSI/SMMU 报错。
- 证据在 live-1221-01a2965a-r6/install-01/，本步为 k2.receipt.json、k2-kms.json、finalscan-1797829934227273800.json 及 device.log。历史记录中的当前状态不再适用。

## 此前 · 2026-12-21T13:09:48+08:00 · k1
- boot_a AB30-DITHER，31666176 B，c61dd73ffcc29d32205818baac9de9b9d6c7752a678e4b4863a668bd76efecfd，live-1221-01a2965a-r6/ab30-dither-pack/boot-ab30-dither-01.img
- vendor_a TU03-HWC01，110546944 B，2098e83b3f9aa11205d9c61ad6d85e66da57b6335bd12c6f6873487298ee2519，live-1221-01a2965a-r6/vendor-tu03-hwc/vendor-TU03-HWC01-2098e83b.img
- system_a MEDIA32，保持原值，1330266112 B，c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf。
- 本步回退 boot_a，31666176 B，14d8f4fce89a77e81f1d18ecb23e01081d4cd871d715312c7971f9952d486252，live-1221-01a2965a-r6/ab30-pack/boot-ab30-01.img。单变量、单分区，出现异常先核真实状态。
- A 槽 active、successful，双路 ADB、三分区精确回读、17 项服务通过。内核 5b77f90a 已实装（AB30 + 8-bpc pingpong 空间抖动），106+15 模块、6903 个 CRC 校验通过。k1-kms 12 组全过，lm/encoder 连续 4 帧 MISR CRC 稳定，前后 dmesg 无 DPU/DSI/SMMU 报错。
- 证据在 live-1221-01a2965a-r6/install-01/，本步为 k1.receipt.json、k1-kms.json、finalscan-1797829812175967400.json 及 device.log。历史记录中的当前状态不再适用。

## 此前 · 2026-12-21T12:59:16+08:00 · v02
- boot_a AB30，31666176 B，14d8f4fce89a77e81f1d18ecb23e01081d4cd871d715312c7971f9952d486252，live-1221-01a2965a-r6/ab30-pack/boot-ab30-01.img
- vendor_a TU03-HWC01，110546944 B，2098e83b3f9aa11205d9c61ad6d85e66da57b6335bd12c6f6873487298ee2519，live-1221-01a2965a-r6/vendor-tu03-hwc/vendor-TU03-HWC01-2098e83b.img
- system_a MEDIA32，保持原值，1330266112 B，c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf。
- 本步回退 vendor_a，110546944 B，67f179d5172b322f5aa762ae6ae416bb12aaac6b36125bf2f591a8ccc039a7ba，live-1221-01a2965a-r6/vendor-tu03/vendor-TU03-67f179d5.img。单变量、单分区，出现异常先核真实状态。
- A 槽 active、successful，双路 ADB、三分区精确回读、17 项服务通过。HWC01（881e1a60）已实装。scan7 17 组中 PQ/HLG（43/44/45/47/48/32/33/35/36）全部切至 AB30，切回 SDR（40/46/34/37/30）全部回落 AB24。stock7 10 组冷启动 26 次回读全部不透明无倒序，01/02 全屏扫出 AB30，71/72/81 混合层仍为 AB24，系统输出仍为 SDR、无 GAMMA_LUT/抖动。
- 证据在 live-1221-01a2965a-r6/install-01/，本步为 v02.receipt.json、v02-kms.json、finalscan-1797829173384934200.json、stock-AB30-TU03-HWC01-1797829227375985600.json 及 device.log。历史记录中的当前状态不再适用。

## 此前 · 2026-12-21T12:43:53+08:00 · b01
- boot_a AB30，31666176 B，14d8f4fce89a77e81f1d18ecb23e01081d4cd871d715312c7971f9952d486252，live-1221-01a2965a-r6/ab30-pack/boot-ab30-01.img
- vendor_a TU03，110546944 B，67f179d5172b322f5aa762ae6ae416bb12aaac6b36125bf2f591a8ccc039a7ba，live-1221-01a2965a-r6/vendor-tu03/vendor-TU03-67f179d5.img
- system_a MEDIA32，保持原值，1330266112 B，c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf。
- 本步回退 boot_a，31666176 B，a9b5dd84cc888509646dd934cb44cdfd60912a0a025502aaa57ba63a1d75aff7，live-01a293b9-r4/role03b/ROLE03B-a9b5dd84.img。单变量、单分区，出现异常先核真实状态。
- A 槽 active、successful，双路 ADB、三分区精确回读、17 项服务通过。AB30 内核 27581bbe 已实装，13 组实测均列出 8 个支持 AB30 的平面。31 号 10 位 sRGB 图层扫出 AB30，PQ、HLG 视频仍为 AB24，13 组系统输出均为 SDR。HWC01 未实装。
- 证据在 live-1221-01a2965a-r6/install-01/，本步为 b01.receipt.json、b01-kms.json 及 device.log。历史记录中的当前状态不再适用。

## 此前 · 2026-12-21T12:40:55+08:00 · v01
- boot_a ROLE03B，31666176 B，a9b5dd84cc888509646dd934cb44cdfd60912a0a025502aaa57ba63a1d75aff7，live-01a293b9-r4/role03b/ROLE03B-a9b5dd84.img
- vendor_a TU03，110546944 B，67f179d5172b322f5aa762ae6ae416bb12aaac6b36125bf2f591a8ccc039a7ba，live-1221-01a2965a-r6/vendor-tu03/vendor-TU03-67f179d5.img
- system_a MEDIA32，保持原值，1330266112 B，c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf。
- 本步回退 vendor_a，110546944 B，af1fdf659224e64e629b74c7c00233f29e1a9e31fdccccd307c10d9c639a6515，native35-01a291a2-r3/photo26/vendor-PHOTO25-af1fdf65.img。单变量、单分区，出现异常先核真实状态。
- A 槽 active、successful，双路 ADB、三分区精确回读、17 项服务通过。系统默认 Turnip 已实装。10 组视频 26 次回读均无透明像素，未加载测试驱动。
- 证据在 live-1221-01a2965a-r6/install-01/，本步为 v01.receipt.json、stock-ROLE03B-TU03-1797828106645573200.json 及 device.log。历史记录中的当前状态不再适用。

# 历史基底 · 2026-12-20

当时 vendor_a 为 PHOTO25，110546944 B，af1fdf659224e64e629b74c7c00233f29e1a9e31fdccccd307c10d9c639a6515。native35-01a291a2-r3\photo26\vendor-PHOTO25-af1fdf65.img。在 CAM26 上只改相机服务，保留权限与手电筒回调。机主实测首次对焦和后摄强制补光正常，成片清晰度另查。TWRP 和 Android 已核验、双路和 A 槽成功，详见 native35-01a291a2-r3\photo26\write.log、post-recheck.log、flash-plan.md。PHOTO25 验收时 boot_a 为 LED26、system_a 为 MEDIA32。当前状态见文件开头。

PHOTO25 回退件 vendor_a 为 CAM26，110542848 B，95b8b7ed2fee82b208bdecc59c29748c363b96e7884ec205a4492ce989921c76。native35-01a291a2-r3\cam26\vendor-CAM26-95b8b7ed.img。仅更新相机服务、ueventd 对实际亮度节点的归属和 sysfs_leds 标签。TWRP 与 Android 精确回读、A 槽成功、双路、服务、后摄有灯前摄无灯、默认关闭、UID 1047 可写和 shell 不可写均验证。保留 UG35 的 USB 与 fstab，boot_a 仍为 LED26，system_a 保持 MEDIA32。证据与回退见 native35-01a291a2-r3\cam26\write.log 和 flash-plan.md。

CAM26 回退件 vendor_a 为 UG35，110538752 B，ed7d852016e63d2a2958a0b00fc44d08ab105f6dad538af5705f673c510faac5。build-01a291a2-r2\images\vendor-ug35.img。保留 FS48 的 fstab，仅更新 USB Gadget 服务、rc 与对应策略。双份 GPT、TWRP 与 Android 均已核验。证据见 build-01a291a2-r2\35-write.log。UG35 与 NET35 合用，RNDIS 和 RNDIS+ADB 已通过实机 USB 网卡绑定 DNS 与 HTTPS。下列 FS48 是 vendor 回退件。system_a 保持 MEDIA32。

当时实装 boot_a 为 ROLE03B，31666176 B，a9b5dd84cc888509646dd934cb44cdfd60912a0a025502aaa57ba63a1d75aff7。live-01a293b9-r4\role03b\ROLE03B-a9b5dd84.img。仅替换 ROLE03 中的 tcpm.ko，Build ID 480161bf5934e429c36a32caeffb575abcfb5a4a。受电切主机后在发起伙伴发现前核实际 USB 角色，避免与 DWC3 复位交错。内核、DTB、充电、QMP01 及其余模块保持原样，vendor_a PHOTO25、system_a MEDIA32 锁定。已核原机 A 槽 successful、三个分区按精确字节回读、USB 与已配对 TLS、17 项服务及双向各 128 MiB 数据校验。直连速率 High-Speed。2026-12-21 #03 同次启动两轮已验：供电坞正反两面均枚举 480 和 10000 Mbps 下游 Hub，DP 配置成功；先断电再拔坞，正反向回原电脑线均自动回连，adbd 713 未重启，EP0 双向正常，各轮双向 16 MiB 校验通过。见 live-verify.log。此项仅验回连，不证明直连 USB 3.x 或外屏实显。证据见 live-01a293b9-r4\role03b\flash-plan-b.md、write.log、boot-verify.log、stream-check.json 和 post-stable.log。

ROLE03B 回退件 boot_a 为 ROLE03，31670272 B，97b50ce67f5ec97e949012605185abab1c963d4ac13ed6c511eefc4aad4f5c40。live-01a293b9-r4\role03\ROLE03-97b50ce6.img。在 LED26 上只替换 tcpm.ko，Build ID 004854c2a0a82308ffac9bbb236a74aaca1c14fe。保留 PHOTO25 与 MEDIA32。首次 Fastboot 重启未见 ADB，机主反馈黑屏后按组合键进入 TWRP。TWRP 与 Android 回读三分区一致，正常重启后 A 槽 successful，双路与 17 项服务已核。首次黑屏原因未定。已有供电坞实测，机主确认不再反复响，但 QMP 进入 DP 时超时，断坞后 EP0out 未启用，有线未自动回连，常规重启恢复。见 live-01a293b9-r4\role03\flash-plan.md、recheck.log、android-after.log。

ROLE03 回退件 boot_a 为 LED26，31666176 B，3b01574305cb4ac1ed22db7727eb672518169d4f606aeebf551325d344da610a。native35-01a291a2-r3\torch26\LED26-3b015743.img。仅修正 BC12 设备树的闪光灯归属，内核、ramdisk、所有模块与充电策略不变。@4 错误子节点、重复探测及 overlay 警告已消失，@5 识别 18/04，默认关闭，上限 50mA。已验 A 槽成功、三分区回读、双路。见 native35-01a291a2-r3\torch26\write.log、flash-plan.md。CAM26 已处理该节点权限及手电筒状态通知。

LED26 回退件 boot_a 为 BC12，31666176 B，0fc4c1ba32792ffa33d4891443695cf35951000086938811f74514ea90a47ac6。native35-01a291a2-r3\BC12-0fc4c1ba.img。在 NET35 上仅更新 ACK Image.gz、tcpm.ko、qcom_pmic_tcpm.ko。保留 07 高电平 DTB、UG35、MEDIA32 和其余 104 个启动模块。已验 A 槽成功、三分区实际长度回读、双路、两个新模块 ID、画面正常、电脑冷启动识别 SDP 与 vivo USB-A 自动识别 DCP。证据见 native35-01a291a2-r3\attach-write.log 和 attach\manifest.json。不可用旧 10B、07 或 NET35 直接叠加新项目。回退前按现场状态复核本次 attach\flash-plan.md。

本次已验回退 boot_a 为 NET35，31662080 B，61f238193bbe1cc79618e0be8ce3675560b426c571d32387fc210d124be841ce。native35-01a291a2-r3\NET35-61f23819.img。仅更新 07 内的 ACK 内核，保留 DTB、ramdisk、全部 106 个启动模块和 UG35。实机 07 中断仍为 level。A 槽启动成功、三分区逐长度回读一致。证据见 native35-01a291a2-r3\net-write.log。

上一已验回退 boot_a 为 07-level，31657984 B，5a0f192a6936ac35b4cfdc439e9f6bae2b48b32bcd2cb52894e669456b0b75b0。build-01a291a2-r2\images\07-level-boot.img。在 10A 上只将内嵌 DTB 的 SPMI 父中断 PDC 1 恢复为原生高电平触发，内核和 ramdisk 不变。已回读、双路和 A 槽 successful。证据见 build-01a291a2-r2\07-write.log。后续基底保留高电平修复。旧 10B-boot.img 仍为边沿触发。

上一步 boot_a 10A，31657984 B，07dc014ee2128d94dd22d134a6a328d190b008d01cd1f3728cc949ae768515da。build-01a291a2-r2\images\10A-boot.img。原内核与 DTB 不变，仅换 qcom_pmic_tcpm.ko。Android 与 A 槽成功、启动模块 ID、三分区精确回读和 USB 电脑口通过，详见 build-01a291a2-r2\10A-实测.md。下列 QMP01 仍是原始回退基底。

仅供查证。实机当前状态需重新确认。以下 SHA-256 均按精确字节长度计算。

- boot_a QMP01，31657984 B，3a376b41672bd28a7bafb423257abe2fcdf22b0468c5a18b66cac09297e388e6。E:\TB371FC-Recovered-20261217\boot-qmp01-31657984.img
- vendor_a FS48，110534656 B，ab5ab0c527552939f5d7fb468c6e30685f53ce3672b3dd4caaf03832c1526066。handoff-20261219\fs48\vendor-fs48.img
- system_a MEDIA32，1330266112 B，c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf。E:\TB371FC-Recovered-20261217\system_a.img。作为 MEDIA32 回读基准。
- FS48 成果见 handoff-20261219\fs48\evidence\long-verify.txt。旧 RECOVERY.md 中写入步骤是历史记录，本次不重放。用户备份仅在台式机本机，不得上传或迁往共享目录。

开发时单变量、单分区。同机身份、物理直连、A 槽 active 和 successful、retry 至少 4、解锁、正常温度供电、至少 10% 和 3650mV，均须刷前实时核对。明示基底、新包、回退件的 SHA-256、大小、差异和可执行回退命令。本轮 #23 的 boot_a、vendor_a 由现场领取者核验后直接刷写和复测。boot_a 仅 bootloader Fastboot，is-userspace=no，容量 100663296 B，空打包和解包回核。vendor_a 仅同机 TWRP，在 tmpfs 按 32 MiB 分块续传，整包核对后写入，精确字节回读一致。上限 580661248 B，0 unlabeled。

复跑适用的完整门禁，核最终配置、DTB、固件、加载次序、模块 CRC 与 Build ID、ELF 依赖、16 KiB 对齐、VINTF、rc、权限与标签。4 KiB 仅限已核准的 26 个具体专有件和对应哈希。异常时保留 90 秒现场，先查实际回读再决定恢复动作。完成后确认启动成功、双路、各 HAL 和目标应用实际使用，保留失败日志和恢复证据。以本次实装计划和当前授权为准。
