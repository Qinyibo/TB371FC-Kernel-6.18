# #23 · V02 单独实装 HWC01

机主已交办 #23 实装。V01、B01 已完成。当前基底为 AB30、TU03、MEDIA32。保持 A 槽和用户数据，单次实装一个目标分区。接手时以 BASELINE.md 和现场精确回读为准。

| 角色 | 文件 | 字节 | SHA-256 |
|---|---|---:|---|
| 当前 boot_a | boot-ab30-01.img | 31666176 | `14d8f4fce89a77e81f1d18ecb23e01081d4cd871d715312c7971f9952d486252` |
| 当前 vendor_a / V02 回退 | vendor-TU03-67f179d5.img | 110546944 | `67f179d5172b322f5aa762ae6ae416bb12aaac6b36125bf2f591a8ccc039a7ba` |
| V02 新 vendor_a | vendor-TU03-HWC01-2098e83b.img | 110546944 | `2098e83b3f9aa11205d9c61ad6d85e66da57b6335bd12c6f6873487298ee2519` |
| system_a 核对 | system_a.img | 1330266112 | `c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf` |
| B01 回退 | ROLE03B-a9b5dd84.img | 31666176 | `a9b5dd84cc888509646dd934cb44cdfd60912a0a025502aaa57ba63a1d75aff7` |
| V01 回退 | vendor-PHOTO25-af1fdf65.img | 110546944 | `af1fdf659224e64e629b74c7c00233f29e1a9e31fdccccd307c10d9c639a6515` |

## V02 正向

在原台式机 `<HOST_HOME>\Documents\Codex\2026-12-21\tb371fc-android-17-qpr2-ack-6-2\work` 中执行，当前窗口的 `TB371FC_OWNER` 应与 NEXT #23 实际领取者一致。核验 `site7.py AB30 TU03` 和 `BASELINE.md` 的条件后执行第一步。当前 HWC `93957620c834de35b5f8eba78b1e71acec5c4820e6ff0edbffcb8bbaaca587a7`，目标 `881e1a607f4d5876ac57d7b5b7074690e19aa0c45c0a53e100a20144180fd330`。两份 vendor 只差这个服务，696 项的其他内容及标签一致，见 `vendor-gates.log`。

第一步进入有线恢复模式，生成本次变更记录。

```powershell
python.exe -B -u .\install7.py enter v02 vendor AB30 TU03 TU03-HWC01
```

核对 READY TWRP。V01 曾在请求 recovery 后停在 bootloader。若复现，先保留 90 秒现场，用 see7.py 确认，按 install7.py 中的 fbgate() 核同机、A 槽与供电。若证实在正确的 bootloader，向已核实的串号执行一次 fastboot reboot recovery，再用 tw_find() 和 tw_state(t,"AB30","TU03") 核实 TWRP。

第二步在同机 TWRP 确认 vendor_a 已卸载、容量与基底一致，再执行单次写入。

```powershell
python.exe -B -u .\install7.py write-once v02 vendor AB30 TU03 TU03-HWC01
```

等到 VERIFIED 后复测。若连接中断或状态异常，保留 90 秒并核实分区内容与 .attempt、收据，凭实际状态决定恢复动作。

## 分步回退

选择与当前实装相符的一行。先执行 `enter`，核对目标模式和镜像后，另行执行 `write-once`。每个操作号只用一次。

| 实际状态 | 恢复后 | 操作参数 |
|---|---|---|
| AB30 + TU03-HWC01 | AB30 + TU03 | `undo-v02 vendor AB30 TU03-HWC01 TU03` |
| AB30 + TU03 | ROLE03B + TU03 | `undo-b01 boot AB30 TU03 ROLE03B` |
| ROLE03B + TU03 | ROLE03B + PHOTO25 | `undo-v01 vendor ROLE03B TU03 PHOTO25` |

V02 回退命令如下。两条分别执行，中间核对 TWRP。其他回退将动词后的参数整体换为表中对应行。

`python.exe -B -u .\install7.py enter undo-v02 vendor AB30 TU03-HWC01 TU03`

`python.exe -B -u .\install7.py write-once undo-v02 vendor AB30 TU03-HWC01 TU03`

若 Android 无法启动，按实际状态用同机有线恢复。V02 对应 `E:\TB371FC-Repair-1219\live-1221-01a2965a-r6\vendor-tu03\vendor-TU03-67f179d5.img`，在 TWRP 核对映射、卸载、分块与整包 SHA、回读。B01 对应 `E:\TB371FC-Repair-1219\live-01a293b9-r4\role03b\ROLE03B-a9b5dd84.img`，在 bootloader Fastboot 核对 is-userspace=no、原机 A 槽、容量和供电。每步恢复后核验实际启动结果。
