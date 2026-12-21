# TB371FC A17 队列状态快照（2026-12-21 20:56 +08:00，来自 queue.json）

共 56 项。状态计数：已完成 12，需要现场/配件/人工 20，观察与复验 16，有阻塞 1，下一项 0，进行中 0，暂缓 7。

> 注：这是 2026-12-21 20:56 的快照；之后还有 12-21 深夜至 12-22 凌晨的 W03–W09 黑屏挂死诊断和 V18 复验记录，见 `status/BASELINE.md` 顶部与 `rounds/live-1221-01a2965a-w08/GEMINI-HANDOFF.md`。

## 已完成（12）

### 35 · USB 网络共享  
- 状态：`done`；时间：2026-12-20 18:20:42；Owner：—
- 结果：NET35+UG35实机3轮USB联网成功，RNDIS和RNDIS+ADB网卡均获DHCP，平板DNS和USB绑定HTTPS每轮两站200。关共享自动恢复4ee7，MTP及PTP实物样本通过。
- 下一步：保留NET35当前版本。转34记录样本与剩余场景；不把小样本算作持续大文件或USB3通过。
- 证据：`native35-01a291a2-r3/validation.md,native35-01a291a2-r3/net-write.log,native35-01a291a2-r3/https-1.log,native35-01a291a2-r3/https-2.log,native35-01a291a2-r3/https-3.log,native35-01a291a2-r3/restored.log`

### 34 · MTP、PTP 和 USB 用途通知  
- 状态：`done`；时间：2026-12-20 18:23:09；Owner：—
- 结果：NET35实机WPD双向逐字节一致，机主正常切换MTP/PTP，熄屏唤醒复读、主机取消后重传、翻面重接、返回仅充电均通过，已核无测试目录残留。
- 下一步：不外推USB3、连续大文件或未授权锁屏读取。
- 证据：`native35-01a291a2-r3/34-bytes.log,native35-01a291a2-r3/34-cancel.log,native35-01a291a2-r3/34-end.log,native35-01a291a2-r3/wake-post.log`

### 19 · HEVC Main 硬件编码接入  
- 状态：`done`；时间：2026-12-21 16:34:52；Owner：—
- 结果：V11 已实装三库及 XML。无权限普通客户端两档硬编回解 HEVC Main 16 帧与 AVC 10 帧，时间戳、关键帧、CSD、EOS 全过。9984 个采样最大误差 1，三组超范围查询均拒绝。
- 下一步：本项已验 1080p 与 2160p 短序列。长期运行与故障恢复单列 20，视频高帧率实播单列 21。
- 证据：`live-1221-01a2965a-r6/install-01/close-v11/RESULT.md`

### 03 · 拔坞后 ADB 不回连  
- 状态：`done`；时间：2026-12-21 01:13:43；Owner：—
- 结果：ROLE03B同次启动两轮验收。正反向供电坞均成功换角、枚举真实USB2与10Gbps集线器，断电退出后正反向回电脑均自动恢复。adbd713、系统787、gadget590不变，IRQ252交回，EP0双向control，双向各16MiB校验通过。
- 下一步：验收限此次坞先断电再拔出。保留ROLE03B，直连仍High-Speed归33，DP外屏实显归36。
- 证据：`live-01a293b9-r4/role03b/live-verify.log,live-pd1.log,live-pd2-on.log,live-back1.log,live-back2.log,stream-back1.json,stream-back2.json`

### 01 · USB 大文件连续传输  
- 状态：`done`；时间：2026-12-20 19:25:39；Owner：—
- 结果：BC12 直连HS完成亮屏熄屏各2轮ADB、1轮Windows WPD单文件1GiB往返共10GiB；旧109772800B两状态两方向也通过。无压缩和分段重试，哈希全一致，移除自建样本。
- 下一步：仅本机直连HS、当前线材和版本通过。USB3速率与独立休眠另验。
- 证据：`native35-01a291a2-r3/stream01/说明.md,native35-01a291a2-r3/stream01/audit.log,native35-01a291a2-r3/01-wpd.log,native35-01a291a2-r3/01-final-check.log`

