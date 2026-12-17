// SPDX-License-Identifier: Apache-2.0
// TB371FC, thermal observations only. Kernel governors own all actuators.
#include <aidl/android/hardware/thermal/BnThermal.h>
#include <aidl/android/hardware/thermal/ICoolingDeviceChangedCallback.h>
#include <aidl/android/hardware/thermal/IThermalChangedCallback.h>
#include <android/binder_manager.h>
#include <android/binder_process.h>
#include <android/log.h>
#include <sys/timerfd.h>
#include <unistd.h>
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <filesystem>
#include <fstream>
#include <map>
#include <mutex>
#include <optional>
#include <string_view>

namespace {
using namespace aidl::android::hardware::thermal;
using ndk::ScopedAStatus;
using std::string;
using std::vector;
using std::optional;
namespace fs = std::filesystem;
using TempCB = std::shared_ptr<IThermalChangedCallback>;
using CoolCB = std::shared_ptr<ICoolingDeviceChangedCallback>;
using Level = ThrottlingSeverity;
constexpr char kTag[] = "ThermalTB371FC";
constexpr int levels = int(Level::SHUTDOWN)+1;

template<class T>
bool readNode(const fs::path& p,T& value) {
    if (std::ifstream(p) >> value) return true;
    __android_log_print(ANDROID_LOG_ERROR,kTag,"Unavailable: %s",p.c_str());
    return false;
}

TemperatureType kind(std::string_view name) {
    using T = TemperatureType;
    if (name.starts_with("cpu") || name.starts_with("cluster")) return T::CPU;
    if (name.starts_with("gpu")) return T::GPU;
    if (name=="mm8013") return T::BATTERY;
    if (name=="wlan-thermal") return T::WIFI;
    if (name=="npu-thermal") return T::NPU;
    if (name=="camera-thermal") return T::CAMERA;
    return T::SOC;
}

CoolingType cooler(std::string_view name) {
    if (name.starts_with("cpufreq-")) return CoolingType::CPU;
    if (name=="devfreq-3d00000.gpu") return CoolingType::GPU;
    if (name=="ath11k_thermal") return CoolingType::WIFI;
    return CoolingType::COMPONENT;
}

struct Zone {
    fs::path path;
    TemperatureThreshold limits;
    bool load(const string& name) {
        limits.name=name;
        limits.type=kind(name);
        limits.hotThrottlingThresholds.assign(levels,NAN);
        limits.coldThrottlingThresholds.assign(levels,NAN);
        vector<int> passive;
        for (int i=0;;++i) {
            auto stem=path/("trip_point_"+std::to_string(i));
            auto file=stem.string()+"_type";
            std::error_code ec;
            if (!fs::exists(file,ec)) {
                if (ec) return false;
                break;
            }
            string type;
            int milli;
            if (!readNode(file,type) || !readNode(stem.string()+"_temp",milli)) return false;
            // Report actual hardware trip values. No synthetic thresholds.
            if (type=="passive") passive.push_back(milli);
            else if (type=="hot") limits.hotThrottlingThresholds[int(Level::SEVERE)]=milli/1000.f;
            else if (type=="critical") limits.hotThrottlingThresholds[int(Level::SHUTDOWN)]=milli/1000.f;
            else return false;
        }
        if (passive.size()>2) return false;
        std::sort(passive.begin(),passive.end());
        for (size_t i=0;i<passive.size();++i)
            limits.hotThrottlingThresholds[int(Level::LIGHT)+i]=passive[i]/1000.f;
        return true;
    }
    Temperature sample() const {
        Temperature t{};
        t.name=limits.name;
        t.type=limits.type;
        int milli;
        t.value=readNode(path/"temp",milli) ? milli/1000.f : NAN;
        t.throttlingStatus=Level::NONE;
        for (int i=1;i<levels;++i) {
            if (t.value>=limits.hotThrottlingThresholds[i]) t.throttlingStatus=Level(i);
        }
        return t;
    }
};

template<class Callback, class Type>
class Listeners {
    std::mutex lock_;
    struct Entry { Callback cb; optional<Type> type; };
    vector<Entry> list_;
    void prune() {
        std::erase_if(list_,[](const Entry& e){return !AIBinder_isAlive(e.cb->asBinder().get());});
    }
  public:
    void reap() {
        std::lock_guard guard(lock_);
        prune();
    }
    ScopedAStatus update(const Callback& cb,bool add,optional<Type> type={}) {
        std::lock_guard guard(lock_);
        prune();
        auto i=std::find_if(list_.begin(),list_.end(),[&](const Entry& w){
            if (!cb) return false;
            const auto lhs=w.cb->asBinder(), rhs=cb->asBinder();
            return !AIBinder_lt(lhs.get(),rhs.get()) && !AIBinder_lt(rhs.get(),lhs.get());
        });
        if (!cb || (add && i!=list_.end()) || (!add && i==list_.end()))
            return ScopedAStatus::fromExceptionCodeWithMessage(EX_ILLEGAL_ARGUMENT,
                "Null, duplicate, or unregistered thermal listener");
        if (add) list_.push_back({cb,type});
        else list_.erase(i);
        return ScopedAStatus::ok();
    }
    template<class Notify> void send(Type type,Notify notify) {
        vector<Entry> copy;
        {
            std::lock_guard guard(lock_);
            prune();
            copy=list_;
        }
        for (const auto& e:copy) if (!e.type || type==*e.type) {
            auto result=notify(e.cb);
            if (!result.isOk())
                __android_log_print(ANDROID_LOG_ERROR,kTag,"Callback: %s",result.getDescription().c_str());
        }
    }
};

class Thermal final : public BnThermal {
    std::map<string,Zone> zones_;
    std::map<string,fs::path> coolers_;
    std::map<string,Level> lastLevel_;
    // Thermal V3 requires stable device order even across offline intervals.
    // CoolingDevice.value is unsigned in meaning. Keep only measured states.
    std::mutex stateLock_;
    std::map<string,int64_t> lastState_;
    Listeners<TempCB,TemperatureType> temps_;
    Listeners<CoolCB,CoolingType> cooling_;

