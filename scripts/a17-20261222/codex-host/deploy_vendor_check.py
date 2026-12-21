from pathlib import Path
import hashlib,sys,json,os,csv,tempfile,subprocess as sp,importlib.util,xml.etree.ElementTree as ET,shutil
E=Path('/mnt/e/TB371FC-Repair-1219')
prev=E/'build-01a291a2-r2'
R=E/'live-1221-01a2965a-r6'
W=Path(__file__).parent
P=E/'TB371FC-Kernel-Evolution/aosp17/kernel/unified'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def js(p):return json.loads(p.read_text())
def module(path):
    spec=importlib.util.spec_from_file_location('checkvendor',path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    return m
vc=module(P/'check-vendor.py')
manifest=js(R/'gc-pack/manifest.json')
mods=js(R/'gc-pack/modules.json')
assert sha(R/'gc-pack/modules.json')==manifest['moduleManifestSHA']
assert len(mods)==121 and sum(m['checks']for m in mods.values())==6903
ver=js(R/'release-TU03.json')['manifest']
boot=E/'live-01a293b9-r4/role03b/ROLE03B-a9b5dd84.img'
assert sha(boot)==manifest['base']['sha256']=='a9b5dd84cc888509646dd934cb44cdfd60912a0a025502aaa57ba63a1d75aff7'
sys.path.insert(0,str(prev))
from boot_read import parse,cpio
import gzip
tree={name:data for name,fields,data,*_ in cpio(gzip.decompress(parse(boot.read_bytes())['ramdisk']))}
order=tree['lib/modules/modules.load']
assert hashlib.sha256(order).hexdigest()==manifest['moduleOrder']=='93ee73bc79501201955f65f225d9d64aa66f06f1b9892a92efd0008e9683e9a5'
qmp=Path('/mnt/e/TB371FC-Recovered-20261217/boot-qmp01-31657984.img')
assert sha(qmp)=='3a376b41672bd28a7bafb423257abe2fcdf22b0468c5a18b66cac09297e388e6'
oldorder=next(data for name,fields,data,*_ in cpio(gzip.decompress(parse(qmp.read_bytes())['ramdisk']))if name=='lib/modules/modules.load')
assert oldorder==order
oldlist=(P/'boot.load').read_text().splitlines()
oldlist[oldlist.index('tcpm.ko'):oldlist.index('tcpm.ko')]=['aux-bridge.ko','phy-qcom-qmp-combo.ko','ps5169.ko','fsa4480.ko','typec_displayport.ko']
assert oldlist==order.decode().splitlines()
print('Confirmed 101 upstream entries plus five QMP/DP modules. QMP01 and ROLE03B order identical.')
config=Path('/root/ack-net.A9YKhA/build/out/.config')
assert sha(config)==manifest['config'] and 'CONFIG_ARM64_4K_PAGES=y' in config.read_text().splitlines()
assert sha(config.parent/'Module.symvers')==manifest['symvers']
with tempfile.TemporaryDirectory(dir='/var/tmp') as td:
    x=Path(td)
    (x/'gate').mkdir();(x/'modules/boot').mkdir(parents=True)
    (x/'modules/vendor').symlink_to(W/'ack/vendor-modules',target_is_directory=True)
    (x/'modules/boot/modules.load').write_bytes(order)
    key,value=next(t for t in config.read_text().splitlines()if t.startswith('CONFIG_ARM64_4K_PAGES=')).split('=')
    (x/'gate/check.tsv').write_text('key\tactual\tresult\n'+key+'\t'+value+'\t'+('match' if value=='y' else 'fail')+'\n')
    src=x/'aosp17/kernel/unified';src.mkdir(parents=True)
    (x/'aosp17/device').symlink_to(P.parents[1]/'device',target_is_directory=True)
    for k in ['check-vendor.py','vendor.list']:shutil.copyfile(P/k,src/k)
    (src/'boot.load').write_bytes(oldorder)
    vc=module(src/'check-vendor.py')
    # Only write results derived from the verified config and exact module inventory.
    with (x/'gate/modules.tsv').open('w')as f:
        rows=csv.writer(f,delimiter='\t');rows.writerow(['filename','name','origin','depends','sha256'])
        for name,m in mods.items():
            origin='boot'if m['loadIndex'] is not None else 'vendor'
            raw=tree['lib/modules/'+name]if origin=='boot'else (x/'modules/vendor'/name).read_bytes()
            assert hashlib.sha256(raw).hexdigest()==m['sha256']
            rows.writerow([name,m['name'],origin,','.join(m['depends']),m['sha256']])
    for name,path,expected in [('photo',E/'native35-01a291a2-r3/photo26/vendor-PHOTO25-af1fdf65.img','af1fdf659224e64e629b74c7c00233f29e1a9e31fdccccd307c10d9c639a6515'),('tu03',R/'vendor-tu03/vendor-TU03-67f179d5.img','67f179d5172b322f5aa762ae6ae416bb12aaac6b36125bf2f591a8ccc039a7ba'),('hwc',R/'vendor-tu03-hwc/vendor-TU03-HWC01-2098e83b.img','2098e83b3f9aa11205d9c61ad6d85e66da57b6335bd12c6f6873487298ee2519')]:
        assert path.stat().st_size==110546944 and sha(path)==expected
        print(name,path.stat().st_size,expected)
        sp.run(['/root/erofs-utils-1.8.3/fsck/fsck.erofs','--extract',path],check=True)
        mount=Path.cwd()/name;mount.mkdir()
        sp.run(['mount','-t','erofs','-o','loop,ro,nodev,nosuid,noexec',path,mount],check=True)
        for xml in (mount/'etc/vintf').rglob('*.xml'):ET.parse(xml)
        assert sha(mount/'bin/hw/android.hardware.camera.provider-service.tb371fc')=='ade3a30d3e86aa6c56930937f8a3c0040fe3d83d5625fc88b883295eae1c59b4'
        assert sha(mount/'bin/hw/android.hardware.usb.gadget-service.tb371fc')=='fb16b068842e4fc73171432e025947ef0204389d39b91a97abe004415b780f79'
        if name!='photo':
            sp.run(['python3','-B',prev/'vendor-tree.py','photo' if name=='tu03' else 'tu03',name,'lib64/hw/vulkan.freedreno.so' if name=='tu03' else 'bin/hw/android.hardware.composer.hwc3-service.drm'],check=True)
        vc.verify(mount,x)
        print('PASS',name,'VINTF XML',len(list((mount/'etc/vintf').rglob('*.xml'))),'init rc',len(list((mount/'etc/init').rglob('*.rc'))))
    for name in ('hwc','tu03','photo'):sp.run(['umount',name],check=True)
print('3_FILESYSTEMS_VALID')
