"""Inspect one public release's startup ordering. Never load its bytecode into a VM.
Run only on a local public APK whose SHA-256 matches the audited version."""
from pathlib import Path
import hashlib,sys,json,os,subprocess as sp,shutil,re
from concurrent.futures import ThreadPoolExecutor
jar=Path(os.environ.get('ANDROID_HOME','E:/android-sdk'))/'cmdline-tools/latest/lib/apkanalyzer-classpath.jar'
java=shutil.which('java') or 'java'
apk=Path(sys.argv[1])
with apk.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
assert digest=='c1153b86dc20a6cc48b2bc800e6fee753caebd90476404fb7a4620ba7046ab72'
base='com.luna.common.arch.navigation.BaseNavigationDelegate'
obs=base+'$observeLiveData$$inlined$observeNotNul$'
main='com.luna.biz.main.main.navigation.'
classes={'vm':main+'NavigationViewModel','graph':obs+'1','pre':obs+'2','ready':obs+'3',
         'event':'com.luna.common.arch.navigation.BaseNavigationViewModel$NavGraphEvent',
         'base':base,'live':'com.luna.common.arch.page.BachLiveData','nav':'androidx.navigation.xruntime.NavController',
         'scheduler':'com.luna.common.arch.launch.util.LaunchOptUtilKt','callback':main+'l',
         'delegate':main+'NavigationDelegate','ultra':'androidx.navigation.UltraNavController','owner':'fd0.s'}
def get(k):
    out=sp.run([java,'-Xmx720m','-Dfile.encoding=UTF-8','-Dcom.android.sdklib.toolsdir='+str(jar.parent.parent),'-cp',jar,
       'com.android.tools.apk.analyzer.ApkAnalyzerCli','dex','code','--class',classes[k],apk],
        stdout=sp.PIPE,stderr=sp.PIPE,timeout=98)
    if out.returncode:raise RuntimeError('cannot inspect '+k)
    return k,out.stdout.decode('utf8','strict').replace('\r','')
def method(k,name):
    m=re.search(r'(?ms)^\.method [^\n]* '+re.escape(name)+r'\(.*?^\.end method',data[k])
    assert m, (k,name)
    return '\n'.join(s.strip() for s in m[0].splitlines() if s.strip() and not s.strip().startswith(('.line','.local','.end local','.source')))