### 07 · 电源键偶发不唤醒  
- 状态：`done`；时间：2026-12-20 13:59:45；Owner：—
- 结果：07-level实装。故障窗按键无IRQ，改后电脑口短按上下沿及熄屏唤醒均成功，同一双C头12V/2A下170.25秒DOWN、170.42秒UP并亮屏，机主两次确认。无残留锁存。
- 下一步：短按范围通过。长按菜单、长期复发观察另计。后续从07-level派生，保留主中断电平触发。
- 证据：`build-01a291a2-r2/07-write.log,build-01a291a2-r2/07-press-pd.log,build-01a291a2-r2/07-latches-pd.log,build-01a291a2-r2/07-woke.log`

### 26 · 闪光灯模块识别  
- 状态：`done`；时间：2026-12-20 21:33:46；Owner：—
- 结果：LED26 清除错误副本，保留 @5 的 50mA 限制。CAM26 正确权限与状态回调，机主确认下拉手电筒恢复。PHOTO25 强制拍照补光已由机主验证，含 8MP，一次点亮后正常释放，未出现原闪退。
- 下一步：维持原生受限白光补光，不扩展到未验证的大电流频闪。
- 证据：`native35-01a291a2-r3/torch26/write.log,native35-01a291a2-r3/cam26/human-tile.log,native35-01a291a2-r3/photo26/first-real.log,native35-01a291a2-r3/clarity25/rear-native.log`

### 32 · POGO 键盘和触控板  
- 状态：`done`；时间：2026-12-19；Owner：—
- 结果：KB01、QMP01 已验证键盘打字和触控板。源码 224daabf4。
- 下一步：只有新回归才重开。合盖看 HALL，下拉看 47。

### 39 · 内核配置耦合  
- 状态：`done`；时间：2026-12-20 21:35:02；Owner：—
- 结果：核完 config-test 的5个文件、18431项、11套展开、291规则、95单设、28局部重编和三套整编。实装121模块依赖清洁，直接换任一套均121不匹配。GDSC是bool，12种对照都有效y。
- 下一步：仅采纳经同源构建和专项回归的差异。保留当前模块配套，不混刷。
- 证据：`native35-01a291a2-r3/configuration/verified.json,native35-01a291a2-r3/configuration/evidence/有效差异.csv,native35-01a291a2-r3/configuration/compare-build.log,native35-01a291a2-r3/configuration/gki-kmi.json,native35-01a291a2-r3/configuration/deliver.log`

### 40 · Vendor 原生化  
- 状态：`done`；时间：2026-12-20 22:23:41；Owner：—
- 结果：限定本轮五类入口，PHOTO25整段及68项文件核准。开机起9项服务各启动一次，接坞、断电回连及翻面后11项AIDL、rc、VINTF目标及库映射比对无变化，未发现旧入口拉起。Goodix 2.1仍由指纹进程实际使用，未删除。
- 下一步：保留现有实现。新增重复服务或错选实证再开。供电坞角色重置、外屏和USB3速率分别归03、36、33。
- 证据：`live-01a293b9-r4/40-photo25.log,40-usb.log,40-after.log`

### MEDIA32 · mediaserver 崩溃  
- 状态：`done`；时间：2026-12-19；Owner：—
- 结果：06eacc849 启用动态 64/32 位服务，MEDIA32 真机已运行。
- 下一步：只验 mediaserver64 稳定、依赖和 tombstone 增量，禁止重刷旧 System。

### 48 · 定期卡启动动画  
- 状态：`done`；时间：2026-12-19；Owner：—
- 结果：FS48 实机修复第 146 段，源码 c5756ff，已解锁并跨过历史复发窗口。
- 下一步：仅复发时读同一次启动的 fsck、dm 映射和 GC 首错。不得复用旧授权修盘。

## 需要现场/配件/人工（20）

