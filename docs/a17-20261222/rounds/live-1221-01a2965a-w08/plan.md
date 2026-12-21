# #08D · 无线唤醒实装与回退

机主要求原生硬件唤醒并授权本次刷写。原台式机，A 槽。保持 S03、其他分区及用户数据。每次一个分区，按真实收据选择正向或回退，每步独立核验。

W01 保持 K2 内核、其余 105 个启动模块、固件和加载顺序，更新 ath11k.ko 与 Wi-Fi 端点 DT 属性 wakeup-source。WR01 对照按字节一致，候选 6904 个版本 CRC 通过。V12 在 V11 的 698 项上只加 etc/wifi 和 wpa_supplicant_overlay.conf。

| 镜像 | 文件 | 字节 | SHA-256 |
|---|---|---:|---|
| K2 | `live-1221-01a2965a-r6/ab30-dither-gc-pack/boot-ab30-dither-gc-01.img` | 31666176 | `df6d1f83b789e00a1acb04c98e7ee8366a2be8e8093ef48ca239661ac6be9594` |
| W01 | `live-1221-01a2965a-w08/w01/boot-K2-W01-e10d2031.img` | 31670272 | `e10d20310f07256bd2d9ddf6fe594c9600bdbaebc801e1437349f1ef3361c5db` |
| V11 | `live-1221-01a2965a-r6/vendor-tu03-hwc02-dc-aud02-hdr10pb-jdsp01-hz144l-egl10-hevcenc/vendor-TU03-HWC02-DC-AUD02-HDR10PB-JDSP01-HZ144L-EGL10-HEVCENC-7d86cd25.img` | 111747072 | `7d86cd25c4ce3360706fab47b38637c5f6e5c6b32187c32ad87096a5fa529a0a` |
| V12 | `live-1221-01a2965a-w08/v12e/vendor-V12-WOW-aa429701.img` | 111751168 | `aa4297019b605f5e32cde3be6e6e7be8569ec4584e868ddc05490428aae5578d` |
| S03 | `live-1221-01a2965a-r6/system-media32-hdr10p2-sf10/system-MEDIA32-HDR10P2-SF10-28978187.img` | 1329352704 | `289781872df1b479f399ab9c67202085c951a7bc91f76b5f7bc6620890c37bb9` |

操作目录 `<HOST_HOME>\Documents\Codex\2026-12-21\tb371fc-android-17-qpr2-ack-6-2\work`。按 BASELINE.md 先验 Android 现场和回退件。enter 核当前三个镜像并切入目标模式，boot_a 仅同机 bootloader Fastboot，vendor_a 仅同机 TWRP。等 READY 后单独执行对应的 write-once。每步检查回读、A 槽、USB 与已配对 TLS、硬件服务和实际模块。异常保留现场 90 秒，依据现场和 .attempt、收据判断，避免重复发送。

## 实装 boot_a · K2 → W01

`python.exe -B -u install8.py enter b01 boot K2 V11 W01`

`python.exe -B -u install8.py write-once b01 boot K2 V11 W01`

## 实装 vendor_a · V11 → V12

`python.exe -B -u install8.py enter v01 vendor W01 V11 V12`

`python.exe -B -u install8.py write-once v01 vendor W01 V11 V12`

## 回退 vendor_a · V12 → V11

`python.exe -B -u install8.py enter undo-v01 vendor W01 V12 V11`

`python.exe -B -u install8.py write-once undo-v01 vendor W01 V12 V11`

## 回退 boot_a · W01 → K2

`python.exe -B -u install8.py enter undo-b01 boot W01 V11 K2`

`python.exe -B -u install8.py write-once undo-b01 boot W01 V11 K2`

若启动异常，原机物理恢复后先核同机、供电、A 槽及镜像。恢复 W01 对应的 K2 时，在 bootloader 核 is-userspace=no 后使用以下命令。V12 的回退为 V11，在同机 TWRP 先核映射、基底和未挂载状态，分片并整包核验后写入和回读。

`& 'E:\android-sdk\platform-tools\fastboot.exe' -s $VerifiedSerial flash boot_a 'E:\TB371FC-Repair-1219\live-1221-01a2965a-r6\ab30-dither-gc-pack\boot-ab30-dither-gc-01.img'`
