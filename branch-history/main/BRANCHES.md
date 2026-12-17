# TB371FC-Kernel-Evolution 分支族谱与完整清单（2026-12-17 盘点）

- 仓库：`Qinyibo/TB371FC-Kernel-Evolution`（私有）；共 **49** 个分支。
- 结论：没有独立“6.18+Android16”仓库；**6.18 硬件线、6.18+Android16、6.18+Android17 都在同一个 `TB371FC-Kernel-Evolution` 仓库的不同分支族里**。
- 本文只做阅读盘点，不删除、不改写任何分支；所有 49 个分支顶端哈希/日期/作者/提交说明均保留在末尾全表。

## A17 · Android 17 QPR2 + ACK 6.18.65（当前主线）（4 分支）

A17 QPR2 当前开发/同步/离线准备线。`exp/a17-qpr2-batch3` 是当前已验 A17 产品线（QMP01/PNO01/MEDIA32）；`exp/a17-qpr2-sprint` 为同阶段短周期线；其余为 A17 离线准备与同步候选。

| 分支 | 顶端提交 | 日期 | 提交说明 |
| --- | --- | --- | --- |
| `exp/a17-qpr2-batch3` | `06eacc849` | 2026-12-16 | a17: enable native 64-bit mediaserver for TB371FC |
| `exp/a17-qpr2-sprint` | `b34227b76` | 2026-12-11 | tb371fc: verify guarded QSEECOM module loads from boot ramdisk |
| `collab/aosp17-qpr2-offline-prep` | `c084dc7f0` | 2026-12-08 | tb371fc: add Linux 6.18.65 + AOSP 17 QPR2 8GB memory tuning guide and audit script |
| `local/tb371fc-sync-20261207-candidate` | `8ed2dc77e` | 2026-12-07 | Fix Qualcomm PD hard-reset signaling and stage V7 charging recovery |

## A16 · ACK 6.18.65 + Android 16 / LineageOS 23（原生 UFS 主线）（13 分支）

6.18 + A16 整机化主线及协作集成线。`collab/ack618-usb-bugfix` 为 12-05/06/07/08 HANDOFF 记录的 Android 16 主线（DEVICE_VERIFIED/原生 UFS）；`integrate-618-batch1..3` 为逐批集成，`tb371fc-sync-*`/`bringup-*` 为每日同步启动；camera/qs/integrated-qs/twrp-pstore/ufs-native-281 为专项/阶段基线。

| 分支 | 顶端提交 | 日期 | 提交说明 |
| --- | --- | --- | --- |
| `collab/ack618-usb-bugfix` | `979d8de22` | 2026-12-12 | docs: record final acceptance recovery evidence |
| `collab/integrate-618-batch3` | `b8ad652cc` | 2026-12-08 | batch3: rebuild tb371fc_qseecom_compat.ko with the /dev/ion heap 27/19 guard |
| `collab/sync-audit-20261208` | `b6b2262ec` | 2026-12-08 | docs: add batch 3 read-only dry run for Gemini review |
| `collab/integrate-618-batch2` | `bff9ec2d6` | 2026-12-08 | batch2: integrate four-QS TFA9894 speakers, WCD938x AMIC1, snd-usb-audio and fuse.ko into pack-ack618-ufs-cloud.sh |
| `collab/integrate-618-batch1` | `c489a69b5` | 2026-12-08 | pack: drop duplicated SMB1396/PS5169/CTN730 I2C enable block |
| `collab/tb371fc-bringup-20261207` | `e9d7367bc` | 2026-12-07 | bringup-20261207: remove legacy zz_tb371fc_unavailable_front.xml so apps see camera.front |
| `collab/camera-reproduction-20261206` | `ef97d2f89` | 2026-12-06 | camera: publish reproducible TB371FC dual camera bring-up and tuning |
| `collab/tb371fc-sync-20261206` | `7bc67bc3c` | 2026-12-06 | tb371fc: add zero-network offline fast-coldboot fixer script for collaborators |
| `collab/camera-native` | `7061bc2cc` | 2026-12-06 | Report TB371FC hardware USB power and live battery transitions |
| `collab/qs-standalone` | `a470c4e73` | 2026-12-06 | evidence(audio): record accepted ten-second solo music on each QS amplifier |
| `collab/integrated-qs` | `46845ab51` | 2026-12-06 | audio(tb371fc): wire a guarded QS TDM pinmux diagnostic into UFS packaging |
| `collab/ufs-native-281` | `c6b4d86c8` | 2026-12-05 | evidence(audio): verify four QS speakers audibly in sequential test |
| `collab/twrp-pstore-readback` | `b4129da45` | 2026-12-04 | Record TB371FC cloud pseudo-NMI build handoff |