### 10A · USB-A 和普通 Type-C 充电识别  
- 状态：`human`；时间：2026-12-20 19:03:59；Owner：—
- 结果：本机 BC12 0fc4c1ba 已解决 vivo 原头原线两面 2.32W→6.97/7.05W，电脑线7.36W。SDP 热插两面、双 C 12V/2A、RNDIS、WPD、短按唤醒、三分区与双路通过。无线曾随熄屏断开，回线恢复。
- 下一步：缺已知CDP和非PD Type-C默认/1.5A/3A电源。实物到位再验，保留当前BC12基底，禁盲升流。
- 证据：`native35-01a291a2-r3/attach/实测.md,native35-01a291a2-r3/attach/measurements.csv,native35-01a291a2-r3/attach/replay.log`

### 10B · 固定 PD 合约与换挡  
- 状态：`human`；时间：2026-12-20 19:07:10；Owner：—
- 结果：机主明确充电暂时按现状，不再修改。BC12双C实际公布9V/2A、12V/2A，原生请求12V/2A，约22.91W。拔线再接5V时许可04→00，AICL C0→D4，覆盖01→00。
- 下一步：暂缓10A、10B、10C与09，保留BC12。若重启充电专题需另验在缆重协商、固定9V和PPS保护，不应用旧包。
- 证据：`native35-01a291a2-r3/bc12-pd-live.log,native35-01a291a2-r3/bc12-s3-next.log,native35-01a291a2-r3/bc12-hotpc.log`

### 16 · 高刷入口与应用切换  
- 状态：`human`；时间：2026-12-21 16:28:15；Owner：—
- 结果：V09 黑屏后已回退 V08，改为 V09B。实测默认渲染 48 到 144 Hz，峰值 60、120、默认 144 以及省电 48 均已记录。V11 复查 144，最小 0.0、峰值 null，省电关闭。
- 下一步：还需确认设置入口和用户场景的持续帧率、外屏恢复及功耗。按机主要求仅收尾。
- 证据：`live-1221-01a2965a-r6/install-01/close-v11/site.json`

### 47 · 通知栏下拉与残留指针  
- 状态：`human`；时间：2026-12-21 20:56:06；Owner：—
- 结果：S04-SHADE47 (79b9d64c, SystemUI.apk c26bfa7a) 已在 W02+V18 上单分区刷入并通过 TWRP/Android 三分区精确回读、双份 GPT(retries=6)、17/17 服务与双路 ADB(<LAN_IP>:45813) 核验，无黑屏。内屏横屏(ROTATION_90, 2944x1840)与竖屏(ROTATION_0, 1840x2944)左中右 6/6 通知栏下拉展开(isOnScreen=true)与收起(isOnScreen=false)全过，SystemUI PID 1122 无崩溃/无重启/无 ANR，零新 tombstone。
- 下一步：待机主在真实镜像投屏/接扩展坞场景下完成开始、进行中与退出后的同次下拉复核；直接回退 system_a=S03 (28978187)。
- 证据：`BASELINE.md;live-1221-01a2965a-w08/ag-s04-shade47.receipt.json;live-1221-01a2965a-w08/s04-shade47/SHA256SUMS`

### 02 · 扩展坞视频与 USB Hub 共存  
- 状态：`human`；时间：2026-12-20 12:51:09；Owner：—
- 结果：当前反插直连device/sink、DP断开。FSA4480绑定19-0042、PS5169绑定9-0028。无host端口，不能复核旧带坞只见根Hub。
- 下一步：保留带坞现场验双方向、DP pin与两个根端口，未切角色。
- 证据：`review-01a291a2/02-live.log`

### 09 · 关机与离线充电画面  
- 状态：`human`；时间：2026-12-19；Owner：—
- 结果：历史关机后光标闪烁，CHG02 资源静态门禁过，不含 FS48。
- 下一步：先分纯电池关机和带电进入 charger，查首个电池回调与资源路径。仅在最新 Vendor 重建。

