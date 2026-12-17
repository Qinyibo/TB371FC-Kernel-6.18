# 硬件研究交接

基线：`review/offline-round1` @ `8f48f0aa52045b3bf647cfa6a80cf779d55e0e05`（含 test-155 `4023cdf` 与 test-156 触控确认）。研究分支 `cursor/hardware-offline-adapt-5698` 从这里拉出，不覆盖成功镜像，不改 `main`。

本环境没有 ACK 源码树，没有真机。凡是写着“静态检查通过”的，都只是补丁夹具、dtc、shellcheck 或算术。没有一项是“编译通过”或“真机已验收”。6.18.64 上的 Wi-Fi 扫描和 test-122 的 120Hz 静态扫描是**历史真机**，不是这份 ACK 桌面包的结果。

## 建议顺序

按“修成的可能、要动的范围、失败代价、是否依赖别的线”排列。每一项都用独立 recovery，不要合成一个大包。

### 1. 120Hz 双模式（研究线 E，补丁 B）

- 可能：高。test-122 已经在 ACK 上跑过 `vtotal=2050` 的 120Hz 静态扫描；test-123 只把 VFP 改成 60Hz 做对照，成功桌面沿用了这个模块。
- 工作：只重编 `panel-novatek-nt36523.ko`，vermagic 对齐。60Hz 留在模式表第一项。
- 风险：模式切换可能让面板 unprepare，触控要靠 test-156 已有的 follower 重载。本分支不改触控。黑屏就换回 60Hz ko。
- 依赖：无。必须继续带 `mem=4608M`。不要和休眠试验打在一起。
- 状态：补丁静态检查通过。编译通过：否。真机待验收。
- 不要把只有 120Hz 的补丁 A 留成新基线。

### 2. Wi-Fi 先分类，再按类加已扫描过的 DTS（研究线 A）

- 可能：扫描这一层较高。同一份 `qca6390.dtsi` 在 Linux 6.18.64 `fd7cfd39` 上两次扫到 BSS。关联和 Android 没做。
- 工作：先在现有桌面上跑只读分类。类 A 才把 dtsi 包含进 kexec DTS 并只换 DTB。类 B 只加匹配 vermagic 的 ath11k/MHI/QRTR 模块。类 C 只放回已经记录哈希的固件，固件不进 git。
- 风险：ACK 板上的调节器标签若对不上，`BUILD.sh` 会停。不要改用别的 870 的供电。不要关 IOMMU。
- 依赖：不依赖 120Hz。不要和蓝牙第一轮打在同一个包里。
- 状态：dtc 与补丁夹具静态检查通过。编译通过：否。真机待验收。

### 3. 休眠：先读 cmdline，再删一个标记（研究线 D）

- 可能：中等，而且取决于 test-156 的 cmdline 里还有没有 `cpuidle.off=1`。仓库里没有这份原文。test-123 有这个参数，它会让 s2idle 没有 cpuidle。
- 工作：只读脚本 + `cmdline_matrix.py`。下一次开机只少一个标记。
- 风险：删错标记可能改变冻结行为。脚本拒绝丢掉 `mem=4608M`、`console=ttyGS0`、`qcom_wdt.arm_at_probe=1`。不关看门狗，不把 `mem_sleep` 设为 deep。
- 依赖：必须先拿到真实 cmdline。不要和 120Hz 用同一份 recovery。
- 状态：脚本静态检查通过。没有内核补丁。真机待验收。

### 4. 音频只做清点（研究线 C）

- 可能：这一轮出声的可能低。原厂 DTBO 是 4×`qcom,wsa881x` + `qcom,wcd938x`，供电 phandle 没解析。TFA9894 是另一套未证实候选，DTBO 里没有这个 compatible。
- 工作：跑 `inventory-audio.sh`。没有 `/dev/snd` 就停，不要加载 TFA 或 WSA。有声卡才允许 1% 的 `speaker-test`。
- 风险：拆掉 076 的 `audio.primary.default.so` stub 会让 AudioService 再次卡住。本轮不要拆。
- 依赖：清点结果。不依赖 Wi-Fi。
- 状态：事实节点 dtc 通过，但是 `disabled`。没有出声补丁。真机待验收的是清点脚本。

### 5. 蓝牙只做分类（研究线 B）

- 可能：低，直到知道传输端口。原厂 `qca,qca6390` 挂在 `vendor` 下，reset GPIO 21，sw-ctrl GPIO 124。没有 uart 属性。`patches/peripherals/0002` 的 uart6 没有本机 HCI 日志，不要刷。
- 工作：`classify-bt.sh`。没有 hci0 就是内核层，不要改 Android 开关。
- 风险：若提前启用错误 UART，可能扰动同一颗 QCA6390。所以和 Wi-Fi 试验分开。
- 依赖：分类结果，最好还有一段原厂 4.19 的蓝牙 dmesg。
- 状态：没有启用补丁。静态检查只覆盖禁用的事实节点和脚本。

### 6. 内存 4696/4697（附加线，不是功能修复）

- 可能：不是“修复”。4696 用来确认日志地址以下仍能进桌面；4697 用来看锁是不是就在 `0x1d3418000` 之后的第一兆字节。test-146 的 4 MiB 块不能当成单页结论。
- 工作：两份 cmdline 副本。其它 token 不动。
- 风险：4697 可能再次硬锁。看门狗会回 Fastboot。不要留在 A 槽，不要加到 5120M 或全部内存。
- 依赖：只读脚本先确认当前是 `mem=4608M`。与上面五条都不要合成一个包。
- 状态：算术静态检查通过。脚本拒绝 8192。真机待验收。

## 文件索引

| 路径 | 作用 |
|---|---|
| `research/BASELINE.md` | 分支起点 SHA |
| `research/hardware-wifi/` | 证据、故障树、dtsi、分类脚本 |
| `research/hardware-bluetooth/` | 原厂 GPIO/电压、禁用事实节点、分类脚本 |
| `research/hardware-audio/` | DTBO 与 TFA 冲突、清点、低音量脚本 |
| `research/hardware-suspend/` | 单标记矩阵、分级脚本 |
| `research/hardware-120hz/` | 补丁 A/B、刷新率算术、测量脚本 |
| `research/hardware-memory/` | test-140 至 148 审计、4696/4697 计算 |
| `research/verify-all.sh` | 六条线的主机静态检查 |

每条线目录内：`README.md`、`EVIDENCE.md`、`ROOT-CAUSE.md`、`PATCHSET/`、`BUILD.sh`、`VERIFY.sh`、`ROLLBACK.md`、`CODEX-HANDOFF.md`。

## 未解决

- test-156 的 cmdline、`lspci`、`/dev/snd`、`/sys/class/bluetooth`、DRM `modes` 都还没从桌面镜像采回来。分类脚本就是为这个缺口写的。
- ACK 树 `kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a` 不在本机，所以没有 dtbs_check、modpost、vermagic。
- 蓝牙传输端口、功放芯片 ID、音频 phandle 都缺。缺的时候没有编造启用补丁。
- 触控执行线、背光映射、`mem=4608M` 成功值都没有改。
