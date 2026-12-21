"""Host-only acceptance evidence, no changes to settings or logs. Scope TB371FC."""
from pad import *
PKG='com.luna.music'
ACT='com.luna.biz.main.main.MainActivity'
CMP=PKG+'/'+ACT
NAV='navigation_container_under_bottom_bar'
TITLE='MainPlayPageFragment'
ROOT=R/'startup'
# Filter on-device. Ignore text, URLs, extras, titles, accounts, song information.
DUMP=(f'dumpsys activity {CMP} | grep -E '+
      shlex.quote(r'^ *ACTIVITY |^ +mResumed=|^ +mCurrentConfig=|^ +mHasWindowFocus=|^ +View Hierarchy:|^ +[A-Za-z0-9._$]+\{[0-9a-f]+ [VIG][^ ]+ [^ ]+ -?[0-9]+,-?[0-9]+-|MainPlayPageFragment\{|^ +mCurState=|^ +#[0-9]+: [^. ]+Fragment\{')+
      " | cut -c1-380")
V=re.compile(r'^(\s+)[\w.$]+\{[a-f0-9]+ ([VIG]\S*) (\S+) (-?\d+),(-?\d+)-(-?\d+),(-?\d+)(?: [^}]*?[\w]+:id/([\w.]+))?[^}]*\}')
def viewstats(raw):
    out={'activityCount':raw.count('ACTIVITY '+CMP+' '),'resumed':'mResumed=true mStopped=false' in raw,'windowFocus':'mHasWindowFocus=true' in raw,'homeFragment':TITLE+'{' in raw,'views':0,'visibleUnderBar':0,'childrenUnderBar':0,'underBarDescendants':0,'tabs':{},'fragmentCount':len(set(re.findall(r'^\s+#[0-9]+: (\S+Fragment\{[a-z0-9]+)',raw,re.M)))}
    c=re.search(r'mCurrentConfig=.*?sw(\d+)dp w(\d+)dp h(\d+)dp (\d+)dpi.*? (port|land) .*?mBounds=Rect\((-?\d+), (-?\d+) - (-?\d+), (-?\d+)\)',raw)
    if not c:return out
    sw,w,h,d,o,x,y,r,b=c.groups();x,y,r,b=map(int,(x,y,r,b))
    out.update(sw=int(sw),widthDp=int(w),heightDp=int(h),density=int(d),config=o,bounds=[x,y,r,b])
    chain=[]
    for line in raw.splitlines():
        m=V.match(line)
        if not m: continue
        spaces,flags,extra,left,top,right,bottom,name=m.groups()
        indent=len(spaces)
        while chain and chain[-1][0]>=indent:chain.pop()
        left,top,right,bottom=map(int,(left,top,right,bottom))
        px,py,shown,inside=(chain[-1][1:5] if chain else (x,y,True,False))
        vis=bool(shown and flags[0]=='V' and right>left and bottom>top)
        out['views']+=1
        if inside:
            out['underBarDescendants']+=1
            if vis:out['visibleUnderBar']+=1
            if chain[-1][5]==NAV:out['childrenUnderBar']+=1
        if name in ('navigation_tab_play','navigation_tab_explore'):
            out['tabs'][name[15:]]=dict(rect=[px+left,py+top,px+right,py+bottom],visible=vis,enabled='E' in flags,clickable='C' in flags,selected='S' in extra)
        if name==NAV:out['hasContainer']=True
        chain.append((indent,px+left,py+top,vis,inside or name==NAV,name))
    return out
def page(t):
    s=viewstats(sh(t,DUMP))
    s['foreground']=bool(sh(t,"dumpsys window displays | grep -F 'mCurrentFocus=' | grep -F "+shlex.quote(CMP)+" | wc -l")=='1')
    s['uptime']=float(sh(t,'cut -d" " -f1 /proc/uptime'))
    return s
