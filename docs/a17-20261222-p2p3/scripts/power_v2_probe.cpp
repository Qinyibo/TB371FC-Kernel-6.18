// Live end-to-end verification probe for TB371FC PowerHAL V2 (IPower V7).
#include <aidl/android/hardware/power/BnPower.h>
#include <aidl/android/hardware/power/IPower.h>
#include <aidl/android/hardware/power/IPowerHintSession.h>
#include <aidl/android/hardware/power/Mode.h>
#include <aidl/android/hardware/power/Boost.h>
#include <aidl/android/hardware/power/SessionHint.h>
#include <aidl/android/hardware/power/WorkDuration.h>
#include <android/binder_manager.h>
#include <android/binder_process.h>
#include <linux/sched/types.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <atomic>
#include <chrono>
#include <cstdio>
#include <fstream>
#include <string>
#include <thread>
#include <vector>

using namespace aidl::android::hardware::power;

static long readNum(const char* path) {
    std::ifstream f(path);
    long v = -1;
    f >> v;
    return v;
}

static uint32_t getTidUclampMin(pid_t tid) {
    struct sched_attr_local {
        uint32_t size;
        uint32_t sched_policy;
        uint64_t sched_flags;
        int32_t sched_nice;
        uint32_t sched_priority;
        uint64_t sched_runtime;
        uint64_t sched_deadline;
        uint64_t sched_period;
        uint32_t sched_util_min;
        uint32_t sched_util_max;
    } attr{};
    attr.size = sizeof(attr);
    long rc = syscall(SYS_sched_getattr, tid, &attr, sizeof(attr), 0);
    if (rc != 0) return 0xFFFFFFFFu;
    return attr.sched_util_min;
}

static int g_fails = 0;
static void check(bool ok, const char* msg) {
    std::printf("[%s] %s\n", ok ? "PASS" : "FAIL", msg);
    if (!ok) g_fails++;
}

