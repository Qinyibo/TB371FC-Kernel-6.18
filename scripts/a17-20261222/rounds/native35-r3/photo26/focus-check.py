"""Run the production focus transitions with a virtual V4L2 motor and deterministic contrast."""
from pathlib import Path
import subprocess as sp
d=Path('joined')
s=(d/'CameraProvider.cpp').read_text(); h=(d/'CameraProvider.h').read_text()
cam=(d/'CamssSensor.cpp').read_text()
assert cam.index('ioctl(videoFd_, VIDIOC_STREAMON')<cam.index('afFd_ = openSubdevByName(')
assert cam.index('close(afFd_)')<cam.index('ioctl(videoFd_, VIDIOC_STREAMOFF')
assert s.count('sensor_.setFocusPosition(')==1 and 'afState_ ? afState_' not in s
prefix=s[s.index('void Tb371fcCameraSession::rejectFocus'):s.index('    // Use true full-resolution')]
prefix=prefix.replace('Tb371fcCameraSession::','').replace('processOne(PendingRequest& req)','processOne(PendingRequest& req, int64_t bound, bool fire)')
scan=s[s.index('    if (spec_.afSubdevName && afPhase_ != AfPhase::kIdle)'):s.index('        NotifyMsg shutter{};')]
scan=scan[:scan.rfind('\n    {')]
members=h[h.index('    enum class AfPhase'):h.index('    std::thread worker_;')]
members=members.replace('    bool moveFocus(int target);','').replace('    void rejectFocus(int error);','')
test=r'''
#include <cstdio>
#include <cassert>
#include <cerrno>
#include <algorithm>
#include <cstdint>
#define ALOGE(...) ((void)0)
#define ALOGI(...) ((void)0)
enum {ANDROID_CONTROL_AF_MODE_CONTINUOUS_PICTURE=4,ANDROID_CONTROL_AF_MODE_CONTINUOUS_VIDEO=3,ANDROID_CONTROL_AF_MODE_AUTO=1,ANDROID_CONTROL_AF_MODE_OFF=0};
enum {ANDROID_CONTROL_AF_STATE_INACTIVE,ANDROID_CONTROL_AF_STATE_PASSIVE_SCAN,ANDROID_CONTROL_AF_STATE_PASSIVE_FOCUSED,ANDROID_CONTROL_AF_STATE_ACTIVE_SCAN,ANDROID_CONTROL_AF_STATE_FOCUSED_LOCKED,ANDROID_CONTROL_AF_STATE_NOT_FOCUSED_LOCKED,ANDROID_CONTROL_AF_STATE_PASSIVE_UNFOCUSED};
static int64_t nowNs=100;
namespace StillLight {int64_t now(){return nowNs;}}
struct PendingRequest {int afMode=4;bool cancelAf=false,triggerAf=false,hasAfRegion=false,hasFocusDist=false;float focusDist=0;int afRegion[4]{};};
struct Image {int64_t timestampNs;};
struct Worker {
 struct {bool afSubdevName=true;int rawWidth=3264,rawHeight=2448;} spec_;
 struct {bool ready=true;int actual=350,calls=0,failure=0;
 bool hasFocusMotor()const{return ready;}
 int getFocusPosition()const{return actual;}
 int setFocusPosition(int pos){++calls;if(calls==failure)return -EIO;actual=pos;return 0;}
 } sensor_;
 double computeRoiSharpness(Image,float*){return flat?0.:1000.-std::abs(530-sensor_.actual);}
 bool flat=false;
'''+members+prefix.replace('void rejectFocus(int error) {','void rejectFocus(int error) { (void)error;')+'''
 Image img{bound};
'''+scan+r'''
 }
 void step(bool tap=false,bool flash=false,bool stale=false,int afMode=4,bool cancel=false){
   PendingRequest req{}; req.triggerAf=tap;req.afMode=afMode;req.cancelAf=cancel;
   nowNs+=10000;processOne(req,stale?1:nowNs+1,flash);
 }
};
int main(){
 Worker a;a.afInitialCountdown_=10;for(int i=0;i<60;++i)a.step();
 assert(a.sensor_.calls==16 && a.afState_==ANDROID_CONTROL_AF_STATE_PASSIVE_FOCUSED);
 assert(std::abs(a.sensor_.actual-530)<=8);
 Worker bad;bad.sensor_.ready=false;bad.step(true);assert(bad.sensor_.calls==0 && bad.afState_!=4);
 Worker front;front.spec_.afSubdevName=false;front.step(true);assert(front.sensor_.calls==0);
 Worker tap;tap.step(true);
 for(int i=0;i<7;i++)tap.step(false,false,true);
 assert(tap.afStepIdx_==0);
 tap.step(false,true);assert(tap.afStepIdx_==0);
 for(int i=0;i<45;i++)tap.step();
 assert(tap.afState_==ANDROID_CONTROL_AF_STATE_FOCUSED_LOCKED);
 tap.step(false,false,false,4,true);assert(tap.afState_==0);
 for(int f=1;f<=16;f++){
  Worker x;x.sensor_.failure=f;x.step(true);
  for(int i=0;i<60;i++)x.step();
  assert(x.sensor_.calls==f && x.afState_==ANDROID_CONTROL_AF_STATE_NOT_FOCUSED_LOCKED);
 }
 Worker flat;flat.flat=true;flat.step(true);for(int i=0;i<45;++i)flat.step();assert(flat.afState_==5);
 puts("PASS stream power ordering, first passive focus, tap, cancel, stale/illuminated frames ignored");
 puts("PASS front/no motor, flat target, 16 failed move positions never report focus");
}
'''
Path('focus-test.cpp').write_text(test)
sp.run(['g++','-std=c++20','-O2','-pthread','-Wall','-Wextra','-Werror','focus-test.cpp','-o','focus-test'],check=True)
sp.run(['./focus-test'],check=True)
