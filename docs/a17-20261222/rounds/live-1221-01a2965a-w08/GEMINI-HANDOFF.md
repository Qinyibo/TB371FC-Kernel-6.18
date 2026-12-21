# TB371FC · Gemini 从 V11 后接手

2026-12-21，北京时间。原 Gemini 会话 `37487d7c-c346-4d02-af34-43bcbcd80cd7`。平台为 Android 17 QPR2 CP4A.261205.010、ACK 6.18.65、QCA6390。

**先确认能否启动。17:08:07 已向 boot_a 写过一次 W01。Fastboot 报告成功，17:08:08 发起重启，此后未取得启动和分区回读收据。没有刷 V12，没有回退 K2。** 机主当时不在平板旁，屏幕情况未知。Codex 已按交接要求停止主机监听，未再触碰设备。最后一次确认能正常启动的组合是 K2 + V11 + S03。不要把这个旧组合当作当前实机状态，也不要重放 b01。

## 接手第一步

在原台式机进入 `E:\TB371FC-Repair-1219`。读 `MASTER.md`、`BASELINE.md` 顶部和本文件。`R` 表示 `live-1221-01a2965a-w08`，`P` 表示 `live-1221-01a2965a-r6\install-01\close-v11`。保留原生实现、既有功能和用户数据，单变量增量编译，现场核验后直接验收。机主只接受硬件唤醒，不做常驻服务、定时保活、定时重连、锁唤醒或开放 5555。

```powershell
Set-Location -LiteralPath 'E:\TB371FC-Repair-1219'
.\NEXT.cmd show
.\NEXT.cmd show -Id 08D
```

#08D 已按现场阻塞移交，普通 show 可能显示没有 ready 项。查看旧进程、队列和新现场证据后，用自己的唯一 Owner 依次 resume、claim #08D，再操作设备。`wifi8.py` 固定了旧 Owner，`site8.py`、`install8.py` 依赖它。复用工具时在本轮副本中绑定新 Owner 并保留队列核对。`R\plan.md` 记录的是本次历史操作号和恢复命令，原 `b01.attempt` 必须保留。

| 新现场 | 应先做的事 |
|---|---|
| Android 已上线 | 核同机、A 槽、启动完成、successful、内核和实际模块 Build ID。恢复已配对 TLS，确认 USB 与 TLS 同次启动。按下表精确长度回读三个分区。若确认 W01，先单测驱动。 |
| TWRP 已上线 | 保持有线，确认同机、槽位、供电与映射。先读可用的启动原因、pstore 和分区哈希。保留现场后判断普通重启或恢复。不要在 TWRP 写 boot_a。 |
| Bootloader Fastboot | 核对同机、spinel、`is-userspace=no`、槽位、供电和容量。需要回读时先进入同机恢复环境。若确认 W01 无法正常启动且需回退，按 `R\plan.md` 只恢复 K2 的 boot_a。 |
| 仍无枚举 | 不推断黑屏、变砖或改槽。机主方便时确认屏幕和直连线，必要时用此前有效的按键组合进 TWRP，停在首页。先恢复可控连接。 |

W01 写入前 A 槽 active、successful，retry 6，电压 4123 mV。日志里 `Fetching super … unknown command` 是 Fastboot 发送镜像前的只读探测失败，随后 Sending 和 Writing boot_a 均为 OKAY，退出码 0。90 秒内无 USB Android、TWRP 或 Fastboot，原无线调试离线，后续也未发现匹配的 TLS 广播。此结果不足以判定原因。`R\device.log`、`b01.transition.json`、`b01.attempt`、`before-08d.md` 为现场依据。

## Gemini 停止之后，Codex 已经完成的工作