def gfx(t,pkg=PKG):
    data=sh(t,'dumpsys gfxinfo '+pkg+' framestats | grep -E '+shlex.quote(r'^(Stats since: |Total frames rendered: |Janky frames: |[0-9]+th percentile: |Number Missed Vsync: |Number Frame deadline missed: |Flags,|[0-9]+,[0-9]+,)'))
    output={'time':utc(),'summary':{}}
    header=[];rows=[];summary=output['summary'];group=0
    for s in data.splitlines():
        if s.startswith('Stats since:'):group+=1
        if ':' in s and group==1:
            k,v=s.split(':',1);summary[k]=v.strip()
        if s.startswith('Flags,'):header=s.rstrip(',').split(',')
        if not header or not re.match('^0,',s):continue
        a=dict(zip(header,s.rstrip(',').split(',')))
        try:
            start=int(a['IntendedVsync']);end=int(a['FrameCompleted']);deadline=int(a['FrameDeadline'])
            if 0<start<end<2**62 and 0<deadline<2**62:
                rows.append([start,end,deadline,int(a.get('FrameInterval',0))])
        except (ValueError,KeyError): pass
    if rows:
        rows.sort();v=sorted(round((b-a)/1e6,3) for a,b,_,_ in rows)
        output['recentUnflagged']={'n':len(v),'p95ms':v[(len(v)*95-1)//100],'p99ms':v[(len(v)*99-1)//100],'late':sum(b>d for a,b,d,_ in rows),'window_s':(rows[-1][0]-rows[0][0])/1e9,'rowsNs':rows}
    return output
def events(t):
    tags=['am_proc_start','wm_on_create_called','wm_on_start_called','wm_on_resume_called','wm_on_paused_called','wm_on_stop_called','wm_on_destroy_called','wm_relaunch_activity','wm_relaunch_resume_activity','wm_activity_launch_time','wm_on_top_resumed_gained_called','wm_on_top_resumed_lost_called']
    lines=sh(t,'logcat -b events -d -v epoch -s '+' '.join(tags)+' | grep -F '+shlex.quote(ACT)+" | tail -350")
    ev=[]
    for s in lines.splitlines():
        m=re.match(r'\s*([0-9.]+)\s+(\d+)\s+\d+\s+I\s+(\w+)\s*:\s+\[(.*)\]',s)
        if not m:continue
        tick,pid,k,fields=m.groups()
        if k not in tags:continue
        a=fields.split(',');info={}
        if k=='am_proc_start':
            if len(a)<4 or a[3]!=PKG:continue
            pid=a[1];info={'proc':int(pid)}
        elif k.startswith('wm_on_'):info={'proc':int(pid),'token':a[0]}
        elif k.startswith('wm_relaunch'):info={'token':a[1],'diff':a[-1] if re.fullmatch('[0-9a-f]+',a[-1]) else '?'}
        elif k=='wm_activity_launch_time' and a[-1].isdigit():info={'token':a[1],'launchMs':int(a[-1])}
        ev.append(dict(at_ms=round(float(tick)*1000),event=k,**info))
    if ev:
        z=ev[0]['at_ms']
        for e in ev:e['at_ms']-=z
    return ev
def observe(d):
    g=d.gate();t=d.u
    check(sh(t,'pidof '+PKG).isdigit(),'app not present')
    res=dict(status='passive_existing_process_not_cold',gate=g,pid=int(sh(t,'pidof '+PKG)),page=page(t),gfx=gfx(t),events=events(t))
    res['wm']=sh(t,"dumpsys activity activities -p "+PKG+" | grep -E 'requestedOrientation=|mGlobalConfig=|mOverrideConfig=|CurrentConfiguration=|state=STOPPED|state=RESUMED' | sed -E 's/.*(sw[0-9]+dp w[0-9]+dp h[0-9]+dp).*/\\1/' | grep -E '^(sw[0-9]+dp| *requestedOrientation=SCREEN_ORIENTATION_| *state=(STOPPED|RESUMED))' | head -8").splitlines()
    res['sizePolicy']=sh(t,"dumpsys platform_compat | grep 'ChangeId(527717849;'; su 0 aflags list | grep -F 'com.android.window.flags.consolidate_size_config_changes ' | tr -s ' '").splitlines()
    d.verify()
    write(ROOT/('resident-'+str(int(time.time()))+'.json'),res)
    print(res['page'],res['wm'],res['sizePolicy'],res['gfx']['summary'],{k:v for k,v in res['gfx'].get('recentUnflagged',{}).items() if k!='rowsNs'})
    print('events',len(res['events']),'procStart',sum(e['event']=='am_proc_start' for e in res['events']),'relaunch',sum(e['event'].startswith('wm_relaunch') for e in res['events']))
if __name__=='__main__':observe(Pair())
