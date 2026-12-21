"""Local Android WM timing only. Remove URI/intent data on device and persist relative times only."""
import re,shlex,sys,time,json
from decimal import Decimal
from pathlib import Path
TAGS='am_proc_start wm_create_activity wm_set_requested_orientation wm_relaunch_resume_activity wm_relaunch_activity wm_activity_launch_time wm_on_create_called wm_on_start_called wm_on_resume_called wm_on_top_resumed_gained_called wm_on_top_resumed_lost_called wm_on_paused_called wm_on_stop_called wm_on_destroy_called'
def cmd(component,since=''):
    assert re.fullmatch(r'[\w.]+/[\w.$]+',component)
    if since:assert re.fullmatch(r'\d+\.\d+',since)
    # The entries carrying an action or data are always truncated before transfer.
    return ('logcat -b events -d -v epoch -v usec '+('-T '+since+' ' if since else '')+'-s '+TAGS+' | grep -F '+
            shlex.quote(component.split('/')[1])+
            r""" | sed -E '/wm_create_activity *:/s/(\[[^,]+,[^,]+,[^,]+,[^,]+).*/\1]/; /am_proc_start *:/s/(\[[^,]+,[^,]+,[^,]+,[^,]+).*/\1]/' | tail -500""")
def parse(raw,component):
    pkg,cls=component.split('/')
    short=pkg+'/'+cls[len(pkg):] if cls.startswith(pkg+'.') else component
    rows=[]
    for s in raw.splitlines():
        m=re.fullmatch(r'\s*(\d+\.\d+)\s+(\d+)\s+\d+\s+I\s+(\w+)\s*:\s*\[(.*)\]\s*',s)
        if not m:continue
        stamp,pid,tag,content=m.groups()
        if tag not in TAGS.split():continue
        tick=int(Decimal(stamp)*1000000)
        a=content.split(',')
        e=dict(us=tick,tag=tag)
        if tag=='am_proc_start':
            if len(a)<4 or a[3]!=pkg or not a[1].isdigit():continue
            e['pid']=int(a[1])
        elif tag.startswith('wm_on_'):
            if len(a)<2 or a[1]!=cls or not a[0].isdigit():continue
            e.update(pid=int(pid),token=a[0])
            if len(a)>=4 and a[-1].isdigit():e['ms']=int(a[-1])
        elif tag=='wm_set_requested_orientation':
            if len(a)!=2 or a[1] not in (short,component) or not re.fullmatch('-?\\d+',a[0]):continue
            e['orientation']=int(a[0])
        elif tag=='wm_activity_launch_time':
            if len(a)<4 or a[2] not in (short,component) or not a[-1].isdigit():continue
            e.update(token=a[1],ms=int(a[-1]))
        elif tag in ['wm_create_activity','wm_relaunch_resume_activity','wm_relaunch_activity']:
            if len(a)<4 or a[3] not in (short,component) or not a[1].isdigit():continue
            e['token']=a[1]
            if 'relaunch' in tag and re.fullmatch('[0-9a-fA-F]{1,8}',a[-1]):e['mask']=a[-1]
        else: continue
        rows.append(e)
    return sorted(rows,key=lambda e:e['us'])
def visits(events):
    bypid={}
    visits=[]
    labels={}
    starts=[e for e in events if e['tag']=='wm_create_activity']
    for i,b in enumerate(starts):
        end=starts[i+1]['us'] if i+1<len(starts) else 2**63-1
        subset=[e for e in events if b['us']<=e['us']<end and e.get('token',b['token'])==b['token']]
        pids={e['pid'] for e in subset if e['tag']=='wm_on_create_called'}
        if len(pids)!=1:continue
        pid=pids.pop()
        rank=labels.setdefault(pid,len(labels)+1)
        # The first launch interval does not by itself imply COLD or user-visible content.
        timeline=[]
        for e in subset:
            if e.get('pid',pid)!=pid:continue
            dt=e['us']-b['us']
            t=e['tag']
            if dt>5_000_000:continue
            r={'atUs':dt,'event':t}
            for k in ['orientation','ms','mask']:
                if k in e:r[k]=e[k]
            timeline.append(r)
        def first(t):
            return next((e for e in timeline if e['event']==t),None)
        def diff(a,z):
            return None if not (a and z) else round((z['atUs']-a['atUs'])/1000,3)
        req=first('wm_set_requested_orientation')
        create=first('wm_on_create_called')
        report=first('wm_activity_launch_time')
        rel=first('wm_relaunch_resume_activity') or first('wm_relaunch_activity')
        firstEnd=None if not create else create['atUs']
        ncreate=sum(e['event']=='wm_on_create_called' for e in timeline)
        visits.append(dict(record=i+1,processGroup=rank,processStartInInterval=first('am_proc_start')!=None,
            tokenMatched=True,requestMatchedByComponentAndWindowOnly=True,
            orientation=None if not req else req['orientation'],firstConfigMask=None if not rel else rel.get('mask'),
            requestToFirstCreateEndMs=diff(req,create),requestToRelaunchMs=diff(req,rel),
            relaunchToFirstCreateEndMs=diff(rel,create),launchReportToRelaunchMs=diff(report,rel),
            createCountWithin5s=ncreate,firstCreateDurationMs=None if not create else create.get('ms'),
            launchReportMs=None if not report else report.get('ms'),timeline=timeline))
    return visits
def live():
    from pad import Pair,write,sh,R,check
    from luna import CMP
    d=Pair()
    gate=d.gate()
    a=visits(parse(sh(d.u,cmd(CMP)),CMP))
    b=visits(parse(sh(d.w,cmd(CMP)),CMP))
    d.verify()
    check(len(a)>=1 and a==b,'event channels do not agree')
    report=dict(scope='prior process, not an acceptance run; callback end times relative to wm_create_activity; no user content',gate=gate,visits=a)
    file=R/'startup'/('lifecycle-'+str(int(time.time()))+'.json')
    write(file,report)
    print(file.name)
    for v in a:print({k:v[k] for k in v if k not in ('timeline','requestMatchedByComponentAndWindowOnly','tokenMatched')})
if __name__=='__main__':live()
