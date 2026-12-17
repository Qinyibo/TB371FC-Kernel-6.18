# 263 · 在 start_kernel 前测量普通启动进度

2026-12-05，北京时间。测试机 <DEVICE-SERIAL>，A 槽，以同机 261 的单份原厂 DTB 普通镜像及 240 的 recovery 阳性镜像为对照。将现有 0/4 秒物理计数器标记从 `primary_entry` 移到 `__primary_switched` 末尾，紧接 `finalise_el2` 返回和栈恢复，紧邻 `start_kernel`。代码仍有轮询上限，仅使用临时寄存器，不改存储或平台寄存器。应用源码补丁的文本与实际参与构建的源码一致。[计时补丁](../../patches/diagnostic/0009-arm64-tb371fc-start-kernel-timing.patch)

两份 ACK 6.18.65 的 `.config`、`System.map` 和 `Module.symvers` 逐字节相同。完整重链接的 Image 除指令之外还因编译时间和 build ID 出现差异，最终四秒镜像仅从独立编译结果复制对应的已核对指令，保留零秒镜像的其余字节。最终 Image 仅在偏移 `0x2569744` 处由 `0c` 变为 `8c`；仅作诊断。Recovery 使用同一已验证的原始 ACK DTB 和 ramdisk，普通组保持 261 的原厂第一份 DTB、ramdisk 与其他头字段。

| 本机目录 `D:/capture/test-263-start-kernel-marker/` | SHA-256 |
| --- | --- |
| `test-263-normal-0.img` | `75f4bc01b9496a6422097e93e9230a65ea569e046c4cafebb1feafb5d3828454` |
| `test-263-normal-4.img` | `a0a4ee62ae2668b6cf009c0aaaf574868d6b9d99be00ee90667743df22081e67` |
| `test-263-recovery-0.img` | `aad42ab288a2ee1f3a03812e0398995f8fa14e352ad2dbda5ad5b5b44614fd3b` |
| `test-263-recovery-4.img` | `d65f6735557b75edddfd6f8060c24e0baf12bbec106a155a4dc9686bc74e945e` |

同一 USB 端口的 recovery 校准结果为 16.013 秒和 20.044 秒，差 4.031 秒。两轮都可稳定读取电量计、回同机 A 槽 Fastboot，再恢复原 TWRP，整区回读一致。零秒轮取得完整 81,920 字节的固件日志，含 recovery 模式、读取 `recovery_a`、`Dtbo hdr magic mismatch 52444E41, with D7B7AB1E` 和其后的 `Exit EBS`，以及随后真实 ACK 输出。四秒轮的固件日志 base64 不完整，时间判据采用独立 USBHUB3 事件。

普通 `boot_a` 以同一份原厂第一 DTB 运行两份 Image。USBHUB3 同一端口记录从 reboot ACK 到首次 Fastboot 枚举为 117.642 秒和 145.892 秒，差 28.250 秒。两轮均从 7 次重试耗到 0，CDC 都是零字节。时间差符合七次四秒延时，支持 ACK 已通过 MMU 开启和 `finalise_el2`，执行到 `start_kernel` 紧前的标记。C 入口及其后的进度缺少直接证据。两轮均从 Fastboot 恢复原 `boot_a`，重新进入原 TWRP，并读回两者的完整哈希。

## 264 · 无效 DTBO 表头

`D:/capture/test-264-invalid-overlay-header/dtbo-a-header-control.img` 仅将原厂 DTBO 的 magic 最后一个字节从 `1e` 改为 `1f`，其余 24 MiB 分区字节与原厂一致。SHA-256 为 `a464f870081a2bcf3a177bddaea3a9771180f49c1eb40f5f137a071c1282f20e`。普通启动继续使用 260 四秒标记镜像，SHA-256 为 `33622e27dcd728781e3a6d3d4b49c6cc6d9d28a055a35ca454845721c4dff6c9`。