### 08D · 熄屏自动重连与默认策略  
- 状态：`human`；时间：2026-12-21 18:23:10；Owner：—
- 结果：W02+V12+S03 installed & verified (boot_a=W02 e3380fad/ath11k 5a54d367, vendor_a=V12 aa429701, system_a=S03 28978187, retries=6, no black screen, 17/17 services, dual ADB <LAN_IP>:35495, paired GPT aligned, zero new tombstones/dmesg errors, vol=1, Asleep). Root causes resolved: V12 auto-enables WoWLAN disconnect+gtk_rekey_failure across boot & Wi-Fi toggle (GTK rekey offload confirmed live); W02 replaces W01 blanket MAC with 4 IPv4/IPv6 TCP PSH|ACK(0x18)+SYN(0x02) hardware patterns & restores firmware NULL keepalive. Default W02+V12 s2idle tests passed (quiet_25s slept 13.319s ignoring router UDP/mDNS/ARP & 1s keepalive; adb_wake_4s ok=True 0.594s; syn_wake_8s ok=True 0.141s; all fw_delta=0, deauth_delta=0, same_adbd, same_port, wakeup=enabled). DNS 17.7ms & TCP 443 ok (no curl in image). Rollbacks: W01 e10d2031 -> K2 df6d1f83, V11 7d86cd25.
- 下一步：Perform 3 unplugged real long-sleep rounds (>10-60 min, no USB, no polling) and battery drain check. Note PC vivo pcsuite queries connbase_id ~0.78s after USB disconnect and Windows adb.exe sends 1s keepalive (times out ~10-13s); disconnect idle adb or wake via adb connect TCP SYN.
- 证据：`BASELINE.md;live-1221-01a2965a-w08/ag-v01.receipt.json;live-1221-01a2965a-w08/ag-b02.receipt.json;live-1221-01a2965a-w08/w02/manifest.json`

### 11 · 最近任务中段掉帧  
- 状态：`human`；时间：2026-12-20 00:20:43；Owner：—
- 结果：锁屏无人，未操作最近任务或读取应用内容。旧样本不外推现版。
- 下一步：授权非隐私现场预热，核丢事件和同帧 CPU、GPU、HWC、vblank，晚呈现不超 3% 且无连续漏帧。
- 证据：`dumpsys usb screen_locked, guides/ui.md`

### 12 · 回弹动画无法打断  
- 状态：`human`；时间：2026-12-19；Owner：—
- 结果：机主主观复现，代码可接管的路径存在。
- 下一步：录制端点回弹期间新的 DOWN 到滑动接管时间，只采输入时序。

### 13 · 应用启动动画顿挫和错位  
- 状态：`human`；时间：2026-12-20 00:21:14；Owner：—
- 结果：仍锁屏、无人，无法验证首末坐标和真实漏帧。未启动应用。
- 下一步：现场用允许的非隐私系统应用分别测冷暖启动，同次关联 Launcher、窗口、SF 和首帧坐标。
- 证据：`dumpsys usb screen_locked,guides/ui.md`

### 14 · 大型应用持续性能  
- 状态：`human`；时间：2026-12-19；Owner：—
- 结果：CPU7 已实测最高 3187200 kHz，不能等价于持续性能。
- 下一步：固定负载、功耗和温度条件，对齐大小核、GPU、带宽和帧时间。

### 21 · 4K 高帧率实播  
- 状态：`human`；时间：2026-12-20 00:35:26；Owner：—
- 结果：锁屏无人，未唤醒或播放。历史 4K60 仅作旧证据，4K120 未证实。
- 下一步：现场使用许可无声样本按 60/120 分开测，核解码 PTS、丢帧及同帧显示。
- 证据：`dumpsys usb,dumpsys display,handoff-20261219/review-1216/venus-issue.md`

### 22 · 播放器及跑分视频卡顿  
- 状态：`human`；时间：2026-12-19；Owner：—
- 结果：现有线索指向应用搬运或 GC，未坐实。
- 下一步：用同一素材对比普通 MediaCodec 路径与目标应用，区分网络与解码。

