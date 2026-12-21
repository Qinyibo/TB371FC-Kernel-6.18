"""Synthetic acceptance gates only; does not create Pair, contact ADB, send input, or launch an app."""
import sys,json,copy,ast
from verify_tabs import eligible,center,target_visible,present,CMP
import verify_tabs,cold,event_order
from rotation_history import snapshot
def stop(*a,**kw):raise AssertionError("device access in offline test")
for m in [verify_tabs,cold]:
    for n in ['adb','sh','Pair','root','page','active','status']:setattr(m,n,stop)
base={'activityCount':1,'resumed':True,'foreground':True,'windowFocus':True,'homeFragment':True,
      'hasContainer':True,'childrenUnderBar':1,'visibleUnderBar':10,'rotation':'1',
      'bounds':[918,0,2026,1840],'fragments':{'home':1,'explore':0},
      'tabs':{k:dict(rect=b,enabled=True,visible=True,clickable=True) for k,b in
       [('play',[1360,1670,1582,1806]),('explore',[918,1670,1139,1806])]}}
hist={'rotation':1,'historyCount':1,'digest':'synthetic'}
res=dict(outcome='auto_home_observed_tabs_not_yet_tested',confirmedExited=True,newPid='12',oldPid='11',
     start={'LaunchState':'COLD','Status':'ok','Activity':CMP},trace=[{'processStartInInterval':True}],
     rotationBefore=dict(hist),rotationAfter=dict(hist),frames=[copy.deepcopy(base),copy.deepcopy(base)])
assert eligible(res)==1
assert center(base,'explore')==(1028,1738)
assert center(base,'play')==(1471,1738)
bad=[
 ('outcome','empty_while_focused'),('confirmedExited',False),('oldPid','12'),('newPid',''),('start.LaunchState','WARM'),('start.Activity','different'),
 ('trace.0.processStartInInterval',False),('rotationAfter.digest','any-physical-rotation'),('rotationAfter.rotation',3),
 ('frames.0.activityCount',2),('frames.1.rotation','3'),('frames.0.windowFocus',False),('frames.1.foreground',False),('frames.1.homeFragment',False),
 ('frames.1.hasContainer',False),('frames.0.childrenUnderBar',0),('frames.1.visibleUnderBar',0),('frames.0.resumed',False),
 ('frames.0.fragments.home',0),('frames.0.fragments.home',2),('frames.0.tabs.play.visible',False),('frames.1.tabs.explore.clickable',False),
 ('frames.1.tabs.play.enabled',False),('frames',[base]),('trace',[])]
def changed(path,val):
    t=copy.deepcopy(res);parent=t;fields=path.split('.')
    for k in fields[:-1]:parent=parent[int(k) if k.isdigit() else k]
    parent[fields[-1]]=val;return t
for path,val in bad:
    try:eligible(changed(path,val))
    except RuntimeError:continue
    raise AssertionError(path)
for b in [[0,1670,1139,1806],[1390,1690,1582,1806],[918,20,1139,100],[918,1600,1139,1870],[918,1600,918,1806]]:
    try:center(changed('frames.0.tabs.explore.rect',b)['frames'][0],'explore')
    except RuntimeError:continue
    raise AssertionError('bad target accepted')
x=copy.deepcopy(base);x['fragments']={'home':0,'explore':1}
assert target_visible(x,'explore') and not target_visible(x,'play')
x['fragments']['home']=1
assert not target_visible(x,'explore') and not target_visible(x,'play')
a=snapshot(lambda s:'mRotation=1 test\n      12-20 06:38:43.148 ROTATION_0 to ROTATION_90')
b=snapshot(lambda s:'mRotation=1 test\n      12-20 06:38:43.148 ROTATION_0 to ROTATION_90\n      12-20 06:39:09.110 ROTATION_90 to ROTATION_0\n      12-20 06:39:11.500 ROTATION_0 to ROTATION_90')
assert a!=b and a['rotation']==b['rotation']
try:snapshot(lambda s:'mRotation=1 test\nmRotation=1 test')
except ValueError:pass
else:raise AssertionError('second display not detected')
print('Synthetic only:',len(bad),'bad launches and 5 unsafe targets rejected. Round-trip rotation and ambiguous display detected. No device input.')
