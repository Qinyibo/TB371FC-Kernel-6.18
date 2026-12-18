# [[TB371FC-M3-REPORT]] C208 · 2026-12-13

## 实机基线

机内 UFS A 槽，Venus01 + C208。沿用 C206 的后摄 RAW10 与 Venus 路径，专项数据见 ../m4-camera/C206-HANDOFF.md。C208 没有重测这些专项。未改 system、userdata、metadata 和 B 槽，未推送。相对路径从本文件夹算起。

- 当前 ../m4-venus/boot-venus01.img，40,935,424 B，SHA-256 a064b7f77b74c4be709573f227b17849f8c16ff8fa2eb2f9462c6aede5baf240
- 当前 ../m4-venus/vendor-c208.img，564,076,544 B，SHA-256 2b031db477c4e237a86e7bcb49205fbae23bcf1e48ab588729c41011a0ee9d80
- 已验前一版 ../m4-venus/vendor-c207.img，563,920,896 B，SHA-256 9551d4a7b6252e83447d78ace9a3cd759dcd2a661cc6ecae674ba224de8fbb45
- 两版各独立打包两次 cmp 一致，TWRP 按精确字节回读一致。C208 为 3191 项，0 unlabeled，18 个 vendor 模块未变。见 build-c20{7,8}*.log、delta-c208.log、c208-flash.log。只在必要时按原身份、电量与哈希门禁走原回滚流程。

## 结果与边界

1. 3db7be912e97cd5376466f0f114845d217b60033，C207。只给现存 Widevine 服务提供固定 VNDK34 的私有 libcrypto，清除 CBS_init 缺符号及关联唤醒锁，未覆盖系统及 vendor 公共库。验证注册与进程存活，未验授权内容播放。仍有专有输入，发布前需要合规提取。
2. 3b6480e4fe4f0acb74066a8ad534ffc10a6cbca6 和 53d0c66cf0536bce24f1de2ff101b60205e91bde。校验本机拓扑、频率与节点，锁定 Pixel libperfmgr 来源。隔离构建使用相对 out，lunch tb371fc trunk_staging userdebug，m -j4 nothing 成功，操作见 power/INTEGRATION.md。没有改 release_config_map.mk。单目标构建与打包可复核，尚未全 ROM 冷编。
3. C208 移除 example 二进制、rc、VINTF 和旧标签。真实 AIDL IPower V7 与 libperfmgr 启动，保留 4 个最低频率节点，3 项限时提示，8 个投票值，不与温控争写上限。打开系统设置时，CPU policy0/4/7 (kHz) 及 GPU (Hz) 从 300000/710400/844800/305000000 到 1171200/1766400/1862400/490000000，约 600 ms 后恢复，最高频率不变。见 c208-pstat.log、c208-launch.log、c208-launch2.log。不能据此声称应用提速。
4. 机内启动 13.54055 s 处理 boot_completed，User 0 已解锁。GPT 22 对通过。cpustatsd 的八核 BPF 统计 60 s 有增量。372.78 s 复查 system_server 918、Power 594、Widevine 584、cpustatsd 715，Asleep，Wake Locks 为 0，电量 38%。见 c208-gpt.log、c208-cpu.log、c208-late.log。接电脑时 USB 活跃，不能算深睡验收。
5. 未闭环。相机 provider 2.4 仍重启，Android 枚举为 0。实机 permissive，c208-avc.log 可见 Power 写频率节点的拒绝。原 vendor 策略 30.0 与 A17 不匹配。隔离图原本 BuildingVendorImage=false，system/sepolicy/build/soong/build_files.go 跳过整组 vendor 输入，生成 1 字节 CIL 和空标签表。须先从板级配置恢复真实策略编译，核对实际标签与权限，禁止直接刷入空产物或只改版本。

本地提交 2d51403ae5e3fc4573267ba0fc2b7fff189effb0
