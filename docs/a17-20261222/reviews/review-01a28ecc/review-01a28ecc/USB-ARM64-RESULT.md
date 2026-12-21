# TB371FC 充电驱动目标编译结果

2026-12-20 原台式机救援系统，作业 usb22.RQStl4。ACK 6.18.65 c22205f6。Android clang 22.0.2 r596125 / 15682573。主机工具仍是 Alpine 的编译器。原版、0010、0010–0013 三组均得到 AArch64 可重定位对象，构建和 WSL 退出码均为 0。没有执行 modpost、制作可安装模块、打包或刷写。

|目标|相对板级原版的新导入|合并 .o 的 SHA-256|
|---|---|---|
|原版|无|891c9bea1e11b0a79a19cfeb99c984adf4dad50d7cad0970d7db70dc226badf5|
|0010|无|40b87e38fbc9c9268a87b4d3b3344648ba1ee7acb3303056811fccbde588bd56|
|联合|___ratelimit|c76ea3d0d9ff89bd5600261517da174af23db0d8f3e6545fd9a0375c09fe5f7e|

回传包 objects-usb22.RQStl4.tar 的 SHA-256 为 ee0e03af70e2133df3bdb55f3023b2827fe02cab12c8518f97ecc89e062c3064。三份哈希和导入列表均已重读 ELF 验证。原版 .text 共 8732 字节，和 QMP01 里的 qcom_pmic_tcpm.ko 完全相同。35 个公共函数、356 项文本重定位，68 项只读段偏移差异都指向相同字符串。__this_module 是未做 modpost 的对象引用。原镜像中有 15 个模块引用 ___ratelimit，参考版本一致。不能据此替代正式导出表或复制 CRC。

## 必须保留的阻塞

- 配置 SHA-256 实机 c214b7dd12acfec39d8174894101cf713d322674349c0e29f1694202cbb5fd05，本次 5fe7c949d92a7648e94c681674ef63597ff66db3ce2664fefc27515eb5c1a981。逐行差异在 llvm22-20261220-024027.log。缺少 PS5169、KTZ8866、memfd 兼容项、pahole 1.22 和若干依赖。不可直接用这份配置打整包。
- 实机 PS5169 已绑定 9-0028，Build ID 1f37d416b7ee6221d65cc4899a2454c73ca6b4e3，和 QMP01 完全一致。以实装 modules.load 为准，不能因旧 boot.load 未列就删掉它。当前板级仓缺 5 个稀疏对象，见 usb-board-blobs.txt 中 display 和 peripherals 两组。当前席位未能读取远端。下一步在已有授权的源码环境核对原始板级输入与 Module.symvers，再按实际基线构建和校验完整模块。
- 原版与候选均未验证固定 PD 回到 5V 时的高压许可和 AICL 恢复。PPS 维持关闭。连续 USB 数据流曾与系统自然挂起同时中断，不能把两条 ADB 视作完全独立的救援通道。没有独立救援现场不复测压力。

## 复核

在本地具备对应 QMP01 回退镜像、已核对的设备内核配置和回传包后，用 Python 3 执行以下只读核验。两个脚本放在一起。

```
python usb-llvm22-audit.py boot-qmp01-31657984.img live-verified.gz objects-usb22.RQStl4.tar
```
