# 2026-11-27 · Linux 6.18 真机 USB 诊断交接

后续 v35 真机结果、v36 待测候选及当前执行约束见 [UFS PHY 隔离记录](23-2026-11-27-UFS-PHY-ISOLATION.md)。下文保留 v34 交接时的接续方案。

## 接续位置

- 当前已完成 v33 真机对照，GPIO180 单独放开后仍能取得完整 6.18 报告。设备为 `spinel / HA1YBASN / A 槽`，随后刷入启用 UFS host/PHY 的 v34，150 秒内未出现第二阶段 CDC，也未观察到新 R108 枚举。用户补充日志结束后灰屏，随后已手动进入 Fastboot。接续按用户最新要求先跑通 QEMU，再针对真机差异修复。
- v31 是当前可用的对照基线。A 槽刷入与设备身份在 `v31/preflight.txt`、`v31/flash.txt` 记录。观测器在主机 +27.881 秒发出一次交接触发，+69.613 秒看到 6.18 的 USB 序列字符串，+91.349 秒收齐报文。6.18 boot ID 为 `4fdf4ad5-6646-451f-8ab3-7d1176fd8e1c`。
- 工作区分支是 `collab/twrp-pstore-readback`，本次进度提交的基点为 `af173bd`。v17–v34 的脚本、验证文档和 QEMU 工具一并同步。v31–v34 关键原始证据已归档到 [共享证据目录](../../host-work/outputs-raw/tb371fc-linux618-v31-v34-20261127/README.md)，大体积镜像仍保存在本机忽略产物中。当天已核对项目上游与第一阶段 Issue，沿用当日结果。
- 本机对 `fastboot boot` 的既有实测返回为 `FAILED (remote: 'unknown command')`。真机测试沿用已授权的 `recovery_a` 流程，核对产品、序列号、A 槽、bootloader Fastboot 和分区大小。诊断 CDC 仅支持输出。用户已确认当前进入 bootloader Fastboot。按 2026-11-27 最新要求，先让候选在 QEMU 中执行到目标功能，再进入真机针对性修复，并记录模拟专用适配。真机仍以 USB 串口、boot ID 和屏幕记录归因。

## 已验证的边界

| 候选 | 单项变化与结果 |
| --- | --- |
| v28 | 最后一条可见日志是 `probe start: f100000.pinctrl`。随后回到 R108，boot ID 已变化，真机 TLMM 返回值未知。 |
| v29 | 仅移除 TLMM 的 `wakeup-parent`。QEMU 进入 `/init`，真机仍复位，USB 确认 R108 boot ID 变化。 |
| v30 | 在 v29 基础上仅禁用 `/soc@0/pinctrl@f100000`。QEMU 进入 `/init`，真机首次通过 CDC 返回完整二级报告。 |
| v31 | 沿用 v30 的 Image、DTB 和命令行，仅替换诊断 initramfs 的 `init`。真机收到 1,881 行完整报告，包含中断计数、延迟探测清单和 dmesg。 |

禁用 TLMM 让真机越过了此前的复位点。这个对照覆盖整个 TLMM 初始化及受它影响的设备，具体 GPIO、寄存器、IRQ 或依赖尚未定位。v25–v26 的 SPMI 父中断刷屏与复位来源也仍需分别确认。

v31–v33 的 UFS 分区表为空。内嵌配置已启用 `CONFIG_SCSI_UFS_QCOM=y` 和 `CONFIG_PHY_QCOM_QMP_UFS=y`，日志确认 UFS 核心及 Qualcomm 平台驱动的 initcall 返回 0。`ufshc@1d84000` 和 `phy@1d87000` 在 v31 DTB 均为 `disabled`，因此目前尚无 UFS host/link 枚举结论。v31 的延迟探测清单只列出音频 VA macro 和 LPASS LPI pinctrl 的时钟依赖。

## v32 · TLMM 全部 GPIO 保留对照

