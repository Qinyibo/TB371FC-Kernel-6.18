// SPDX-License-Identifier: Apache-2.0
// Live, read-only Binder test. No thermal or cooling overrides.
#include <aidl/android/hardware/thermal/BnThermalChangedCallback.h>
#include <aidl/android/hardware/thermal/BnCoolingDeviceChangedCallback.h>
#include <aidl/android/hardware/thermal/IThermal.h>
#include <android/binder_manager.h>
#include <android/binder_process.h>
#include <algorithm>
#include <cmath>
#include <cstdio>
using namespace aidl::android::hardware::thermal;
using ndk::ScopedAStatus;
using std::vector;

struct Sink final : BnThermalChangedCallback {
    ScopedAStatus notifyThrottling(const Temperature& t) override {
        printf("temperature event %s %.2f\n",t.name.c_str(),t.value);
        return ScopedAStatus::ok();
    }
    ScopedAStatus notifyThresholdChanged(const TemperatureThreshold& t) override {
        printf("threshold event %s\n",t.name.c_str());
        return ScopedAStatus::ok();
    }
};
struct Cooler final : BnCoolingDeviceChangedCallback {
    ScopedAStatus notifyCoolingDeviceChanged(const CoolingDevice& d) override {
        printf("cooling event %s %lld\n",d.name.c_str(),(long long)d.value);
        return ScopedAStatus::ok();
    }
};
#define CHECK(x) do { if (!(x)) { fprintf(stderr,"failed: %s\n",#x); return 1; } } while (0)
int main() {
    ABinderProcess_startThreadPool();
    auto t=IThermal::fromBinder(ndk::SpAIBinder(
        AServiceManager_checkService("android.hardware.thermal.IThermal/default")));
    CHECK(t);
    int v=0;
    CHECK(t->getInterfaceVersion(&v).isOk() && v==3);
    vector<Temperature> x,y;
    vector<TemperatureThreshold> z;
    vector<CoolingDevice> c,d;
    CHECK(t->getTemperatures(&x).isOk());
    CHECK(t->getCoolingDevices(&c).isOk());
    CHECK(t->getTemperatureThresholds(&z).isOk());
    printf("IThermal V%d zones=%zu limits=%zu cooling=%zu\n",v,x.size(),z.size(),c.size());
    CHECK(x.size()==26 && z.size()==x.size() && c.size()==5);
    for (int i=0;i<4;i++) {
        CHECK(t->getTemperatures(&y).isOk() && y.size()==x.size());
        for (size_t j=0;j<x.size();j++)
            CHECK(x[j].name==y[j].name && y[j].name==z[j].name && x[j].type==y[j].type);
        CHECK(t->getCoolingDevices(&d).isOk() && d.size()==c.size());
        for (size_t j=0;j<c.size();j++) CHECK(c[j].name==d[j].name && d[j].value>=0);
    }
    CHECK(t->getTemperaturesWithType(TemperatureType::SKIN,&y).isOk() && y.empty());
    CHECK(t->getTemperaturesWithType(TemperatureType::BATTERY,&y).isOk());
    CHECK(y.size()==1 && y[0].name=="mm8013" && std::isfinite(y[0].value));
    CHECK(t->getCoolingDevicesWithType(CoolingType::CPU,&d).isOk() && d.size()==3);
    printf("stable order, SKIN absent, battery %.2f C, cpu coolers %zu\n",y[0].value,d.size());
    auto s=ndk::SharedRefBase::make<Sink>();
    auto f=ndk::SharedRefBase::make<Cooler>();
    CHECK(t->registerThermalChangedCallback(s).isOk());
    CHECK(t->registerThermalChangedCallbackWithType(s,TemperatureType::GPU).getExceptionCode()==EX_ILLEGAL_ARGUMENT);
    CHECK(t->unregisterThermalChangedCallback(s).isOk());
    CHECK(t->unregisterThermalChangedCallback(s).getExceptionCode()==EX_ILLEGAL_ARGUMENT);
    CHECK(t->registerCoolingDeviceChangedCallbackWithType(f,CoolingType::CPU).isOk());
    CHECK(t->registerCoolingDeviceChangedCallbackWithType(f,CoolingType::CPU).getExceptionCode()==EX_ILLEGAL_ARGUMENT);
    CHECK(t->unregisterCoolingDeviceChangedCallback(f).isOk());
    CHECK(t->unregisterCoolingDeviceChangedCallback(f).getExceptionCode()==EX_ILLEGAL_ARGUMENT);
    puts("both callback lifecycles OK, duplicate and double unregister rejected");
}
