# A17 增量补丁索引（2026-12-18 至 2026-12-22）

本目录是 2026-12-18 之后在本地（Codex/ChatGPT 主机 + Google Antigravity/Gemini 会话 + `E:\TB371FC-Repair-1219` 工作根）产生或汇总的补丁归档。与公开仓库 `android-17` 既有 `patches/` 完全相同的文件已自动去重，不在此重复。完整来源与哈希见 `../INDEX.csv`。

## 01-fs48-f2fs · FS48 · F2FS 挂载前检查（对应私有仓 exp/a17-qpr2-batch3 提交 c5756ff）

共 1 个文件。

| 文件 | 来源 | 字节 |
| --- | --- | ---: |
| `FS48.patch` | `E:handoff-20261219/fs48/FS48.patch` | 1789 |

## 02-display-hdr-audio-video · 显示 / HDR / GPU / 合成器（AB30、DSPP GC/Gamma、8bpc dither、HWC02–04、Mesa Turnip P010、EGL 10 位、SF 虚拟显示、Soong bitness）

共 34 个文件。

| 文件 | 来源 | 字节 |
| --- | --- | ---: |
| `0001-dpu-linear-ab30.patch` | `E:live-1221-01a2965a-r6/ab30/0001-dpu-linear-ab30.patch` | 482 |
| `0001-dpu-mixer-dspp.patch` | `E:live-1221-01a2965a-r6/gc/0001-dpu-mixer-dspp.patch` | 1649 |
| `0001-drm-msm-dpu-enable-8bpc-pingpong-dither.patch` | `E:native-stage1/patches/0001-drm-msm-dpu-enable-8bpc-pingpong-dither.patch` | 1444 |
| `0001-mesa-util-use-f-dupfd-query.patch` | `E:live-1221-fc-r5/gpu17/mesa/0001-mesa-util-use-f-dupfd-query.patch` | 1083 |
| `0001-package-bitness.patch` | `E:live-1221-01a2965a-r6/patches/soong/0001-package-bitness.patch` | 1906 |
| `0002-dpu-sm8250-gamma.patch` | `E:live-1221-01a2965a-r6/gc/0002-dpu-sm8250-gamma.patch` | 8535 |
| `0002-drm-panel-nt36523-add-tb371fc-variants.patch` | `E:build-01a291a2-r2/board/patches/display/0002-drm-panel-nt36523-add-tb371fc-variants.patch` | 14648 |
| `0002-isa-order.patch` | `E:live-1221-01a2965a-r6/patches/mesa/0002-isa-order.patch` | 540 |
| `0002-mesa-25.2.8-platform-android-rgba1010102.patch` | `E:live-1221-fc-r5/gpu17/mesa/0002-mesa-25.2.8-platform-android-rgba1010102.patch` | 613 |
| `0002-platform-android-add-rgba1010102-visual.patch` | `E:live-1221-fc-r5/gpu17/mesa/0002-platform-android-add-rgba1010102-visual.patch` | 631 |
| `0003-drm-msm-dsi-add-tb371fc-phy.patch` | `E:build-01a291a2-r2/board/patches/display/0003-drm-msm-dsi-add-tb371fc-phy.patch` | 3281 |
| `0003-turnip-p010.patch` | `E:live-1221-01a2965a-r6/patches/mesa/0003-turnip-p010.patch` | 7731 |
| `0005-backlight-ktz8866-add-tb371fc-pair.patch` | `E:build-01a291a2-r2/board/patches/display/0005-backlight-ktz8866-add-tb371fc-pair.patch` | 7564 |
| `0005-mmc-sdhci-msm-sequence-optional-sd-redriver.patch` | `E:build-01a291a2-r2/board/patches/platform/0005-mmc-sdhci-msm-sequence-optional-sd-redriver.patch` | 2938 |
| `0006-input-nt36523-skip-probe-fw-update-when-panel-follower.patch` | `E:build-01a291a2-r2/board/patches/ack-61865/0006-input-nt36523-skip-probe-fw-update-when-panel-follower.patch` | 1776 |
| `0007-backlight-ktz8866-preserve-android-interface.patch` | `E:build-01a291a2-r2/board/patches/display/0007-backlight-ktz8866-preserve-android-interface.patch` | 2054 |
| `0007-drm-msm-dpu-round-up-compressed-dsi-width.patch` | `E:build-01a291a2-r2/board/patches/display/0007-drm-msm-dpu-round-up-compressed-dsi-width.patch` | 829 |
| `0008-backlight-ktz8866-skip-unchanged-brightness.patch` | `E:build-01a291a2-r2/board/patches/display/0008-backlight-ktz8866-skip-unchanged-brightness.patch` | 1509 |
| `01-dpu.patch` | `E:native35-01a291a2-r3/01-dpu.patch` | 2484 |
| `03-dsi.patch` | `E:native35-01a291a2-r3/03-dsi.patch` | 1144 |
| `bitness.patch` | `W:bitness.patch` | 554 |
| `display.patch` | `E:build-01a291a2-r2/compare/59177f6c48/c17/patches/base/display.patch` | 64720 |
| `dither-8bpc.patch` | `A:dither-8bpc.patch` | 512 |
| `hdr10p-v4l2-codec2-2.patch` | `E:live-1221-01a2965a-r6/v06b/hdr10p-v4l2-codec2.patch` | 10362 |
| `hdr10p-v4l2-codec2.patch` | `E:live-1221-01a2965a-r6/v06/hdr10p-v4l2-codec2.patch` | 10358 |
| `hwc-full.patch` | `W:hwc-full.patch` | 7286 |
| `hwc02-mixed-hdr.patch` | `A:hwc02-mixed-hdr.patch` | 811 |
| `hwc03-internal-hdr-caps.patch` | `A:hwc03-internal-hdr-caps.patch` | 1300 |
| `hwc04-internal-hdr-modes.patch` | `A:hwc04-internal-hdr-modes.patch` | 949 |
| `libgui-wb-hdr-metadata.patch` | `E:live-1221-01a2965a-r6/sys-hdr10p/libgui-wb-hdr-metadata.patch` | 818 |
| `sf-tests-only.patch` | `W:sf-tests-only.patch` | 1709 |
| `sf.patch` | `E:live-1221-01a2965a-r6/sf.patch` | 2987 |
| `st2094-40-system.patch` | `E:live-1221-01a2965a-r6/sys-hdr10p/st2094-40-system.patch` | 36592 |
| `target.patch` | `E:live-1221-01a2965a-r6/target.patch` | 5316 |