### 24 · HDR10+ 与受保护视频  
- 状态：`human`；时间：2026-12-21 20:56:06；Owner：—
- 结果：已收口至 W02(e3380fad) + V18(8c7bf659) + S04-SHADE47(79b9d64c)。① V15(HWC04) 全部 3 模式(144/120/60 Hz)上报 supportedHdrTypes=[2,3,4]、420.0/0.323 nits(dv=false, wideColorGamut=false)，B 站《【4KHDR】可能是效果最好的HDR视频》HDR 真彩打通 P010 3840x2176、BT2020_ITU_PQ、hdr10-plus-info、AB30。② V18 修复 pre-DRC flush 后 CSD→IDR 卡 128x128 NV12 与 vb2_dma_contig -EFAULT(fetchLinearBlock(getInputBufferSize())=8388608 B)，无 bind-mount 持久化实测《2000 尼特起步》HDR 真彩走通 P010 3840x2176(可见 3840x2160)、BT2020_ITU_PQ、max-luminance=1000、plane[45] AB30、RX_DELTA=21022156，普通 1080p SDR(NV12/DEVICE/AB24) 无回归。③ V16/V17/V18 落地 JamesDSP 原生 AIDL 扬声器专属挂载(audio_effects_config.xml <device type="AUDIO_DEVICE_OUT_SPEAKER" address="CARD_0_DEV_0">，POST_PROC + Volume::NONE，消除 convBench 线程)，Effect ID 19(Session -0002) 活跃播放 ave=1.10 ms / max=4.44 ms / 零欠载(原 DynamicsProcessing 28.3 ms)，audio HAL 与 audioserver 均 0.0% CPU，音量 1→2→1 正常并恢复 1/15。④ 开源 HDR10+(ST 2094-40) libgui+surfaceflinger+libtonemap 链路沿用 S03 并完整保留于 S04-SHADE47。
- 下一步：待机主主观验收音画听感与真实观感；受保护/DRM(Widevine) 视频未测；AHAL_StreamAlsaBase refinePosition -1 日志刷屏列为后续独立抛光项；直接回退 vendor_a=V17(e1128c67)。
- 证据：`BASELINE.md;live-1221-01a2965a-w08/ag-v15.receipt.json;live-1221-01a2965a-w08/ag-v17.receipt.json;live-1221-01a2965a-w08/ag-v18.receipt.json;live-1221-01a2965a-w08/v18-csd/v18-csd.patch`

### 28 · USB-C 音频  
- 状态：`human`；时间：2026-12-19；Owner：—
- 结果：内核支持与播放器真实路由仍需分开验。
- 下一步：核 USB 类、AudioPolicy 设备及路由，区分模拟转接器和数字声卡。

### 29 · 蓝牙 A2DP 与 HID  
- 状态：`human`；时间：2026-12-19；Owner：—
- 结果：btlinux 控制器和基础开启已通过，外设长稳未齐。
- 下一步：先验证连接、休眠后回连和按键事件，核 sysbta 与实际音频路由。

### 30 · microSD 和 exFAT  
- 状态：`human`；时间：2026-12-19；Owner：—
- 结果：FAT 公开卷能用，exFAT 和唤醒后恢复未全验。与 UFS 开机无依赖。
- 下一步：等独立测试卡，先核只读识别和供电状态。

### 31 · CTN730 手写笔  
- 状态：`human`；时间：2026-12-19；Owner：—
- 结果：有输入节点，真笔配对和使用未证实。
- 下一步：核驱动、供电与 InputReader，区分磁吸充电与触控数据。

### HALL · 键盘合盖事件  
- 状态：`human`；时间：2026-12-19；Owner：—
- 结果：键盘恢复不代表霍尔开关正常。历史带坞睡眠会花屏。
- 下一步：只做驱动注册和开关事件路由核查，优先脱坞。

