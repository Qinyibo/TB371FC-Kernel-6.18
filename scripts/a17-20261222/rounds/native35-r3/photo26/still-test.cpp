// No hardware. Simulate the same rolling sensor boundaries and failure paths.
#include <atomic>
#include <cassert>
#include <cstdint>
#include <ctime>
#include <utility>
#include <thread>
#include <condition_variable>
#include <functional>
#include <deque>
#include <cstdio>
static int64_t virt=1000000000;
static int fake_monotonic(clockid_t which, timespec *ts){
 assert(which==CLOCK_MONOTONIC); ts->tv_sec=virt/1000000000;ts->tv_nsec=virt%1000000000;return 0;
}
#define clock_gettime fake_monotonic
#include "StillLight.h"
#undef clock_gettime
using namespace tb371fc::camera;
int main() {
 for(int x=0;x<128;x++){
  bool rear=x&1,photo=x&2,cancel=x&4,always=x&8,autoMode=x&16,need=x&32,single=x&64;
  bool expect=false;
  if(rear&&photo&&!cancel){if(always)expect=true;else if(autoMode) expect=need;else expect=single;}
  assert(expect==StillLight::requested(rear,photo,cancel,always,autoMode,need,single));
 }
 puts("PASS 128 decision combinations, no exposure on front/preview/off/cancel");
 int brightness=0,writes=0;bool writeErr=false,readErr=false,badread=false,offErr=false;
 TorchController t([&](int* v){*v=badread?0:brightness;return readErr?-EIO:0;},[&](int v){
  assert(v==0||v==255||v==128);++writes;
  if(v&&writeErr)return -EIO;
  if(!v&&offErr){offErr=false;return -EIO;}
  brightness=v;return 0;});
 assert(t.stillLight(true)==-EBUSY && !writes);
 assert(t.beginCamera()==0);
 for(int k=0;k<256;k++){
  int64_t start=virt;
  StillLight l(&t);assert(l.start()==0&&brightness==255);
  for(int j=4;j>=0;--j)assert(!l.accept(start-j*33000000,true));
  assert(!l.accept(start+1,true));
  virt+=33000000;assert(!l.accept(virt,true));assert(!l.accept(virt,true));
  virt+=33000000;assert(!l.accept(virt,false));
  assert(!l.accept(virt-44000000,true));
  assert(!l.accept(virt,true));
  virt+=33000000; assert(l.accept(virt,true)&&l.boundaries()==3);
  assert(l.finish()==0 && brightness==0);assert(l.finish()==0);
 }
 puts("PASS 256 captures: stale ring, future/duplicate/bad timestamps, confirmed LED then OFF before processing");
 for(int phase=0;phase<4;phase++){
  {StillLight l(&t);assert(l.start()==0);for(int n=0;n<phase;n++){virt+=10000000;l.accept(virt,true);}}
  assert(brightness==0);
 }
 {StillLight l(&t);assert(!l.start());virt+=501000000;assert(!l.timeoutMs());assert(!l.accept(virt,true));}
 assert(!brightness);
 writeErr=true;{StillLight l(&t);assert(l.start()==-EIO);}writeErr=false;assert(!brightness);
 readErr=true;{StillLight l(&t);assert(l.start()==-EIO);}readErr=false;assert(!brightness);
 badread=true;{StillLight l(&t);assert(l.start()==-EIO);}badread=false;assert(!brightness);
 {StillLight l(&t);assert(!l.start());offErr=true;assert(l.finish()==-EIO);}assert(!brightness);
 assert(t.setMode(true)==-EBUSY);t.endCamera();
 assert(t.setMode(true)==0 && brightness==128);assert(t.setMode(false)==0 && !brightness);
 puts("PASS cancellation, timeout, failed ON/readback/OFF, quick tile ownership and release, no sensor access");
}