    ScopedAStatus temperatures(optional<TemperatureType> type,vector<Temperature>* out) {
        std::lock_guard guard(stateLock_);
        out->clear();
        for (const auto& [name,zone]:zones_)
            if (!type || zone.limits.type==*type) {
                auto t=zone.sample();
                if (!std::isfinite(t.value) && lastLevel_.contains(name))
                    t.throttlingStatus=lastLevel_.at(name);
                out->push_back(t);
            }
        return ScopedAStatus::ok();
    }
    ScopedAStatus thresholds(optional<TemperatureType> type,vector<TemperatureThreshold>* out) const {
        out->clear();
        for (const auto& [name,zone]:zones_)
            if (!type || zone.limits.type==*type) out->push_back(zone.limits);
        return ScopedAStatus::ok();
    }
    ScopedAStatus devices(optional<CoolingType> type,vector<CoolingDevice>* out) {
        std::lock_guard guard(stateLock_);
        out->clear();
        for (const auto& [name,state]:lastState_) {
            if (type && cooler(name)!=*type) continue;
            CoolingDevice d{};
            d.name=name;
            d.type=cooler(name);
            d.value=state;
            out->push_back(d);
        }
        return ScopedAStatus::ok();
    }

  public:
    bool discover() {
        std::error_code ec;
        fs::directory_iterator it("/sys/class/thermal",ec);
        for (;!ec && it!=fs::directory_iterator();it.increment(ec)) {
            const auto& p=it->path();
            auto base=p.filename().string();
            string name;
            if (base.starts_with("thermal_zone")) {
                if (!readNode(p/"type",name)) return false;
                Zone z{p,{}};
                if (!z.load(name) || !zones_.emplace(name,std::move(z)).second) return false;
            } else if (base.starts_with("cooling_device")) {
                if (!readNode(p/"type",name) || !coolers_.emplace(name,p).second) return false;
            }
        }
        for (const auto& [name,path]:coolers_) {
            int64_t state;
            if (!readNode(path/"cur_state",state) || state<0) return false;
            lastState_.emplace(name,state);
        }
        return !ec && zones_.contains("cpu0-thermal") && zones_.contains("gpu-top-thermal")
            && zones_.contains("mm8013") && coolers_.contains("cpufreq-cpu0");
    }
    ScopedAStatus getTemperatures(vector<Temperature>* out) override {
        return temperatures({},out);
    }
    ScopedAStatus getTemperaturesWithType(TemperatureType type,vector<Temperature>* out) override {
        return temperatures(type,out);
    }
    ScopedAStatus getTemperatureThresholds(vector<TemperatureThreshold>* out) override {
        return thresholds({},out);
    }
    ScopedAStatus getTemperatureThresholdsWithType(TemperatureType type,
                                                    vector<TemperatureThreshold>* out) override {
        return thresholds(type,out);
    }
    ScopedAStatus getCoolingDevices(vector<CoolingDevice>* out) override {
        return devices({},out);
    }
    ScopedAStatus getCoolingDevicesWithType(CoolingType type,vector<CoolingDevice>* out) override {
        return devices(type,out);
    }
    ScopedAStatus registerThermalChangedCallback(const TempCB& cb) override {
        return temps_.update(cb,true);
    }
    ScopedAStatus registerThermalChangedCallbackWithType(const TempCB& cb,TemperatureType t) override {
        return temps_.update(cb,true,t);
    }
    ScopedAStatus unregisterThermalChangedCallback(const TempCB& cb) override {
        return temps_.update(cb,false);
    }
    ScopedAStatus registerCoolingDeviceChangedCallbackWithType(const CoolCB& cb,CoolingType t) override {
        return cooling_.update(cb,true,t);
    }
    ScopedAStatus unregisterCoolingDeviceChangedCallback(const CoolCB& cb) override {
        return cooling_.update(cb,false);
    }
    ScopedAStatus forecastSkinTemperature(int32_t seconds,float*) override {
        if (seconds<0)
            return ScopedAStatus::fromExceptionCodeWithMessage(EX_ILLEGAL_ARGUMENT,"Negative horizon");
        return ScopedAStatus::fromExceptionCodeWithMessage(EX_UNSUPPORTED_OPERATION,
                                                          "No calibrated skin sensor");
    }

