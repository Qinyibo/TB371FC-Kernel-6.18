
---

## 6. 已知崩溃服务（单列）

### 6.1 证据状态先说清楚

Chief 交接里点名的崩溃签名是 `minijail_parse_seccomp_filters_from_fd`，以及 `qspmhal`、`dspservice`、`wfdhdcphalservice`、`sxrservice`、`qvrservice`。

**本工作区（`wt-c-hal`）内没有找到这些日志。** 实测：

- `grep -r minijail` 全仓只命中 `host-work/session-helpers/.../adbd-main.src`（那是 AOSP 源码拷贝，不是设备日志）。
- `evidence/los23/local-test-076-quiet-console/android-excerpts.txt` 里没有 minijail 行，只有 18 条 `FATAL EXCEPTION IN SYSTEM PROCESS: main`（PID 2499→6088，间隔约 5 秒，即 system_server 反复重启）和最后三条 `SystemServerTiming`（`StartAudioService` 130 ms、`Phase_550` 576 ms、`Phase_600` 86 ms）。
- 四份含 `dspservice` / `wfdhdcp` 字样的 kernel tail 里，`vendor.dspservice` 都是**正常 started**（如 `init: ... started service 'vendor.dspservice' has pid 21639`），没有 exec 失败。

所以下面的相关性是**离线树里查出来的**，不是实机日志复现的，标 `UNVERIFIED`。

### 6.2 查到的强相关：崩溃集合 == 有 seccomp 策略的集合

`/vendor/etc/seccomp_policy/` 只有 12 个文件：

| 策略文件 | 对应服务 | 交接是否列为崩溃 |
| --- | --- | --- |
| `qspm.policy` | `qspmhal` | 是 |
| `vendor.qti.hardware.dsp.policy` | `vendor.dspservice` | 是 |
| `wfdhdcphalservice.policy` | `wfdhdcphalservice` | 是 |
| `wfdvndservice.policy` | `wfdvndservice` | 交接未点名，同族 |
| `wifidisplayhalservice.policy` | `wifidisplayhalservice` | 交接未点名，同族 |
| `sxr@2.0.policy` | `sxrd`（`/vendor/bin/hw/sxrservice`） | 是 |
| `qvr@2.0.policy` | `qvrd_vndr`（`/vendor/bin/hw/qvrservice`） | 是 |
| `codec2.vendor.base-arm.policy` | `vendor-qti-media-c2-hal-1-0`（32 位策略） | 否 |
| `codec2.vendor.ext-arm.policy` | 同上 | 否 |
| `mediacodec.policy` | `vendor.media.omx` / mediacodec | 否 |
| `imsrtp.policy` | `vendor.ims_rtp_daemon` | 否 |
| `qti-systemd.policy` | `qcomsysd`（默认 disabled） | 否 |

203 个唯一服务里只有这 12 个有策略文件，而交接点名的 7 个崩溃服务**全部**落在里面。反向也成立：没有策略文件的 191 个服务，没有一个被报告崩溃。这个相关性太整齐，不像巧合。

### 6.3 机理假设（`UNVERIFIED`，可证伪）

seccomp 策略在这条链上有两个入口：

1. **init 侧**：init 为服务装策略时调用 libminijail 解析 policy 文件。Android 16 的 init 默认按服务名找 `<service>.policy`，找不到就跳过 seccomp，**不报错**。
2. **服务自身**：部分 vendor 服务（WFD、QSPM、DSP、SXR/QVR 这一族）自己 `dlopen` libminijail 并调用 `minijail_parse_seccomp_filters_from_fd()` 装策略。

如果崩溃签名确实是 `minijail_parse_seccomp_filters_from_fd`，那大概率是**第 2 条**：这些二进制把策略当作自己进程的一部分去解析，而 libminijail / 内核 seccomp ABI 在 6.18 + Android 16 组合下与 Android 11 时代不同（例如 `SECCOMP_RET_*` 处理、`arch` 校验、`PTRACE_SECCOMP_GET_FILTER` 支持），解析失败后进程直接 abort → init 反复 restart。

这解释了两个现象：为什么崩溃是这一小撮服务（它们自带策略解析），以及为什么 `vendor.dspservice` 在 test-076 的 tail 里能正常 started（重启循环里总会有一次成功）。

### 6.4 真机取证清单（纯读取，不写分区）

```sh
# 1) 直接确认崩溃签名是否存在
logcat -b all -d | grep -iE 'minijail|seccomp' | head -100
dmesg | grep -iE 'seccomp|minijail' | head -100

# 2) 确认哪些服务在重启循环
getprop | grep '^\[init\.svc\.' | grep -vE 'running|stopped'

# 3) 确认策略文件实际存在性与架构
ls -l /vendor/etc/seccomp_policy/
file /vendor/bin/vendor.qti.qspmhal@1.0-service /vendor/bin/dspservice \
     /vendor/bin/hw/sxrservice /vendor/bin/hw/qvrservice /vendor/bin/wfdhdcphalservice

# 4) 单服务定位：手工拉起并看退出码
stop vendor.dspservice; start vendor.dspservice
logcat -b all -d | grep -A5 'vendor.dspservice'
```

