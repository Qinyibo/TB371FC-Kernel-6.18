# test-093 · 只换 DTB（watchdog timeout-sec=20）

| 项 | 值 |
| --- | --- |
| 候选（Windows） | `outputs/tb371fc-linux618-android16/local-test-093-dtb-wdt20/tb371fc-android16-firststage.img` |
| 候选（WSL） | `/var/tmp/tb371fc-los23-local-20261128/local-test-093-dtb-wdt20/tb371fc-android16-firststage.img` |
| 大小 | 80,601,088 B |
| sha256 | `84652a80a00d4aab8610378e86400315feacc37722933d5690456353a4ff33d2` |
| 相对 090 fix3 的唯一改动 | `payload/board.dtb` → `630e24f367e2e526dcf1637eedfbbc6024d0246d45a3db7db44caaa4fe0e20e9`（113,161 B） |
| 未改 | `Image` `4cd21935…`、`initramfs.cpio.gz` `0f1c9c1f…`、`cmdline` `134b3956…`、vendor/TF 载荷 |

自检（解包产出镜像）：

| 核对 | 结果 |
| --- | --- |
| 镜像内 `payload/board.dtb` | `630e24f3…` ✅ |
| `fdtget -t x <readback>/soc@0/watchdog timeout-sec` | `14`（= 20 秒）✅ |
| 镜像内 `payload/Image` | `4cd21935…` ✅ |
| 内嵌 `image-list` | data `67bb43ee…` / system `6bcc3cc4…` / vendor `ea088ba9…` ✅ |
| 内嵌 `sd-samples` vendor | `2110dde3…` / `6331f390…` / `30e14955…` ✅ |
| 内嵌 Stage-2 `init` | `71364982…`（084 复合描述符，`bDeviceClass 0xef`）✅ |
| `cmdline` 内 `audit=0` | 0 命中 ✅ |

约束遵守：未改内核、未改 initramfs、未改 cmdline、未动 vendor/TF 载荷；未关闭看门狗、未动 nowayout；未接触设备。