int main() {
    setvbuf(stdout, nullptr, _IONBF, 0);
    ABinderProcess_startThreadPool();
    std::string svc = std::string(IPower::descriptor) + "/default";
    auto binder = ndk::SpAIBinder(AServiceManager_waitForService(svc.c_str()));
    auto power = IPower::fromBinder(binder);
    if (!power) {
        std::printf("[FAIL] cannot bind %s\n", svc.c_str());
        return 1;
    }

    SupportInfo info{};
    auto st = power->getSupportInfo(&info);
    check(st.isOk(), "getSupportInfo ok");
    auto hasMode = [&](Mode m) { return (info.modes & (int64_t{1} << (int)m)) != 0; };
    auto hasHint = [&](SessionHint h) { return (info.sessionHints & (int64_t{1} << (int)h)) != 0; };
    check(hasMode(Mode::INTERACTIVE) && hasMode(Mode::LAUNCH) &&
          hasMode(Mode::EXPENSIVE_RENDERING) && hasMode(Mode::SUSTAINED_PERFORMANCE) &&
          hasMode(Mode::LOW_POWER) && hasMode(Mode::AUDIO_STREAMING_LOW_LATENCY),
          "SupportInfo exposes all 6 expected modes");
    check(hasHint(SessionHint::CPU_LOAD_UP) && hasHint(SessionHint::CPU_LOAD_SPIKE) &&
          hasHint(SessionHint::GPU_LOAD_UP) && hasHint(SessionHint::GPU_LOAD_SPIKE),
          "SupportInfo exposes CPU+GPU session hints");

    // 1. EXPENSIVE_RENDERING -> GpuMin 587000000
    power->setMode(Mode::INTERACTIVE, true);
    power->setMode(Mode::LOW_POWER, false);
    power->setMode(Mode::SUSTAINED_PERFORMANCE, false);
    power->setMode(Mode::EXPENSIVE_RENDERING, true);
    usleep(50000);
    long gmin = readNum("/sys/class/devfreq/3d00000.gpu/min_freq");
    std::printf("  EXPENSIVE_RENDERING=1 -> gpu_min=%ld\n", gmin);
    check(gmin == 587000000, "EXPENSIVE_RENDERING raises gpu min_freq to 587MHz");
    power->setMode(Mode::EXPENSIVE_RENDERING, false);
    usleep(50000);
    gmin = readNum("/sys/class/devfreq/3d00000.gpu/min_freq");
    std::printf("  EXPENSIVE_RENDERING=0 -> gpu_min=%ld\n", gmin);
    check(gmin == 305000000, "EXPENSIVE_RENDERING=0 releases gpu min_freq to 305MHz");

    // 2. AUDIO_STREAMING_LOW_LATENCY -> Cpu0Min 1075200
    power->setMode(Mode::AUDIO_STREAMING_LOW_LATENCY, true);
    usleep(50000);
    long c0 = readNum("/sys/devices/system/cpu/cpufreq/policy0/scaling_min_freq");
    std::printf("  AUDIO_LOW_LAT=1 -> cpu0_min=%ld\n", c0);
    check(c0 == 1075200, "AUDIO_STREAMING_LOW_LATENCY raises cpu0 min to 1075.2MHz");
    power->setMode(Mode::AUDIO_STREAMING_LOW_LATENCY, false);
    usleep(50000);
    c0 = readNum("/sys/devices/system/cpu/cpufreq/policy0/scaling_min_freq");
    std::printf("  AUDIO_LOW_LAT=0 -> cpu0_min=%ld\n", c0);
    check(c0 == 300000, "AUDIO_STREAMING_LOW_LATENCY=0 releases cpu0 min to 300MHz");

    // 3. INTERACTION boost -> cpu0/4/7 + gpu + top-app uclamp
    power->setBoost(Boost::INTERACTION, 0);
    usleep(40000);
    c0 = readNum("/sys/devices/system/cpu/cpufreq/policy0/scaling_min_freq");
    long c4 = readNum("/sys/devices/system/cpu/cpufreq/policy4/scaling_min_freq");
    long c7 = readNum("/sys/devices/system/cpu/cpufreq/policy7/scaling_min_freq");
    gmin = readNum("/sys/class/devfreq/3d00000.gpu/min_freq");
    double tu = 0; { std::ifstream f("/dev/cpuctl/top-app/cpu.uclamp.min"); f >> tu; }
    std::printf("  INTERACTION -> c0=%ld c4=%ld c7=%ld gpu=%ld top_uclamp=%.2f\n", c0, c4, c7, gmin, tu);
    check(c0 >= 1075200 && c4 >= 1766400 && c7 >= 1862400 && gmin >= 490000000 && tu >= 29.0,
          "INTERACTION boost raises all CPU+GPU floors and top-app uclamp");
    usleep(260000);
    c4 = readNum("/sys/devices/system/cpu/cpufreq/policy4/scaling_min_freq");
    gmin = readNum("/sys/class/devfreq/3d00000.gpu/min_freq");
    std::printf("  INTERACTION after 260ms -> c4=%ld gpu=%ld\n", c4, gmin);
    check(c4 == 710400 && gmin == 305000000, "INTERACTION boost auto-expires back to idle");

    // 4. LOW_POWER suppresses boosts & EXPENSIVE_RENDERING
    power->setMode(Mode::LOW_POWER, true);
    power->setBoost(Boost::INTERACTION, 0);
    power->setMode(Mode::EXPENSIVE_RENDERING, true);
    usleep(40000);
    c4 = readNum("/sys/devices/system/cpu/cpufreq/policy4/scaling_min_freq");
    gmin = readNum("/sys/class/devfreq/3d00000.gpu/min_freq");
    std::printf("  LOW_POWER=1 + boosts -> c4=%ld gpu=%ld\n", c4, gmin);
    check(c4 == 710400 && gmin == 305000000, "LOW_POWER suppresses INTERACTION and EXPENSIVE_RENDERING");
    power->setMode(Mode::EXPENSIVE_RENDERING, false);
    power->setMode(Mode::LOW_POWER, false);

    // 5. ADPF HintSession: per-thread uclamp.min via sched_setattr + CPU/GPU miss handling
    std::atomic<bool> stop{false};
    std::atomic<pid_t> workerTid{0};
    std::thread worker([&]() {
        workerTid.store(gettid());
        while (!stop.load()) usleep(5000);
    });
    while (workerTid.load() == 0) usleep(1000);
    pid_t tid = workerTid.load();
    uint32_t u0 = getTidUclampMin(tid);
    std::printf("  ADPF worker tid=%d initial uclamp_min=%u\n", tid, u0);

    std::shared_ptr<IPowerHintSession> sess;
    SessionConfig cfg{};
    int64_t target = 6944444; // 144 Hz
    st = power->createHintSessionWithConfig(getpid(), getuid(), {tid}, target, SessionTag::APP, &cfg, &sess);
    std::printf("  createHintSessionWithConfig ok=%d err=%s sess=%p id=%ld\n",
                st.isOk(), st.isOk() ? "ok" : st.getDescription().c_str(), sess.get(), (long)cfg.id);
    check(st.isOk() && sess != nullptr, "createHintSessionWithConfig succeeded");
    if (!sess) {
        stop.store(true);
        worker.join();
        return 3;
    }

    // 5a. CPU overrun (+50%) + low GPU -> per-thread uclamp > 0 + Cpu4=1766400 + Cpu7=1862400
    WorkDuration w1{};
    w1.timeStampNanos = 1000000;
    w1.durationNanos = 10500000;
    w1.cpuDurationNanos = 10500000;
    w1.gpuDurationNanos = 2000000;
    st = sess->reportActualWorkDuration({w1});
    usleep(4000);
    uint32_t u1 = getTidUclampMin(tid);
    c4 = readNum("/sys/devices/system/cpu/cpufreq/policy4/scaling_min_freq");
    c7 = readNum("/sys/devices/system/cpu/cpufreq/policy7/scaling_min_freq");
    std::printf("  ADPF CPU+50%% -> uclamp_min=%u c4=%ld c7=%ld\n", u1, c4, c7);
    check(st.isOk() && u1 >= 200 && c4 >= 1766400 && c7 >= 1862400,
          "ADPF CPU+50% applies per-thread uclamp_min and ADPF_CPU_HIGH");

    // 5b. GPU-bound overrun (cpu=3ms, gpu=9ms > target) -> GPU floor jumps to 587MHz!
    // Wait out 14ms pulse first
    usleep(30000);
    WorkDuration w2{};
    w2.timeStampNanos = 2000000;
    w2.durationNanos = 10000000;
    w2.cpuDurationNanos = 3000000;
    w2.gpuDurationNanos = 9000000;
    st = sess->reportActualWorkDuration({w2});
    usleep(4000);
    gmin = readNum("/sys/class/devfreq/3d00000.gpu/min_freq");
    std::printf("  ADPF GPU-bound (9ms>6.94ms) -> gpu_min=%ld\n", gmin);
    check(st.isOk() && gmin >= 587000000, "ADPF GPU-bound miss raises gpu min_freq to 587MHz");

    // 5c. SUSTAINED_PERFORMANCE caps uclamp_min <= 512 and blocks HIGH
    power->setMode(Mode::SUSTAINED_PERFORMANCE, true);
    WorkDuration w3{};
    w3.timeStampNanos = 3000000;
    w3.durationNanos = 18000000;
    w3.cpuDurationNanos = 18000000;
    w3.gpuDurationNanos = 12000000;
    sess->reportActualWorkDuration({w3});
    usleep(4000);
    uint32_t u3 = getTidUclampMin(tid);
    gmin = readNum("/sys/class/devfreq/3d00000.gpu/min_freq");
    c7 = readNum("/sys/devices/system/cpu/cpufreq/policy7/scaling_min_freq");
    std::printf("  ADPF SUSTAINED_PERF -> uclamp_min=%u gpu_min=%ld c7=%ld\n", u3, gmin, c7);
    check(u3 <= 512 && gmin <= 490000000 && c7 == 844800,
          "SUSTAINED_PERFORMANCE caps uclamp<=512 and suppresses HIGH boosts");
    power->setMode(Mode::SUSTAINED_PERFORMANCE, false);

    // 5d. close() resets thread uclamp_min to 0 and releases floors
    sess->close();
    usleep(30000);
    uint32_t uEnd = getTidUclampMin(tid);
    c4 = readNum("/sys/devices/system/cpu/cpufreq/policy4/scaling_min_freq");
    gmin = readNum("/sys/class/devfreq/3d00000.gpu/min_freq");
    std::printf("  ADPF close() -> uclamp_min=%u c4=%ld gpu=%ld\n", uEnd, c4, gmin);
    check(uEnd == 0 && c4 == 710400 && gmin == 305000000, "ADPF close() resets uclamp=0 and floors=idle");

    stop.store(true);
    worker.join();
    std::printf("RESULT: fails=%d\n", g_fails);
    return g_fails == 0 ? 0 : 2;
}
