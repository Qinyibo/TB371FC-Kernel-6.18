# test-081 / test-082 收尾状态（2026-12-01 02:45）

**一句话：图形栈已经从「黑屏」推进到「开出机动画、SurfaceFlinger 可用、AUTOCONFIG 七项全过」；唯一未解决的是 Android 起来后约 60–77 秒的自动复位，且复位前 60 秒的设备侧观测还没打通。按用户要求停止本轮工作，状态与证据在此归档。**

---

## 1. 已经确认可用（本轮真实进展）

| 项 | 证据 |
|---|---|
| 图形栈工作 | 用户现场看到开机动画（三个白点）；控制台 `starting service 'surfaceflinger'` pid 887；`zygote=running` |
| AUTOCONFIG 七项 | `DONE mode=verify ok=7 fail=0`（memfd / dexopt / audio / lights / pdb / fingerprint / console） |
| ADB 接口存在 | 完整 USB 描述符：interface 2 = `class ff/42/01`，`is_adb: true`（首次确认） |
| PDB fixture | `-> /dev/block/loop54 (/data/local/tmp/tb371fc-pdb.JOKIrS/pdb-test.raw)`，不是实体 FRP |
| 五件图形组件 | 逐件复查未变：allocator `87ff17f3` / mapper `7087d95f` / libEGL_mesa `c5463cf7` / libGLESv2_mesa `789db2ee` / libgallium_dri `b820d0bd` |

## 2. 未解决：复位窗口

多轮实测（从 PID 0106 出现到 USB 消失）：

| 轮次 | 窗口 |
|---|---|
| run1（081 R2） | 72.844 s |
| run2（081 R2） | 72.656 s |
| run5（082 初版） | 62.711 s |
| 082 修复轮 | 77.1 s |
| 082 最新轮 | 62.9 s |

不是固定超时，是 **60–77 秒的相近故障窗口**。
复位前控制台无 panic / oops / BUG；`watchdog0` 存在（`active/30/?`），但 trace 未捕获到 ping 事件。

## 3. 观测为什么一直打不通

三层原因，逐层查清：

1. **Stage-1 身份校验**：换 vendor 后 `sd-samples` 未重算 → `SD identity samples did not match vendor` 直接回 fastboot。**已修**（按 1 MiB 块重算 0/256/511）。
2. **beacon 自退**：控制台曾工作、之后双通道连续 5 拍不可用就退出，正好死在观测窗口起点。**已修**（不再自退）。
3. **写控制台阻塞**：`0104 → 0106` 的 USB 重配置拆掉 ttyGS0，`emit` 直接 `printf >> ttyGS0` **阻塞**，整个进程卡死，93.65 秒之后全黑。**修法已设计但未落地**：先写 kmsg、再 `timeout 1` 写控制台；TF 自挂（vold 用 FUSE，`/proc/mounts` 里看不到 mmcblk 来源，所以一直判不可用）；本轮关掉 USB 重绑定让控制台活到复位。

## 4. 当前设备与产物状态

- 设备：`<DEVICE-SERIAL>`，spinel，A 槽，unlocked，`recovery_a` 0x6400000，停在 fastboot / stage-1。
- 已刷进设备的 recovery：`806fc4422eb50583d51092d952a1eb34319a3f67c7fe94fd5d1e961cb259a5f3`（80,601,088 B）
- TF 卡上（`T:\TB371FC-LOS23\`）：
  - `vendor-graphics-v2.raw` = `ea088ba93f1425347368fd55592dfffb9f27313e989c75fbde92ad10f37868ea`（537,067,520 B）
  - `system.raw` = `6bcc3cc4…`（2,685,145,088 B）
  - `data.gz` = 158,011,760 B
  - `image-list` 三行与上面一致
  - 回退副本：`vendor-graphics-v2-081r2.raw`（`3c51c02d…`）、`vendor-074.raw`
  - 为腾空间删除了过时的 `vendor.raw` 与 `vendor-072.raw`

## 5. 回退

1. 刷回 081 R2 recovery：`9224a76c89721ccb9c5b02703058858d365475afd24e1f0f4569ddc54123fef9`
2. 把 `vendor-graphics-v2-081r2.raw` 改名回 `vendor-graphics-v2.raw`
3. 两者必须成对替换，否则 Stage-1 身份校验不过。

## 6. 下一步（未执行）

1. 落地「写控制台不阻塞 + TF 自挂」两处修改并重打 recovery
2. 本轮先关闭 `sys.usb.ffs.ready=1` 时的 idProduct 改动与 UDC 重绑定，让 CDC 控制台活到复位，补上 93 秒→复位那 60 多秒的盲区
3. 拿到复位前完整 beacon 记录后再定位根因；在拿到之前不改内核/看门狗配置

## 7. 本轮判定过的事实（避免重复走弯路）

- `Power-on reason: Triggered from Hard Reset` **不能**区分人为断电／看门狗／PMIC 自主复位，不构成任何单方结论。
- 复位的 `PS_HOLD` 签名同样不能排除 Android 用户态主动重启。
- 图形栈**不要再动**：它已经能画出开机动画。
- Windows 侧 adb server 曾被 Oppo Connect 的 adb 36.0.1 占用 5037；已改用 SDK adb 独立 5038。
- adb 目前仍连不上，但**接口确实存在**（ff/42/01），问题在主机侧枚举，不在设备侧缺功能。
