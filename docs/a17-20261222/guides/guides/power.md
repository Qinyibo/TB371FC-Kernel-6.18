# 充电 · 选当前子项

以下相对路径以 <PROJECT_ROOT> 为根。只查本题涉及的小段。旧候选不得替代实测。唯一在机参考见 [BASELINE](../BASELINE.md)。

## 10A · 当前第一步

1. 先读 round1/apk2.log 末尾和 verify-apk.log。上次台式机后台 apk 仍在安装，extract.log 表明签名校验过的工具包另解压在 /root/llvm-env/usr，Alpine clang 21.1.2 能启动。旧下载 *.part 不是成品。不要同时跑第二个包管理进程。
2. 在原台式机用 TB371FC-Rescue-1219，进入 /root/ack61865，核 Makefile 6.18.65。若没有这个发行版就做主机测试和代码检查，绝不从笔记本挂载或修改共享虚拟盘。若编译器定位不到 resource-dir，先比较 clang -print-resource-dir 和 /usr/lib/llvm21/lib/clang/21/include，再用真实匹配头文件。发行版 Clang 只做编译诊断，不得冒充锁定工具链。
3. ACK 提交 c22205f6c5bc5c483d45ffd8d39340a505976a2a。round1/ack 为源文件摘录，board 为按 m1/M1-base.diff 和 0002–0009 叠加后的文件，m1 八项原哈希已验。板级目录 TB371FC-Kernel-Evolution/aosp17/kernel/power。先查 unified/board-series.sh，严禁把补丁叠到错误顺序。0010 仍在 round1/charge，未接入该脚本。
4. 在隔离树重放 0010，校对 qcom_pmic_typec_port.c 与 qcom_pmic_typec_pdphy.c 两个结果。以实际函数运行 python3 power-test.py charge/qcom_pmic_typec_port.c（在 round1，需 gcc），重新验证最终版及失败分支。首次 PASS 为 128 类结果 × 436 电压值 × 100 请求，还有插拔、延迟回调、换挡、寄存器失败。它不覆盖 PHY 和真实调度。之后刚改过 PD_HEADER_EXT_HDR，尚未跑目标对象编译。
5. 针对候选再查零请求是否还可能是 PD 暂停、APSD 迟到跨会话、同一连接重复启用 sink 以及限流失败后硬件是否仍处于旧模式。500mA 与 1600mA 是旧日志中的值，不能把它当通用可供能力。保留既有 24W 高压上限及 3A 上限。不要把安全降额宣称为提升充电速度。

## 10B · 固定 PD

实机声明固定 5V/3A、9V/3A、12V/2.5A，PPS 3.3–11V/3A。实机 QMP01 中 qcom_pmic_tcpm 的 Build ID 与回读一致，确认高压限额为 24W。历史 65W 源曾掉压。单独核 0007 在收到 Source_Cap 时写入的许可与 0008/0009 的换挡回退。当前 0010 只加了有效数据包判断等约束，未证明 5V 许可恢复完整，也不能从无合同标志推断已经授权高压。没有板级依据不写新的寄存器值。

## 10C · 电荷泵

round1/pps/tb371fc_smb1396_pps.c 为反馈补丁与 v2 的组合，按 LF 归一化与归档候选一致。未证明与 release 所需的统一 OOT 输入完全一致。先核原始哈希、Kbuild 及应用顺序，避免把缺失构建输入换成任意旧源。保持 enable=0。验证锁存、禁用不写硬件、降压失败和拔线、温控退场，平均电流不得单独承担瞬态保护。旧实机的 PD 9V/3A 合约与启泵记录不能证明 A17 达到 27W 或 35W。

## 在场矩阵

电脑口、常规 USB-A、只有固定档的 PD、PPS、多口重分配分别测。记录线型、负载、温度、SOC、PDO/APDO、请求上限和回读，以及外置表测输入与电池净充入，勿混算。只协商共同支持的档位，不引入品牌白名单或私有协议猜测。禁止主动触发危险故障。