### 23 · 内屏 10 位 HDR 输出  
- 状态：`human`；时间：2026-12-21 13:27:03；Owner：—
- 结果：全链路5步单变量实装验收完成(boot_a=AB30-DITHER-GC df6d1f83/80a69259，vendor_a=TU03-HWC02-DC 66f98e9e，system_a=MEDIA32未动)：8/8平面AB30、8-bpc pingpong空间抖动、CRTC 93/94/95暴露GAMMA_LUT_SIZE=1024、HWC02全屏与kDefault叠加HDR保持AB30、display_id_0.xml线性0.323..420.0 nits生效(displayBrightnessNits=256.020020)；v04-kms 17组scan7与10组stock7(26/26回读)全过，零DPU/DSI/SMMU报错，已恢复息屏/音量1/无测试包。
- 下一步：请机主或仪器复核：灰阶色阶与高光、双DSI左右一致、144/120/60Hz切换、休眠恢复、实测面板色域与峰值亮度；以及在独立DRM-master窗口补测GAMMA_LUT非零R/G/B通道隔离与归零。MEDIA32锁定期间sf.patch待系统包解锁后合入。
- 证据：`BASELINE.md;live-1221-01a2965a-r6/install-01/v04.receipt.json;live-1221-01a2965a-r6/install-01/v04-kms.json;live-1221-01a2965a-r6/install-01/finalscan-1797830712852457100.json`

## 观察与复验（16）

### 36 · DP 失败回滚与外屏  
- 状态：`observe`；时间：2026-12-21 01:21:35；Owner：—
- 结果：ROLE03B正反两面机主确认外屏实显，HPD1、256B EDID双块校验正常、2xHBR2 D分配，2560x1440约60Hz，10Gbps Hub在。两面断电均DP退场且DSI 144Hz，临时断电为机主调整线材。回电脑双路与EP0正常。
- 下一步：实显通过。v2等三补丁原件和隔离测试在，未实装验证故障清理，不主动热拔或故障注入。4K、外屏音频未验。
- 证据：`live-01a293b9-r4/role03b/display-on-normal.log,display-on-reverse.log,display-off-normal.log,display-off-reverse.log,display-return.log`

### 04 · QMP 时钟与内外屏恢复  
- 状态：`observe`；时间：2026-12-20 12:51:52；Owner：—
- 结果：QMP模块实机Build ID与QMP01一致，主PIPE引用1，副PIPE及DP链路和像素时钟0。DSI连接，DP断开，未见匹配时钟报错。
- 下一步：只核直连。禁止诱发带坞睡眠；外屏两方向和重入仍待现场。
- 证据：`review-01a291a2/04-match.log,review-01a291a2/04-live.log`

### 05 · 拔坞附近意外重启  
- 状态：`observe`；时间：2026-12-19；Owner：—
- 结果：历史一次，尚无复位源。不与 F2FS 的用户态循环合并。
- 下一步：自然事件记录同次 boot_id、uptime、USB 时间线、PMIC 与 pstore。

### 06 · USB 传输在线但受电离线  
- 状态：`observe`；时间：2026-12-20 12:50:54；Owner：—
- 结果：本次启动81秒至1666秒，计数2890000升3038000µAh，32%至34%，净增148mAh，USB online与TCPM均1，VBUS约4.939V。数据configured。
- 下一步：前次300秒停滞本次未复现。未换线或重插，仍需独立输入电流与PMIC中断证据。
- 证据：`review-01a291a2/06-live.log,review-01a291a2/10A-asleep1.log`

### 43 · 跨重启证据留存  
- 状态：`observe`；时间：2026-12-20 00:16:21；Owner：—
- 结果：实机保留 1MiB ramoops，0.10264 秒后端注册，init 挂载 pstore，现有目录 0 项。主机已留自然挂起事件。
- 下一步：等待自然重启，在早期和系统服务后核非空及消费者清理。不能将空目录归因于引导覆盖。
- 证据：`dmesg ramoops,proc/mounts,init.rc 409–416,review-01a28ecc/01.md`

