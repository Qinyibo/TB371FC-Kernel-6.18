# 10A 实机补测
HONOR 直连，Android 17 / 6.18.65 / A，双路核对同设备同启动、adbd 和 system_server 一致。未记录身份。DP 断开，USB device + sink。原运行驱动，未上 0010/0011。
- 本次启动 5.797093s APSD 0x01，对照 board 的 SDP BIT(0)，floor=500mA，5.797157s 和 6.724952s req=0mA target=500mA cfg=500mA aicl=500mA。
- Type-C default，partner supports_usb_power_delivery=no，TCPM [C] 5000000uV，current_max=0。pm8150b-usb-observed online=1；UDC configured/high-speed。有线与无线都可读。
- mm8013 Discharging，电流依次 +514000、+513000、+516000uA，末次双路一致。Android USB powered=true，status=3，电量计数 7887000 到 7878000，86%，温度 16.1 至 16.3°C，末次系统 Awake。不能从这些数值推出实际 VBUS 电流，不能把 0mA 唯一解释为默认 Rp。
- 仅一次电脑口启动，未换线回插，未实测 CDP/DCP/FLOAT、1.5/3A、固定 PD 或 PPS。10A.md 为主机测试。
