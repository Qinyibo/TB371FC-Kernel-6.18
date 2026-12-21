"""Explicit, finite runs of this session's own packages on an already-unlocked, silent tablet."""
from cold import *
from contextlib import contextmanager
def present(t,p):
    return bool(sh(t,'pm list packages -u '+p+" | grep -Fx "+shlex.quote('package:'+p)+' || :'))
def strict(d,rot,allowed=''):
    g=ready(d,rot)
    launcher=sh(d.u,'cmd package resolve-activity --brief -a android.intent.action.MAIN -c android.intent.category.HOME |tail -1').split('/')[0]
    check(re.fullmatch(r'\w+(\.\w+)+',launcher),'launcher missing')
    names=[launcher]
    if allowed:names.append(allowed)
    pat="mCurrentFocus=.*("+('|'.join(re.escape(n) for n in names))+")/"
    check(sh(d.u,'dumpsys window displays |grep -Ec '+shlex.quote(pat)+' || :')=='1','user foreground or permission window')
    return g
@contextmanager
def testapp(d,rot,p,apk,h):
    expected={
        'org.example.tbaudit.r5.flat':'9698fa6782861aab32debb7276e2f839aa635c92f53999d7a37504395e629e43',
        'org.example.tbaudit.r5.split':'7fecf6e6ec1a27c9a157e990c3529af8eac56af0085eabfd895c516d637f49ae',
        'org.example.displayprobe.r5':'ad2f8c5182536aaa0967dd47bfa01b473758da448278755ddc92f061454d4815',
        'org.example.routeaudit.r5.flat':'51d52f251595b9521eee989e26f46a790b9dd8a44e93ec96c20a40cb7048cf00',
        'org.example.routeaudit.r5.split':'c2b7b9b82ee207da5d0f41f04440e5ffdb9c71158a7831220e246ff54ab537de'}
    check(boot(d) and p in expected and expected[p]==h,'boot or sample outside scope')
    check(hashfile(apk)==h,'APK mismatch')
    strict(d,rot)
    check(not present(d.u,p),'test package already existed')
    result=adb('-t',d.u,'install','--user','0','-t',apk,timeout=90)
    check('Success' in result,'installation not confirmed')
    path=sh(d.u,'pm path '+p)
    check(path.startswith('package:/data/app/') and path.endswith('/base.apk') and '\n' not in path,'unexpected installed code')
    def ours():
        d.verify()
        check(sh(d.u,'pm path '+p)==path,'installed path changed')
        check(sh(d.u,'sha256sum '+shlex.quote(path[8:])).split()[0]==h,'installed hash changed')
    try:
        ours()
        yield
    finally:
        ours()
        check('Success' in adb('-t',d.u,'uninstall',p,timeout=60),'cleanup failed')
        check(not present(d.u,p),'package remains')
        print('uninstalled',p)
def run(d,rot,p,cls,extras,tag,complete):
    t=d.u
    strict(d,rot,p)
    old=sh(t,'pidof '+p+' || :')
    sh(t,'am force-stop --user 0 '+p)
    check(not sh(t,'pidof '+p+' || :'),'PID still present')
    ready(d,rot)
    mark=sh(t,'date +%s.%N')
    check(re.fullmatch(r'\d+\.\d+',mark),'timestamp')
    start=sh(t,'am start -W --user 0 -n '+shlex.quote(p+'/'+cls)+' '+extras)
    check('Status: ok' in start and 'LaunchState: COLD' in start,'startup not cold')
    pid=sh(t,'pidof '+p)
    check(pid.isdigit() and old!=pid,'PID unchanged')
    data={'pid':pid,'previous':old,'class':cls,'extras':extras,'launch':dict(re.findall('^(LaunchState|WaitTime|TotalTime): (.+)$',start,re.M))}
    limit=time.monotonic()+12
    lines=[]
    while time.monotonic()<limit:
        check(rotation(t)==str(rot) and sh(t,'pidof '+p+' || :')==pid,'test state drift')
        lines=sh(t,'logcat -b main -d --pid='+pid+' -T '+mark+' -s '+tag+':I -v raw').splitlines()
        if complete(lines):break
    data['lines']=lines
    data['completion']=complete(lines)
    data['gate']=strict(d,rot,p)
    data['gfx']=gfx(t,p)
    f=R/'probe-runs'/(tag+'-'+str(time.time_ns())+'.json')
    write(f,data)
    print(f.name,p,pid,cls,extras,'completion',data['completion'],flush=True)
    check(data['completion'],'observation timeout (not a pass)')
    return data
