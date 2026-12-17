# 研究线 E · 2944×1840 120Hz

当前桌面是 60Hz，因为 test-123 把面板垂直后沿改成了 60Hz 对照，后面的成功镜像沿用了这个模块。驱动不是“不能跑 120Hz”。

基线：`review/offline-round1` @ `8f48f0aa52045b3bf647cfa6a80cf779d55e0e05`。不要动背光映射，不要改触控驱动。

| 候选 | 作用 | 状态 |
|---|---|---|
| A `PATCHSET/A-fixed-120hz-test122-timings.patch` | 唯一模式改回 test-122 的 120Hz | 静态检查通过；编译通过：否；真机待验收 |
| B `PATCHSET/B-dual-60-120.patch` | 保留 60Hz 为第一项，增加 120Hz | 静态检查通过；编译通过：否；真机待验收 |
| C Android 模式暴露 | 不另写补丁。两个 DRM mode 都应出现在 connector `modes` | 方案，未测试 |
| D 动态切换 | 先做整模式切换。60 与 120 的原厂 pen 命令相同，第一轮不发 DCS | 方案，未测试 |
| E `scripts/measure-refresh.sh` | 读模式和 dumpsys，不写属性 | 静态检查通过；真机待验收 |

优先上机的是 **B**。A 只做“确认 120Hz 仍能点亮”的对照，测完就回退，不能当新基线。
