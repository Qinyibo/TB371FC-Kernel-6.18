"""No actions: read only WindowManager's eight retained rotation records and redacted events."""
import re,datetime,hashlib,sys,json,time
from pathlib import Path
from event_order import cmd,parse,visits
def history(shell):
    body=shell(r"""dumpsys window displays | grep -E '^ +[0-9:-]+ [0-9:.]+ ROTATION_[0-9]+ to ROTATION_[0-9]+$|^ +mRotation=[0-9] '""")
    now=re.findall('mRotation=(\\d)',body)
    if len(now)!=1:raise ValueError('ambiguous physical rotation')
    prev=[(stamp,int(a)//90,int(b)//90) for stamp,a,b in re.findall(r'(\d\d-\d\d \d\d:\d\d:\d\d\.\d+) ROTATION_(\d+) to ROTATION_(\d+)',body)]
    if prev and (int(now[0])!=prev[-1][2] or any(x[2]!=y[1] for x,y in zip(prev,prev[1:]))):raise ValueError('missing or out-of-order retained history')
    return int(now[0]),prev
def snapshot(shell):
    n,p=history(shell)
    return dict(rotation=n,historyCount=len(p),digest=hashlib.sha256(json.dumps(p,separators=(',',':')).encode()).hexdigest())
def wall(stamp,year,offset):
    d=datetime.datetime.strptime(str(year)+'-'+stamp+' '+offset,'%Y-%m-%d %H:%M:%S.%f %z')
    return int(d.timestamp()*1000+.5)
def live():
    from pad import sh,Pair,check,R,write
    from luna import CMP
    d=Pair()
    year,offset=sh(d.u,'date "+%Y %z"').split()
    current,records=history(lambda s:sh(d.u,s))
    check((current,records)==history(lambda s:sh(d.w,s)),'history mismatch')
    check(year=='2026' and offset=='-1100','time base drift')
    raw=parse(sh(d.u,cmd(CMP)),CMP)
    check(raw==parse(sh(d.w,cmd(CMP)),CMP),'two buffers differ')
    verified=json.loads((R/'startup/lifecycle-1797803911.json').read_text())
    check(visits(raw)==verified['visits'],'new launch; use new evidence')
    stamp=[(wall(ts,year,offset),a,b) for ts,a,b in records]
    starts=[x['us']//1000 for x in raw if x['tag']=='wm_create_activity']
    diffs=[(x['us']//1000,x['mask']) for x in raw if 'mask' in x]
    check(len(starts)==3 and len(diffs)==9 and len(stamp)==8,'different corpus')
    check(all(a[0]<b[0] for a,b in zip(stamp,stamp[1:])),'time discontinuity')
    def when(t):
        if t<stamp[0][0]:return None
        return [r[2] for r in stamp if r[0]<=t][-1]
    first=starts[0]
    samples=[]
    for i,t in enumerate(starts):
        v=verified['visits'][i]
        report=next(k['atUs'] for k in v['timeline'] if k['event']=='wm_activity_launch_time')
        request=next(k['atUs'] for k in v['timeline'] if k['event']=='wm_set_requested_orientation')
        end=t+max(report, max(k['atUs'] for k in v['timeline'] if k['event']=='wm_on_create_called' and k['atUs']<1_000_000))//1000
        samples.append(dict(record=i+1,processGroup=v['processGroup'],newProcessEvent=v['processStartInInterval'],
            initialRotation=when(t),requestRotation=when(t+request//1000),launchReportRotation=when(t+report//1000),
            rotationsThroughLaterOfReportAndInitialCreateWindow=sum(t<=k[0]<=end for k in stamp),
            firstConfigMaskWithin5s=v['firstConfigMask'],afterAnchorMs=t-first))
    rr=[dict(atMs=t-first,old=a,new=b) for t,a,b in stamp]
    delta=[dict(atMs=t-first,mask=m,rotation=when(t),sinceLastRotationMs=t-max(s[0] for s in stamp if s[0]<=t)) for t,m in diffs]
    check([v['initialRotation'] for v in samples]==[0,1,1],'mismatched start orientations')
    check([v['mask'] for v in delta[3:]]==['d00']*6 and all(0<=v['sinceLastRotationMs']<30 for v in delta[3:]),'cross-clock check')
    check(all(v['rotationsThroughLaterOfReportAndInitialCreateWindow']==0 for v in samples),'initial measurement interrupted')
    check(d.key==verified['gate']['bootTag'],'different boot')
    d.verify()
    result=dict(scope='historical alignment only; sample 1 started in portrait. No new acceptance trial.',
      timeBase='WindowManager rotation wall clock compared to event log epoch at millisecond precision; six later matched rotations check local time conversion.',
      visits=samples,rotationHistory=rr,relaunches=delta,transportAgreement=True,classification='natural portrait when rotation=0, landscape when rotation=1. No visual outcome inferred.')
    dest=R/'startup'/('aligned-'+str(int(time.time()))+'.json')
    write(dest,result)
    print(dest.name,[(s['initialRotation'],s['newProcessEvent'],s['firstConfigMaskWithin5s']) for s in samples])
    print('rotation offsets',[(v['mask'],v['sinceLastRotationMs']) for v in delta])
if __name__=='__main__':live()
