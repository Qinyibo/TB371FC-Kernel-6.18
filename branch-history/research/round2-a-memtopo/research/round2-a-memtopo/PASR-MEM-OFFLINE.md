# 4.19 mem-offline/PASR 与 vendor HAL PASR 区分

冻结基线 `940efa9d5d4163015e8dab2f9ab87f1dfbc1ff32`。本文件不把任何机制写成已证实根因。

## 1. 必须分开的两件事物

| 对象 | 是什么 | 本轮直接证据 | 与锁死的关系 |
|---|---|---|---|
| **4.19 内核 mem-offline / PASR** | Qualcomm 内核驱动，把部分 DDR 以 memory block（常 512 MiB）登记为可下线/可自刷新的热插拔内存。Stage-1 日志句为 `mem-offline: Added memory blocks ranging from mem16 - mem19` | test-140 / test-145 的 Stage-1 CDC 均有此句（E3）。没有 “offline / online / entering self-refresh / PASR enable” 等后继行 | 这是内存块下线/自刷新路径，**不是** userspace HAL |
| **vendor HAL PASR** | Android 用户空间 `vendor.qti.power.pasrmanager@1.0-service`，init 服务名 `pasr-hal-1-0` | test-145 CDC：约 88s `Parsing ... vendor.qti.power.pasrmanager@1.0-service.rc`，随后 `starting service 'pasr-hal-1-0'`（E3）。test-140 同样启动（pid 908） | 任务/知识库称 test-131 已排除“名为 PASR 的 vendor HAL”。**本轮未重读 test-131 原始日志**，把“HAL 不是必要触发条件”记为待独立复核的 E2（来自知识库），不升为 E3 |

二者同名 “PASR”，层不同：一个是 4.19 内核 memory-hotplug/自刷新，一个是 vendor 电源 HAL。不能互相替代。

## 2. mem16–mem19 与 6.18 尾部 4×512 MiB 的对照

- 6.18 `memory-audit.json` 与 test-145 Early memory 在 `0x200000000–0x27fffffff` 有 **2 GiB** 可用 RAM，audit 拆成 4 段 512 MiB（E3）。
- 4.19 只说添加了 **mem16–mem19 四个 block**，未打印每个 block 的物理基址或 `memX` 的编号规则（缺口）。
- 按高通常见 512 MiB/块、且编号 16–19 正好四个，与尾部 4×512 MiB **强对应（E2）**，但不是 E3 地址级证明。
- 6.18 test-145 `kernel-kmsg.txt` **零** `mem-offline:` 行（E3）。这些银行在 6.18 里是 `ZONE_NORMAL` 的普通 System RAM，不是已登记的 offlinable block。
- 冻结树 `configs/tb371fc-ack61865-test121b.config` 约 319 KiB；本轮 GitHub 拉取被截断，**未能检索** `CONFIG_QCOM_MEM_OFFLINE` / `CONFIG_*PASR*`。6.18 无驱动打印支持“本启动未运行 mem-offline”，但不能代替完整 kconfig 核对。

## 3. DDR bank 掉电 / 自刷新状态

本轮 **没有** 下列任一直接证据（缺口，保持 E0/E1）：

- mem16–19 在 Stage-1 或 kexec 交接时已被 `offline`；
- 某 bank 已进入硬件自刷新或掉电；
- 6.18 访问了处于自刷新/掉电的物理页；
- RPMh/DDR 控制器状态（rescue 时 `RPMH irq_sts=0x0 tcs_in_use=0x0` 只能说明 apps_rsc 当时未见挂起 TCS，不能证明 DDR 自刷新状态）。

因此：“6.18 缺少 mem-offline，所以踩了仍在 PASR 掉电的 bank”——最多是 **E1 假说**，而且面临关键反证：

> test-140 用 `mem=5120M` 使 Early memory / ZONE_NORMAL 最高只到 `0x1edbf8fff`，**整段 0x200000000–0x27fffffff 不可见**，拉起 zygote 后仍于 228.371s 失响应。若锁死“必须”踩 mem16–19 或顶部约 2.1 GiB，则 test-140 不应复现。

这并不排除 test-145 第 8 块**碰巧**写到了高端银行（机制上可能，见交叉核对中的 zonelist 假说），只排除“该类硬锁死以这些银行为必要充分条件”。

## 4. 证据等级汇总

| 主张 | 等级 | 说明 |
|---|---|---|
| 4.19 Stage-1 打印 6075MB 限制，并 Added mem16–mem19 | E3 | 原始 CDC |
| mem16–19 对应 0x200000000 起 4×512 MiB | E2 | 尺寸与块数吻合，缺每块基址 |
| 6.18 把该 2 GiB 当普通 ZONE_NORMAL RAM，本启动无 mem-offline 打印 | E3/E2 | 无打印为 E3；无完整 kconfig 为缺口 |
| 这些 bank 在交接时已掉电/自刷新 | E0 | 无状态日志 |
| 缺少 mem-offline 是 test-145/140 硬锁死根因 | 不超过 E1，且被 test-140 反证“必要性” | 不得写成根因 |
| vendor HAL PASR 不是必要触发条件 | E2（依赖 test-131 知识库，本轮未重读原日志） | 与 mem-offline 不是同一事物 |

相关区域行见 `RESERVED-HOLE-MAP.tsv` 中 `0x200000000` 起四行。
