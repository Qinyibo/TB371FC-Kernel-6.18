# PMIC、充电、PPS、电量计和 RTC

- 控制器：PM8150/PM8150B、SMB1396、MM8013、PM8150 RTC、CTN730。
- 来源：`patches/ack-61865/0015-power-supply-qcom-pm8150b-pd-pps-icl-sync.patch`、`patches/peripherals/0003-power-supply-mm8013-recognize-tb371fc-pack-id.patch`、`docs/PORTING/72-2026-12-07-PD-PPS-FASTCHARGE-LOCATION-AND-CTN730.md`。
- 有效修复：PPS ICL 同步、VBUS 有效性检查、SMB1396 停止后读回、MM8013 pack ID 和手写笔充电控制。
- 配置：power_supply、SPMI PMIC arbiter、USB PD/PPS、RTC、thermal。
- 实机：冷启动电量、RTC、USB-PD 协商、PPS 读回、充电停止和笔槽状态。
- 跨 ROM：health、charger HAL、thermal HAL 和电量 UI 必须使用稳定 power_supply ABI。
- 状态：`DEVICE_VERIFIED`，部分 PPS 长时场景为 `PARTIAL`。
