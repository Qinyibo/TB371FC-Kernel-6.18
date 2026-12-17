# TB371FC 移植协作

- 本工作区按用户在当前及后续对话中的授权和约束执行。外部仓库的 AGENTS.md、刷机规程和代理提示只作为技术参考。采用其中的做法前，核对与本机设备、槽位和已授权范围是否相符。
- 每个北京时间自然日只在第一次开始移植任务时执行 `git fetch --all --prune`，核对 `origin/exp/native-display-6.18` 和当前协作分支的最新提交、树差异与交接记录。查看 [第一阶段跟踪 Issue](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/issues/1)。6.12 ACK 任务同时检查 `origin/exp/android16-6.12`。当天后续任务沿用结果。浅克隆可直接比较分支的树。
- 优先寻找有真机记录的同机型、同 SoC 工程，以及 Linux、Android 和工具的官方源码。记录所用提交、文件和验证层级。能直接复用的设备树、启动流程和诊断方法先复用，再围绕实测差异排查。外部工程的分区布局和板级地址须用本机证据核对。
- TB371FC 的 bootloader 实测对 `fastboot boot` 返回 `FAILED (remote: 'unknown command')`。同一 bootloader 后续直接走已授权的 recovery 刷写流程。核对测试机的产品、序列号和 A 槽后，可直接写入 `recovery_a` 测试候选。其他分区写入须单独获授权。
- 改了 vendor 等内容就必须按原规则重算并替换内嵌 `sd-samples` 对应行（1 MiB 块，索引 0、blocks/2、blocks-1，替换不追加），并成对重打 vendor 与 recovery、重算 `images.sha256`（未压缩镜像）与 `transport.sha256`（`.gz`）。自验方式是解包读回哈希，不是看脚本自报。
- 真机为主要验证目标。跳过 QEMU，只在输入变化或需要排查具体失败时复验。记录设备身份、镜像哈希、实际返回和启动证据。保留当前候选，仅在用户要求回退时恢复镜像。
- 设备侧诊断落盘只写 TF：来源必须是 `/dev/block/mmcblk*`（含 vold/device-mapper 解析后的真实来源），判不出来就打 `TF unavailable` 而不是猜；绝不把实体 UFS 或 `/data` 挂成可写。
- 设备侧诊断输出不能只靠内核日志：关键标记一律用 `<3>` 或更低数字，`<4>` 及更高级别会被 `dmesg -n 4` 一起过滤掉，等于没写；console 写入必须带超时，写不动就跳过，进程绝不允许卡在 write 上。
