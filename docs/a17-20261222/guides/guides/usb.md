# USB · 源码选择

- 根为 <PROJECT_ROOT>。round1/ug03 是还原的旧实装 Gadget 源码基线。正式仓仍有早期版本，先比较 UG03 的 Android.bp、rc、SELinux、build.sh 和 UsbGadget.cpp，不丢热插拔恢复。
- handoff-20261219/usb-rndis 内两件来自 DeepSeek 任务 dd4e8e5aa8b5f6aabd9d9a70aef2ac2e，已完成但未编测，先做 diff 和宿主负例。只读复核任务 1f4f6d7129b73638a956a83b6f604463 属于充电。
- Tethering 实机选择 RNDIS，接口匹配 usb 或 rndis，NCM 正则为空。配置启用 RNDIS/NCM。目标 rndis.gs4，PID 为 4ee3 和 4ee4，核实际 VID、接口 OS 描述符、SELinux 和驱动枚举。网络函数没有 FunctionFS ready。组合才等 adb，旧 MTP/PTP、角色、解绑和故障返回须保持。不得通过服务保活脚本补救。
- 既有构建脚本要求 AIDL Gadget V2、API 36、匹配 NDK 和真实系统库。板上 USB gadget 服务 SHA-256 为 e5017df0f5a2ab12729435fc27b3bda38a28db07af0412be679653b6fd2ba935。缺 ABI 输入时只报源码候选。
- 历史 USB 大文件停传曾在主机到设备路径出现。32 MiB 分块是恢复与刷机传输措施。系统文件传输、ADB 连续传输、USB 3.x 速率和网络共享必须分开验收。
