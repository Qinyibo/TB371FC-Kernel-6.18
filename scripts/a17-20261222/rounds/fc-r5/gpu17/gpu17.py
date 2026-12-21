"""Non-writing probe. Pairs each GPU-service failure with a pinned profile definition."""
from pad import *
from collections import Counter
N=OLD/'shade47/native-build'
GIT=Path('C:/Program Files/Git/cmd/git.exe')
def src(name,path):
    meta=json.loads((N/'meta'/(name.replace('/','+')+'.json')).read_text(encoding='utf-8-sig'))
    repo=N/'packs'/(name.replace('/','+')+'.git')
    def git(*a):return sp.check_output([GIT,'--git-dir='+str(repo),*a])
    check(git('rev-parse','HEAD').decode().strip()==meta['commit'],'ref drift')
    b=git('show',meta['commit']+':'+path)
    return b,{'project':name,'commit':meta['commit'],'path':path,'sha256':hashlib.sha256(b).hexdigest()}
def version(n):
    n=int(n);return '%d.%d.%d'%(n>>22,(n>>12)&1023,n&4095)
def get(t,s):
    data=adb('-t',t,'exec-out','cmd','gpu',s)
    return json.loads(data)
def num(n):return int(n,0) if isinstance(n,str) else int(n)
def take(t):
    j=get(t,'vkjson')
    check(len(j['devices'])==1,'gpu count')
    v=j['devices'][0];p=v['properties']
    d=dict(loader=version(j['apiVersion']),api=version(p['apiVersion']),gpu=p['deviceName'],driver=v['driverProperties']['driverInfo'])
    d['deviceExtensions']=sorted(x['extensionName'] for x in v['extensions'])
    d['instanceExtensions']=sorted(x['extensionName'] for x in j['extensions'])
    d['formats']={str(int(k)):{key:num(n) for key,n in f.items()} for k,f in v['formats']}
    d['features']={k:bool(x) for name in ['bit8StorageFeatures','bit16StorageFeatures','protectedMemoryFeatures','shaderAtomicInt64Features'] for k,x in v[name].items()}
    d['features']['wideLines']=bool(v['features']['wideLines'])
    d['properties']={key:num(p['limits'][key]) for key in ['optimalBufferCopyOffsetAlignment','optimalBufferCopyRowPitchAlignment']}
    d['properties']['lineWidthGranularity']=p['limits']['lineWidthGranularity']
    d['properties']['subgroupSupportedStages']=int(v['subgroupProperties']['supportedStages'])
    return d
def query(t):
    # No log clearing, no global verbosity changes, only two tags and one service PID.
    pid=sh(t,'pidof gpuservice');check(pid.isdigit(),'gpu pid')
    start=sh(t,'date +%s.%N')
    check(re.fullmatch(r'\d+\.\d+',start),'timestamp')
    q=get(t,'vkprofiles')
    output=sh(t,'logcat -b main -v brief -d --pid='+pid+' -T '+start+
      r""" | grep -E '^[ED]/(Profiles ERROR|vkprofiles)\(' | sed -E 's/^[DE]\/[^()]+\([ 0-9]*\): //'""")
    check(sh(t,'pidof gpuservice')==pid,'gpu restarted')
    blocks=[];one=[]
    for line in output.splitlines():
        if line.startswith('Unsupported '):one.append(line)
        elif line=='vpGetPhysicalDeviceProfileSupport fail, supported = 0':
            blocks.append(one);one=[]
        else:raise RuntimeError('unexpected profile record')
    failed=[n for n,v in q.items() if v!='SUPPORTED']
    check(all('No VkPhysicalDevice supports' in q[n] for n in failed),'unexpected query error')
    check(len(blocks)==len(failed) and not one and all(blocks),'timing or reporting mismatch '+repr([len(x) for x in blocks]))
    return {n:[] if s=='SUPPORTED' else blocks.pop(0) for n,s in q.items()}
def definitions(keys):
    ordered=list(keys)
    check(ordered==['VP_ANDROID_'+n for n in ['baseline_2021','baseline_2021_cpu_only','baseline_2022','15_minimums','16_minimums','17_requirements','vulkan_profile_2025']],'profile order differs')
    files=[];defs={}
    for n in keys:
        b,h=src('frameworks/native','vulkan/vkprofiles/profiles/'+n+'.json')
        j=json.loads(b);p=j['profiles'][n];files.append(h)
        defs[n]={'requires':p.get('profiles',[]),'api':p['api-version'],'sets':p['capabilities'],'details':j['capabilities']}
    for f in ['vkprofiles.cpp','generated/vulkan_profiles.cpp']:
        b,h=src('frameworks/native','vulkan/vkprofiles/'+f);files.append(h)
    return defs,files