if __name__=='__main__' and sys.argv[2]=='--verify':
    with ThreadPoolExecutor(2) as pool:data=dict(pool.map(get,classes))
    checks={}
    def seq(k,name,*pats):
        m=method(k,name)
        for s in pats:
            j=m.find(s)
            if j<0:return False
            m=m[j+len(s):]
        return True
    # Match decisions, jump targets, call order and the register that carries the defer bit.
    checks['graph_required_for_nav_saved_state']=seq('nav','saveState','->mGraph:', 'const/4 v1, 0x0','if-nez v0, :cond_6','return-object v1',':cond_6','->onSaveState(')
    checks['fragment_activity_view_model']=seq('delegate','n','ViewModelProviders;->of(','ViewModelProvider;->get(','->F7(Z)V')
    checks['subclass_uses_base_on_create']=seq('delegate','onCreate','invoke-super','BaseNavigationDelegate;->onCreate(')
    checks['three_observers_in_order']=seq('base','m','->O4()', 'NotNul$1;-><init>', '->observe(', '->Q4()', 'NotNul$2;-><init>', '->observe(', '->P4()', 'NotNul$3;-><init>', '->observe(')
    checks['main_thread_uses_inline_set']=seq('live','postValue','->isInMainThread()Z','if-eqz v0, :cond_1f','->setValue(',':cond_1f','invoke-super','->postValue(')
    checks['uses_androidx_dispatch']=seq('live','setValue','invoke-super','MutableLiveData;->setValue(') and seq('live','observe','invoke-super','LiveData;->observe(')
    checks['cached_or_async_graph']=seq('vm','L6','->o:Z','if-eqz v0, :cond_1d','return-void',':cond_1d','iput-boolean','->o:Z','->n:','if-eqz v0, :cond_45','{p0, v0, p1}','->f8(',':cond_45','->J()Z','->G()Z','->subscribe(',':cond_77','->mainThread()','->observeOn(','->subscribe(')
    checks['bridge_boolean_preserved']=all(seq('vm',n,'{p0, p2, p1}','->f8(') for n in ['M6','T6'])
    checks['request_deferred_graph']=seq('vm','i7','const/4 v2, 0x1','iput-boolean v2, p0,','->v:Z','{p0, v2}','->L6(Z)V','{p0, v1}','->L6(Z)V','->k8()V','->p:Z')
    checks['event_holds_defer_boolean']=seq('event','<init>','iput-boolean p2, p0,','->b:Z') and seq('event','b','->b:Z','return ')
    checks['dispatch_paths_and_ready_mark']=seq('vm','f8','->setStartDestination(','{v1, p1, p2}','NavGraphEvent;-><init>','->J()Z','if-eqz p1, :cond_81','->G()Z','if-eqz p1, :cond_81','{p1, p0, v1}', 'l;-><init>','LaunchOptUtilKt;->c(', 'goto :goto_88',':cond_81','->O4()','->postValue(',':goto_88','const/4 p1, 0x1','iput-boolean p1, p0,','->s:Z','if-eqz p2, :cond_99','->p:Z','if-nez p1, :cond_95','->k8()V',':cond_95','->z8()V')
    checks['graph_scheduled_on_main']=seq('scheduler','c','Looper;->getMainLooper()', 'Handler;-><init>','Lfd0/s;-><init>', 'Handler;->post(') and seq('owner','run','LaunchOptUtilKt;->a(') and seq('scheduler','a','->d(') and seq('scheduler','d','Function0;->invoke()')
    checks['posted_graph_reaches_observable']=seq('callback','invoke','->N5(') and seq('vm','N5','->i8(') and seq('vm','i8','->O4()', '->setValue(')
    checks['ready_consumes_once_after_flags']=seq('vm','k8','const/4 v1, 0x0','->v:Z','if-eqz v0, :cond_31','->s:Z','if-nez v0, :cond_1a','goto :goto_31',':cond_1a','iput-boolean v1, p0,','->v:Z','->P4()','Boolean;->TRUE','->postValue(')
    checks['pre_requires_two_flags']=seq('vm','z8','->t:Z','if-eqz v0, :cond_30','->s:Z','if-nez v0, :cond_1a','goto :goto_30',':cond_1a','->Q4()','->postValue(')
    checks['graph_skips_installed']=seq('graph','onChanged','->getGraph()','if-eqz v0, :cond_22','goto :goto_61',':cond_22','NavGraphEvent;->b()Z','if-eqz v0, :cond_49','const/4 v2, 0x1','->putBoolean(','->setGraph(',':cond_49','->setGraph(')
    def lastString(k,name,last,register):
        s=method(k,name).split(last)[0]
        return re.findall('const-string(?:/jumbo)? '+register+r', "([^"]+)"',s)[-1]
    key=lastString('graph','onChanged','->putBoolean(','v1')
    checks['same_defer_key']=bool(key and key==lastString('nav','onGraphCreated','->getBoolean(','v0'))
    checks['explicit_defer_exits_before_navigate']=seq('nav','onGraphCreated','->isEmpty()', '->getBoolean(', 'if-eqz v3, :cond_89','const/4 v1, 0x1',':cond_89','->remove(', 'if-eqz v1, :cond_91','return-void',':cond_91','->navigate(')
    checks['pre_no_graph_returns']=seq('pre','onChanged','->getGraph()', 'if-nez v0, :cond_23','goto/16 :goto_a6',':cond_23','BaseNavigationDelegate;->c(', '->preNavigate(',':goto_a6','return-void')
    checks['ready_no_graph_returns']=seq('ready','onChanged','->getGraph()', 'if-nez p1, :cond_22','goto :goto_42',':cond_22','->getCurrentDestination()','if-nez v0, :cond_42','->navigate(',':goto_42','return-void')
    checks['graph_observer_no_direct_fallback']=not any(n in method('graph','onChanged') for n in ('->navigate(', '->preNavigate(', '->P4()', '->Q4()'))
    checks['controller_inherits_graph_restore']=not re.search(r'(?m)^\.method .*\b(setGraph|onGraphCreated|restoreState|saveState)\(',data['ultra'])
    result={'scope':'release static control flow only; no evidence a flag or event fired in a live process',
        'sha256':digest,'checks':checks,'total':len(checks),'pass':sum(checks.values())}
    print('checks',result['pass'],result['total'],'failed',[k for k,v in checks.items() if not v])
    if not all(checks.values()):sys.exit(3)
    with Path(sys.argv[3]).open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,indent=2);f.write('\n')
    print('ROUTE_DONE')
