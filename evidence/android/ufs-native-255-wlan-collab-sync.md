# 255 · 机内 UFS Wi-Fi 首次关联与协作进度同步

2026-12-05 00:24–00:27，北京时间，<DEVICE-SERIAL> / spinel / 解锁 A 槽。协作分支 collab/ack618-usb-bugfix 已复核至 e154e9bd59799e841da5606c290e12725a7a4722。

## 255 真机

254 已包含 QCA6390 的板级节点、12 个已经构建的模块和三份固件。255 单独把经 159 实机验证的早期装载引入当前首阶段脚本，保留 ACK Image、DTB、命令行、触控及其他归档内容。全部 1,205 个导入 CRC 依加载顺序与当前内核和依赖匹配。amss.bin、m3.bin、board-2.bin 与 159 的运行时包逐字节一致。

- test-255.img 为 26,951,680 字节，SHA-256 为 8b2b77c84726b91e7e3d946164cd5d4a75fc48c9fe5589108aa79e2e61c36b9e。
- 4.127 秒检测到 QCA6390 hw2.0，4.699 秒读到固件版本，5.675 秒确认 phy0。Android 中仍可见同一 phy0，wlan0 已出现并由 ath11k_pci 驱动。82.365 秒记录 wlan0 associated。该轮宿主只请求打开 Wi-Fi，测试网络密码未进入采集或 Git。
- 本轮没有保存 DHCP、IPv4 或默认路由证明，不能把关联当作联网完成。Android 完成启动，天马触控在 9.587 秒与 29.243 秒两次报告固件就绪。
- 通过 ADB 主动请求回同机 Fastboot，随后恢复原 TWRP。recovery_a 整区回读 SHA-256 为 2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7。boot_a 本轮未写入。原始镜像、CRC、触控、USB 和无线日志留在 D:/capture/test-255-ufs-wlan/。wifi-state.txt SHA-256 为 abd201bdca6c3ba2721650dea59a10a52af00d0d2ff38bb67afc001f823192d0。

## 两边进度

| 项目 | 协作分支 USB NBD/kexec | 本机 ACK 从 recovery 读取机内 UFS |
| --- | --- | --- |
| 60/120 Hz | 6f84e38 修正 120 Hz VFP/VBP，改后复验实物画面 | 245 引入同一补丁，Android 明确枚举两档；本机物理刷新率切换仍待验证 |
| 触控 | 2f208c7 有输入和中断；另修补 probe 时序 | 254 接回与当前内核 CRC 一致的触控模块，实测点按和滑动；255 两次恢复固件就绪 |
| 实体键 | e154e9b 现场按过三个键，修复 kexec 后的 PMIC 中断 | 247 引入按键 DT 节点，254 扫描时读到音量加中断计数；保留本机直启中断配置 |
| Wi-Fi | 2f208c7 让 phy0 进入 Android 网络命名空间，并取到扫描结果 | 255 从现有机内载荷装载 Wi-Fi，完成关联；本轮未使用额外的命名空间迁移 |
| 8 GB 机型内存 | 1435fa4 去掉 mem=4608M，保留 80 MiB 后 MemTotal 为 6,645,900 KiB，满载样本回读通过 | 255 仍沿用 mem=4608M；需要同机单独验证此内存窗口与去限额后启动 |

8 GB 是设备规格。协作方实验的系统可用量约 6.34 GiB。本机 ACK 直启时 ABL 会改写 /memory，下次应先核对最终 DTB 中 0x1d3000000..0x1d7ffffff 的保留状态，再跑受控内存回读。两边的成果均未验证 ABL 从普通 boot_a 直启 ACK 并使用机内持久加密数据卷。