def check_conditions(d,raw,defs):
    result={}
    for n,diagnostics in raw.items():
        p=defs[n]
        def ext_names(profile):
            keys=[a for a in profile['sets'] if isinstance(a,str)]
            direct=set().union(*(set(profile['details'][k].get('extensions',{})) for k in keys))
            return direct.union(*(ext_names(defs[req]) for req in profile['requires']))
        missing=sorted(ext_names(p)-set(d['deviceExtensions'])-set(d['instanceExtensions']))
        ext=sorted(set(s.split(': ',1)[1] for s in diagnostics if s.startswith('Unsupported extension: ')))
        check(set(ext)<=set(missing),'extension mismatch '+n+repr(set(ext)-set(missing)))
        optional=[];required=[]
        for s in diagnostics:
            if 'wideLines ==' in s or 'lineWidthGranularity' in s:
                check(n=='VP_ANDROID_16_minimums' and d['features']['wideLines']==False and
                   ['wideLinesEnabledConstrained','wideLinesDisabledUnconstrained'] in p['sets'] and
                   p['details']['wideLinesDisabledUnconstrained']['features']['VkPhysicalDeviceFeatures']['wideLines']==False,'wide lines alt')
                optional.append(s);continue
            if s.startswith('Unsupported feature condition:'):
                attr=s.split(' == ')[0].split('::')[-1].split('.')[-1]
                check(s.endswith(' == VK_TRUE') and d['features'][attr] is False,'unknown feature '+attr)
            elif 'subgroupSupportedStages' in s:check(not d['properties']['subgroupSupportedStages'] & 16,'fragment')
            elif 'optimalBufferCopy' in s:
                key=s.split(' <= ')[0].split('.')[-1];check(d['properties'][key]>64,'alignment')
            elif s.startswith('Unsupported API version:'):
                check(s.split(': ')[1]==p['api'] and list(map(int,d['api'].split('.')))<list(map(int,p['api'].split('.'))),'API version')
            elif not s.startswith('Unsupported extension:'):raise RuntimeError('new condition '+s)
            required.append(s)
        result[n]=dict(status='SUPPORTED' if not diagnostics else 'UNSUPPORTED',api=p['api'],inherits=p['requires'],missingMandatoryExtensions=missing,reportedAbsentExtensions=ext,unmatchedManifestOnly=sorted(set(missing)-set(ext)),confirmedFailedConditions=required,alternativeBranchOnly=optional)
    return result
def libraries(t):
    files=['/system/lib64/libvulkan.so','/system/lib64/libEGL.so','/vendor/lib64/hw/vulkan.freedreno.so','/vendor/lib64/egl/libEGL_mesa.so','/vendor/lib64/egl/libGLESv2_mesa.so','/vendor/lib64/libgallium_dri.so']
    hashes={s.split()[1]:s.split()[0] for s in sh(t,'sha256sum '+' '.join(files)).splitlines()}
    procs={}
    for name in ('surfaceflinger','com.luna.music','gpuservice'):
        pid=sh(t,'pidof '+name+' || :')
        if not pid.isdigit(): continue
        paths=root(t,'cut -d/ -f2- /proc/'+pid+'/maps | grep -E "^(vendor|system)/lib64/(hw/vulkan|egl/lib|lib(vulkan|EGL|GLES|gallium))" | sort -u')
        procs[name]=sorted(set('/'+s.strip() for s in paths.splitlines())&set(files))
    return dict(hashes=hashes,mappings=procs,properties=sh(t,'getprop ro.hardware.vulkan; getprop ro.hardware.egl; pm list features | grep -iE "vulkan|glesversion"').splitlines())
if __name__=='__main__':
    d=Pair();g=d.gate()
    u=take(d.u);v=take(d.w);check(u==v,'TLS vkjson drift')
    raw=query(d.u);r2=query(d.w);check(raw==r2,'TLS profile drift')
    defs,files=definitions(raw)
    report=check_conditions(u,raw,defs)
    libs=libraries(d.u)
    d.verify()
    evidence=dict(begin=g,checked=utc(),matchingTransports=True,gpu=u,profiles=report,source=files,libs=libs)
    path=R/'gpu17'/('inventory-'+str(int(time.time()))+'.json')
    write(path,evidence)
    print(path.name,u['gpu'],u['api'],u['driver'],len(u['deviceExtensions']),len(u['formats']),u['properties'])
    for n,m in report.items():print(n,m['status'],len(m['confirmedFailedConditions']),m['unmatchedManifestOnly'])
    print(libs['mappings'])