def audit(d,rot):
    for item in json.loads((R/'startup/audit-apks.json').read_text()):
        p=item['package'];kind=p.split('.')[-1]
        with testapp(d,rot,p,R/('startup/audit-'+kind+'.apk'),item['sha256']):
            for suffix,trial in [('', 'control'),('','bundleOnly'),('','reconcile'),('$StaticPortrait','control'),('$HandlesSmallest','control')]:
                def done(lines):
                    ev=[dict(re.findall(r'(\w+)=([^ ]+)',line)) for line in lines if 'event=' in line]
                    if not ev:return False
                    wanted='2' if not suffix and rot in (1,3) else '1'
                    current=[e for e in ev if e.get('id')==wanted]
                    return any(e.get('event')=='commit' for e in current) and any(e.get('event')=='gain' for e in current)
                run(d,rot,p,'org.example.tbaudit.Audit'+suffix,'--es trial '+trial,'LaunchAudit',done)
def order(d,rot):
    for info in json.loads((R/'startup/order-results.json').read_text(encoding='utf8'))['apks']:
        p=info['package'];kind=p.split('.')[-1]
        apk=R/('startup/order-'+kind+'.apk')
        with testapp(d,rot,p,apk,info['sha256']):
            for mode,both in [('inline',False),('early',False),('early',True),('queued',False),('held',True)]:
                def done(lines):
                    rows=[dict(re.findall(r'(\w+)=([^ ]+)',v)) for v in lines if 'event=' in v]
                    if not rows:return False
                    current=[r for r in rows if r.get('id')==max(s.get('id','0') for s in rows)]
                    return all(any(v.get('event')==k for v in current)for k in ['gain','graph','frame','resolved'])
                hist=physical(d.u)
                data=run(d,rot,p,'org.example.tbaudit.OrderActivity',
                     '--es phase focus --es order '+mode+' --ez onBoth '+str(both).lower(),'OrderAudit',done)
                check(hist==physical(d.u),'physical rotation changed during sample')
                print('last', [s for s in data['lines'] if 'event=frame' in s][-1][:215])
def display(d,rot):
    p='org.example.displayprobe.r5'
    with testapp(d,rot,p,R/'gpu17/DisplayProbe.apk','ad2f8c5182536aaa0967dd47bfa01b473758da448278755ddc92f061454d4815'):
        for number in (0,1,4,2,3):
            def done(lines):
                return any(x.startswith(('PIXELCOPY','RAMP_8BIT_COPY')) or (x.startswith('RESULT ') and 'presented' not in x) for x in lines)
            data=run(d,rot,p,'org.example.displayprobe.DisplayTest','--ei test '+str(number),'DisplayProbe',done)
            print(data['lines'][-3:])
if __name__=='__main__':
    d=Pair()
    if sys.argv[1:] not in (['--audit'],['--order'],['--display']):print(d.gate());sys.exit(0)
    g=ready(d)
    rot=int(g['orientation'][0])
    check(rot in (1,3),'landscape required')
    strict(d,rot)
    if sys.argv[1]=='--audit':audit(d,rot)
    elif sys.argv[1]=='--order':order(d,rot)
    else:display(d,rot)
    d.verify()
    print('after',d.gate())
