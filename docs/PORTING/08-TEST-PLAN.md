# 验证方案

1. 离线：核对 system/vendor API、boot header、DTB/DTBO 条目、分区布局、VINTF 矩阵和模块信息。以分区文件和哈希锁定样本。
2. 构建：按各源码线记录工具链、配置、补丁和 Git SHA。检查 DTB、模块符号、`modpost`、`Module.symvers` 和产物 SHA256。
3. 真机授权后：先验证启动和日志回收，再按子系统检查 native DPU/DSI、刷新率、触控与恢复、DSP 保护、GPU 硬件渲染、无线、电源与温控。规定清楚每项的环境、预期和回滚条件。

验证等级沿用任务书的 `VERIFIED_DEVICE`、`BUILD_ONLY`、`CODE_PRESENT`、`INFERRED`、`UNKNOWN`、`BLOCKED`。上游项目的真机记录只对其指定产物、设备和测试条件有效。