## 03-media-venus-hevc · 媒体 · Venus / Codec2 / HEVC 硬编 / V4L2 解码器生命周期（V06/V11/V17/V18/V20）

共 9 个文件。

| 文件 | 来源 | 字节 |
| --- | --- | ---: |
| `0017-media-venus-decoder-session-csd.patch` | `E:build-01a291a2-r2/venus/patches/ack-61865/0017-media-venus-decoder-session-csd.patch` | 7505 |
| `0018-media-venus-streaming-lifecycle.patch` | `E:build-01a291a2-r2/venus/patches/ack-61865/0018-media-venus-streaming-lifecycle.patch` | 5404 |
| `0020-media-venus-preserve-decoded-visible-rectangle.patch` | `E:build-01a291a2-r2/venus/patches/ack-61865/0020-media-venus-preserve-decoded-visible-rectangle.patch` | 1659 |
| `0021-media-venus-release-unattached-decoder-sessions.patch` | `E:build-01a291a2-r2/venus/patches/ack-61865/0021-media-venus-release-unattached-decoder-sessions.patch` | 2999 |
| `hevc-main.patch` | `E:incoming-desktop/20261219-195514/capture-text/TB371FC-20261215-P0/P1V05/source/hevc-main.patch` | 24474 |
| `v11-hevc-enc-and-v20.patch` | `E:live-1221-01a2965a-r6/v11-hevc-enc/v11-hevc-enc-and-v20.patch` | 36207 |
| `v17-csd.patch` | `E:live-1221-01a2965a-w08/v17-csd/v17-csd.patch` | 6929 |
| `v18-csd.patch` | `E:live-1221-01a2965a-w08/v18-csd/v18-csd.patch` | 7108 |
| `v20-v4l2encoder-safe-teardown.patch` | `E:live-1221-01a2965a-r6/v20-codec2/v20-v4l2encoder-safe-teardown.patch` | 1366 |

## 04-audio · 音频 · JamesDSP 原生 AIDL 音效挂载（postproc / 扬声器 devicePort）

共 1 个文件。

| 文件 | 来源 | 字节 |
| --- | --- | ---: |
| `jdsp-v16-postproc.patch` | `A:jdsp-v16-postproc.patch` | 1132 |

## 05-wifi-wake-wowlan · Wi-Fi · ath11k 硬件唤醒、wakeup-source DTS、WoWLAN 默认配置（W01 / W02 / V12）

