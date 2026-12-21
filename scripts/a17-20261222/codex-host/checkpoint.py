from pathlib import Path
from pad import *
w=Path(__file__).parent
r=Path('<PROJECT_ROOT>/live-1221-01a2965a-r6')
d=Pair();d.verify()
t=d.u
current={'gate':d.gate(),'build':sh(t,'getprop ro.build.id;uname -r').splitlines()}
assert current['gate']['dual']
current['components']={}
for n,p in [('surfaceflinger','/system/bin/surfaceflinger'),('composer','/vendor/bin/hw/android.hardware.composer.hwc3-service.drm'),('vulkan','/vendor/lib64/hw/vulkan.freedreno.so')]:
    current['components'][n]=sh(t,'sha256sum '+p).split()[0]
current['screen']=root(t,"cat /sys/class/drm/card0-DSI-1/status; cat /sys/kernel/debug/dri/0/DSI-1/output_bpc; cat /sys/firmware/devicetree/base/soc@0/display-subsystem@ae00000/dsi@ae94000/panel@0/compatible|tr '\\000' '\\n'").splitlines()
current['SF']=sh(t,"dumpsys SurfaceFlinger |grep -E '^GLES:|HWC Support:|Current color mode:|displayBrightnessNits=|activeMode=\\{id='|cut -c1-194|sort -u").splitlines()
current['calibration']=sh(t,"dumpsys display |grep -E 'mBacklight=null, mNits=|mHdrBrightnessData=|mHbmData=null'|cut -c1-123 |sort -u").splitlines()
current['rotation']=sh(t,'settings get system accelerometer_rotation')
current['media']=sh(t,"dumpsys audio|grep -A8 '^- STREAM_MUSIC:'|grep 'streamVolume:'")
current['packagesRemoved']=not sh(t,'pm list packages -u org.example.tucheck.r6;pm list packages -u org.example.tbvideo.r5')
current['services']=sh(t,'pidof surfaceflinger;pidof android.hardware.composer.hwc3-service.drm').splitlines()
assert current['components']=={'surfaceflinger':'a5a6067f87734b40920c08bfd812ea871b9e82020cb9a0998d24f4a9523e4668','composer':'93957620c834de35b5f8eba78b1e71acec5c4820e6ff0edbffcb8bbaaca587a7','vulkan':'6d0f659073ab85599a95b020cb4e1a49d889373ce348f2bd40485fe2b57cb850'}
assert current['gate']['bootTag']==json.loads((r/'baseline.json').read_text())['gate']['bootTag']
assert current['packagesRemoved'] and current['rotation']=='1' and current['media']=='streamVolume:1'
assert not current['gate']['screenOn'] and not current['gate']['playing']
d.verify()
p=r/('readback-'+str(time.time_ns())+'.json');write(p,current)
print(p.name,current['screen'],current['services'],current['media'],current['packagesRemoved'])