1. **V11 编解码验收已完成。** 原会话任务 1882 写完 V11，步骤 1889 的探针构建发生 shell 引号错误。Codex 用 Windows SDK 编译并复跑原探针，再用无权限应用交替调用正式硬件组件。1080p、2160p 共 HEVC Main 16/16 帧，AVC 10/10 帧。9,984 个 Y/U/V 样本最大误差 1，关键帧、参数集、PTS、EOS 及三项超范围查询通过。临时应用已移除。详见 `P\RESULT.md`、`site.json`、`checks.json`。
2. **保留此前显示和音频成果。** V09 首版曾黑屏并回退，已用 V09B 恢复默认 144 Hz。60、120、144 Hz 有切换记录，省电时 48 Hz。V10 的 EGL RGB10A2 从 0 增至 12 个，离屏读值准确。S03 已合入虚拟屏 10 位修复。S04 缺 host bindgen 未装。#19 已结案，#16 待场景验收，#17 与 #20 留观察。此次只接续 #08D。
3. **重新定位故障。** 机主记得的是静置后无线调试断开，无法确定普通 Wi-Fi 是否同时断开。以下对照全在刷 W01 之前的 K2 + V11 + S03 上完成。USB 供电一直在，测试时短暂断开 USB 数据并恢复。RTC 仅设单次实验截止。没有完成真实拔线长睡验收。

| 对照 | 观察结果 | 结论边界 |
|---|---|---|
| USB 数据保持连接 | DWC3 返回 -16，休眠被拒绝 | 普通有线息屏不能证明真休眠 |
| 默认 WoWLAN 关闭 | s2idle 9.659 秒。内核主动 DEAUTH_LEAVING，固件启动次数 1→2。恢复后 IP 相同、adbd PID 不变，TLS 端口变化，原无线连接失效 | 这是实测到的一种断线机制 |
| 只开断连及 GTK 异常唤醒 | 休眠 15.657 秒，睡中 ADB 请求失败。由 RTC 唤醒后原通道可用 | 保住关联仍可能叫不醒设备 |
| 临时 ICMP 匹配 | 休眠 6.903 秒，单次 ping 有回应，唤醒原因 IRQ 193 PCIe PME，原 TLS 通道可用 | 短时无线硬件唤醒已有证据 |
| 其余 6 轮含单播或 TCP 的规则 | 计划发送 ADB 请求前就已唤醒，记录睡眠 0–0.416 秒 | 不能计作 ADB 按需唤醒成功。需排查过宽匹配和无关流量 |

## 已实现的候选与风险

- **W01，Fastboot 返回 OKAY，回读和启动待证。** 只改 K2 的 ath11k.ko 和 DTB 中 `/soc@0/pcie@1c00000/pcie@0/wifi@0` 的 `wakeup-source`。保留原内核、其余 105 个启动模块和固件。驱动在已关联 STA 且收到 disconnect 配置、没有显式匹配规则等条件下，按当前站点 MAC 匹配收包，补 GTK 重协商失败事件，标记板型跳过周期性 NULL 保活。应复核此策略是否误唤醒。W01 单独使用 V11 时，用户态默认仍可能没有启用 WoWLAN。
- **V12，未写。** `R\v12e` 为最终离线包。V11 原有 698 个节点逐项一致，只增加 `etc/wifi` 和 `wpa_supplicant_overlay.conf`。两行配置为 `wowlan_triggers=disconnect gtk_rekey_failure`、`wowlan_disconnect_on_deinit=1`。先确认 W01 实际启动、旧连接和受控测试，再决定是否实装 V12。需验 supplicant 真正读取、重启后自动启用、手动关闭 Wi-Fi 正常生效。
- **恢复时的额外线索。** K2 与 W01 的 ramdisk 压缩长度分别为 10,260,153 和 10,260,739 字节，DTB 起点因此后移 4 KiB。标准 v2 空打包、独立解包和重复构建都通过。布局变化仅供排查，尚无证据指向它或无线驱动导致启动异常。

## 构建、证据与验收