共 6 个文件。

| 文件 | 来源 | 字节 |
| --- | --- | ---: |
| `0000-retain-wr01.patch` | `E:live-1221-01a2965a-w08/w01/0000-retain-wr01.patch` | 1359 |
| `0001-ath11k-wake-2.patch` | `E:live-1221-01a2965a-w08/w02/0001-ath11k-wake.patch` | 2555 |
| `0001-ath11k-wake-w02.patch` | `A:w02/0001-ath11k-wake-w02.patch` | 2503 |
| `0001-ath11k-wake.patch` | `E:live-1221-01a2965a-w08/w01/0001-ath11k-wake.patch` | 1876 |
| `0002-wakeup-source-binding.patch` | `E:live-1221-01a2965a-w08/w01/0002-wakeup-source-binding.patch` | 300 |
| `0003-tb371fc-wowlan.patch` | `E:live-1221-01a2965a-w08/v12e/0003-tb371fc-wowlan.patch` | 651 |

## 06-usb-charge-tcpm · USB / 充电 / TCPM / BC12 / PPS / 网络共享（ROLE03、07、10A/10B/10C、35、DWC3、PS5169、FSA4480、HDMI DP）

共 24 个文件。

| 文件 | 来源 | 字节 |
| --- | --- | ---: |
| `0001-tcpm-defer-partner-binding.patch` | `E:live-01a293b9-r4/role03/0001-tcpm-defer-partner-binding.patch` | 549 |
| `0002-tcpm-check-dr-swap.patch` | `E:live-01a293b9-r4/role03/0002-tcpm-check-dr-swap.patch` | 1436 |
| `0003-tcpm-host-before-discovery.patch` | `E:live-01a293b9-r4/role03b/0003-tcpm-host-before-discovery.patch` | 1925 |
| `0005-usb-typec-stage-ps5169-redriver-driver.patch` | `E:build-01a291a2-r2/board/patches/peripherals/0005-usb-typec-stage-ps5169-redriver-driver.patch` | 18188 |
| `0006-usb-typec-ps5169-propagate-i2c-errors.patch` | `E:build-01a291a2-r2/board/patches/peripherals/0006-usb-typec-ps5169-propagate-i2c-errors.patch` | 9366 |
| `0012-fsa4480-propagate-route-errors.patch` | `E:incoming-desktop/20261219-195514/capture-text/TB371FC-20261215-P0/USB3/DockWR02/proof/dp/0012-fsa4480-propagate-route-errors.patch` | 7033 |
| `0014-tcpm-contract.patch` | `E:review-01a28ecc/0014-tcpm-contract.patch` | 2383 |
| `0017-pps-remove-dead-i2c-fallback.patch` | `E:live-1221-01a2965a-w08/pps10c/0017-pps-remove-dead-i2c-fallback.patch` | 1274 |
| `07-level.patch` | `E:build-01a291a2-r2/07-level.patch` | 470 |
| `10A-after-0012.patch` | `E:build-01a291a2-r2/10A-after-0012.patch` | 451 |
| `10B-after-0014.patch` | `E:build-01a291a2-r2/10B-after-0014.patch` | 2382 |
| `10B-verify-aicl.patch` | `E:build-01a291a2-r2/10B-verify-aicl.patch` | 2992 |
| `47-inputdispatcher-stale-device-dedupe.patch` | `E:incoming-desktop/20261219-195514/capture-text/TB371FC-20261216-OpenCode/47-input/47-inputdispatcher-stale-device-dedupe.patch` | 2614 |
| `dwc3-ep0-diagnostic.patch` | `E:incoming-desktop/20261219-195514/capture-text/TB371FC-20261216-OpenCode/03-dwc3/dwc3-ep0-diagnostic.patch` | 1583 |
| `ep0pack-dwc3.patch` | `E:handoff-20261219/review-1216/ep0pack-dwc3.patch` | 276 |
| `net35-gre.patch` | `E:build-01a291a2-r2/net35-gre.patch` | 3220 |
| `net35-original-dpu.patch` | `E:build-01a291a2-r2/net35-original-dpu.patch` | 1299 |
| `net35.config.diff` | `E:build-01a291a2-r2/net35.config.diff` | 732 |
| `pps-skip-hw-when-disabled-v2.patch` | `E:incoming-desktop/20261219-195514/capture-text/TB371FC-20261216-OpenCode/10-charge/pps-skip-hw-when-disabled-v2.patch` | 5765 |
| `pps-skip-hw-when-disabled.patch` | `E:incoming-desktop/20261219-195514/capture-text/TB371FC-20261216-OpenCode/10-charge/pps-skip-hw-when-disabled.patch` | 1955 |
| `ug03-with-policy.patch` | `E:incoming-desktop/20261219-195514/capture-text/TB371FC-20261215-P0/USB3/DockWR02/proof/ug03-with-policy.patch` | 8855 |
| `usb.patch` | `E:build-01a291a2-r2/compare/59177f6c48/c17/patches/base/usb.patch` | 32899 |
| `usb35-official.patch` | `E:review-01a28ecc/usb35-official.patch` | 15690 |
| `usb35-rebind.patch` | `E:review-01a28ecc/usb35-rebind.patch` | 1626 |