## Linux 6.18 纯内核 / ACK-UFS 启动取证（9 分支）

`exp/native-display-6.18` 为 Linux 6.18 硬件 bring-up 主线（原生显示/触控/GPU/PCIe）；`exp/android16-6.12` 为 Android 16 ACK 6.12 对照实验（非当前 6.18 线）；其余为 6.18 源码重建、ACK 6.18.65 硬件资格/后启动、UFS 只读/保留 SD、chief 脚本等阶段分支。

| 分支 | 顶端提交 | 日期 | 提交说明 |
| --- | --- | --- | --- |
| `exp/ack156-hardware-qualification` | `0e3820c6f` | 2026-12-05 | Record ADSP PAS bring-up and exact firmware lookup failure |
| `exp/dot-182-ufs-readonly` | `56595fe17` | 2026-12-03 | Verify exact rollback inputs for all five live UFS logical partitions |
| `exp/ack-postboot-bringup` | `f6666c432` | 2026-12-02 | host: add the retain-after-boot pack script and refresh the snapshot contrast runner |
| `exp/sd-retained-bringup` | `58e852ea7` | 2026-12-02 | Archive the retained-TF time daemon isolation |
| `exp/chief-scripts-20261201` | `9cb863f6a` | 2026-12-01 | scripts: update the R108 recovery/handoff tooling used by the ACK display rounds |
| `exp/linux618-source-rebuild` | `8ed7cacac` | 2026-11-30 | Capture desktop evidence when Android reports boot completion |
| `exp/linux618-source-rebuild-offline-docs` | `fbfcd30dc` | 2026-11-30 | docs: archive offline handoffs (audio, boot, reset timeline) and add host capture helper |
| `exp/native-display-6.18` | `9ae8564d2` | 2026-11-25 | chore(firmware): add verified TB371FC Linux 6.18 hardware firmware blobs to private-blobs/firmware |
| `exp/android16-6.12` | `c09f2734e` | 2026-11-20 | Pin ColorOS 16 R5 as the Android integration baseline |

## 离线评审 / 研究与冻结（并行 Agent 产物）（17 分支）

离线并行审查与冻结轮次，不应作为当前部署分支；包含 12-01/02 的 NMI、framework、HAL、证据、ACK、内存拓扑、用户态、TLBI、SMMU、review、WIP 存档。保留为历史可追溯/可 cherry-pick 的资料。

| 分支 | 顶端提交 | 日期 | 提交说明 |
| --- | --- | --- | --- |
| `cursor/hardware-offline-adapt-5698` | `b388615d5` | 2026-12-02 | research: add offline hardware handoff for the ACK desktop baseline |
| `review/offline-round1` | `8f48f0aa5` | 2026-12-02 | docs: confirm test-156 touch works after user verification |
| `wip/los23-collab-review-20261202` | `1c75ec04a` | 2026-12-02 | scripts: archive the local test-native-los edits from the 1129 collab review |
| `wip/audio-live-20261202` | `a3b8c6855` | 2026-12-02 | host: archive the SD init contrast pack script left from the 1201 audio session |
| `exp/offline-b-framework` | `a6fad9a25` | 2026-12-02 | docs(agents): separate observation gaps from execution failures |
| `exp/offline-a-nmi` | `0c645427c` | 2026-12-02 | docs(agents): require unpack-and-verify for packaged candidates |
| `research/round2-b-userspace` | `89404f683` | 2026-12-02 | research(agent-b): add round2 userspace convergence pre-audit |
| `research/round2-c-tlbi` | `e2980ef51` | 2026-12-02 | research(agent-c): add offline round-2 TLBI errata and log verification |
| `research/round2-e-msm-smmu` | `d0e886b22` | 2026-12-02 | docs: inventory portable DPU, SMMU, and GMU sync_state fixes |
| `research/round2-a-memtopo` | `0ed7c6842` | 2026-12-02 | research(agent-a): round2 memtopo/PASR reconcile for test-140/145 |
| `research/freeze-b-framework` | `d968b2fb5` | 2026-12-01 | research(agent-b): add freeze-20261202 Zygote/SystemServer path and reversible gates |
| `research/freeze-f-adversarial` | `b87a7e975` | 2026-12-01 | research(agent-f): adversarial review of test-133 empty ramoops and test-132 timing |
| `research/freeze-c-kernel` | `c86d1b56f` | 2026-12-01 | research(agent-c): add offline round-1 kernel core, binder, and crash-kexec docs |
| `research/freeze-a-memory` | `d91c0150e` | 2026-12-01 | research(agent-a): freeze-20261202 route-2 ENTRY/EXIT design and memory audit notes |
| `exp/offline-c-hal` | `ff04e0441` | 2026-12-01 | agents: update HAL-line notes |
| `exp/offline-d-evidence` | `fab15a419` | 2026-12-01 | collector: coerce snapshot fields to float in the timebase so a text rtc no longer crashes finish() |
| `exp/offline-e-ack` | `7daa8397e` | 2026-11-30 | Add the ACK 6.18 migration diff and risk inventory |