- 从 v29 的 DTB 派生，仅增加 `gpio-reserved-ranges = <0 181>`，重新启用 TLMM 并保留全部 GPIO。Image、命令行和诊断 initramfs 与 v31 逐字节相同。独立解包确认 DTB 仅含该属性差异，boot v2 SHA1 ID 核验通过。
- 真机身份为 `spinel / HA1YBASN / A 槽`，已刷入 `recovery_a`。主机 +27.995 秒发出一次交接触发，+69.749 秒打开第二阶段 CDC，+92.048 秒收齐完整报告。Linux `6.18.64-tb371fc-diag` 的 CPU 0–7 在线，boot ID 为 `35323252-6b8b-4f63-9ab4-34d9905ddb10`。
- GPIO117 的 pinctrl 请求返回 `-EINVAL`，符合所有 GPIO 均被保留的设置。UFS host 和 PHY 仍禁用。该结果把问题缩小到有效引脚及相关访问路径，具体 GPIO、MMIO 或 IRQ 根因仍待对照。
- Linux 6.18.64 的 `drivers/gpio/gpiolib.c` 注册时遍历有效 GPIO 并调用 `get_direction`，`drivers/pinctrl/qcom/pinctrl-msm.c` 的 `msm_gpio_get_direction()` 读取引脚控制寄存器。全保留设置跳过这些方向读取，也影响 GPIO/IRQ 有效性和后续消费者。源码与局部反汇编保存在 `artifacts/2026-11-27/v32/`。
- 镜像 `v32/tb371fc-r108-kexec-v32-tlmm-reserved.img` 的 SHA256 为 `0844f986ca2e78d4394032169d141c8ab3ad3d657de29a7d8c4e8831ae68476c`。身份、刷写、时间线和完整报文均位于 `artifacts/2026-11-27/v32/`。

## v33 · 单独放开 UFS_RESET

- v33 仅把 v32 的 `gpio-reserved-ranges` 从 `<0 181>` 改为 `<0 180>`，放开 GPIO180（UFS_RESET）。Image、命令行和 initramfs 均与 v32 相同，UFS host 和 PHY 仍禁用。
- 镜像 SHA256 为 `c9cca2305363f9cd22f3602b9362846515310a9812eb60c8df3bde0a0f342464`。boot v2 SHA1 ID 和逐属性 DTB 差异已核验。设备身份、A 槽及实体 bootloader 已核对，刷写 `recovery_a` 返回 `OKAY`。主机 +27.991 秒发出交接触发，+69.750 秒打开第二阶段 CDC，+92.090 秒收到完整报告。Linux `6.18.64-tb371fc-diag` 八核在线，boot ID 为 `faa41e55-65ad-47d2-aeeb-f6d4c19c92db`。证据保存在 `artifacts/2026-11-27/v33/`。
- GPIO180 的有效方向读取可以随 TLMM 注册一同通过。该候选尚未让 UFS 驱动申请和切换复位脚，复位输出路径需要 v34 实测。普通 GPIO 0–179 中的故障范围仍待定位。

## v34 · 启用 UFS host 和 PHY

- 从 v33 派生，仅把 `/soc@0/ufshc@1d84000` 和 `/soc@0/phy@1d87000` 的 `status` 设为 `okay`。GPIO0–179 仍保留，GPIO180 用作 UFS reset。Image、命令行及 initramfs 与 v33 逐字节相同。
- 已核对 Linux 6.18.64 的 `qcom,sc7180-ufshc.yaml`（包含 SM8250）、`qcom,ufs-common.yaml`、QMP UFS PHY binding 和 `ufs-qcom.c`。DTB 中 host 的八路时钟、PHY 的三路时钟、互连、reset、GDSC 和五路供电均存在，复位脚为 TLMM GPIO180 active-low。原始供电来源见存档走线证据。上述为属性核对，完整 schema 校验尚未执行。
- 镜像 `v34/tb371fc-r108-kexec-v34-ufs-enabled.img` 的 SHA256 为 `9cc5e8c7dbd01c196dbd744c433f21bcf18f955f29823febec11a3f1456f1428`。身份、槽位、分区大小与封装已核验，刷写返回 `OKAY`。主机 +27.970 秒发出交接触发，+68.388 秒 R108 CDC 断开，150.061 秒观察窗口结束时仍无完整第二阶段报告，窗口内也未见新 R108 枚举。该次无 6.18 boot ID，当前证据无法确定具体停点或是否复位。全部证据位于 `artifacts/2026-11-27/v34/`。