第 3 条特别值得先做：如果 `qspmhal` 的二进制是 **64 位**而策略按 32 位 arch 写，或者反过来，解析必然失败。`codec2.vendor.*-arm.policy` 的命名说明这套策略本来就是按 32/64 位分文件管理的，其他几个没带后缀，可能就是移植时漏了。

### 6.5 逐服务状态

| 服务 | tier | 状态 | 说明 |
| --- | --- | --- | --- |
| `qspmhal` | T4 | `UNVERIFIED` | 交接列为崩溃。QSPM = Qualcomm System Power Manager，桌面路径上不直接参与；可先按 T2 隔离观察 |
| `vendor.dspservice` | T4 | `UNVERIFIED` | 交接列为崩溃，但 test-076 tail 里正常 started。ADSP RPC 与音频相关，隔离前需确认音频路径不依赖 |
| `wfdhdcphalservice` | T2 | `UNVERIFIED` | WFD HDCP；无 VINTF 声明（rc 无 `interface`），可安全隔离 |
| `wfdvndservice` | T2 | `UNVERIFIED` | 同上 |
| `wifidisplayhalservice` | T2 | `UNVERIFIED` | 投屏；有 `vendor.qti.hardware.wifidisplaysession` 在**主 manifest** 里，属 T3 级联项 |
| `sxrd` | T2 | `UNVERIFIED` | XR 服务，`late_start` class；`vendor.qti.hardware.qxr` 的 5 个接口在 fragment 里，隔离需连带移除 |
| `qvrd_vndr` | T2 | `UNVERIFIED` | 同上，`/vendor/bin/hw/qvrservice` |
| `boringssl_self_test32_vendor` / `64` | T4 | **高风险** | 带 `reboot_on_failure reboot,boringssl-self-check-failed`。自检失败会直接触发整机重启。test-024 的两次运行都停在 "vendor 32 位 BoringSSL 自检附近"。**这是本轮最该优先排除的复位候选** |
| `display-color-hal-1-0` | T4 | 已观测异常 | test-076 r2：该服务退出并重启，是日志里最后一条内核事件。非桌面必需，建议隔离 |
| `vendor.fps_hal` | T3 | 已证可隔离 | test-076-fingerprint-absent 用 `unavailable-feature` 把 `ctl.interface_start` 指纹错误从 6113 条降到 0，证明可隔离且不阻塞 |

`boringssl_self_test32/64` 为什么高风险：它们**不在任何 class 里**（rc 无 `class` 行），只有 `reboot_on_failure`。这类服务由 init 按需执行，一旦自检失败就写 BCB 重启。它既不是 T0（不阻塞桌面），也不能随便删（删掉就没自检保护），所以列 T4 并建议**先只做「记录失败原因」的正式修复**，不要用隔离当手段。

---

## 7. VINTF 交叉索引要点

以下是人工核对出来的、会影响「隔离是否干净」的差异，不是机器穷举。

1. **allocator 有双重声明，且当前默认自启的是错的那个。**
   `etc/vintf/manifest/allocator-minigbm.xml` 声明 `android.hardware.graphics.allocator` **v2** `IAllocator/default`；
   `etc/vintf/manifest/vendor.qti.hardware.display.allocator-service.xml` 同时声明 `android.hardware.graphics.allocator` **v3/v4** 和 `vendor.qti.hardware.display.allocator` v3/v4。
   而 rc 侧 `vendor.graphics.allocator`（minigbm）是 `disabled`，`vendor.qti.hardware.display.allocator` 没有 `disabled`。
   → 若不在 test-077 里显式 `start` minigbm allocator，框架拿到的是原厂 QTI allocator，不是已验证的那套。**这是隔离 `vendor.qti.hardware.display.allocator` 之前必须先解决的选择问题**，否则会同时失去两个 allocator。

2. **`android.hardware.light` 只在 fragment 里**（`android.hardware.lights-qti.xml` 声明 `ILights/default`，AIDL）。主 manifest 没有。隔离 lights 时必须一起移除这个 fragment，否则框架会一直等 `ILights`。

3. **`mapper` 是 native HAL，不是 init 服务**：`lib64/hw/mapper.minigbm.so` + `mapper-minigbm.xml` 声明 `mapper@5.0 @5.0/minigbm`。同时 `lib/hw`、`lib64/hw` 里还有 `android.hardware.graphics.mapper@3.0-impl-qti-display.so` / `@4.0`。两套 mapper 并存，靠 `ro.hardware.egl` / gralloc 选择。

4. **XR 族在 fragment 里没有对应 rc**：`vendor.qti.hardware.qxr` 声明 `IQXR{Core,Cam,Split,Mod,Audio}Service` 5 个接口，由 `qvrservice`（服务名 `qvrd_vndr`）提供。隔离 qvrservice 必须移除 `vendor.qti.hardware.qxr-service.xml`。

