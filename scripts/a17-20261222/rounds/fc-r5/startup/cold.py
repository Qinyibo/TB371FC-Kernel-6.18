"""One explicitly requested host test at a time. No unlocking, mute, rotation or global settings."""
from luna import *
def ready(d,rot=None):
    d.verify();g=d.gate()
    for f in ['unlocked','interactive','screenOn','muted']:check(g[f],f+' gate closed')
    check(g['playing']==0 and g['displayCount']==1 and len(g['orientation'])==1,'audio or display')
    if rot is not None:check(g['orientation']==[str(rot)],'rotation changed')
    return g
def home(s):
    tabs=s.get('tabs',{})
    nav=all(all(tabs.get(k,{}).get(j,False) for j in ['enabled','visible','clickable']) for k in ['play','explore'])
    return bool(nav and s.get('activityCount')==1 and s.get('resumed') and s.get('foreground') and s.get('windowFocus') and s.get('homeFragment') and s.get('hasContainer') and s.get('childrenUnderBar',0)>0 and s.get('visibleUnderBar',0)>0)
def status(t):
    return sh(t,'pidof '+PKG+' || :')
def on_home_or_test(t):
    launcher=sh(t,'cmd package resolve-activity --brief -a android.intent.action.MAIN -c android.intent.category.HOME | tail -1')
    check(re.match(r'^[\w.]+/',launcher),'unknown launcher')
    return sh(t,"dumpsys window displays | grep -F 'mCurrentFocus=' | grep -E "+shlex.quote('('+re.escape(launcher.split('/')[0])+'/|'+re.escape(CMP)+')')+" | wc -l")=='1'
def rotation(t):
    return sh(t,"dumpsys display | sed -n 's/^ *mCurrentOrientation=//p'")
def version(t):
    return all(x in sh(t,'dumpsys package '+PKG+' | grep -E "versionName|versionCode|targetSdk"') for x in ['100220030','22.0.0','targetSdk=30'])
def cold(d,rot):
    t=d.u;g=ready(d,rot)
    check(on_home_or_test(t) and version(t),'not in permitted foreground or wrong version')
    res={'initial':g,'oldPid':status(t),'frames':[],'outcome':'inconclusive'}
    dest=ROOT/('cold-'+str(time.time_ns())+'.json')
    try:
        check(not res['oldPid'] or res['oldPid'].isdigit(),'ambiguous process')
        sh(t,'am force-stop --user 0 '+PKG)
        limit=time.monotonic()+5
        while status(t):
            check(time.monotonic()<limit,'prior process did not exit')
        res['confirmedExited']=True
        check(rotation(t)==str(rot),'rotation before launch')
        ready(d,rot)
        start=time.monotonic()
        launch=sh(t,'am start -W --user 0 -a android.intent.action.MAIN -c android.intent.category.LAUNCHER -f 0x10200000 -n '+CMP)
        result=dict(re.findall(r'^(Status|LaunchState|TotalTime|WaitTime|Activity): (.*)$',launch,re.M))
        res.update(start=result,newPid=status(t))
        check(result.get('Status')=='ok' and result.get('LaunchState')=='COLD' and result.get('Activity')==CMP,'not cold or different component')
        check(res['newPid'].isdigit() and res['newPid']!=res['oldPid'],'PID not renewed')
        consecutive=0
        while time.monotonic()<start+18:
            g=ready(d,rot)
            check(status(t)==res['newPid'],'process changed')
            s=page(t);s.update(ms=round((time.monotonic()-start)*1000),rotation=rotation(t))
            res['frames'].append(s)
            check(s['rotation']==str(rot),'rotation in run')
            if home(s):consecutive+=1
            else:consecutive=0
            if consecutive>=2:break
        res['events']=[x for x in events(t) if str(x.get('proc'))==res['newPid']]
        token_set={e['token'] for e in res['events'] if 'token' in e}
        res['server']=[e for e in events(t) if e.get('token') in token_set and not e.get('proc')]
        res['gfx']=gfx(t)
        res['last']=ready(d,rot)
        if consecutive>=2:
            res['outcome']='auto_home_observed_tabs_not_yet_tested'
        elif len(res['frames'])>=2 and all(r.get('hasContainer') and r.get('windowFocus') and r.get('resumed') and r.get('foreground') and r.get('underBarDescendants')==0 and not r.get('homeFragment') for r in res['frames'][-2:]):
            res['outcome']='empty_while_focused'
        else:res['outcome']='no_stable_home_review'
        return res['outcome']
    finally:
        write(dest,res)
        print(dest.name,res.get('newPid','-'),res['outcome'])
if __name__=='__main__':
    d=Pair()
    if sys.argv[1:]==['--single-landscape']:
        g=ready(d)
        check(g['orientation'][0] in ['1','3'],'must already be landscape')
        cold(d,int(g['orientation'][0]))
    elif sys.argv[1:]==['--single-portrait']:
        g=ready(d)
        check(g['orientation'][0] in ['0','2'],'must already be portrait')
        cold(d,int(g['orientation'][0]))
    else:print(d.gate())
