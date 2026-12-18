# M3 验收进度 · 2026-12-14 凌晨

按 V3.5 将 M3 划为 20 个可复核的检查点，每项等权。现有真机通过项 4/20，约 20%。熄屏 Wi-Fi 长测掉线未自动恢复，随后电脑 USB 长接又发现停充后误报，故撤回两项短测通过。此口径不线性对应剩余工时。每项只计表中指定的范围，离线编译通过不加分。换用 M3 内核和 Vendor 后仍需重复检查。

| # | 检查点 | 现状 |
|---|---|---|
| 1 | 原生 cpustatsd 八核数据 | 已有实测，服务运行，八核统计变化 |
| 2 | 144 Hz 单档和板级刷新率 RRO | 已有实测，尚未证明四档切换 |
| 3 | 温度与散热节点可读 | 已有实测，26 路温度与 5 个散热设备 |
| 4 | 电脑 USB 熄屏供电 | [长接约 6 小时 23 分后停充](fuel45/README.md)，系统仍报充电。[Health 剩余容量两接口实机对照](health46/README.md) 均读到 5,358,000 µAh，正式服务仍待部署。停充和拔线边界待复核 |
| 5 | 熄屏 ADB 大文件双向传输 | 已有实测，USB 2.0 每方向 2,208,460,800 字节，SHA-256 一致 |
| 6 | 熄屏但未挂起时 Wi-Fi 联网 | [首次丢信标](wifi31/first-loss.log) 后 PNO 未启动，一次手动扫描恢复。[第二次连接超过 3 小时](wifi41/README.md)，末段 22 分钟无新掉线。双开关已用实机服务字节码核实，自动恢复未通过 |
| 7 | 唤醒锁、UCLAMP 和组级调度 | 新内核已编，待真机 |
| 8 | MGLRU、THP、zRAM、cgroup 限额与 LMKD | [LMKD 两个 PSI 监听已实证](memory40/README.md)。两个 system 目标增量验证完成，现机缺启用属性及 rc，SwapTotal 仍为 0，限额为 max |
| 9 | 历史 BPF 加载错误全部消失 | 早期日志有 10 个对象，9 个同类错误加 1 个 FUSE。现机 8/10 对象有完整节点，fuseMedia 和 dmabufStats 仍失败。[逐项实测](pm28/live28.log) |
| 10 | 功耗模型、亮度曲线、Doze、桌面窗口 | 55 个频点离线匹配，尚无亮度标定和新模型实测 |
| 11 | 60/72/120/144 Hz 切换与 Power ADPF | [当前仅有三档](display32/README.md)，没有 72 Hz，最小与峰值均为 144。[ADPF 独立实机队列测试](power30/README.md) 通过，系统仍未接入，未验切换和提频 |
| 12 | 温控降频与保留内存差异 | [现机内存三路核对一致](memory37/README.md)。63,604 KiB 中本机历次变化解释 8,680 KiB，剩余 54,924 KiB 缺协作者运行时记录。[温控 55 个阈值与 42 条绑定](thermal39/README.md) 已核，实际降频和恢复待验 |
| 13 | s2idle、RPMh、genpd 与唤醒触摸、Wi-Fi | 连接 USB 时挂起被拒，实测成功 0，失败 1。[独立触控候选](pm28/README.md) 尚未上机 |
| 14 | 原生 USB 服务、SuperSpeed 与正反插、亮灭屏、Fastboot | [PS5169 供电修订](usb42/README.md) 两次独立编译一致，六处旧 PHY 设置已对照但未启用。当前 USB 框架服务缺失，UDC 为 high-speed |
| 15 | OTG 与 DP | 未通过，当前为从机，DP 关闭 |
| 16 | UHID 蓝牙键鼠 | 已确认现机 HID Host 禁用。新内核、属性和权限链离线核验完成，待配对 |
| 17 | exFAT 与外设存储 | 平板内存文件自检、fstab 解析通过。实际卡槽挂载和读写待验 |
| 18 | USB 以太网与 UVC | 模块依赖已核，未交付 |
| 19 | 大音量破音 | [离线全幅测试和曲线复核](audio36/README.md) 排除了声道复制时的数值放大，未定位声学根因。降幅候选未上机 |
| 20 | USB-A、C-C PD、PPS 与拔线停泵 | 待外部设备验证，不以电脑口统计代替 |

## 证据

[充电器历史对照与原生 SPMI 设备复用](charge47/README.md)

[首轮配对核验、现机回读与误配拦截](delivery44/README.md)

[两处启动告警精确归因](icc43/README.md) · [冷、热构建图加载实测](speed38/README.md)

[外设实机自检](peripherals33/README.md) · [合并构建与模块加载](modules35/README.md) · [候选哈希](modules35/images.log)

[夜间自检](M3-SELFTEST.md) · [USB 高速方案](usb26/README.md) · [Android USB 状态](usb26/observed.log) · [现场最短清单](ONSITE.md)

下次真机优先顺序为同 ABI 的无线固件策略、M3 配对内核模块、原生 USB 服务、SuperSpeed、DP。第一轮配对不夹带 USB 实验。每次切换单独核验回退组合。
