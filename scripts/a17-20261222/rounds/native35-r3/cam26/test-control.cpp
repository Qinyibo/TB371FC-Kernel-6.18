// Host simulation of the actual C++ torch controller. Does not open any device.
#include "TorchController.h"
#include <cassert>
#include <atomic>
#include <chrono>
#include <cstdio>
#include <vector>
#include <algorithm>
using T=tb371fc::camera::TorchController;
using M=T::Mode;
int main(){
 std::atomic<int> value{0},writes{0};std::atomic<bool> fail{false};
 std::mutex lock; std::condition_variable cv;std::vector<M> log;
 T t([&](int *v){*v=value.load();return 0;},[&](int i){
    if(fail.load()) return -EIO;
    assert(i>=0&&i<=255);value=i;++writes;return 0;});
 auto listen=[&](M m){std::lock_guard<std::mutex> g(lock);log.push_back(m);cv.notify_all();return true;};
 auto until=[&](size_t n,M last){std::unique_lock<std::mutex> g(lock);assert(cv.wait_for(g,std::chrono::seconds(2),[&]{return log.size()>=n;}));assert(log.at(n-1)==last);};
 t.subscribe(listen);
 int32_t level=0;
 assert(!t.strength(&level)&&level==128);
 assert(t.setStrength(0)==-EINVAL&&t.setStrength(256)==-EINVAL&&writes==0);
 for(unsigned i=0;i<100;i++){
   int v=i%3==0?128:i%3==1?1:255;
   assert(!t.setStrength(v));until(2*i+1,M::On);assert(value==v);
   assert(!t.strength(&level)&&level==v);
   assert(!t.setMode(false));until(2*i+2,M::Off);assert(value==0);
   assert(!t.strength(&level)&&level==128);
 }
 puts("PASS 100 x level-on/off, bounds and default strength 128 on OFF");
 assert(!t.setStrength(7));until(201,M::On);
 assert(!t.setMode(true));until(202,M::On);assert(value==7);
 assert(!t.beginCamera());until(203,M::Unavailable);assert(value==0);
 assert(t.setMode(true)==-EBUSY&&t.setStrength(254)==-EBUSY);
 assert(t.beginCamera()==-EBUSY); t.endCamera();until(204,M::Off);t.endCamera();
 fail=true;assert(t.setMode(true)==-EIO&&value==0);fail=false;
 assert(!t.setMode(true));until(205,M::On);assert(value==128);assert(!t.setMode(false));until(206,M::Off);
 puts("PASS camera priority, double release, preserved brightness, I/O errors");
 t.subscribe([&](M m){if(m==M::On)assert(!t.setMode(false));return listen(m);});
 assert(!t.setMode(true));until(207,M::On);until(208,M::Off);assert(!value);
 t.subscribe([&](M){t.subscribe(listen);return false;});
 assert(!t.setMode(true));until(209,M::On);assert(!t.setMode(false));until(210,M::Off);
 puts("PASS callback reentrancy, failed stale callback replaced, Binder-order simulation");
 auto loop=[&](){for(int i=0;i<150;i++){assert(!t.setStrength(12));assert(!t.setMode(false));}};
 std::thread a(loop),b(loop);a.join();b.join();assert(!value);assert(!t.strength(&level)&&level==128);
 printf("PASS concurrent writes %d; no sensor, file or device opened\n",writes.load());
}