测试前在 TWRP 回读确认候选 DTBO 已写入。普通启动无 CDC，从同一 reboot ACK 到首次 Fastboot 枚举为 **24.865 秒**，比原厂覆盖表的 260 四秒组（14.918 秒）多 9.947 秒，比 262 的合法空覆盖表（14.935 秒）多 9.930 秒，仍只消耗一次 A 槽重试。主机原始记录在本机 `D:/capture/test-264-invalid-overlay-header/normal-4/usb.etl` 和 `events.jsonl`。264 单独测出的约十秒差无法定位到 ABL 或内核。测试后恢复原 `boot_a`、`recovery_a` 和 `dtbo_a`，同机原 TWRP 三块完整哈希与测试前相同。

## 265 · 无效表头的零秒对照

沿用 264 已校验的诊断 DTBO 与同一主机端口，普通镜像换回 260 的零秒版本。Fastboot 首次枚举为 **12.324 秒**，确认读取重试数时仍为 6，两轮 CDC 均为零。零/四秒的首次枚举相差 **12.541 秒**，与单次重试预期的约四秒不一致。现有两轮无法判断计时块是否执行，也不能用 264 的单独延时确认内核 panic。原始记录在本机 `D:/capture/test-265-invalid-overlay-zero/`。设备已经恢复至同机原 TWRP，三块原厂分区的 SHA-256 读回通过。

## 266 · 根节点 board-id

根据 Gemini 的交叉建议，用 `fdtput -t x ack-board-b.dtb / qcom,board-id b 0` 把 260 的基础 ACK DTB 从 `<0 0>` 改成 `<0xb 0>`。逐字节核对 DTB，只在偏移 `0xef` 发生 `00 → 0b`。两份普通镜像保持各自的 260 内核、ramdisk、cmdline、段偏移与大小，只更新这个字节和 boot v2 的 SHA-1 ID。原 `dtbo_a` 每轮前后均经校验。

| 本机目录 `D:/capture/test-266-ack-board-id/` | SHA-256 | Fastboot 首次枚举 | A 槽重试数 | CDC |
| --- | --- | ---: | --- | ---: |
| `test-266-ack-board-b-0.img` | `ee2dbe95e8e4ee8d0d8942bd1cc1820f672a3123cc859fb86f90b97568f58ee9` | 15.028 秒 | 7→6 | 0 字节 |
| `test-266-ack-board-b-4.img` | `2a6475ece30e1220e7ca8035fa55e4d0696ad3c7efd47b0ee9862dcd720a87b1` | 14.890 秒 | 7→6 | 0 字节 |

只改此字段不足以恢复入口信号。原厂树的 `<0xb 0>` 出现在已选 DTBO 及成功启动后的 FDT。原厂 ABL 字符串能证明有精确匹配诊断文本，实际是否进入该分支仍需本机运行证据。公开参考的精确匹配还要求多个匹配位满足。两轮结束后原 TWRP 在线，`boot_a`、`recovery_a` 和 `dtbo_a` 均回读一致。

再次从原厂第 2 项 DTBO 及 262 对应的空操作 DTBO 用 `fdtget` 取得根字段。两者都是 `qcom,board-id=<0xb 0>`，根下均无 `qcom,msm-id`、`qcom,pmic-id`、`qcom,pmic-id-size`。无同机证据可直接补 PMIC ID。回查 263 成功 recovery 的原始固件日志，可见坏 magic 提示后打印了三段 `RAM Partitions`、`Update Device Tree total time: 11 ms` 和 `Exit EBS`。该次 recovery 的 ACK `/memory@80000000` 已通过树改写，普通启动的同一阶段尚无本机日志。DeepSeek 的独立源码审读（`330d485ebbe734b3ae839ed7ad3a8ef6`）也指出公开参考在 `/memory` 查找失败会返回错误，而参考 libfdt 容许省略 unit address，需用普通启动实测收敛。

## 267 · 根内存节点名称

用 `libfdt` 的 `fdt_set_name` 把 266 四秒组的根子节点 `/memory@80000000` 改名为 `/memory`。用 `dtc` 反编译前后结果，核对唯一语义变化为节点名。刻意保持全部 19 段 RAM、`device_type` 和 `reg`。候选 DTB SHA-256 为 `c500f1ff0d1656f83b095bdffc471605cdd61974070893ae279068426b42bb78`。普通镜像 `D:/capture/test-267-ack-memory-node/test-267-ack-memory-4.img` 为 96 MiB，SHA-256 为 `a6cc624144801027ef24a4ea18ee71269ada90d168b2e890fb318da91533929d`。原厂 `dtbo_a` 保持原 SHA-256。

