# 10B · PS_RDY 与 VBUS 到达顺序

2026-12-20 11:55。未改在机系统。ACK c22205f6 的 tcpm.c 与 round1/board 对应文件哈希相同。补丁 0014-tcpm-contract.patch 的 SHA-256 为 e054185c3c46abab1199ce543b2e6df6de2ec397fb9510bd093ececce231276f。与 0010–0013 不同，0014 修改 tcpm.c，涉及通用 TCPM 模块，需要单独评审。不能沿用上次 qcom_pmic_tcpm 的 ARM64 成功结论。

原版延迟 VBUS 直接报 READY，限流调用未执行。VBUS 已到且许可写失败，原版仍宣布 9V。候选合并两条完成路径，限流失败不发布新电压或电流；明确失败转入原生 ERROR_RECOVERY 并将错误返回待处理的可调供电请求。无可选限流回调的设备保留原逻辑。断开仍清零缓存。没有新增寄存器值。

实测为主机模拟。使用两个真实状态分支、实际限流函数和 0010–0013 板级控制函数，模拟寄存器、计时及通知。两种顺序、14 处错误组合、重新进入、限额及无回调通过。未验整机并发、硬件输出、完整状态机和 ARM64 编译。两种顺序均复现 12V 直回 5V 后 allowance=04、AICL=00。不能把过渡前的 5V 待机直接当作回落。继续保留未验收。

在空目录内，R 为 round1，E 为 review-01a28ecc，K 为已重放 0010–0013 的临时树。先用 pd-pair.py 生成 joined.c，再将 tcpm.c 的 LF 副本放在 K 的相同路径下并应用 0014。
```sh
f=drivers/usb/typec/tcpm/tcpm.c
python3 "$E/pd-pair.py" "$R" "$K"
tr -d '\r' < "$R/board/$f" > "$K/$f"
git -C "$K" apply --check "$E/0014-tcpm-contract.patch" && git -C "$K" apply "$E/0014-tcpm-contract.patch"
python3 "$E/pd-transition-test.py" "$R/board/$f" "$K/$f" joined.c
cc -std=gnu11 -DBEFORE contract-before.c -o before && ./before
cc -std=gnu11 contract-after.c -o after && ./after
```
保留 10B.md、joined.log 对照。主机 Windows Zig cc 实测另开 -Wall -Wextra -Werror -Wno-unused-function。