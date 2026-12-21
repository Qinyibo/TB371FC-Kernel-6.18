# NET35 · 本机验证记录

2026-12-20 · AOSP 17 QPR2，ACK 6.18.65。由 07-level + UG35 + MEDIA32 起步，只写 boot_a 一次。未写 system、dtbo、B 槽或用户分区。WPD 样本由机主另行允许，使用独立空目录后清理。

## 从故障到恢复

UG35 原先已能建立网卡。实机日志显示 netd 需要的 CT、FTP/PPTP helper、IPv6 rpfilter 和流量控制过滤器缺失。转发规则未安装，来自电脑的外网连接全部被丢弃。原始失败基线在上级 build-01a291a2-r2/35-net-failure.log。

这次在原生 ACK 补齐 9 项内核配置。GRE 状态放回 conntrack 已有的按网络命名空间分配区，初始化先于协议使用，清理沿用 conntrack 的 netns 退出。未手改版本表，也未手动修改防火墙、路由或代理。

原机开机的 TB371FC_TAKEOVER 确认显示控制器须先停止 4 个接口和 6 个控制路径。用驱动现有 enable_timing 和带超时的 reset 接口，在切换地址空间前完成接管，失败时退出并归还电源引用。保留原有 DWC3 连接态管理。DSI 传输准备和 SCM 调用的时钟、电源、带宽引用按结果配对，DMA 申请与释放对称按页处理。旧诊断打印和 6 个无消费者的诊断导出未回植。旧启动内核没有完全等同的源码树，本次为新的可验证内核版本。

## 实机结果

- 界面由机主确认显示正常。32.2 秒内 Android 开机完成，A 槽标记成功。用有线端读取动态 TLS 端口，匹配设备、启动 ID 和 adbd。三个活动分区回读哈希相符。电荷泵保持 N。
- 开 USB 调试共享 2 轮，关 USB 调试纯 RNDIS 1 轮。Windows 在两种 PID 下获得 DHCP 配置，DNS 与网关均指向平板。绑定指定 USB 网卡、向其网关做 DNS 查询，用正常证书验证访问百度和腾讯，三轮均收到 HTTPS 200。微软站点三轮为 HTTPS 403，TLS 成功，未计为业务访问成功。关闭共享恢复 4ee7，IPv4 转发关闭。证据在 net35-tether-1.log、net35-tether-2.log、no-debug.log、https-1.log 到 https-3.log、restored.log。
- 机主在系统设置选择 MTP 和 PTP，分别通过 Windows 便携设备接口把新建的 1,048,833 字节二进制样本和 5,972 字节 JPEG 传入内部共享存储，平板端校验并经 Windows 读回，SHA-256 一致。MTP 在熄屏唤醒后再次读回一致。清理时首次 Windows 异步删除结果读取异常，核实文件已消失后仅移除空目录，并复查两目录不存在。第二次复用同一测试样本，Windows WPD 异步复制返回 Canceled，重新传输 1,048,833 字节逐字节一致，设备样本和空目录已清理。取消只证明主机请求已取消，未测连续大文件。
- 开机仍有 interconnect debugfs 两个字符串节点模式警告。平台已有的闪光灯寄存器读取失败也仍在，未启用闪光灯、相机或麦克风。没有将它们标为已解决。

## 复核

原生代码改动为 01-dpu.patch、02-scm.patch、03-dsi.patch、04-existing-dwc3.patch，基于此前的网络隔离树。make -j12，.config 为 9b1d2bcd46ddba3faf56282838d068d6f78be115c7b30374ed54051fec92a1c3。9 个固件和 121 个模块的 6,895 处版本绑定通过，BTF 三处函数原型检查通过。pahole 1.22 的 DW_TAG_label 诊断不作为验证结论，见 btf.log。构建与实装证据在 run-100750.log、pack.log、abi.log、net-write.log、boot-health.log。两个只读评审任务 5f5df0a32dd14fdb87942bcbf0292787 和 0eda8e6fb85c31de7e40dc83e34c0339 均成功，源码与实机由本机独立核验。
