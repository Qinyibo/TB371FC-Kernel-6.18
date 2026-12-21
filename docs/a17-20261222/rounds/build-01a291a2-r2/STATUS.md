# TB371FC · 2026-12-20 现场记录

**停在 35 · USB 共享转发。** 机主休息，要求遇到卡点即停，等醒来协作。系统可正常启动，最后核对为熄屏充电，电脑直连、共享关闭、无线 TLS 和有线 ADB 可用。没有启动后台监控或安排重刷。下次接手按 MASTER.md 先运行 NEXT.cmd show，再按 35 的证据恢复。不要把其他 ready 项当成本轮已解除阻塞。

## 实际装在平板上

|分区|镜像及长度|SHA-256|
|---|---|---|
|boot_a|07-level-boot.img · 31,657,984 B|5a0f192a6936ac35b4cfdc439e9f6bae2b48b32bcd2cb52894e669456b0b75b0|
|vendor_a|vendor-ug35.img · 110,538,752 B|ed7d852016e63d2a2958a0b00fc44d08ab105f6dad538af5705f673c510faac5|
|system_a|MEDIA32 · 1,330,266,112 B，未写|c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf|

保留原生 Android 17 QPR2 与 ACK 6.18.65，保留 FS48 挂载前检查。原始回退件、当前镜像路径及刷前要求见 E:\TB371FC-Repair-1219\BASELINE.md。详细证据位于同级 build-01a291a2-r2。只写过 10A、07 的 boot_a 和 UG35 的 vendor_a，未切槽。10A 操作时 Fastboot 自动只读查询 super 不受支持，写入 boot_a 已成功，只做了一次正常重启并准确回读，没有重复写入。移除了机主指定取消的 Gemini 刷前复核要求。

## 已确认的变化

- **电源键和换线。** 首次换双 C 线时，主电源按键和 Type-C 均发生硬件锁存，按键计数不变，TCPM 停在 TOGGLING。07 只改了启动镜像内的设备树，恢复 ACK 与同机 TWRP 使用的 PDC 1 高电平触发，保留 10A 驱动。电脑口和双 C 充电中，按下、松开、亮屏均已确认。此次开机的现场通过，不外推长期零复发。
- **充电。** 07 下这只充电头正反插均达成固定 12 V / 2 A 合同。板载采样约 11.59 V、1.98 A，估算输入 23 W，非外部功率计。拔下后许可、覆盖清零，自动限流恢复。回电脑时遇到实际 FLOAT 0x10，目标和硬件上限均为 500 mA，不再错误抬至 1,600 mA。原来 SDP 0x01 也保持 500 mA。电荷泵 N，24 W 保护和温控保留。9 V、多口分流、不拔线低电流重协商、CDP/DCP 及长期稳定性未验。
- **USB 服务。** 原生 QPR2 源码构建的 AIDL 工具配合 NDK r30，重建原服务的完整哈希与实装相同。新服务两次构建一致。Vendor 中只变更服务、启动 rc 和对应策略，696 个条目中 0 个无标签，实机策略编译通过，当前为 Permissive，未验 enforcing。现场确认 Windows 共享网卡、地址分配和网关、DNS、MTP 与 PTP 枚举、切回仅充电，双路 ADB 恢复。没有读取个人文件或照片，也未做双向 MTP/PTP 文件校验。
- **共享仍不能上网。** 虽然 usb0 已进入共享状态，Windows 网卡正常，Android 的 CT、rpfilter 和 tc 过滤器未能安装，转发流量被丢弃。绑定 USB 网卡的外网 HTTPS 超时。没有放开防火墙或修改电脑默认网络配置。
- **未上机。** 10B07 固定 PD 保护候选、PPS 关断候选、DP 回滚修复、正式 HEVC 硬编和高刷切换都不能按已完成交付。旧 10B 不含 07 中断修复，禁止直接刷入。C17 只用于比较硬件现象和实验，不引入其服务或兼容层。

## 35 的确切断点

首版网络配置使 88 个启动模块和部分 Vendor 模块依赖的 CRC 改变。把 GRE 状态归回连接跟踪已有的按网络命名空间分配区，复用 nf_gre_pernet，未改写版本表或模块二进制。新构建目录为原台式机 E 盘救援发行版中的 /root/ack-net.A9YKhA/build。最后构建已退出 0，配置哈希 9b1d2bcd46ddba3faf56282838d068d6f78be115c7b30374ed54051fec92a1c3。最终 Image 哈希 e0bbdf1c4ffe406aaccabf7e7403b9d5d36229afacfb15427074f6a33999cf89，**未打包刷入**。9 项网络配置、9 个固件、3 个 BTF 追踪点、现用 121 个模块的 6,895 项版本绑定通过。检查记录见 net-real-check.log、net35-btf.log、net-go-063324.log。

阻塞是整颗内核的板级一致性。与已验 QMP01 内核相比，候选尚缺 dpu_kms_halt_legacy_scanout 这一显示交接实现，DSI、DWC3、QSEE 等内建函数也有差异，详见 net35-final-layout.log。函数大小只能用作找差异的线索。缺少可信板级来源和等效性证据，不能凭模块兼容就换整颗内核。保留已验 07 + UG35，下一步需先核原始板级实现，再在机主能协助恢复时验证显示、启动、共享外网及断开恢复。

现场日志按题号查 07-raw.log、07-write.log、07-press-pd.log、07-pd-2.log、07-pd-normal.log、07-reattach-apsd.log、07-replug-3.log、35-final.log、35-write.log、35-net-failure.log、35-mtp.log、35-ptp.log、35-restored.log。勿把旧版离线记录当成当前实机状态。