### APEX · APEX 早期启动异常  
- 状态：`observe`；时间：2026-12-19；Owner：—
- 结果：曾记录 bootstrap-apexd-failed，尚无完整首错现场。
- 下一步：自然复发时先收 bootreason、apexd、init 和挂载时间线。

### 08A · Wi-Fi 指定网络搜不到  
- 状态：`observe`；时间：2026-12-19；Owner：—
- 结果：已有 ath11k 扫描时钟修复，当前不能假定所有 AP 都通过。
- 下一步：同一次扫网对照内核 BSS、native、框架与目标 AP 时基，不导出附近网络列表。

### 08B · Wi-Fi 自然断流  
- 状态：`observe`；时间：2026-12-19；Owner：—
- 结果：历史负载下无线断流，ADB 掉线本身不能证明固件崩溃。
- 下一步：保留首个断连事件、固件日志、链路、IP、DNS 与时间线。

### 08C · ath11k 异常恢复  
- 状态：`observe`；时间：2026-12-21 20:56:06；Owner：—
- 结果：实机 ath11k Build ID 5a54d367 (W02)。意外捕获真实 ath11k_pci RDDM 固件崩溃(t=867.766s, fw 0x10121492)，驱动自动触发硬件重启并在 1.26s 内恢复关联 <WIFI_SSID> 与无线 ADB。历史 4 段清理模拟各百轮通过。
- 下一步：继续自然观察，不主动诱发固件崩溃。
- 证据：`BASELINE.md;review-01a28ecc/wifi08c.py;review-01a28ecc/radio.log`

### 15 · 显示侧 SMMU 异常  
- 状态：`observe`；时间：2026-12-19；Owner：—
- 结果：旧 cb=13 报错与跑分卡顿时间没有重合。
- 下一步：对齐 fault 时刻、上下文、导入对象、释放和 fence。

### 17 · OpenGL ES 与 Vulkan 能力  
- 状态：`observe`；时间：2026-12-21 16:34:55；Owner：—
- 结果：V10 已装 EGL 10 位，RGB10A2 配置 0 到 12 个，原 8 位选择保留。FD650 离屏精确回读 500/701/202/3，V11 核对库哈希未变。
- 下一步：后续仅复核新版本窗口兼容和 Vulkan Profile 旧缺项。EGL 10 位配置缺失已解除，未宣称 Vulkan 1.4。
- 证据：`live-1221-01a2965a-r6/install-01/close-v11/RESULT.md`

### 18 · 内存、zRAM 和休眠调度  
- 状态：`observe`；时间：2026-12-20 00:29:54；Owner：—
- 结果：zram0 启动 12.39s 生效，实有换入换出，PSI 均值 0、OOM 0。自然 s2idle 4 成功 0 失败，均先挂起再 ep0out 与 HS-PHY 告警，RTC 唤醒。
- 下一步：关联 01/03。需采事发唤醒源、主机 PM 和在途请求，带独立救援再控压。当前不能把 USB 当休眠起因。
- 证据：`review-01a28ecc/18.md,review-01a28ecc/01.md`

### 20 · Venus 固件首次异常和恢复  
- 状态：`observe`；时间：2026-12-21 16:34:57；Owner：—
- 结果：V11 含编码器退出清理。HEVC、AVC 在 1080p、4K 间依次编码和回解再切回，五组成功。服务 PID、故障计数与崩溃记录不变。
- 下一步：正常释放和重入已通过。保留真实固件异常、streamoff 失败与恢复的观察，不主动诱发。
- 证据：`live-1221-01a2965a-r6/install-01/close-v11/RESULT.md`

