# 休眠、电源管理和温控

- 控制器：PMIC genpd、CPUFreq/thermal、USB wake、s2idle。
- 来源：`docs/PORTING/64-2026-12-06-SENSORS-COLDBOOT-HALL-LID-AND-CPUFREQ.md`、`docs/PORTING/75-2026-12-07-S2IDLE-ENTRY-AUDIT.md`、`docs/PORTING/86-2026-12-08-PERIPHERAL-RUNTIME-HARDENING.md`。
- 有效修复：genpd sync-state 泄漏、SPMI inherited IRQ、USB gadget 保持唤醒、外设生命周期和 PPS 轮询收敛。
- 实机：s2idle 进入/退出、屏幕关闭 USB、CPUFreq、温控和冷启动电源状态。
- 跨 ROM：Suspend blocker、thermal HAL、powerhint 和 vendor init 不得回写通用硬件补丁。
- 状态：基础路径 `PARTIAL`，新候选黑屏问题阻塞完整回归。
