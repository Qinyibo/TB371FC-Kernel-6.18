# 2026-11-27 UFS 真机隔离与收尾

设备为 spinel / HA1YBASN / A 槽，第二阶段内核 6.18.64-tb371fc-diag。

- v35 只启用 PHY，probe 返回 0，host 禁用。
- v36 host/PHY 启用并删除 reset-gpios，完整报告到达，link startup 失败，返回 -EIO，分区列表为空。
- v37 保留 v34 DTB，Image 仅将 GPIO 获取参数 GPIOD_OUT_HIGH 改为 GPIOD_OUT_LOW，host probe 返回 0，成功枚举约 126 GB sda 和 sda1–sda15。
- qemu 子目录归档上一阶段已运行的模拟记录，当前用户流程为真机优先。

各版本保留设备预检、刷写返回、时间线、完整第二阶段报告、候选哈希、DTB、构建命令与载荷清单。大镜像和 Image 保存在本机 artifacts。restore 子目录记录原 recovery 恢复及 Android 启动确认。源码级最终复位时序修复和介质读写验证待后续推进。