## 从哪里开始

1. 先补齐 v34 板级 DTB 在 QEMU 下的依赖，确认 UFS host/PHY probe、link 与模拟 LUN 枚举。当前进入 `/init` 的运行中，两个 UFS 节点均返回 `-517`，GCC 与 RPMh RSC 也延迟探测，尚未覆盖目标路径。PHY 驱动把 host reset 的获取延迟到 power-on，拆分节点时需据实际执行路径设计对照。
2. TLMM 方向沿 v32/v33 的保留范围继续定位 GPIO0–179，后续候选只改变范围或诊断位置。普通 GPIO 的方向读取及其 IRQ/消费者路径仍需要区分。真机在 CDC 枚举前复位时，记录新 R108 boot ID 和复位时序。
3. UFS 验收先看 host/PHY probe、link 和分区枚举。诊断 initramfs 当前只报告 `/proc/partitions` 与 dmesg，根文件系统位于内存。

## 复现与文件索引

| 用途 | 本机位置 |
| --- | --- |
| 精确镜像与哈希 | `artifacts/2026-11-27/v31/tb371fc-r108-kexec-v31-full-report.img`，SHA256 `f9a7571c1716df23c4a4f8d1ca8d23085ed53df89e5fbc99cc9ac5c6084bd8a1` |
| 扩展报告 | `artifacts/2026-11-27/v31/v31-second-stage-report.txt`，SHA256 `a8c13fb007c77a595edaea904e9f228ddc4dafec06cdd2a8424f425268321fde` |
| 真机证据 | `artifacts/2026-11-27/v31/{v31-timeline.txt,v31-cdc-acm.log,v31-usb-last.txt,preflight.txt,flash.txt}` |
| 重打包与核验 | `artifacts/2026-11-27/v31/build-command.txt`，从仓库根目录运行。重建时把 `--output` 改成新路径。二级载荷校验和在 `v31/readback/SHA256SUMS`。 |
| QEMU 基线 | `~/.cache/tb371fc-qemu-6287cd9/build-native/qemu-system-aarch64`，源码 `6287cd9a41e5114de6cf3a4ac38b0fd85872ee06`。详细适配与覆盖范围见 [QEMU 与真机对照](21-2026-11-27-QEMU-TB371FC.md)。 |

v28–v31 的历史 QEMU 输入、输出与命令详见文档 21。v34 的新增模拟结果见下节。后续执行 QEMU 优先流程。

真机观察脚本 `v34/observe.py` 会从 Fastboot 重启 recovery、发送一次触发并读取到 `TB371FC-LINUX618-DIAG END`。需要复验时，先把脚本复制到新的运行目录，以免覆盖原始记录。候选仍在输出诊断 CDC 的情况下，可从现有串口继续接收周期性报告。

## v34 · QEMU 复现与当前依赖缺口

- 使用 v34 独立解包的 Image、板级 DTB 和 initramfs。模拟副本沿用文档 21 的 `/timer` 三项适配、PDC/RPMh/LLCC/SMEM 参考模型，以及略过 TSENS、qcom_stats 的命令行。运行记录在 `artifacts/2026-11-27/qemu/run-v34-ufs-empty/`，输入与适配清单在 `qemu/input-v34-qtimer/provenance.json`。
- 该次 4.726493 秒打印进入原 `/init`，25 秒观察期间未见 panic。UFS host 与 PHY 的多次 probe 均返回 `-517`，GCC 和 RPMh RSC 仍延迟探测。普通串口尚未注册，无法由 `/dev/console` 输出扩展报告。当前模拟总线尚未附加 LUN。
- 接续先定位依赖，再附加独立合成 LUN，检查 host/PHY 成功返回、链路与块设备枚举。当前 QEMU 结果尚不足以定位真机灰屏原因。v35 尚未构建或刷写。
