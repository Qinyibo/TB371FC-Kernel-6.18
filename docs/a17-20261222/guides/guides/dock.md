# DP 与扩展坞

QMP01、UG03 及 PNO01 的历史名称属于不同层。当前 FS48 只替换 PNO01 的一行 fstab。对照历史插拔日志前核对 boot、vendor 与实际驱动 ID。DP 能力通告、进入 Alt Mode、HPD、读 EDID、训练、实际外屏和 USB Hub 为独立判据。

旧 #36 v1 被否决，v2 才有可保留的交叉复核。不能在 on_stream 失败时与 DRM disable 重复释放时钟和 PHY。#04 QMP 已在机，禁止用早期 force-init 猜测替代。#03 的 ep0 日志补丁只能用来定位，不能宣称修好。

危险场景不要主动复现。现场若异常，优先保住无线调试，核对 boot_id 和系统 PID，不强制切换 USB、休眠或反复拔插。
