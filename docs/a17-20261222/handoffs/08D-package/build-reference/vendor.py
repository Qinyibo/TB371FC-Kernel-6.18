import os,csv,shutil,tempfile,hashlib,subprocess as sp,json,stat,difflib,sys,importlib.util
from pathlib import Path
from contextlib import contextmanager
import xml.etree.ElementTree as ET
W=Path(__file__).resolve().parent
D=Path(os.environ['D'])
E=Path('/mnt/e/TB371FC-Repair-1219')
P=E/'build-01a291a2-r2'
R=E/'live-1221-01a2965a-r6'
S=E/'TB371FC-Kernel-Evolution/aosp17/kernel/unified'
B=S.parents[1]/'device/lenovo/tb371fc'
bt=R/'ab30-dither-gc-pack/boot-ab30-dither-gc-01.img'
base=next((R/'vendor-tu03-hwc02-dc-aud02-hdr10pb-jdsp01-hz144l-egl10-hevcenc').glob('*.img'))
def run(*a):sp.run(a,check=True)
def sha(b):return hashlib.sha256(b).hexdigest()
def h(p):return sha(p.read_bytes())
def js(p):return json.loads(p.read_text())
assert h(base)=='7d86cd25c4ce3360706fab47b38637c5f6e5c6b32187c32ad87096a5fa529a0a' and base.stat().st_size==111747072
assert h(bt)=='df6d1f83b789e00a1acb04c98e7ee8366a2be8e8093ef48ca239661ac6be9594'
sys.path.insert(0,str(P))
from boot_read import cpio,parse
import gzip
tools=Path('/root/erofs-utils-1.8.3')
def mk(dst,source):
    with open(dst.with_suffix('.log'),'wb')as log:
        sp.run([tools/'mkfs/mkfs.erofs','-T','1796963693','-U','37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f','-zlz4hc,9',dst,source],stdout=log,stderr=sp.STDOUT,check=True)
@contextmanager
def mounted(image,p):
    p.mkdir();run('mount','-t','erofs','-o','loop,ro,nodev,nosuid,noexec',image,p)
    try:yield p
    finally:run('umount',p)
def info(f):
    a=f.lstat()
    attrs={k:os.getxattr(f,k,follow_symlinks=False)for k in os.listxattr(f,follow_symlinks=False)}
    assert b'unlabeled' not in attrs.get('security.selinux',b'')
    return (a.st_mode,a.st_uid,a.st_gid,attrs,os.readlink(f)if f.is_symlink()else h(f) if f.is_file()else None)
def tree(root):return {p.relative_to(root).as_posix():info(p)for p in [root,*root.rglob('*')]}
rel='etc/wifi/wpa_supplicant_overlay.conf'
conf=(W/'wpa_supplicant_overlay.conf').read_bytes()
assert conf==b'wowlan_triggers=disconnect gtk_rekey_failure\nwowlan_disconnect_on_deinit=1\n'
def verify(p):
    d=tree(p)
    assert set(d)-set(before)=={'etc/wifi',rel} and len(d)==700
    delta = [k for k,v in before.items() if v!=d[k]]
    assert not delta, (len(delta),[(k,before[k][:4],d[k][:4])for k in delta[:2]])
    for key,mode in [('etc/wifi',0o40755),(rel,0o100644)]:
        assert d[key][:3]==(mode,0,0)
        assert d[key][3]['security.selinux'].rstrip(b'\0')==b'u:object_r:vendor_configs_file:s0'
    assert (p/rel).read_bytes()==conf
    assert h(p/'bin/hw/wpa_supplicant')=='87e7597f62a2bbcadbf80f083458e07c37b0387aa4645d10fd8d038193b9066c'
    print('TREE 698 original nodes exact mode, owner, xattrs, targets and contents; + directory and overlay only')