## 07-systemui-shade47 · SystemUI · 通知栏下拉与残留指针 #47（S04-SHADE47、AIDL 对齐、框架 InputDispatcher 补丁）

共 25 个文件。

| 文件 | 来源 | 字节 |
| --- | --- | ---: |
| `00-board-align-aidl-build.patch` | `E:live-1221-fc-r5/shade47/00-board-align-aidl-build.patch` | 648 |
| `00-match-installed-resource-product.patch` | `E:live-1221-fc-r5/shade47/00-match-installed-resource-product.patch` | 311 |
| `00-systemui-only-disable-sample-install.patch` | `E:live-1221-fc-r5/shade47/00-systemui-only-disable-sample-install.patch` | 304 |
| `00-systemui-only-no-vendor-packaging.patch` | `E:live-1221-fc-r5/shade47/00-systemui-only-no-vendor-packaging.patch` | 342 |
| `0001-SystemUI-scope-shade-actions.patch` | `E:live-01a293b9-r4/shade47/0001-SystemUI-scope-shade-actions.patch` | 6688 |
| `01-display-combine.patch` | `E:live-1221-fc-r5/shade47/01-display-combine.patch` | 613 |
| `01-display-tests.patch` | `E:live-1221-fc-r5/shade47/01-display-tests.patch` | 3492 |
| `02-idle-scene.patch` | `E:live-1221-fc-r5/shade47/02-idle-scene.patch` | 1005 |
| `03-debug-trace-only.patch` | `E:live-1221-fc-r5/shade47/03-debug-trace-only.patch` | 12457 |
| `04-touch-log-mask.patch` | `E:live-1221-fc-r5/shade47/04-touch-log-mask.patch` | 443 |
| `05-06b-07-tests-together.patch` | `E:live-1221-fc-r5/shade47/05-06b-07-tests-together.patch` | 9394 |
| `05-forward-pointer-membership.patch` | `E:live-1221-fc-r5/shade47/05-forward-pointer-membership.patch` | 1731 |
| `05-forward-pointer-tests.patch` | `E:live-1221-fc-r5/shade47/05-forward-pointer-tests.patch` | 4830 |
| `06-after-05.patch` | `E:live-1221-fc-r5/shade47/06-after-05.patch` | 4850 |
| `06-end-interrupted-shade-drag.patch` | `E:live-1221-fc-r5/shade47/06-end-interrupted-shade-drag.patch` | 4653 |
| `06-end-interrupted-tests.patch` | `E:live-1221-fc-r5/shade47/06-end-interrupted-tests.patch` | 2301 |
| `06-tests-after-05.patch` | `E:live-1221-fc-r5/shade47/06-tests-after-05.patch` | 2301 |
| `06b-after-05.patch` | `E:live-1221-fc-r5/shade47/06b-after-05.patch` | 5255 |
| `06b-end-interrupted-shade-drag.patch` | `E:live-1221-fc-r5/shade47/06b-end-interrupted-shade-drag.patch` | 4983 |
| `07-after-05-06b.patch` | `E:live-1221-fc-r5/shade47/07-after-05-06b.patch` | 1985 |
| `07-count-only-finger-travel-tests.patch` | `E:live-1221-fc-r5/shade47/07-count-only-finger-travel-tests.patch` | 1826 |
| `07-count-only-finger-travel.patch` | `E:live-1221-fc-r5/shade47/07-count-only-finger-travel.patch` | 1753 |
| `diagnostics-only.patch` | `E:live-01a293b9-r4/shade47/diagnostics-only.patch` | 7785 |
| `r5-ui-scope-2.patch` | `E:live-01a293b9-r4/shade47/native-build/r5-ui-scope-2.patch` | 646 |
| `r5-ui-scope-3.patch` | `E:live-01a293b9-r4/shade47/native-build/r5-ui-scope-3.patch` | 957 |