5. **有声明、没有独立 rc 的包**（由别的进程/库内部提供，别去找 rc）：
   `vendor.qti.hardware.cacert`、`vendor.qti.hardware.data.latency`、`vendor.qti.hardware.mwqemadapter`、`vendor.qti.hardware.camera.postproc`（由 camera provider 提供）、`vendor.qti.ims.callinfo`、`vendor.qti.ims.factory`、`vendor.qti.imsrtpservice`（由 `imsrcsd` 提供）、`com.qualcomm.qti.uceservice`、`vendor.goodix.hardware.biometrics.fingerprint`（由 `fps_hal` 提供）。

6. **Gatekeeper 在 APEX 里**：`apex/com.android.hardware.gatekeeper.nonsecure.apex`，不在 vendor manifest。framework 的 gatekeeper 依赖它，与本树无关，但排查 keystore 问题时别在 vendor 树里找。

7. **`sharedsecret` / `secureclock` 由 keymint service 提供**（`android.hardware.security.sharedsecret-service.xml`、`secureclock-service.xml` 两个 fragment）。隔离 keymint 会连带掉这两个。

8. **`ro.hardware.egl` 不在这棵树里**：`build.prop` 写的是 `ro.hardware.egl=adreno`，而 test-077 用的是 `ro.hardware.egl=mesa`。mesa 的选择来自运行时（第一阶段 initramfs/wrapper 或 `persist.graphics.egl`），不是 vendor 树内的属性。做「固化图形栈」时必须记住这一点，否则会去改一个不在树里的值。

---

## 8. 证据缺口

| 缺口 | 影响 | 补法 |
| --- | --- | --- |
| `minijail_parse_seccomp_filters_from_fd` 无本地日志 | §6 全部标 `UNVERIFIED` | 按 §6.4 真机取证；本轮禁止真机，留给下一轮 |
| framework 侧 `compatibility_matrix.xml` 不在树内 | 无法判定 framework「强制要求」哪些 vendor HAL；T3 隔离的 VINTF 风险无法离线闭环 | 从 system 镜像取 `/system/etc/vintf/compatibility_matrix.xml` |
| Phase 600 之后的复位发起方未知 | 最小 vendor 候选只能收敛变量，不能证明「因此能到桌面」 | 现有证据里 PMIC 每次都是 Hard Reset + cold boot + PS_HOLD；test-076 各轮把复位时刻从 123 s 推到 253 s，说明与启动时序相关而非固定看门狗超时 |
| 无 `/dev/snd` | 音频 HAL 的 ALSA 路径在 test-076 r10 里 `adev_open` 返回 `-19` | 属内核/驱动侧，不在本清单范围，但会决定 `vendor.audio-hal` 是否真的「必需且可用」 |
| vendor matrix 是 `system-sdk 30` / `vendor-ndk 30` | vendor 是 Android 11 世代，跑在 SDK 36 系统上；VINTF 检查口径与实测日志可能不一致 | 与 Chief 确认是否要在最小候选里改 matrix（不建议第一轮动） |
| `import` 目标缺失 2 个：`/vendor/etc/init/hw/init.qcom.test.rc`、`/vendor/etc/init/hw/init.qti.ufs.rc` | `init.qcom.rc` 显式 `import` 了它们，但树里没有这两个文件。init 对缺失的 import **静默继续**，所以看起来只是「那些服务没定义」。若原厂 UFS/test 相关服务本该在这里，我们的服务清单就少了一整块 | 从原厂 vendor 备份或 ColorOS 的 vendor 分区取这两份文件比对；`hal-rc-audit.sh` 已把结果固定在 `rc-audit.txt` |

---

## 9. 变更记录

- **2026-11-30 · 第二版**（C 线审查修订）：
  - 解决 204 / 203 差异。根因是 `service-index.tsv` 多一行空服务名，索引行数被当成了服务数。权威口径定为 `service.unique = 203`（声明 206、重复名 3），`service-index.tsv` 与 `service-tiers.tsv` 现在都是 203 行，tier 计数合计 203。
  - 主 manifest HAL 包数 57 → **53**（第一版把 `<interface><name>` 也数进去了）；fragment 文件数 28 → **31**；`etc/init` 文件数 109+6 → **114**（递归一次，其中 106 个定义服务、8 个不含）。
  - 新增机器可校验的 stats 块与 `scripts/check-hal-stats.sh`，手改数字会直接 FAIL。
  - 新增 `hal-rc-audit.sh`，发现 2 个 `import` 目标缺失。
- **2026-11-30 · 第一版**：全量抽取 init 服务、manifest 包、fragment、`lib*/hw` 实现库、seccomp 策略；建立 T0–T4 分级；发现「崩溃集合 == 有 seccomp 策略集合」的强相关；记录 allocator 双重声明、light 只在 fragment、`ro.hardware.egl` 不在树内三个会误导隔离的坑。
