# 候选补丁 0002：SystemServer 阶段门禁（阻塞等待，不跳过服务）

**状态：候选，未在真机验证。不是根因修复。不要合入主线。**  
对齐依据：设备 logcat 中实际出现的 `SystemServerTiming` 名称（InitBeforeStartServices、StartWatchdog、StartActivityManager、StartPowerManager、WaitForDisplay、OnBootPhase_100、StartDomainVerificationService、StartPackageManagerService）。插入点按这些名字放置，落地时必须在设备 Framework 树里定位同名 `timings.startX` 调用，**不要把其它 AOSP 树的行号当本设备源码**。

配套流程见 `../SYSTEMSERVER-GATE-PLAN.md`。

## 建议的辅助方法（伪代码）

```java
// CANDIDATE — illustrative only, unverified.
// 禁止在等待失败时 return 并继续后续 startXxx；只能阻塞、转储或终止。
private static void tb371fcGate(String gate, String nextStep) {
    if (!gate.equals(SystemProperties.get("debug.tb371fc.ss_gate", ""))) {
        return; // 非本轮门：不阻塞，也不假装完成
    }
    SystemProperties.set("debug.tb371fc.ss_gate.phase", "wait");
    Slog.i("TB371FC_SSG", "ENTER gate=" + gate + " next=" + nextStep);
    // 同时写 /dev/ttyGS0（通过小 JNI 或已有 console 通道），见 GATE 方案。
    long deadlineMs = 1000L * SystemProperties.getInt("debug.tb371fc.ss_gate.deadline_s", 90);
    long start = SystemClock.elapsedRealtime();
    int n = 0;
    while (true) {
        String go = SystemProperties.get("debug.tb371fc.ss_gate.go", "");
        if (gate.equals(go)) {
            Slog.i("TB371FC_SSG", "LEAVE gate=" + gate + " reason=RELEASED");
            SystemProperties.set("debug.tb371fc.ss_gate.phase", "released");
            return; // 返回后调用者必须继续真正的下一个 startXxx
        }
        if (SystemClock.elapsedRealtime() - start > deadlineMs) {
            Slog.w("TB371FC_SSG", "LEAVE gate=" + gate + " reason=TIMEOUT dumping=1");
            // TODO: dump Java backtrace / proc wchan to console and /data/local/tmp
            // 然后由主机 stop zygote。不要 skip 后续服务。
            SystemProperties.set("debug.tb371fc.ss_gate.phase", "timeout");
            // 可选：阻止看门狗误报的临时放宽只在有文档的情况下做，默认不做。
            try { Thread.sleep(24 * 3600 * 1000L); } catch (InterruptedException ignored) {}
            return;
        }
        if ((n++ % 2) == 0) {
            Slog.i("TB371FC_SSG", "HEARTBEAT gate=" + gate + " n=" + n);
        }
        try { Thread.sleep(500); } catch (InterruptedException ignored) {}
    }
}
```

## 插入点（与日志对应，不是服务清单）

1. **G0** `StartWatchdog` 的 `timings.end` 之后。
2. **G1** `StartActivityManager` 完成之后、`StartPowerManager` 调用之前。
3. **G2** `WaitForDisplay` / 相应 `OnBootPhase(PHASE_WAIT_FOR_DEFAULT_DISPLAY)` 完成之后、`StartPackageManagerService` 调用之前。
4. **G3** `StartPackageManagerService` **正常返回之后**（有 took to complete 才算完成）、`startCoreServices()` 之前。

一轮只把 `debug.tb371fc.ss_gate` 设为其中之一。

## 明确禁止

```java
// 禁止：
// if (SKIP_PMS) { timings.end(); return dummy; }
// startCoreServices(); // 伪造成功
```
