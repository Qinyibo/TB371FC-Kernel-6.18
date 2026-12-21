"""python test-gadget.py patched/usb/gadget/UsbGadget.cpp
c++ -std=c++20 -pthread -Wall -Wextra -Werror gadget-host.cpp -o gadget-host"""
import sys
from pathlib import Path
s=Path(sys.argv[1]).read_text()
head=r'''
#include <cassert>
#include <cerrno>
#include <chrono>
#include <condition_variable>
#include <cstdio>
#include <cstring>
#include <mutex>
#include <memory>
#include <string>
#include <thread>
#include <future>
#include <cstdint>
using std::string;
struct F { enum : int64_t { NONE=0, ADB=1,MTP=4,PTP=16,RNDIS=32 }; };
enum class Status {ERROR, SUCCESS, FUNCTIONS_APPLIED, FUNCTIONS_NOT_APPLIED, CONFIGURATION_NOT_SUPPORTED};
enum class UsbSpeed {UNKNOWN,FULLSPEED,HIGHSPEED,SUPERSPEED,SUPERSPEED_10Gb};
struct ScopedAStatus{static ScopedAStatus ok(){return {};}};
struct CB {
 Status last=Status::ERROR;int64_t mask=-1;
 ScopedAStatus setCurrentUsbFunctionsCb(int64_t m,Status s,int64_t){mask=m;last=s;return {};}
 ScopedAStatus getCurrentUsbFunctionsCb(int64_t m,Status s,int64_t){mask=m;last=s;return {};}
 ScopedAStatus resetCb(Status s,int64_t){last=s;return {};}
 ScopedAStatus getUsbSpeedCb(UsbSpeed,int64_t){return {};}
};
using Callback=std::shared_ptr<CB>;
struct BnUsbGadget{
 virtual ScopedAStatus setCurrentUsbFunctions(int64_t,const Callback&,int64_t,int64_t)=0;
 virtual ScopedAStatus getCurrentUsbFunctions(const Callback&,int64_t)=0;
 virtual ScopedAStatus reset(const Callback&,int64_t)=0;
 virtual ScopedAStatus getUsbSpeed(const Callback&,int64_t)=0;
};
#define __android_log_print(...) ((void)0)
#define F_OK 0
static bool bus=true,ready=true,blockBind=false;static int failAt=0,cleanupError=0,readCount=0;
static string links[3],udc,pid;
static std::promise<void> entered;
static bool signalEnter=false;
static bool failure(const string&){return false;}
static int hostAccess(const char*,int){if(bus)return 0;errno=ENOENT;return -1;}
static int hostUnlink(const char* path){
 int n=path[strlen(path)-1]-'0';assert(n==1||n==2);
 if(cleanupError==n){errno=EIO;return -1;}
 if(links[n].empty()){errno=ENOENT;return -1;}
 links[n].clear();return 0;
}
static int hostSymlink(const char* path,const char* link){
 int n=link[strlen(link)-1]-'0';assert(n==1||n==2);
 if(failAt==n||!links[n].empty()){errno=EIO;return -1;}
 links[n]=path;return 0;
}
#define access hostAccess
#define unlink hostUnlink
#define symlink hostSymlink
static bool setValue(const string& path,const string& val){
 if(path.ends_with("UDC")){
  if(blockBind&&val!="none")return false;
  udc=val=="none"?"":val;
 }
 if(path.ends_with("idProduct"))pid=val;
 return true;
}
static bool readValue(const string& path,string& val){
 if(path.ends_with("UDC")){val=udc;return true;}
 if(path.ends_with("/ready")){
  assert(path.find("functions/ffs.")!=string::npos);++readCount;val=ready?"1":"0";
  if(signalEnter){signalEnter=false;entered.set_value();}
  return true;
 }
 return false;
}
'''
code=s[s.index('constexpr char root'):s.index('bool failure(')]+s[s.index('string linkPath('):s.index('} // namespace')]
code=code.replace('constexpr char tag[]','[[maybe_unused]] constexpr char tag[]')
cases=r'''
int main(){
 using namespace std::literals;
 assert(isGadgetEvent("add@/devices/a600000.usb/gadget.0\0SUBSYSTEM=gadget\0"sv));
 assert(isGadgetEvent("remove@/devices/a600000.usb/gadget.0\0SUBSYSTEM=gadget\0"sv));
 assert(!isGadgetEvent("change@/devices/a600000.usb/gadget.0\0SUBSYSTEM=gadget\0"sv));
 assert(!isGadgetEvent("add@/devices/a600000.usb/gadget.0\0SUBSYSTEM=udc\0"sv));
 Gadget g;auto cb=std::make_shared<CB>();
 auto set=[&](int64_t m){g.setCurrentUsbFunctions(m,cb,0,1);return cb->last;};
 assert(std::size(profiles)==8);
#ifdef BASELINE
 failAt=2;
 assert(set(F::RNDIS|F::ADB)==Status::ERROR);
 assert(!links[1].empty()&&links[2].empty()&&udc.empty());
 puts("BEFORE reproduced leftover f1 on f2 failure");
 return 0;
#endif
 for(auto &a:profiles)for(auto &b:profiles){
  assert(set(a.mask)==Status::SUCCESS);
  readCount=0;
  assert(set(b.mask)==Status::SUCCESS);
  assert(readCount==int(b.mediaIsFfs)+int(bool(b.mask&F::ADB)));
  assert(udc.empty()==(b.mask==F::NONE));
  int k=1;
  if(b.media)assert(links[k++]==functionPath(b.media,b.mediaIsFfs));
  if(b.mask&F::ADB)assert(links[k++]==functionPath("adb",true));
  for(;k<=2;k++)assert(links[k].empty());
  if(b.pid)assert(pid==b.pid);
 }
 for(auto m:{F::MTP,F::PTP,F::RNDIS}){
  for(int i=1;i<=2;i++){
   failAt=i;
   assert(set(m|F::ADB)==Status::ERROR);
   g.endpointsChanged();
   assert(links[1].empty()&&links[2].empty()&&udc.empty());
   failAt=0;assert(set(m|F::ADB)==Status::SUCCESS);
  }
 }
 cleanupError=2;assert(set(F::NONE)==Status::ERROR);
 assert(links[1].empty()&&!links[2].empty());cleanupError=0;assert(set(F::NONE)==Status::SUCCESS);
 ready=false;assert(set(F::RNDIS)==Status::SUCCESS);
 assert(set(F::RNDIS|F::ADB)==Status::ERROR&&udc.empty());
 ready=true;g.endpointsChanged();assert(udc==controller);
 bus=false;assert(set(F::MTP)==Status::ERROR&&udc.empty());
 bus=true;g.endpointsChanged();assert(udc==controller);
 blockBind=true;assert(set(F::ADB)==Status::ERROR&&udc.empty());
 blockBind=false;g.endpointsChanged();assert(udc==controller);
 assert(set(F::MTP|F::PTP)==Status::CONFIGURATION_NOT_SUPPORTED);
 ready=false;signalEnter=true;
 auto pending=std::make_shared<CB>();auto f=entered.get_future();
 std::thread t([&]{g.setCurrentUsbFunctions(F::MTP|F::ADB,pending,5000,2);});
 assert(f.wait_for(std::chrono::seconds(2))==std::future_status::ready);
 assert(set(F::RNDIS)==Status::SUCCESS);
 t.join();assert(pending->last==Status::ERROR);
 g.getCurrentUsbFunctions(cb,3);assert(cb->mask==F::RNDIS&&cb->last==Status::FUNCTIONS_APPLIED);
 g.reset(cb,4);assert(cb->last==Status::SUCCESS);
 assert(set(F::NONE)==Status::SUCCESS);
 puts("PASS 64 ordered transitions, 6 link failures, cleanup failure, FFS, UDC absence/reentry, bind retry, invalid profile, superseded callback, reset");
}
'''
Path('gadget-host.cpp').write_text(head+code+cases)

