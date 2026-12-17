# 2026-11-27 · TB371FC Linux 6.18 启动证据

设备为 `spinel / HA1YBASN / A 槽`，内核为 `6.18.64-tb371fc-diag`。本目录保存 v31–v34 的身份核对、刷写返回、时间线、载荷校验和、板级 DTB 和可用的完整第二阶段报告。`SHA256SUMS` 覆盖原始证据文件。

| 候选 | recovery 镜像 SHA256 | 观测 |
| --- | --- | --- |
| v31 | `f9a7571c1716df23c4a4f8d1ca8d23085ed53df89e5fbc99cc9ac5c6084bd8a1` | TLMM 禁用，八核在线，完整 CDC 报告 |
| v32 | `0844f986ca2e78d4394032169d141c8ab3ad3d657de29a7d8c4e8831ae68476c` | TLMM 启用并保留全部 GPIO，完整 CDC 报告 |
| v33 | `c9cca2305363f9cd22f3602b9362846515310a9812eb60c8df3bde0a0f342464` | 单独放开 GPIO180，完整 CDC 报告 |
| v34 | `9cc5e8c7dbd01c196dbd744c433f21bcf18f955f29823febec11a3f1456f1428` | 启用 UFS host/PHY，150 秒内无第二阶段 CDC，用户反馈日志后灰屏 |

v34 未取得 6.18 boot ID。设备随后由用户手动进入 Fastboot。详细边界与接续位置见 [交接记录](../../../docs/PORTING/22-2026-11-27-LINUX618-USB-HANDOFF.md)。

`qemu/input-v34-qtimer/` 保存从 v34 板树派生的模拟 DTB 和适配清单。`qemu/run-v34-ufs-empty/` 保存命令、结果和串口日志。QEMU 源码为 `6287cd9a41e5114de6cf3a4ac38b0fd85872ee06`，二进制 SHA256 为 `fe75f92c7fa97b23adbe64ee01455ca2930854fa28fc38ac664f50251826c796`。4.726493 秒进入 `/init`，UFS host/PHY、GCC 与 RPMh RSC 仍返回 `-517`，目标 UFS 链路仍待验证。模拟总线尚未附加 LUN。

大体积 Image、initramfs、recovery 镜像与源代码压缩包保存在本机 `artifacts/2026-11-27/`。构建命令引用这些本机输入，重建需取得对应载荷并核对校验和。
