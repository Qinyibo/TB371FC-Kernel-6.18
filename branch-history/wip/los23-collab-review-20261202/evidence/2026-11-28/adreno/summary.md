# TB371FC device01 Adreno 650 真机验收 · 2026-11-28

云端 `/hy-tmp/tb371fc-migration/runs/adreno-device01-73193d6`，项目基线 `73193d6ae3634d133242b605c21ac4bf006f31e2`。保留触控候选的 Image `f3207d400dc747f52ae38265b61f2ff927e738c60d7e7908a91f09c1bd6f61de`、命令行和天马触控设备树配置，增量启用 GPU 和 GMU。固件采用清单锁定的 `a650_sqe.fw`（版本 `0x112`）、GMU 和签名 ZAP 文件。云端用 AArch64 GCC 12 构建 Mesa 25.2.8 Freedreno-only 运行时，配套包使用 Noble ARM64 的 libc 与动态加载器。运行时归档 SHA-256 `fca1424ed7e372b3c8557dea6502bf0431859e6f19188e35654918f1114ccd2a`。

- 设备 `device01 / spinel / A 槽`，Fastboot 仅写入 `recovery_a`。候选 83,251,200 B，SHA-256 `a173e16dd7c43c26545e9d82cbb7c1da375ea067baca817c8f2fa8d7e4b604c2`。Fastboot 发送和写入均返回 `OKAY`。
- 首轮完成 R108 handoff、完整 Linux CDC 报告和 GPU 固件加载。`gpu probe` 当次未收到 CDC 回复，经 CDC 回 Fastboot。第二轮复用已写镜像，模块加载后先握手再发送 GPU 命令。
- 第二轮通过 DRM render node `/dev/dri/renderD128` 打开测试。驱动为 `msm`，`GL_RENDERER=FD650`，GLES 硬件绘制读回红色 `255,0,0,255` 和绿色 `0,255,0,255`，进程以 `0` 退出。内核报告 GMU `v2.1.8`，仍有 `vdd`、`vddcx` 占位供电提示。
- 通过 CDC 返回 bootloader Fastboot，保留本轮候选。验收覆盖 Linux Freedreno 硬件 GLES 像素读回。Android 图形栈和 GPU 电源管理仍待验证。

`test-002/gpu-probe.log`、`test-002/gpu-render.log`、`test-002/dmesg.log` 和 `test-002/returned-fastboot.json` 保存最终真机结果。`test-001/` 保留首轮采集，`candidate/` 保存镜像和清单。