    void sample(bool inspect) {
        temps_.reap();
        cooling_.reap();
        for (const auto& [name,zone]:zones_) {
            auto t=zone.sample();
            if (inspect) printf("%s %.3f C level %d\n",name.c_str(),t.value,int(t.throttlingStatus));
            if (!std::isfinite(t.value)) continue;
            {
                std::lock_guard guard(stateLock_);
                auto i=lastLevel_.find(name);
                if (i!=lastLevel_.end() && i->second==t.throttlingStatus) continue;
                lastLevel_[name]=t.throttlingStatus;
            }
            temps_.send(t.type,[&](const TempCB& cb){return cb->notifyThrottling(t);});
        }
        for (const auto& [name,path]:coolers_) {
            CoolingDevice d{};
            d.name=name;
            d.type=cooler(name);
            if (!readNode(path/"cur_state",d.value) || d.value<0) {
                __android_log_print(ANDROID_LOG_ERROR,kTag,
                    "%s offline, last observation retained, no event",name.c_str());
                continue;
            }
            if (inspect) printf("%s state %lld\n",name.c_str(),(long long)d.value);
            {
                std::lock_guard guard(stateLock_);
                auto& previous=lastState_.at(name);
                if (previous==d.value) continue;
                previous=d.value;
            }
            cooling_.send(d.type,[&](const CoolCB& cb){return cb->notifyCoolingDeviceChanged(d);});
        }
    }
};
} // namespace

int main(int argc,char** argv) {
    bool inspect=argc==2 && std::string_view(argv[1])=="--inspect";
    if (argc!=1 && !inspect) return 2;
    auto thermal=ndk::SharedRefBase::make<Thermal>();
    if (!thermal->discover()) {
        __android_log_print(ANDROID_LOG_ERROR,kTag,"Failed to discover or read thermal devices");
        return 1;
    }
    thermal->sample(inspect);
    if (inspect) return 0;
    int timer=timerfd_create(CLOCK_MONOTONIC,TFD_CLOEXEC);
    const itimerspec every={{2,0},{2,0}};
    if (timer<0 || timerfd_settime(timer,0,&every,nullptr)) {
        perror("thermal timer");
        return 1;
    }
    if (!ABinderProcess_setThreadPoolMaxThreadCount(1)) return 1;
    ABinderProcess_startThreadPool();
    std::string name=std::string(Thermal::descriptor)+"/default";
    if (AServiceManager_addService(thermal->asBinder().get(),name.c_str())!=STATUS_OK) {
        __android_log_print(ANDROID_LOG_ERROR,kTag,"Registration failed for %s",name.c_str());
        return 1;
    }
    uint64_t ticks;
    while (TEMP_FAILURE_RETRY(read(timer,&ticks,sizeof(ticks)))==sizeof(ticks)) {
        thermal->sample(false);
    }
    perror("thermal timer read");
    return 1;
}
