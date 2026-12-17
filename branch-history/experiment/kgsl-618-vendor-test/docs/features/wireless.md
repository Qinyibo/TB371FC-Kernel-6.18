# Wi-Fi 和蓝牙

- 控制器：QCA6390 Wi-Fi、Qualcomm 蓝牙，板级 SDIO/UART/电源由 TB371FC DTS 描述。
- 来源：`patches/ack-61865/0009-bluetooth-allow-af-bluetooth-in-non-init-netns.patch`、`docs/resources/wlan.sha256`、`docs/PORTING/45-2026-12-04-PLANA-ACK618-FULL-PARITY.md`。
- 依赖：WLAN firmware、校准/persist MAC、Bluetooth vendor service 和 rfkill。
- 实机：冷启动 Wi-Fi、蓝牙配对和硬件电源状态。
- 跨 ROM：wpa_supplicant、Bluetooth AIDL/HIDL、SELinux 和 firmware search path 在目标 ROM 层。
- 状态：Wi-Fi/蓝牙冷启动 `DEVICE_VERIFIED`。
