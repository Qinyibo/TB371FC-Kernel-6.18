"""M4: retain TB371FC encryption parameters and install a small tablet feature set."""
import gzip
import json
from pathlib import Path
import struct
import subprocess
from xml.etree import ElementTree as ET
import build as b
from build import check, sha, cat
from audit_apex import entries
import vintf

SRC = b.ROOT/'out/c17-m3'
DST = b.ROOT/'out/c17-m4'
DTC = b.P/'toolchain/dtc-1.7.2'
NODE = '/firmware/android/fstab/metadata'
FSTABS = ['fstab0','etc/fstab.qcom','etc/fstab.tb371fc']
FEATURES = {
    'etc/permissions/oplus.feature.android.xml': [
        'oplus.hardware.type.tablet','oplus.software.windowmode.compact',
        'oplus.software.display.google_extension_embedding','oplus.software.display.google_extension_layout',
        'oplus.software.display.oplus_activity_embedding'],
    'etc/extension/com.oplus.app-features.xml': [
        'com.android.launcher.TASKBAR_ENABLE','com.android.systemui.qs_deform_enable'],
    'etc/extension/com.oplus.oplus-feature.xml': [
        'oplus.software.view.autolayout','oplus.software.view.spring_over_scroller',
        'oplus.software.screenshot.touch_stylus_module']
}

def storage(data, vendor):
    rows = [l.split() for l in data.decode().splitlines()]
    targets = ['/metadata','/data'] if vendor else ['/metadata']
    for target in targets:
        match = [r for r in rows if r[1]==target]
        check(len(match)==1 and len(match[0])==5,target)
        row = match[0]
        flags = row[4].split(',')
        check(flags.count('formattable')==1 and 'encryptable' not in flags,target)
        flags.remove('formattable')
        row[4] = ','.join(flags)
        if target=='/data':
            check(row[:3]==['/dev/block/by-name/userdata','/data','f2fs'] and
                  flags==['latemount','wait','fileencryption=aes-256-xts:aes-256-cts:v2',
                          'metadata_encryption=aes-256-xts','keydirectory=/metadata/vold/tb371fc/metadata_encryption'],target)
        else:
            check(row[2]=='ext4' and flags==['wait','first_stage_mount'],target)
    result = ''.join(' '.join(row)+'\n' for row in rows).encode()
    check(result==data.replace(b',formattable',b'') and b'formattable' not in result,'unexpected fstab drift')
    return result

def flags(path):
    return subprocess.check_output([DTC/'fdtget','-t','s',path,NODE,'fsmgr_flags'],cwd=DTC/'libfdt',text=True).strip()

def early(dt,fs):
    base,overlay,output = [DST/f for f in ('base.dtb','storage.dtbo','board.dtb')]
    base.write_bytes(dt)
    check(flags(base)=='wait,first_stage_mount,formattable','old DT')
    dts = '/dts-v1/; /plugin/; / { fragment@0 { target-path = "'+NODE+'"; __overlay__ { fsmgr_flags = "wait,first_stage_mount"; }; }; };'
    subprocess.run([DTC/'dtc','-I','dts','-O','dtb','-o',overlay,'-'],input=dts.encode(),cwd=DTC/'libfdt',check=True)
    subprocess.run([DTC/'fdtoverlay','-i',base,'-o',output,overlay],cwd=DTC/'libfdt',check=True)
    check(flags(output)=='wait,first_stage_mount','new DT')
    (DST/'fstab.tb371fc').write_bytes(storage(fs,False))
    return output.read_bytes(),(DST/'fstab.tb371fc').read_bytes()

def verify_boot():
    raw = (DST/'boot_a.img').read_bytes()
    pos = 4096
    for field in (8,16,1648):
        n = struct.unpack_from('<I',raw,field)[0]
        data = raw[pos:pos+n]
        pos += b.align(n,4096)
        if field==16:
            ram = gzip.decompress(data)
            fs = (DST/'fstab.tb371fc').read_bytes()
            check(b.ramdisk(ram,fs)==ram and ram.count(fs)==1,'packed fstab')
        elif field==1648:
            check(data==(DST/'board.dtb').read_bytes(),'packed DTB')

def ui():
    src = b.lock(b.A/'coloros17-audit/partitions/my_product.img','356659e4eb5901fc10a9a8c656d597bf553fc37390850b1807eb3a47db7614a0')
    files = {}
    for path,names in FEATURES.items():
        xml = ET.fromstring(cat(src,path))
        check(xml.tag in ('oplus-config','extend_features'),path)
        out = ET.Element(xml.tag)
        for name in names:
            matches = [el for el in xml if el.get('name')==name]
            check(len(matches)==1 and not len(matches[0]) and matches[0].tag in ('oplus-feature','app_feature'),name)
            out.append(matches[0])
        ET.indent(out)
        files['my_product/'+path] = ET.tostring(out,encoding='utf-8',xml_declaration=True)+b'\n'
    return files

