# TB371FC · HANDOFF
修订 249 · 2026-12-17T02:06:37+08:00 · 由 hub.py 生成，禁止手改

源码 exp/a17-qpr2-batch3 @ 06eacc849679670a321371ac776ec5579a7845ea · 已跟踪改动 4
工作树 <HOST-HOME>/.codex/worktrees/tb371fc-a17-batch3/TB371FC-Kernel-Evolution
-  M aosp17/device/lenovo/tb371fc/device.mk
-  M aosp17/device/lenovo/tb371fc/rootdir/fstab.tb371fc
-  M aosp17/device/lenovo/tb371fc/sepolicy/vendor/file_contexts
-  M aosp17/device/lenovo/tb371fc/sepolicy/vendor/hal_tb371fc.te
设备记录 twrp_no_userdata_mapper · 2026-12-17T01:35:56+08:00 TWRP 3.7.1_12-0 A; 74% charging 4098mV; 3 images readback OK. /data not mounted. Last Android CP Error GC segment 146. No repair. · QMP01 + PNO01
设备记录永不代替当前读数。未登记的进程、编译、刷机与 ADB 均须另核。
登记执行 1 · 在途 1 · 设备持有人 Codex-1217-A
最近任务事件 {"id": "48", "action": "note", "actor": "Codex-1217-A", "rev": 249, "time": "2026-12-17T02:06:37+08:00"}
可领取顺序 04、43、36、05、01、03、02、06

## 在途、最近更新和优先候选

### #48 启动约1.5小时后 F2FS CP Error 导致 /data 写入 EIO 与 Zygote 崩溃循环（停在启动动画） · 执行中 · Codex-1217-A 接班号 241 · build,device,repo · 源码基线已变
FS48已过离线预检；验证旧版首次接入无线开关0未开启，主机监听修复7项测试通过，现PID60816。DS cf2c90a012366095504270d19f145e00输出超限，隔离小测试e46efb7438af319a8b3f77ac41d5db41已验。备份PID64188持续，未写入。归档远端1ce3fe9f0，Release images-20261216 9/9哈希一致。
下一步 → 等到VERIFIED且同机、回退条件成立，按FS48.md执行；复核原生检查、SSA及长稳
关联证据见 D:\capture\TB371FC-20261217-FS48\FS48.md
**在途勿重发** {"id": "fs48-1217-backup01", "kind": "test", "started": "2026-12-17T01:41:45+08:00", "plan": "机主授权备份后原生fsck。只读加密userdata 112170184704字节，备份隔离至D盘非同步本地，禁止云传。并行准备fstab check及同步修复，离线DeepSeek 2dfb02dd395e2b395f75a9d2192d0b8a", "base": "da1c0a45b909a6c8bc120bff48ffeab62432b09ae513a0f50be302a554e39593"}

### #46 跨开发者复刻 · 受阻
离线证据与缺口已核对，缺专项授权/独立构建/长时现场条件，标记 blocked
下一步 → 保持当前基线；待专项计划与安全条件后再单变量推进
关联证据见 D:\capture\TB371FC-20261216-OpenCode\38-46-release\release-readiness-offline-audit.md

### #45 A/B 更新、成功标记与回滚 · 受阻
离线证据与缺口已核对，缺专项授权/独立构建/长时现场条件，标记 blocked
下一步 → 保持当前基线；待专项计划与安全条件后再单变量推进
关联证据见 D:\capture\TB371FC-20261216-OpenCode\38-46-release\release-readiness-offline-audit.md

### #44 长期稳定性与待机 · 受阻
离线证据与缺口已核对，缺专项授权/独立构建/长时现场条件，标记 blocked
下一步 → 保持当前基线；待专项计划与安全条件后再单变量推进
关联证据见 D:\capture\TB371FC-20261216-OpenCode\38-46-release\release-readiness-offline-audit.md

### #42 SELinux 正式收口 · 受阻
离线证据与缺口已核对，缺专项授权/独立构建/长时现场条件，标记 blocked
下一步 → 保持当前基线；待专项计划与安全条件后再单变量推进
关联证据见 D:\capture\TB371FC-20261216-OpenCode\38-46-release\release-readiness-offline-audit.md

### #38 同源全量构建 · 受阻
离线证据与缺口已核对，缺专项授权/独立构建/长时现场条件，标记 blocked
下一步 → 保持当前基线；待专项计划与安全条件后再单变量推进
关联证据见 D:\capture\TB371FC-20261216-OpenCode\38-46-release\release-readiness-offline-audit.md

### #04 QMP 初始化超时和 PIPE 时钟重复关闭 · 待推进
QMP01 在 MEDIA32 重启后运行正常：模块 Live、USB/键盘/触控板在线，无重复关钟告警；带坞 DP 首错复测待条件
下一步 → 安全条件下带坞/DP 复测并观察重复关钟告警；异常回退 boot-kb01
关联证据见 D:\capture\TB371FC-20261216-OpenCode\04-qmp\post-boot-20261216-check.txt

### #43 异常重启后没有上一次的末期记录 · 待推进
已完成 #43 持久日志方案只读评估（pstore/ramoops/RP01 结论、PSTORE_BLK/PMSG/FTRACE 当前配置与约束、主机转发唯一安全补充）；未改配置/DT/分区/设备，待专项授权
下一步 → 无跨重启持久后端授权前不做新持久化修改；下轮异常现场用主机侧实时转发并保留原始证据
关联证据见 D:\capture\TB371FC-20261216-OpenCode\43-boot\persistent-log-backend-audit.md

### #36 HDMI 完整能力和持续热插拔 · 待推进
已完成 Gemini 指出的 #36 v2 回滚边界修正与隔离编译；未真机/未刷写，待再次复核与安全现场
下一步 → 保留v2隔离候选；现场带坞测试须等待#04/#36安全条件、回退与Gemini刷前复核
关联证据见 D:\capture\TB371FC-20261216-OpenCode\36-hdmi\dp-ctrl-v2-result.md

## 资料
原始证据与题号见 D:/capture/TB371FC-20261216-Gemini-Review/00-INDEX.md
历史基底见 D:\capture\TB371FC-20261217-FS48\partition-check.txt
长提示词 D:/capture/TB371FC-20261215-P0/TB371FC-A17-LONG-RUN-V3.8-UNATTENDED-20261216.md
在途作业先按原句柄核实，人工许可不继承。