同一口 14.951 秒首次重枚举 Fastboot，重试 7→6，CDC 0 字节。单改节点名不足以恢复入口。`reg` 的占位形态未改变，也尚无证据说它是失败因素。原 TWRP、`boot_a`、`recovery_a` 和 `dtbo_a` 已逐项读回。下一轮从 261 的阳性基础树出发，移除 `__symbols__`，核对能否把同一原厂树的实机表现切换到 260 的短返回。

## 268 · 原厂基础树去除 overlay 符号表

从 261 已有入口信号的四秒镜像出发，用 `fdtput -r stock-no-symbols.dtb /__symbols__` 去除符号表。`dtc` 反编译按去除该根子树和空行后完全相同。DTB 从 538,819 字节降到 450,287 字节，SHA-256 为 `62d3ec02ff58de4b08552edd3362058066d8fdd163e966e19cac498be493fb95`。原厂第 2 项 overlay 用 `fdtoverlay` 对原树应用成功，对去表树返回 `FDT_ERR_NOTFOUND`。镜像头只更新 DTB 长度和 boot v2 ID，内核、ramdisk、cmdline 和 DTB 起始偏移相同，同机原厂 `dtbo_a` 保持原样并通过读回。候选镜像 `D:/capture/test-268-stock-without-symbols/test-268-stock-no-symbols-4.img` 为 96 MiB，SHA-256 为 `5eb23f7f69fcdd0991cac100325dd5244f039081713526b3eb700588d8bb2396`。

实机 Fastboot 首次枚举 **15.010 秒**，A 槽重试 **7→6**，CDC **0 字节**。未改树的 261 在同一 USB 口为 **145.777 秒、7→0**，`__symbols__` 的移除在原厂基础树上复现了 ACK 树的短返回形态。这个对照显著支持原厂 overlay 要求基础树具备可解析的符号。它仍不提供失败当轮 ABL 的调用点，也不能区分额外的 ACK 树问题。`boot_a`、`recovery_a` 和 `dtbo_a` 全量 SHA-256 均恢复为原厂值，ADB 在线于原 TWRP。下一步选能由 ABL 正常应用的最小 ACK 板级覆盖方案，先复核真实加载器所需的 DTBO 条目与 fixup 行为，保留 261 作阳性对照。

## 269–271 · 原厂表内单项覆盖层对照

269 继续使用 268 的去符号表原厂 DTB 和同一 boot 镜像。原厂 DTBO 表有 14 项，索引 2 从偏移 431,842 开始、长 502,232 字节。只替换这一段的内容，保留表头、条目偏移和长度、匹配字段、剩余 13 项和分区尾部。新片段用 `target-path = "/chosen"` 写入 `tb371fc,dtbo-control = "entry-2"`。板端回读候选 DTBO SHA-256 为 `b79fbc489babe74b91faf911ac4754f81e8f82f1747860ee7bc57bd6c050a375`。`fdtoverlay` 离线能在 268 的原厂树和 260 的 ACK 树写出该属性，移除测试属性以后反编译内容相同。

