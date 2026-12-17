# test-094 · qcom-wdt 钳制 20 s + 重打 recovery

| 项 | 值 |
| --- | --- |
| **新 Image** | `/var/tmp/tb371fc-los23-local-20261128/kernel-memfd-ashmem-r1/out-094/arch/arm64/boot/Image` |
| Image 大小 / sha256 | **48,101,384 B / `b735e5d7a27ef6d0df12a758a01437f117e0729984bd7526bfeca8c3dfa60d1b`** |
| 内核版本串 | `6.18.64-tb371fc-android16-firststage` |
| 源码改动 | `drivers/watchdog/qcom-wdt.c`（sha256 `aedb85b520d15a43c4e22b65ed07ad0c26a19c8e3cff7a32e95b66d9f0c1470d`） |
| 补丁位置 | 注释 `test-094` 在 **第 112 行**；钳制在 **第 119–120 行**（`if (timeout > 20) timeout = 20;`） |
| `qcom_wdt_start()` | **未改**：BITE = `wdd->timeout`，BARK = `timeout - pretimeout`（pretimeout 仍 1 s） |
| nowayout | 未动 |

| 项 | 值 |
| --- | --- |
| **recovery（Windows）** | `outputs/tb371fc-linux618-android16/local-test-094-wdt-clamp/tb371fc-android16-firststage.img` |
| **recovery（WSL）** | `/var/tmp/tb371fc-los23-local-20261128/local-test-094-wdt-clamp/tb371fc-android16-firststage.img` |
| recovery 大小 / sha256 | **80,605,184 B / `1035636e34fac52662bb5b7b808b69d846514cf8491ddcdbe523b5c60fd83c3c`** |

自检（从产出的 recovery 解包）：

| 核对 | 结果 |
| --- | --- |
| `payload/Image` | `b735e5d7a27ef6d0df12a758a01437f117e0729984bd7526bfeca8c3dfa60d1b` ✅ |
| `payload/board.dtb` | `630e24f367e2e526dcf1637eedfbbc6024d0246d45a3db7db44caaa4fe0e20e9` ✅ |
| `fdtget -t x … /soc@0/watchdog timeout-sec` | `14`（= 20 s，双保险仍在）✅ |
| `payload/initramfs.cpio.gz` | `0f1c9c1f0ed45c7d108701b58d7fa11cfec004087aa629d7734e2eef3b9f66a8`（未改）✅ |
| `payload/cmdline` | `134b3956728a0d1d79e17d8ee3e52b699657a52fde688e49668bf4e6e8bbc20f`，`audit=0` 0 命中 ✅ |
| 内嵌 `image-list` | data `67bb43ee…` / system `6bcc3cc4…` / vendor `ea088ba9…` ✅ |
| 内嵌 `sd-samples` vendor | `2110dde3…` / `6331f390…` / `30e14955…` ✅ |
| 内嵌 Stage-2 `init` | `7136498290017016279be049b6241d2ec2e8d1a6a94016bea768b33df54f6a3c`，`bDeviceClass 0xef` ✅ |

同批模块（源码未变，字节与 090/093 相同）：`sdhci-msm.ko` `ad7ff8c8…`、`tb371fc-ktz8866.ko` `790964f0…`、`panel-novatek-nt36523.ko` `f59be757…`。

回退：删掉 `qcom_wdt_set_timeout()` 里 `test-094` 注释块 + 两行钳制即恢复原行为。