## 发布/预览、审计、跨 ROM 与实验（5 分支）

`release/6.18-preview-v1` 预览发布；`audit/r5-618-compat-20261212` 对 ColorOS R5 矩阵/包裹密钥审计；`experiment/kgsl-618-vendor-test` KGSL vendor 实验；`codex/coloros17-port`、`codex/third-party-os-base` 为 ColorOS 17/第三方 OS 移植探索，不属当前验证主线。

| 分支 | 顶端提交 | 日期 | 提交说明 |
| --- | --- | --- | --- |
| `codex/coloros17-port` | `8e4a83326` | 2026-12-12 | os: integrate TB371FC ColorOS 17 M1 through M4.1 port and handoff |
| `experiment/kgsl-618-vendor-test` | `d1c327b3b` | 2026-12-12 | config: restore SECURITY_SELINUX_DEVELOP=y lost in the 4.19->6.18 jump |
| `codex/third-party-os-base` | `401970773` | 2026-12-12 | docs: fill in the tested LOS packer commit reference |
| `audit/r5-618-compat-20261212` | `b7c12db7e` | 2026-12-12 | Audit exact ColorOS R5 matrix and wrapped-key requirements against 6.18 |
| `release/6.18-preview-v1` | `a75795364` | 2026-12-11 | fix: ignore self-referential resource manifest entry |

## 默认分支（历史早期，不要作为日常基线）（1 分支）

默认分支停在 2026-11-20 的早期 Qualcomm UFS 配置，文档明确 `exp/native-display-6.18` 才是 6.18 主工作分支；保留为初始基线。

| 分支 | 顶端提交 | 日期 | 提交说明 |
| --- | --- | --- | --- |
| `main` | `d2b9cf8b2` | 2026-11-20 | Build and verify the early Qualcomm UFS driver configuration |

## 全部 49 分支按日期倒序（完整清单，无省略）