## 08-kernel-hang-diag · 内核 · 重启黑屏挂死诊断内核补丁（W03–W07：qcom-wdt、DPU KMS）

共 5 个文件。

| 文件 | 来源 | 字节 |
| --- | --- | ---: |
| `dpu-kms-w06-fix.patch` | `E:live-1221-01a2965a-w08/hang-diag/w06-build/dpu-kms-w06-fix.patch` | 4062 |
| `dpu-kms-w07-clean.patch` | `E:live-1221-01a2965a-w08/hang-diag/w07-build/dpu-kms-w07-clean.patch` | 4373 |
| `qcom-wdt-arm-at-probe.patch` | `E:live-1221-01a2965a-w08/hang-diag/w03-build/qcom-wdt-arm-at-probe.patch` | 1049 |
| `qcom-wdt-w04-dump.patch` | `E:live-1221-01a2965a-w08/hang-diag/w04-build/qcom-wdt-w04-dump.patch` | 3667 |
| `qcom-wdt-w05-kth.patch` | `E:live-1221-01a2965a-w08/hang-diag/w05-build/qcom-wdt-w05-kth.patch` | 3720 |

## 09-native-drivers-camera · 原生驱动与相机/闪光灯/充电附着（NE35 内核、26-provider、BC12 attach 等）

共 3 个文件。

| 文件 | 来源 | 字节 |
| --- | --- | ---: |
| `02-scm.patch` | `E:native35-01a291a2-r3/02-scm.patch` | 1505 |
| `26-provider.patch` | `E:native35-01a291a2-r3/cam26/26-provider.patch` | 12835 |
| `bc12-attach.patch` | `E:native35-01a291a2-r3/attach/bc12-attach.patch` | 14167 |

## 99-other · 其他补充与参考补丁（评审轮、旧板级补丁、C17 对照充电补丁、QMP/HDMI/PPS 反馈、性能表、TU01/TU03 等）

共 46 个文件。