def vendor_gate(p,tag):
    root=x/tag; gate=root/'gate';gate.mkdir(parents=True)
    (root/'modules/boot').mkdir(parents=True)
    (root/'modules/vendor').symlink_to(W.parent/'ack/vendor-modules',target_is_directory=True)
    src=root/'aosp17/kernel/unified';src.mkdir(parents=True)
    (root/'aosp17/device').symlink_to(S.parents[1]/'device',target_is_directory=True)
    for k in ['check-vendor.py','vendor.list']:shutil.copyfile(S/k,src/k)
    for item in (p/'etc/vintf').rglob('*.xml'):ET.parse(item)
    moddir=D.parent/'w01'
    mods=js(moddir/'modules.json')
    assert h(moddir/'modules.json')==js(moddir/'manifest.json')['modules']
    assert len(mods)==121 and sum(m['checks']for m in mods.values())==6904
    target=moddir/js(moddir/'manifest.json')['file']
    tree0={name:data for name,fields,data,*_ in cpio(gzip.decompress(parse(target.read_bytes())['ramdisk']))}
    order=tree0['lib/modules/modules.load']
    assert sha(order)=='93ee73bc79501201955f65f225d9d64aa66f06f1b9892a92efd0008e9683e9a5'
    real=(S/'boot.load').read_text().splitlines()
    real[real.index('tcpm.ko'):real.index('tcpm.ko')]=['aux-bridge.ko','phy-qcom-qmp-combo.ko','ps5169.ko','fsa4480.ko','typec_displayport.ko']
    assert real==order.decode().splitlines()
    (src/'boot.load').write_bytes(order)
    (root/'modules/boot/modules.load').write_bytes(order)
    cfg=W.parent/'metaW08/running.config'
    assert h(cfg)==js(moddir/'manifest.json')['config'] and 'CONFIG_ARM64_4K_PAGES=y' in cfg.read_text().splitlines()
    (gate/'check.tsv').write_text('key\tactual\tresult\nCONFIG_ARM64_4K_PAGES\ty\tmatch\n')
    with (gate/'modules.tsv').open('w')as f:
        rows=csv.writer(f,delimiter='\t');rows.writerow(['filename','name','origin','depends','sha256'])
        for name,m in mods.items():
            origin='boot'if m['loadIndex'] is not None else 'vendor'
            b=tree0['lib/modules/'+name]if origin=='boot'else (root/'modules/vendor'/name).read_bytes()
            assert sha(b)==m['sha256']
            rows.writerow([name,m['name'],origin,','.join(m['depends']),m['sha256']])
    spec=importlib.util.spec_from_file_location('vendorcheck',src/'check-vendor.py')
    vc=importlib.util.module_from_spec(spec);spec.loader.exec_module(vc)
    vc.verify(p,root)
    for sub in ('vintf','init'):
        for path in (p/'etc'/sub).rglob('*'):
            if path.is_file() and path.suffix in ('.xml','.rc'):
                assert path.read_bytes()==(W.parent/'metaW08/vendor'/path.relative_to(p)).read_bytes()
    print('PASS exact VINTF, init, ELF and modules',tag)
def build(x):
    global before
    f=x/'base.img';shutil.copyfile(base,f);assert h(f)==h(base)
    run(tools/'fsck/fsck.erofs','--extract',f)
    with mounted(f,x/'old')as old:
        before=tree(old)
        assert len(before)==698 and 'etc/wifi'not in before
        mk(x/'control.img',old)
        assert h(x/'control.img')==h(f),'V11 empty repack'
        print('V11 empty repack exact')
        vendor_gate(old,'checkV11')
        # Host-only offline EROFS assembly. Preserve every existing inode's security metadata.
        stage=x/'stage';stage.mkdir()
        upper=x/'upper';work=x/'work'
        upper.mkdir();work.mkdir()
        os.chown(upper,before['.'][1],before['.'][2])
        for a,b in before['.'][3].items():os.setxattr(upper,a,b)
        run('mount','-t','overlay','overlay','-o',f'lowerdir={old},upperdir={upper},workdir={work}',stage)
        try:
            make_image(x,stage)
        finally:
            run('umount',stage)
def make_image(x,stage):
        for key in ('etc/wifi',rel):
            p=stage/key
            if key==rel:p.write_bytes(conf);p.chmod(0o644)
            else:p.mkdir(mode=0o755)
            os.setxattr(p,'security.selinux',before['etc/displayconfig'][3]['security.selinux'])
        verify(stage)
        out=x/'vendor.img';mk(out,stage);mk(x/'repeat.img',stage)
        assert h(out)==h(x/'repeat.img') and 0<out.stat().st_size<=580661248 and out.stat().st_size%4096==0
        run(tools/'fsck/fsck.erofs','--extract',out)
        with mounted(out,x/'new')as new:
            verify(new);vendor_gate(new,'checkV12')
        dst=D/('vendor-V12-WOW-'+h(out)[:8]+'.img')
        shutil.copyfile(out,dst);assert h(dst)==h(out)
        (D/'wpa_supplicant_overlay.conf').write_bytes(conf)
        (D/'manifest.json').write_text(json.dumps(dict(base=h(base),file=dst.name,sha256=h(dst),bytes=dst.stat().st_size,overlay=sha(conf),entries=700,roundTrip=True,repeat=True),indent=2)+'\n')
        print('VENDOR_DONE',dst.name,dst.stat().st_size,h(dst))
with tempfile.TemporaryDirectory(dir='/var/tmp')as tmp:
    x=Path(tmp);build(x)
board=(B/'device.mk').read_text()
mark='PRODUCT_COPY_FILES += \\\n    device/lenovo/tb371fc/task_profiles.json'
assert board.count(mark)==1
new=board.replace(mark,mark.split('\n')[0]+'\n    device/lenovo/tb371fc/wifi/wpa_supplicant_overlay.conf:$(TARGET_COPY_OUT_VENDOR)/etc/wifi/wpa_supplicant_overlay.conf \\\n'+mark.split('\n')[1])
def patch(src,dst,path):return ''.join(difflib.unified_diff(src.splitlines(True),dst.splitlines(True),'a/'+path if src else '/dev/null','b/'+path))
(D/'0003-tb371fc-wowlan.patch').write_text(patch(board,new,'device/lenovo/tb371fc/device.mk')+patch('',conf.decode(),'device/lenovo/tb371fc/wifi/wpa_supplicant_overlay.conf'))
print('PRODUCT_PATCH_DONE')