- 原台式机工具目录 `<HOST_HOME>\Documents\Codex\2026-12-21\tb371fc-android-17-qpr2-ack-6-2\work`。`w08` 保存增量构建和打包脚本。`wifi8.py`、`idle8.py`、`cmp8.py` 为测试工具，`site8.py`、`install8.py` 为上次作业控制程序。仅在主机使用。
- WSL `TB371FC-Rescue-1219`，无线模块对照源 `/root/ack-10a.KE7rGK/build`。先用 `R\w01\0000-retain-wr01.patch` 复现原 WR01，避免丢失已验恢复修复。`control.ko` 和 `reverse.ko` 均等于原机模块，候选与重编一致。K2 实际运行内核导出和 106 + 15 个模块共 6,904 项 CRC 核对通过。核验文件见 `R\w01\manifest.json`、`modules.json`、`graph.log`、`R\v12e\build.log`、`R\vintf-init.log`。补丁 0001、0002、DTS 片段位于 `w01`，0003 和配置位于 `v12e`。
- 本机 `R\handoff\summary.json` 记录九轮对照，其中 `eventSent=false` 表示当时没有发出预定刺激。先用实际收据和读回结果更新 `BASELINE.md`。再区分原 TLS 连接、监听端口、adbd、Wi-Fi 关联、固件重启和上网能力。设备在真实拔线下至少做 3 轮静置，覆盖长睡，期间不轮询设备。结束时先用旧无线通道发一次明确请求，记录请求时刻、实际睡眠时长、唤醒 IRQ、IP/端口和原通道结果，再检查 DHCP、DNS、HTTPS 与耗电。提前唤醒、RTC 唤醒、主动重连都要单列。
- 原始脱敏测试文件为 `R\usbtest-*.json` 和 `R\work.log`。同名 b01、v01 也曾用于旧 HDR 轮次，务必按目录区分。原工作机上的完整镜像留在原处。交接 ZIP 只含说明、脱敏证据、补丁和构建参考，不含刷机镜像。

## 本机镜像索引

以下文件名均相对项目根。散列按镜像实际字节长度计算。W01 的文件散列只验证了本地构件，写后实机内容仍待回读。

**K2 · 最后已验 boot_a，W01 的回退件**  
`live-1221-01a2965a-r6/ab30-dither-gc-pack/boot-ab30-dither-gc-01.img`  
31666176 B，SHA-256 `df6d1f83b789e00a1acb04c98e7ee8366a2be8e8093ef48ca239661ac6be9594`

**W01 · boot_a 写入工具返回成功，待回读**  
`live-1221-01a2965a-w08/w01/boot-K2-W01-e10d2031.img`  
31670272 B，SHA-256 `e10d20310f07256bd2d9ddf6fe594c9600bdbaebc801e1437349f1ef3361c5db`

**V11 · 最后已验 vendor_a，本轮未写**  
`live-1221-01a2965a-r6/vendor-tu03-hwc02-dc-aud02-hdr10pb-jdsp01-hz144l-egl10-hevcenc/vendor-TU03-HWC02-DC-AUD02-HDR10PB-JDSP01-HZ144L-EGL10-HEVCENC-7d86cd25.img`  
111747072 B，SHA-256 `7d86cd25c4ce3360706fab47b38637c5f6e5c6b32187c32ad87096a5fa529a0a`

**S03 · 最后已验 system_a，本轮未写**  
`live-1221-01a2965a-r6/system-media32-hdr10p2-sf10/system-MEDIA32-HDR10P2-SF10-28978187.img`  
1329352704 B，SHA-256 `289781872df1b479f399ab9c67202085c951a7bc91f76b5f7bc6620890c37bb9`

**V12 · 仅离线候选，未写**  
`live-1221-01a2965a-w08/v12e/vendor-V12-WOW-aa429701.img`  
111751168 B，SHA-256 `aa4297019b605f5e32cde3be6e6e7be8569ec4584e868ddc05490428aae5578d`