| 文件 | 来源 | 字节 |
| --- | --- | ---: |
| `0001-hid-i2c-add-optional-wake-gpio.patch` | `E:build-01a291a2-r2/board/patches/peripherals/0001-hid-i2c-add-optional-wake-gpio.patch` | 2509 |
| `0001-input-tb371fc-port-hardened-novatek-spi-to-linux618.patch` | `E:build-01a291a2-r2/board/patches/touch/0001-input-tb371fc-port-hardened-novatek-spi-to-linux618.patch` | 103899 |
| `0001-pd-only.patch` | `E:build-01a291a2-r2/compare/59177f6c48/c17/charging/0001-pd-only.patch` | 27244 |
| `0002-enforce-icl.patch` | `E:build-01a291a2-r2/compare/59177f6c48/c17/charging/0002-enforce-icl.patch` | 5509 |
| `0002-input-nt36523-bound-spi-transfers.patch` | `E:build-01a291a2-r2/board/patches/touch/0002-input-nt36523-bound-spi-transfers.patch` | 1436 |
| `0002-mm-port-memfd-ashmem-shim.patch` | `E:build-01a291a2-r2/board/patches/ack-61865/0002-mm-port-memfd-ashmem-shim.patch` | 10355 |
| `0002-typec-pm8150b-cc-detach.patch` | `E:build-01a291a2-r2/board/aosp17/kernel/power/0002-typec-pm8150b-cc-detach.patch` | 966 |
| `0003-power-supply-mm8013-recognize-tb371fc-pack-id.patch` | `E:build-01a291a2-r2/board/patches/peripherals/0003-power-supply-mm8013-recognize-tb371fc-pack-id.patch` | 1110 |
| `0003-qc-safe.patch` | `E:build-01a291a2-r2/compare/59177f6c48/c17/charging/0003-qc-safe.patch` | 8155 |
| `0003-scsi-ufs-qcom-deassert-tb371fc-device-reset-at-probe.patch` | `E:build-01a291a2-r2/board/patches/diagnostic/0003-scsi-ufs-qcom-deassert-tb371fc-device-reset-at-probe.patch` | 1398 |
| `0011-detach.patch` | `E:review-01a28ecc/0011-detach.patch` | 697 |
| `0012-default-rp.patch` | `E:review-01a28ecc/0012-default-rp.patch` | 3362 |
| `0013-pd-rx.patch` | `E:review-01a28ecc/0013-pd-rx.patch` | 2954 |
| `0014-drm-msm-dpu-raise-sm8250-max-bw-high-for-144hz.patch` | `E:build-01a291a2-r2/board/patches/tb371fc/0014-drm-msm-dpu-raise-sm8250-max-bw-high-for-144hz.patch` | 1339 |
| `0014-qcom-scm-export-qseecom-compat-helpers.patch` | `E:build-01a291a2-r2/board/patches/kernel/0014-qcom-scm-export-qseecom-compat-helpers.patch` | 2902 |
| `0015-fixed-5v.patch` | `E:review-01a28ecc/0015-fixed-5v.patch` | 4516 |
| `0016-pps-init-rollback.patch` | `E:review-01a291a2/0016-pps-init-rollback.patch` | 4340 |
| `16-board-reference.patch` | `E:live-1221-fc-r5/perf/16-board-reference.patch` | 532 |
| `16-live-table.patch` | `E:live-1221-fc-r5/perf/16-live-table.patch` | 467 |
| `19-source.patch` | `E:review-01a28ecc/19-source.patch` | 714 |
| `19-xml.patch` | `E:review-01a28ecc/19-xml.patch` | 558 |
| `25-focus.patch` | `E:native35-01a291a2-r3/photo26/25-focus.patch` | 13170 |
| `26-dts.diff` | `E:native35-01a291a2-r3/torch26/26-dts.diff` | 1167 |
| `26-photo.patch` | `E:native35-01a291a2-r3/photo26/26-photo.patch` | 18669 |
| `36-after-v2.patch` | `E:review-01a291a2/36-after-v2.patch` | 3297 |
| `36-pm.patch` | `E:review-01a291a2/36-pm.patch` | 4139 |
| `36-v2.patch` | `E:review-01a291a2/36-v2.patch` | 2266 |
| `change.patch` | `W:mixed/change.patch` | 1916 |
| `dp-ctrl-retrain-rollback-v2.patch` | `E:incoming-desktop/20261219-195514/capture-text/TB371FC-20261216-OpenCode/36-hdmi/dp-ctrl-retrain-rollback-v2.patch` | 2346 |
| `dp-ctrl-retrain-rollback.patch` | `E:incoming-desktop/20261219-195514/capture-text/TB371FC-20261216-OpenCode/36-hdmi/dp-ctrl-retrain-rollback.patch` | 1929 |
| `gc-all.patch` | `W:ack/gc-all.patch` | 10090 |
| `hwui-01-reset-reused-frame-info.patch` | `E:live-1221-fc-r5/perf/hwui-01-reset-reused-frame-info.patch` | 1743 |
| `integration.patch` | `E:build-01a291a2-r2/compare/59177f6c48/c17/patches/base/integration.patch` | 516 |
| `main-lf.patch` | `E:review-01a291a2/host19/main-lf.patch` | 24019 |
| `pnoapply-add-wifi.patch` | `E:handoff-20261219/review-1216/pnoapply-add-wifi.patch` | 380 |
| `pps-feedback.patch` | `E:incoming-desktop/20261219-195514/capture-text/TB371FC-20261215-P0/PPS-Feedback01/pps-feedback.patch` | 7423 |
| `qmp-force-init.patch` | `E:handoff-20261219/review-1216/qmp-force-init.patch` | 459 |
| `qmp-return-count.patch` | `E:incoming-desktop/20261219-195514/capture-text/TB371FC-20261216-OpenCode/04-qmp/qmp-return-count.patch` | 4881 |
| `qseecom.patch` | `E:build-01a291a2-r2/compare/59177f6c48/c17/patches/base/qseecom.patch` | 37227 |
| `regression.patch` | `W:regression.patch` | 1352 |
| `scheduler.patch` | `E:build-01a291a2-r2/compare/59177f6c48/c17/patches/base/scheduler.patch` | 13723 |
| `test-only-launch-phase.patch` | `E:live-1221-fc-r5/startup/test-only-launch-phase.patch` | 3266 |
| `tu01.patch` | `W:tu01.patch` | 5276 |
| `tu03.patch` | `W:tu03.patch` | 8271 |
| `ug03-rndis.patch` | `E:review-01a28ecc/ug03-rndis.patch` | 7445 |
| `wifi-recovery.patch` | `E:handoff-20261219/review-1216/wifi-recovery.patch` | 1919 |