def kernel_level(system,vendor):
    name = 'etc/vintf/manifest.xml'
    data = cat(vendor,name)
    check(sha(data).hexdigest()=='b964d8bf167c1d069a071e5d508355d3b58b064222fb41a3dead0d6ed0c1108e','vendor manifest')
    matrix = ET.fromstring(cat(system,'system/etc/vintf/compatibility_matrix.202604.xml'))
    check(matrix.find("kernel[@version='6.18.0'][@level='202604']") is not None,'C17 kernel level')
    old = b'<kernel target-level="5" />'
    check(data.count(old)==1,'kernel element')
    data = data.replace(old,b'<kernel target-level="202604" />')
    check(ET.fromstring(data).get('target-level')=='5','device FCM must remain 5')
    return {name:data}

def stage():
    parent = json.loads((b.ROOT/'evidence/m3/BUILD.json').read_text())
    imgs = {k:Path(v) for k,v in json.loads((SRC/'stage.json').read_text())['images'].items()}
    check(list(imgs)==['system','vendor','system_ext','product'],'LP order')
    for key,path in imgs.items():
        b.lock(path,parent['partitions'][key+'_a']['sha256'])
    DST.mkdir()
    b.OUT = DST
    check(b.boot(early)==parent['kernel_sha256'],'kernel')
    verify_boot()
    vendor = kernel_level(imgs['system'],imgs['vendor'])
    for name in FSTABS:
        data = cat(imgs['vendor'],name)
        check(sha(data).hexdigest()=='b58ff939c1823ed35f4126782ed193d4c877963eb2ce2bdf0c6efb4b5bb9f6a2',name)
        vendor[name] = storage(data,True)
    check(not entries(imgs['system'],'my_product'),'unexpected my_product')
    features = ui()
    for k,files in [('vendor',vendor),('system',features)]:
        print('Building',k,flush=True)
        imgs[k] = b.overlay(imgs[k],files)
    state = {'inputs':b.inputs,'images':{k:str(v) for k,v in imgs.items()}}
    (DST/'stage.json').write_text(json.dumps(state,indent=2))
    return state

def finish():
    b.OUT = DST
    state = json.loads((DST/'stage.json').read_text())
    b.inputs.update(state['inputs'])
    imgs = {k:Path(v) for k,v in state['images'].items()}
    parent = json.loads((b.ROOT/'evidence/m3/BUILD.json').read_text())
    for part,path in b.POLICY_PATHS:
        check(sha(cat(imgs[part],path)).hexdigest()==parent['identical_m2_policy_inputs'][path],path)
    for name in FSTABS:
        check(cat(imgs['vendor'],name)==storage(cat(SRC/'vendor.img',name),True),name)
    check(cat(imgs['vendor'],'etc/vintf/manifest.xml')==kernel_level(SRC/'system.img',SRC/'vendor.img')['etc/vintf/manifest.xml'],'kernel FCM')
    status = vintf.audit(imgs)
    check(not status['missing_required'] and status['policy_supported'],'VINTF')
    apex = json.loads((SRC/'apex.json').read_text())
    for name,entry in apex['apex'].items():
        data = cat(imgs[entry['partition']],entry['path'])
        check(sha(data).hexdigest()==entry['sha256'],name)
    for path,entry in apex['jars'].items():
        if path.startswith('/system/'):
            check(sha(cat(imgs['system'],path[1:])).hexdigest()==entry['sha256'],path)
    for name in ('bootclasspath.pb','systemserverclasspath.pb'):
        path = 'system/etc/classpaths/'+name
        check(cat(imgs['system'],path)==cat(SRC/'system.img',path),name)
    (DST/'apex.json').write_bytes((SRC/'apex.json').read_bytes())
    (DST/'features.json').write_text(json.dumps(FEATURES,indent=2)+'\n')
    layout = b.pack(imgs)
    b.verify(layout)
    names = ['boot_a.img','super.img','vendor.img','system.img','apex.json','features.json','board.dtb','fstab.tb371fc']
    hashes = {name:b.digest(DST/name) for name in names}
    result = dict(device='TB371FC',slot='a',status='BUILD_ONLY',flashable=False,boot_test='UNKNOWN',
                  parent='evidence/m3/BUILD.json',inputs=b.inputs,outputs=hashes,partitions=layout,
                  kernel_sha256=parent['kernel_sha256'],device_fcm=5,kernel_fcm=202604,
                  scripts={name:b.digest(b.ROOT/name) for name in ['m4.py','audit_apex.py','vintf.py','build.py']},
                  strict_policy_unchanged=parent['m2_policy_sha256'],factory_apex=len(apex['apex']),
                  classpath_jars=len(apex['jars']),formattable_removed=['DT metadata','ramdisk metadata',*FSTABS])
    (DST/'BUILD.json').write_text(json.dumps(result,indent=2)+'\n')
    (DST/'SHA256SUMS').write_text(''.join(f'{v}  {k}\n' for k,v in hashes.items()))
    print(hashes)

if __name__=='__main__':
    stage()
    finish()
