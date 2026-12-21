from finish11 import *
from site7 import BPATH,VPATH,SPATH,local,CFG
def receipt(s):return js(PROOF/(s+'.receipt.json'))
def imageof(s):
    r=receipt(s)
    tag='vendor' if s.startswith('v')else 'system'if s.startswith('s')else 'boot'
    fol=ROOT/((tag+'-'+r[tag].lower())if tag!='boot'else r[tag].lower()+'-pack')
    f,=fol.glob('*.img')
    check(r['readback'] and hashfile(f)==r['hash'],s)
    return dict(file=f.relative_to(E).as_posix(),sha256=r['hash'],size=f.stat().st_size,finished=r['finished'],label=r[tag])
def record():
    own()
    cur={k:imageof(k)for k in ['k2','v08','v09b','s02','s03','v10','v11']}
    for a,b in [('v08','v09b'),('v09b','v10'),('v10','v11'),('s02','s03')]:
        check(receipt(b)['rollback']==cur[a]['sha256'],'rollback '+b)
    with exclusive():
        d=getstate(); t=d.u
        before=state(d);print('state',before)
        for path,tag in [(BPATH,'k2'),(VPATH,'v11'),(SPATH,'s03')]:
            obj=cur[tag]
            out=root(t,'dd if='+path+' bs=4096 count='+str(obj['size']//4096)+' 2>/dev/null | sha256sum',60)
            check(out.split()[0]==obj['sha256'],'readback '+tag)
            print('readback',tag,obj['sha256'][:12])
        components={k:v for s in ['v09b','v10','v11']for k,v in receipt(s)['extra'].items()}
        components['/system/bin/surfaceflinger']=receipt('s03')['surfaceflinger']
        for k in ('common','components','v4l2'):
            name='libv4l2_codec2_'+k+'.so'
            components['/vendor/lib64/'+name]=hashfile(ROOT/'v11-hevc-enc'/name)
        for l in root(t,'sha256sum '+' '.join(components)).splitlines():
            h,n=l.split();check(components[n]==h,n);print(n,h[:10])
        check(root(t,'zcat /proc/config.gz |sha256sum').split()[0]==CFG,'config')
        services=sh(t,'service list')
        names=['android.hardware.'+s+'/default' for s in ['usb.IUsb','usb.gadget.IUsbGadget','media.c2.IComponentStore','health.IHealth','audio.core.IModule','graphics.composer3.IComposer','sensors.ISensors','power.IPower','thermal.IThermal','wifi.IWifi','biometrics.fingerprint.IFingerprint','light.ILights']]+['SurfaceFlinger:','battery:','usb:','media.player:','android.hardware.camera.provider.ICameraProvider/internal/0']
        check(all(n in services for n in names),'services')
        d.verify()
        out=dict(images=cur,active=['k2','v11','s03'],components=components,readback=True,services=len(names),at=utc(),state=before)
    hz=js(SCR/'v09_live_check.json')
    out['refresh']={k:v.splitlines()[0] for k,v in hz.items()if k.startswith(('active_sf','peak_'))}
    out['bench']={}
    for k in ['bench_before48','bench_after_v09b_144']:
        b=js(SCR/(k+'.json'))
        out['bench'][k]=dict(hz=b['active_render_rate'].splitlines()[0],cold=b['settings_cold']['total_ms'],frames={app:{n:row[n]for n in ('total_frames','janky_frames','janky_pct')} for app,row in b['gfxinfo'].items()},sha256=hashfile(SCR/(k+'.json')))
    out['egl']={k:[s for s in (SCR/(k+'.txt')).read_text().splitlines()if s.startswith(('SUMMARY','CHOOSE'))]for k in ['egl_configs_before_v10','egl_configs_after_v10']}
    print('refresh',out['refresh'],'egl',out['egl'])
    OUT.mkdir(exist_ok=True)
    write(OUT/'site.json',out)
if __name__=='__main__':record()
