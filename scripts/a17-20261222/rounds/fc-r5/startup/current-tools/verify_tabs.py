"""Explicit two-tab trial only after a separately verified, untouched auto-home. No unlock or popup handling."""
from cold import *
def present(s):
    return all([s.get('activityCount')==1,s.get('resumed'),s.get('foreground'),s.get('windowFocus'),
                s.get('hasContainer'),s.get('childrenUnderBar',0)>0,s.get('visibleUnderBar',0)>0])
def target_visible(s,target):
    if not present(s):return False
    f=s.get('fragments',{})
    if target=='play':return home(s) and f.get('home')==1 and not f.get('explore')
    if target=='explore':return f.get('explore',0)>0 and not f.get('home')
    return False
def center(s,k):
    check(k in ('play','explore') and present(s),'unconfirmed foreground')
    x,y,r,b=s['bounds']
    rects={}
    for a in ['play','explore']:
        tab=s['tabs'][a]
        check(tab['enabled'] and tab['visible'] and tab['clickable'],'tab unavailable')
        l,t,rr,bb=tab['rect']
        check(x<=l<rr<=r and y<=t<bb<=b and t>=y+(b-y)*.65,'not bottom region')
        rects[a]=tab['rect']
    L,T,U,B=rects[k]
    a,b,c,d=rects['play' if k=='explore' else 'explore']
    check(U<=a or c<=L,'overlapping views')
    return ((L+U)//2,(T+B)//2)
def eligible(r):
    check(r['outcome']=='auto_home_observed_tabs_not_yet_tested' and r['confirmedExited'],'not automatic')
    check(r['oldPid']!=r['newPid'] and r['newPid'].isdigit(),'not new')
    check(r['start']['LaunchState']=='COLD' and r['start']['Status']=='ok' and r['start']['Activity']==CMP,'launch')
    check(len(r['trace'])==1 and r['trace'][0]['processStartInInterval'],'no process start proof')
    a=r['rotationBefore']
    check(a==r['rotationAfter'] and a['rotation'] in [1,3],'display changed')
    check(len(r['frames'])>=2 and all(target_visible(v,'play') for v in r['frames'][-2:]),'no independent home evidence')
    check(all(f['rotation']==str(a['rotation']) for f in r['frames']),'intervening orientation')
    return a['rotation']
def execute(name):
    check(re.fullmatch(r'cold-[0-9]+\.json',name)!=None,'invalid record')
    f=ROOT/name
    check(f.is_file() and not f.is_symlink() and f.resolve().parent==ROOT.resolve(),'unexpected record')
    r=json.loads(f.read_text(encoding='utf8'))
    rot=eligible(r)
    dest=f.with_name(f.stem+'-tabs.json')
    check(not dest.exists(),'already attempted')
    d=Pair()
    check(boot(d) and verified_app(d.u) and r['last']['bootTag']==d.key,'different device, boot or release')
    t=d.u
    log=dict(cold=name,sha256=hashfile(f),steps=[],status='interrupted_or_not_proven')
    def gate():
        ready(d,rot)
        check(status(t)==r['newPid'] and physical(t)==r['rotationAfter'],'new process or rotation')
    def expect(k):
        end=time.monotonic()+12
        last=None
        while time.monotonic()<end:
            gate()
            s=page_confirmed(t)
            check(s.get('foreground') and s.get('windowFocus') and s.get('activityCount')==1,'focus changed or dialog visible')
            if target_visible(s,k):
                if last and last['bounds']==s['bounds'] and last['tabs']==s['tabs']:return s
                last=s
            else:last=None
        raise RuntimeError('target activity page not confirmed: '+k)
    try:
        for before,after in [('play','explore'),('explore','play')]:
            s=expect(before)
            pos=center(s,after)
            gate()
            final=page_confirmed(t)
            check(target_visible(final,before) and center(final,after)==pos,'page moved')
            check(sh(t,"dumpsys window displays |grep -F 'mCurrentFocus=' |grep -cF "+shlex.quote(CMP)+" || :")=='1','focus changed at input')
            stage={'from':before,'to':after,'before':s,'attemptTime':utc()}
            log['steps'].append(stage)
            # No coordinate is hard-coded and no input is sent on the launch path.
            sh(t,'input touchscreen tap %d %d'%pos)
            stage['after']=expect(after)
        gate()
        log['status']='verified_play_explore_play'
    finally:
        write(dest,log)
        print(dest.name,log['status'])
if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='--after-record':execute(sys.argv[2])
    else:print('No action. Requires one separate, verified successful cold record.')