269 实机仍在 **14.969 秒**回 Fastboot，A 槽重试 **7→6**，CDC **0 字节**。随后恢复并读回原厂三个分区。原始事务在 `D:/capture/test-269-stock-index2-isolation/`。所核对的 AOSP `libufdt` 在合并片段前无条件调用外部 fixup 处理，基础树少 `__symbols__` 或覆盖层少 `__fixups__` 均会使该参考实现退出。离线 `fdtoverlay` 和此参考的差异是 262 与 269 阴性的一种可能解释。现有设备日志尚未确认 R108 内的实现或失败位置。[AOSP libufdt](https://android.googlesource.com/platform/system/libufdt/+/3084ce7cbdff84093286459758f99c15082e6556/ufdt_overlay.c)

270 固定 260 的四秒内核，在 ACK DTB 上为 `/chosen` 添加一个未占用的 phandle 和唯一导出符号 `tb371fc_boot_chosen`，第 2 项 overlay 通过 `target = <&tb371fc_boot_chosen>` 引用它，形成实际 `__fixups__`。保留 `<0 0>` 基础树板号和原厂条目 `<0xb 0>` 匹配字段。对最终填充后的 overlay 离线验证匹配、合并和规范化树文本，除了探针字段、phandle 和符号没有其他变化。产物路径为 `D:/capture/test-270-ack-labelled-overlay/`。

| 文件 | SHA-256 |
| --- | --- |
| `test-270-ack-labelled-4.img` | `1cc8870b4084d45fa7c47e9dabf5f64c35c219cb22b71f8e5b935184a1dc79cd` |
| `dtbo-a-entry2-control.img` | `7f2238bef5134a945cfb211ef785f57528baa4922ef854c1890158cf9e2059fa` |

270 首次 Fastboot 枚举为 **24.304 秒**，A 槽重试 **7→6**，CDC **0 字节**。与 260 的原厂覆盖表同端口四秒组相比多 9.386 秒。普通镜像 boot 头仍保留原厂 `console=ttyMSM0,115200n8`，未携带此前 recovery 用的 `panic=10` 参数。普通退出的时间差本身没有给出 panic 或 UEFI 阶段证据。

271 严格配对零秒版 `D:/capture/test-271-ack-labelled-zero/test-271-ack-labelled-0.img` SHA-256 为 `07da84056017d15a6156e93f5d24c5123de947daded08b7b84ce709054bb4cfe`。两轮均先从同机实机回读相同诊断 `dtbo_a`。分别解包 boot v2 后，ramdisk、ACK DTB、cmdline 逐字节相同。解压的两份 Image 均为 49,399,816 字节，只在 `Image+0x25520c0` 有 `0c → 8c`，对应 `primary_entry` 的 0/4 秒计时上限。boot 头仅允许 kernel_size 与 ID 变化。

271 首次 Fastboot 枚举为 **20.378 秒**，与 270 相差 **3.926 秒**。同一 USBHUB3 端口、同一设备、同为 **7→6**、CDC **0 字节**。270/271 配对强烈支持普通 `boot_a` 携带 ACK 树时已经到达 `primary_entry`，并实测证明槽位只扣一次与该入口信号可以同时存在。现有记录仍缺失败当轮的固件日志，尚未在该 ACK DTB 和 overlay 组合下确认 `__primary_switched`、`start_kernel` 或 Android。下一步保留这对 FDT 载荷，用 263 已校准的 `__primary_switched` 后期标记重复零/四秒对照。两轮结束后进入原 TWRP，原 `boot_a`、`recovery_a`、`dtbo_a` 的完整读回 SHA-256 均一致。

## 272 · ACK 基础树进入 start_kernel 调用前

复用 270–271 的 ACK 设备树、实际匹配的第 2 项 DTBO、原厂 ramdisk 和 cmdline。只有内核换成 263 在 `__primary_switched` 中编入 0/4 秒标记的配对版本。两份解压 Image 逐字节核对仅差 `Image+0x2569744`，标记位于完成 MMU 切换和 `finalise_el2` 之后、`bl start_kernel` 紧前。两轮以同一块已从设备回读校验的诊断 DTBO 连续测试。

| 本机目录 `D:/capture/test-272-ack-labelled-pre-start-kernel/` | SHA-256 | Fastboot 首次枚举 | A 槽重试 | CDC |
| --- | --- | ---: | --- | ---: |
| `test-272-ack-labelled-0.img` | `42071b544b894003e52da0345732007e214127378c1db030c446f3a9a2d7a235` | 20.372 秒 | 7→6 | 0 字节 |
| `test-272-ack-labelled-4.img` | `1408f0697354b4328c6f2a1fd4f39f9d310e0250766e4a87f3cf168c4cf9605f` | 24.307 秒 | 7→6 | 0 字节 |

同一 USB 端口差 **3.935 秒**，与 263 recovery 校准的 4.031 秒一致。普通 `boot_a` 使用 ACK DTB 和专用 overlay 已观测到 `start_kernel` 调用前最后的汇编标记。普通启动是否进入 C 代码、initramfs 或 Android 仍需独立证据。原 TWRP 在线，`boot_a`、`recovery_a` 和 `dtbo_a` 全量读回与原厂备份一致。
