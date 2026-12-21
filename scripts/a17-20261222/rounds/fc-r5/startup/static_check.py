"""Read-only API/branch audit. Emits checks and digests only. No tracing, hooks or mutation."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import subprocess as sp, re, json, sys, os, shutil
from zipfile import ZipFile
import datetime
sdk=Path(os.environ.get('ANDROID_HOME','E:/android-sdk'))
tool=sdk/'cmdline-tools/latest/lib/apkanalyzer-classpath.jar'
aapt=sdk/'build-tools/35.0.0/aapt2.exe'
java=shutil.which('java') or 'java'
apk=Path(sys.argv[1])
out=Path(sys.argv[2])
def digest(path):
    with open(path,'rb') as fp:
        h=sha256()
        for b in iter(lambda:fp.read(1048576),b''):h.update(b)
        return h.hexdigest()
h=digest(apk)
if h!='c1153b86dc20a6cc48b2bc800e6fee753caebd90476404fb7a4620ba7046ab72':raise ValueError('different version: gates refer to one APK only')
b='com.luna.common.arch.navigation.BaseNavigationDelegate'
obs=b+'$observeLiveData$$inlined$observeNotNul$'
nav='androidx.navigation.xruntime.NavController'
targets={'delegate':b,'pre':obs+'2','late':obs+'3','nav':nav,'state':'androidx.navigation.xcommon.NavGraphNavigator','main':'com.luna.biz.main.main.MainActivity'}
def get(item):
    # Android SDK apkanalyzer. Output stays in memory.
    k,n=item
    r=sp.run([java,'-Xmx800m','-Dfile.encoding=UTF-8','-Dcom.android.sdklib.toolsdir='+str(tool.parent.parent),'-cp',tool,'com.android.tools.apk.analyzer.ApkAnalyzerCli','dex','code','--class',n,apk],stdout=sp.PIPE,stderr=sp.PIPE,timeout=90)
    if r.returncode: raise RuntimeError(r.stderr.decode('utf8','replace')[:310])
    return k,r.stdout.decode('utf8','replace').replace('\r','')
with ThreadPoolExecutor(2) as pool: source=dict(pool.map(get,targets.items()))
def method(k,name):
    result=re.search(r'(?ms)^\.method [^\n]* '+re.escape(name)+r'\(.*?^\.end method',source[k])
    if not result: raise ValueError('method missing '+k+' '+name)
    return result.group()
tests={}
def ordered(label,k,name,*pats):
    v=method(k,name)
    for pat in pats:
        i=v.find(pat)
        if i<0:
            print('FAIL',label,pat)
            tests[label]=False;return
        v=v[i+len(pat):]
    tests[label]=True
ordered('bundle_nonnull_sets_restore_marker','delegate','onCreate','const/4 v1, 0x0','if-eqz p1, :cond_14','const/4 v1, 0x1',':cond_14','iput-boolean v1, p0,','->i:Z','->s(Landroid/os/Bundle;)V')
ordered('marker_accessor','delegate','c','->i:Z','return ')
ordered('pre_navigation_skips_restored','pre','onChanged','->getGraph()','->c(Lcom/luna/common/arch/navigation/BaseNavigationDelegate;)Z','if-eqz p1, :cond_90','ldPreNavigate skipped','goto',':cond_90','->preNavigate(')
ordered('separate_late_route_exists','late','onChanged','->getGraph()','->getCurrentDestination()','if-nez','->getStartDestination()','->navigate(')
ordered('persists_router_bundle','delegate','onSaveInstanceState','->saveState()Landroid/os/Bundle;','navigation_state','->putBundle(')
ordered('consumes_router_bundle','delegate','s','navigation_state','->getBundle(','->restoreState(')
ordered('navigator_registered','nav','<init>','Landroidx/navigation/xcommon/NavGraphNavigator;','->addNavigator(')
ordered('save_navigator_data_before_testing_stack','nav','saveState','->mGraph:','->onSaveState()Landroid/os/Bundle;','->putBundle(','->mBackStack:','->isEmpty()Z')
ordered('navigator_serializes_empty_array','state','onSaveState','new-instance','Landroid/os/Bundle;','->size()I','new-array','->putIntArray(','return-object')
ordered('two_independent_inputs','nav','restoreState','->getBundle(','->mNavigatorStateToRestore:','->getIntArray(','->mBackStackToRestore:')
ordered('restored_navigator_short_circuit','nav','onGraphCreated','->mNavigatorStateToRestore:','if-eqz v0, :cond_32','->onRestoreState(',':cond_30','const/4 v0, 0x0','goto :goto_33',':cond_32','const/4 v0, 0x1',':goto_33','->mBackStackToRestore:',':cond_70','if-eqz v0, :cond_a1','->mBackStack:','->isEmpty()Z','->navigate(',':cond_a1','return-void')
ordered('current_destination_reads_stack','nav','getCurrentDestination','->mBackStack:','->peekLast()')
ordered('conditional_saved_state_clear','main','onCreate','->f(','->clear()V','->onCreate(')
ordered('alternate_dispatch_possible','main','onCreate','PatchProxy;->proxy(','->isSupported:Z','return-void')
manifest=sp.check_output([aapt,'dump','xmltree',apk,'--file','AndroidManifest.xml']).decode('utf8','replace')
block=next(x.split('E: intent-filter')[0] for x in manifest.split('E: activity (') if 'android:name(0x01010003)="com.luna.biz.main.main.MainActivity"' in x[:850])
for tag,value in [('configChanges','0x000007b0'),('screenOrientation','3'),('launchMode','1')]:
    tests['manifest_'+tag]=re.search(r'android:'+tag+r'\([^)]*\)='+value+r'\b',block)!=None
result=dict(scope='static only, no assertion of runtime path',apkSHA256=h,checks=tests,passCount=sum(tests.values()),total=len(tests))
print(json.dumps(result,indent=2))
if all(tests.values()):
    out.parent.mkdir(parents=True,exist_ok=True)
    with out.open('x',encoding='utf8') as f: json.dump(result,f,indent=2)
else:sys.exit(1)