### 25 · 前后摄与对焦  
- 状态：`observe`；时间：2026-12-20 21:33:32；Owner：—
- 结果：机主验收通过后摄首次对焦、保存、补光和成片清晰度，按用户要求保留现状。旧列表和选择修复后实拍 3264×2448，机主确认清晰，元数据 FIRED，最终熄灭。
- 下一步：本轮相机收工，不再要求操作。前摄完整拍摄、独立无补光和快门重复扫焦时延仅保留观察。
- 证据：`native35-01a291a2-r3/clarity25/accepted.md,native35-01a291a2-r3/clarity25/rear-native.log,native35-01a291a2-r3/clarity25/size-change.log`

### 37 · 内核和模块配套  
- 状态：`observe`；时间：2026-12-19；Owner：—
- 结果：FS48 已实测 121/121 模块 ID，106 boot 加 15 vendor，6895 导入无冲突。
- 下一步：变更后从最新镜像解包比对实际 boot.load、依赖、版本符号和加载顺序。

### 44 · 长期待机与稳定性  
- 状态：`observe`；时间：2026-12-20 12:11:45；Owner：—
- 结果：机主先发现关机后按组合键进TWRP，另一主机可能有操作。SID0显示KPD冷启和KPDPWR_AND_RESIN，TWRP未启用PSTORE，不能归因为睡死或刷写。
- 下一步：按机主要求暂停追查，复现再沟通。原待机分组仍未验。
- 证据：`review-01a291a2/44-twrp.log`

## 有阻塞（1）

### 10C · PPS 与 SMB1396 异常退出  
- 状态：`blocked`；时间：2026-12-20 14:02:44；Owner：—
- 结果：07双面固定PD和回电脑均关泵，0016独立KO通过modpost，未替换。C17 PPS7的容错和提速未照搬。
- 下一步：维持enable=N，禁用路径已核。电芯、短时保护及I2C永久异常关断未证实，不启泵。
- 证据：`build-01a291a2-r2/10C-07.log,build-01a291a2-r2/target-pps-r2.log,review-01a291a2/10C-teardown.log`

## 暂缓（7）

### 33 · 电脑直连 USB 3.x  
- 状态：`deferred`；时间：2026-12-21 02:11:26；Owner：—
- 结果：机主明确接受电脑直连USB 2.0，停止推进。ROLE03B接坞正反均10 Gbps，直连两面High-Speed，EP0和传输正常。
- 下一步：保持现状，只有机主明确要求时再开，不自动排测。
- 证据：`live-01a293b9-r4/role03b/33-post-display.log,live-verify.log`

### 27 · 人脸识别能力  
- 状态：`deferred`；时间：2026-12-19；Owner：—
- 结果：未确定 A17 可用的原生人脸 Provider。
- 下一步：先查传感器、授权和原生接口支持，不能冒充安全等级。

### 41 · 4 KiB 与 16 KiB 页兼容  
- 状态：`deferred`；时间：2026-12-19；Owner：—
- 结果：当前内核 4 KiB，仅已核准 17 SSC 和 9 QSEE/指纹专有件例外。
- 下一步：按模块和确切哈希核对，其他源码 ELF 保持 16 KiB 对齐。

### 38 · 同源全量构建  
- 状态：`deferred`；时间：2026-12-19；Owner：—
- 结果：D 盘不可用，已恢复最小 E 盘环境与部分源树。
- 下一步：核 ACK、AOSP、工具链、设备树、固件及清单，先从已验输出反推缺项。

### 42 · SELinux 正式收口  
- 状态：`deferred`；时间：2026-12-19；Owner：—
- 结果：机主要求功能修复后再做，当前为 Permissive。
- 下一步：按真实调用方、标签和最小权限逐项归因，禁止批量放行。

### 45 · A/B OTA 与回滚  
- 状态：`deferred`；时间：2026-12-19；Owner：—
- 结果：A 槽成功位可用，B 槽与 OTA 未验。
- 下一步：只读核 update_engine、快照与分区布局。

### 46 · 社区复刻  
- 状态：`deferred`；时间：2026-12-19；Owner：—
- 结果：已有 FS48 源码修复和恢复环境，完整上游依赖与授权资料仍需整理。
- 下一步：依赖 38，核干净仓、工具版本和最小构建输入。
