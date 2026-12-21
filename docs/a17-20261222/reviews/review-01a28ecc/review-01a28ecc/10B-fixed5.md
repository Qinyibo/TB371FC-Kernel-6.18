# 10B · 固定 9/12V 直接回落 5V

2026-12-20。0014 和 0015 均为未上机的独立候选。早前 Android Clang 22 的原版、0010、联合版编译只覆盖到 0013。

## 对照与效果

复用板级 0008、0009 和原驱动在退出时已经使用的许可清零、AICL 两位掩码和 USB51 设置。调压控制、24W 限制与泵开关未放宽。0014 的两条 TCPM 完成路径见 10B-transition.md。0015 仅在受电已开启、明确非零请求、目标 5000mV、前序配置成功且寄存器读到 FORCE_9V 或 FORCE_12V 时恢复 AICL 和清除固定许可。用带掩码的写入保留并发 Source_Cap 的 CONTINUOUS 位。代码不将 5V 请求视为实际 VBUS 测量。

|主机模拟路径|修订前许可 / AICL / ICL override|修订后|
|---|---|---|
|9V 直回 5V|02 / 00 / 00|00 / 14 / 00|
|12V 直回 5V|04 / 00 / 00|00 / 14 / 00|
|初始接收 Source_Cap 后仍是 5V|08 / 14 / 00|08 / 14 / 00|

上表为十六进制寄存器模型。若起点已是 08（新能力或 PPS），不清 08，也不把 AICL 状态猜成已恢复。此情形仍可能保留禁用的 AICL。不是全路径修复。写入顺序与硬件读回、并发以及固定电压合同的外部电流仍需实测。失败由 TCPM 转入原生错误恢复，测试模拟重入，未执行真实断电或协议复位。

## 复现

E 为 review-01a28ecc 完整路径，R 为 round1，K 为 usb-check.py --prepare-only 产生的 usb-tcpm-check 绝对路径。另开空目录。
```sh
python3 "$E/pd15-replay.py" "$R" "$E" "$K"
for f in contract15 check-rp joined; do
  cc -std=gnu11 -Wall -Wextra -Werror -Wno-unused-function -O0 "$f.c" -o "$f" && "./$f" || exit 1
done
```
实测工具为 Zig 0.13.0 cc，输出见 pd15-results.log。0015 SHA-256 6f788f79ebad40122eade4eaaed978dcaa154d723d7cef248d2df81916ac404e，LF 后 port.c 目标 d2f1e4910bab7e197f41e326b3f7a05544b29a674afec8789237aabadfa71878，tcpm.c 目标 87980b13d422e2a3c6b2ddd4ff78c469c60b6d50aeef8e714d932d6955c76080。

下一步为同一版 tcpm 和 qcom_pmic_tcpm 的完整模块构建及回退核验。保留同源 Module.symvers、板级源、原机环境与交叉复核条件。不要以旧编译脚本或原型对象代替正式产物。