| 分支 | 顶端提交(9位) | 完整 SHA | 日期 | 作者 | 提交说明 |
| --- | --- | --- | --- | --- | --- |
| `exp/a17-qpr2-batch3` | `06eacc849` | `06eacc849679670a321371ac776ec5579a7845ea` | 2026-12-16T06:55:31Z | Qinyibo | a17: enable native 64-bit mediaserver for TB371FC |
| `codex/coloros17-port` | `8e4a83326` | `8e4a83326be300f21b17b8f54500dfe8a1be516e` | 2026-12-12T15:43:43Z | Codex | os: integrate TB371FC ColorOS 17 M1 through M4.1 port and handoff |
| `experiment/kgsl-618-vendor-test` | `d1c327b3b` | `d1c327b3ba605043bd2e50982068aad10ce4acb9` | 2026-12-12T13:31:03Z | tem423 | config: restore SECURITY_SELINUX_DEVELOP=y lost in the 4.19->6.18 jump |
| `codex/third-party-os-base` | `401970773` | `4019707736ea0c38e976afc4776bd7fda6ca2275` | 2026-12-12T10:29:35Z | Codex | docs: fill in the tested LOS packer commit reference |
| `audit/r5-618-compat-20261212` | `b7c12db7e` | `b7c12db7e8d8ad7c27b493be7463de8bfed20361` | 2026-12-12T09:29:13Z | Qinyibo | Audit exact ColorOS R5 matrix and wrapped-key requirements against 6.18 |
| `collab/ack618-usb-bugfix` | `979d8de22` | `979d8de22826dbc33b22b85828ae4cda54898ce5` | 2026-12-12T03:05:42Z | Codex | docs: record final acceptance recovery evidence |
| `exp/a17-qpr2-sprint` | `b34227b76` | `b34227b76fd02b392afe96f16655188e9052197b` | 2026-12-11T16:26:16Z | Qinyibo | tb371fc: verify guarded QSEECOM module loads from boot ramdisk |
| `release/6.18-preview-v1` | `a75795364` | `a75795364cfd16a9b9201669aa54932de712f7df` | 2026-12-11T15:33:18Z | Codex | fix: ignore self-referential resource manifest entry |
| `collab/integrate-618-batch3` | `b8ad652cc` | `b8ad652cc34fa69c8871e4264a6b0cfdd0085760` | 2026-12-08T15:54:52Z | Codex | batch3: rebuild tb371fc_qseecom_compat.ko with the /dev/ion heap 27/19 guard |
| `collab/sync-audit-20261208` | `b6b2262ec` | `b6b2262ecc9ab7ac54d12aa45da7d3136c753d85` | 2026-12-08T15:26:44Z | Codex | docs: add batch 3 read-only dry run for Gemini review |
| `collab/integrate-618-batch2` | `bff9ec2d6` | `bff9ec2d6ae1bec2df63774ec3f2e5eee6bb452c` | 2026-12-08T15:17:23Z | Codex | batch2: integrate four-QS TFA9894 speakers, WCD938x AMIC1, snd-usb-audio and fuse.ko into pack-ack618-ufs-cloud.sh |
| `collab/integrate-618-batch1` | `c489a69b5` | `c489a69b56d274b3c482ad4e2f425899d017b449` | 2026-12-08T15:03:46Z | Codex | pack: drop duplicated SMB1396/PS5169/CTN730 I2C enable block |
| `collab/aosp17-qpr2-offline-prep` | `c084dc7f0` | `c084dc7f08fa15b59575f53240d1290b5b84e401` | 2026-12-08T06:31:38Z | Qinyibo | tb371fc: add Linux 6.18.65 + AOSP 17 QPR2 8GB memory tuning guide and audit script |
| `local/tb371fc-sync-20261207-candidate` | `8ed2dc77e` | `8ed2dc77e918b01598526e889deeb11e46c3fc60` | 2026-12-07T13:40:05Z | Qinyibo | Fix Qualcomm PD hard-reset signaling and stage V7 charging recovery |
| `collab/tb371fc-bringup-20261207` | `e9d7367bc` | `e9d7367bc6f42be748ecf51f733b5c0912720b07` | 2026-12-07T04:00:29Z | Qinyibo | bringup-20261207: remove legacy zz_tb371fc_unavailable_front.xml so apps see camera.front |
| `collab/camera-reproduction-20261206` | `ef97d2f89` | `ef97d2f898da37fc929112fbd1b9ff8d49c0cedf` | 2026-12-06T13:52:24Z | TB371FC-Collaboration | camera: publish reproducible TB371FC dual camera bring-up and tuning |
| `collab/tb371fc-sync-20261206` | `7bc67bc3c` | `7bc67bc3c759267b128ff98e2920bbb0b7474808` | 2026-12-06T12:20:30Z | Qinyibo | tb371fc: add zero-network offline fast-coldboot fixer script for collaborators |
| `collab/camera-native` | `7061bc2cc` | `7061bc2cc9c3903eae8f426d7cb43cd9bb57f0f6` | 2026-12-06T06:34:56Z | Qinyibo | Report TB371FC hardware USB power and live battery transitions |
| `collab/qs-standalone` | `a470c4e73` | `a470c4e733838a8b3cf5b8f2bbf56b6fbf1bbc71` | 2026-12-06T00:26:16Z | Qinyibo | evidence(audio): record accepted ten-second solo music on each QS amplifier |
| `collab/integrated-qs` | `46845ab51` | `46845ab511487f725d2a8be821d2245372f2d4aa` | 2026-12-06T00:00:52Z | Qinyibo | audio(tb371fc): wire a guarded QS TDM pinmux diagnostic into UFS packaging |
| `collab/ufs-native-281` | `c6b4d86c8` | `c6b4d86c89fda4d81d2d1d294c65951499b69c72` | 2026-12-05T14:44:31Z | Qinyibo | evidence(audio): verify four QS speakers audibly in sequential test |
| `exp/ack156-hardware-qualification` | `0e3820c6f` | `0e3820c6f8425741beb09783105c141e5e3694f2` | 2026-12-05T02:53:26Z | Codex | Record ADSP PAS bring-up and exact firmware lookup failure |
| `collab/twrp-pstore-readback` | `b4129da45` | `b4129da45f2fc9847d1bc615eceafb38746630bb` | 2026-12-04T08:04:46Z | xiuyityer | Record TB371FC cloud pseudo-NMI build handoff |
| `exp/dot-182-ufs-readonly` | `56595fe17` | `56595fe1787ce4dfa75592a3d0e8bd632913b5a6` | 2026-12-03T07:00:15Z | Codex | Verify exact rollback inputs for all five live UFS logical partitions |
| `cursor/hardware-offline-adapt-5698` | `b388615d5` | `b388615d522156290e3505147af409c8183a3810` | 2026-12-02T09:20:31Z | Cursor Agent | research: add offline hardware handoff for the ACK desktop baseline |
| `review/offline-round1` | `8f48f0aa5` | `8f48f0aa52045b3bf647cfa6a80cf779d55e0e05` | 2026-12-02T09:06:57Z | Chief | docs: confirm test-156 touch works after user verification |
| `wip/los23-collab-review-20261202` | `1c75ec04a` | `1c75ec04aa2ca87e6ef56bc0ef6d1ffa47459f0a` | 2026-12-02T09:03:14Z | Chief | scripts: archive the local test-native-los edits from the 1129 collab review |
| `wip/audio-live-20261202` | `a3b8c6855` | `a3b8c6855f5e5ec4c1171b2717fa18abdc110ed9` | 2026-12-02T09:03:13Z | Chief | host: archive the SD init contrast pack script left from the 1201 audio session |
| `exp/ack-postboot-bringup` | `f6666c432` | `f6666c432ce10e6469ff8ca31516cefee609af94` | 2026-12-02T09:03:01Z | Chief | host: add the retain-after-boot pack script and refresh the snapshot contrast runner |
| `exp/offline-b-framework` | `a6fad9a25` | `a6fad9a25d5ba60fe2d069687e7a3720aa9da0a7` | 2026-12-02T09:01:44Z | Chief | docs(agents): separate observation gaps from execution failures |
| `exp/offline-a-nmi` | `0c645427c` | `0c645427c48db038ca57d40f5cbe046163eba161` | 2026-12-02T09:01:39Z | Chief | docs(agents): require unpack-and-verify for packaged candidates |
| `exp/sd-retained-bringup` | `58e852ea7` | `58e852ea7420c623d9f4ce4f2d449035c1e4fccc` | 2026-12-02T05:38:53Z | Codex | Archive the retained-TF time daemon isolation |
| `research/round2-b-userspace` | `89404f683` | `89404f683fde13caa38b62a12dc6b4285dfd0412` | 2026-12-02T01:42:18Z | Cursor Agent | research(agent-b): add round2 userspace convergence pre-audit |
| `research/round2-c-tlbi` | `e2980ef51` | `e2980ef5166a5ab572d2582583c6785742f7745a` | 2026-12-02T01:33:48Z | Cursor Agent | research(agent-c): add offline round-2 TLBI errata and log verification |
| `research/round2-e-msm-smmu` | `d0e886b22` | `d0e886b22f1ab57b55e448d57151e72dbbca5ec0` | 2026-12-02T01:32:40Z | Cursor Agent | docs: inventory portable DPU, SMMU, and GMU sync_state fixes |
| `research/round2-a-memtopo` | `0ed7c6842` | `0ed7c6842143ef44ea11abcfd79cba32de365685` | 2026-12-02T01:32:22Z | Cursor Agent | research(agent-a): round2 memtopo/PASR reconcile for test-140/145 |
| `research/freeze-b-framework` | `d968b2fb5` | `d968b2fb501d14ec6ae2d543134b420b93b050b7` | 2026-12-01T19:24:26Z | Cursor Agent | research(agent-b): add freeze-20261202 Zygote/SystemServer path and reversible gates |
| `research/freeze-f-adversarial` | `b87a7e975` | `b87a7e9757b921baacbf65d448352d3c73b8e1be` | 2026-12-01T19:18:01Z | Cursor Agent | research(agent-f): adversarial review of test-133 empty ramoops and test-132 timing |
| `research/freeze-c-kernel` | `c86d1b56f` | `c86d1b56f170f7355422b85dbfd5ad75911abc8b` | 2026-12-01T19:17:39Z | Cursor Agent | research(agent-c): add offline round-1 kernel core, binder, and crash-kexec docs |
| `research/freeze-a-memory` | `d91c0150e` | `d91c0150efffe1ade97d307bdd27079c080bbcf0` | 2026-12-01T19:16:40Z | Cursor Agent | research(agent-a): freeze-20261202 route-2 ENTRY/EXIT design and memory audit notes |
| `exp/chief-scripts-20261201` | `9cb863f6a` | `9cb863f6a8083981bf73a7c569ef71500a294b19` | 2026-12-01T09:59:09Z | Codex | scripts: update the R108 recovery/handoff tooling used by the ACK display rounds |
| `exp/offline-c-hal` | `ff04e0441` | `ff04e0441bd71a63f192f99d9933c07c1cbd020b` | 2026-12-01T09:58:44Z | Codex | agents: update HAL-line notes |
| `exp/offline-d-evidence` | `fab15a419` | `fab15a419b77d43a4b5fb97f9ac88892dd80cb51` | 2026-12-01T01:12:06Z | tb371fc | collector: coerce snapshot fields to float in the timebase so a text rtc no longer crashes finish() |
| `exp/linux618-source-rebuild` | `8ed7cacac` | `8ed7cacac3d666d81019fc2a65b3dfce358ae309` | 2026-11-30T15:21:07Z | Codex | Capture desktop evidence when Android reports boot completion |
| `exp/offline-e-ack` | `7daa8397e` | `7daa8397ecf61445cdd102e22723df9dc17522df` | 2026-11-30T08:29:34Z | ACK-migration | Add the ACK 6.18 migration diff and risk inventory |
| `exp/linux618-source-rebuild-offline-docs` | `fbfcd30dc` | `fbfcd30dc47730e978afeff111d8c407ab784bf9` | 2026-11-30T03:29:56Z | Codex | docs: archive offline handoffs (audio, boot, reset timeline) and add host capture helper |
| `exp/native-display-6.18` | `9ae8564d2` | `9ae8564d2bb961dc32ed95da5c4d776c1bf8749f` | 2026-11-25T07:41:46Z | Qinyibo | chore(firmware): add verified TB371FC Linux 6.18 hardware firmware blobs to private-blobs/firmware |
| `exp/android16-6.12` | `c09f2734e` | `c09f2734e3d7eb74d4f5e4145d576ed302607e89` | 2026-11-20T14:33:58Z | Codex | Pin ColorOS 16 R5 as the Android integration baseline |
| `main` | `d2b9cf8b2` | `d2b9cf8b2591499fd60ac0eb83978164b3caf458` | 2026-11-20T05:10:22Z | Codex | Build and verify the early Qualcomm UFS driver configuration |

## 与三套工作线的对应关系（回答“三个还是两个”）

1. **6.18 纯内核/硬件 bring-up**：`exp/native-display-6.18` 及其历史/离线支撑分支（`exp/linux618-source-rebuild*`、`exp/offline-*`、`research/*` 等）。
2. **6.18 + Android 16 / LineageOS 23**：`collab/ack618-usb-bugfix` 与 `collab/integrate-618-batch1..3`、`collab/tb371fc-sync-*` 等（均在同一个 Evolution 仓库）。`exp/android16-6.12` 是早期 ACK 6.12 对照实验，不等于当前 6.18 A16 主线。
3. **6.18 + Android 17 QPR2**：`exp/a17-qpr2-batch3`（当前已验主线）、`exp/a17-qpr2-sprint`、`collab/aosp17-qpr2-offline-prep` 等；新建的 `TB371FC-A17-ACK-Archive-20261216` 是 A17 归档镜像仓，不是原始开发仓。
4. 另外 `rom-`（ColorOS 16 私有调试环境）、`TB371FC-Kernel-Modernization`/`android_kernel_lenovo_tb371fc`（4.19 旧线）不是 6.18+A16/A17 开发仓。
