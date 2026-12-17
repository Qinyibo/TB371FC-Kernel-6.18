"""Offline TB371FC ColorOS 17 integration. No device operations."""
import bridge
import gzip, hashlib, io, json, os, re, shutil, struct, subprocess, tarfile
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parent
K = ROOT.parents[2]  # <kernel repository>/os/coloros17/port
A = K/'artifacts/2026-12-12'
L = A/'los-preflight'
P = A/'coloros17-prepared'
T = Path.home()/'Documents/Codex/TB371FC-ColorOS14-Port'
H = T/'tools/host-tools'
E = H/'erofs-utils/1.9.4/bin'
ENV = dict(os.environ, DYLD_LIBRARY_PATH=str(H), DYLD_INSERT_LIBRARIES=str(H/'liblz4.1.dylib'))
OUT = ROOT/'out/c17-m2'
sha = hashlib.sha256
inputs = {}

def check(ok, msg):
    if not ok:
        raise ValueError(msg)

def digest(path):
    h = sha()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(4<<20), b''):
            h.update(block)
    return h.hexdigest()

def lock(path, expected):
    check(digest(path)==expected, str(path))
    inputs[path.name] = expected
    return path

def erofs(tool, *args):
    return subprocess.check_output([E/(tool+'.erofs'), *args], env=ENV, timeout=240)

def cat(img, name):
    return erofs('dump','--cat','--path=/'+name,img)

def crc32c(data):
    crc = 0xffffffff
    for byte in data:
        crc ^= byte
        for _ in range(8):
            crc = (crc>>1) ^ (0x82f63b78 if crc&1 else 0)
    return crc

def restore_root(src,dst):
    # Both pinned donors have 32-byte root inodes and one shared label.
    with src.open('rb') as original, dst.open('r+b') as result:
        a = original.read(4096)
        b = bytearray(result.read(4096))
        check(a[1038:1040]==b[1038:1040] and a[1064:1072]==b[1064:1072]==bytes(8),'inode layout')
        pos = struct.unpack_from('<H',a,1038)[0]*32+32
        check(a[pos+4]==1 and b[pos+4]==0,'root xattr layout')
        x = struct.unpack_from('<I',a,pos+12)[0]*4
        check(a[x:x+36]==b[x:x+36] and b'selinuxu:object_r:' in a[x:x+36],'shared SELinux context')
        checksum = struct.unpack_from('<I',b,1028)[0]
        b[1028:1032] = bytes(4)
        check(crc32c(b[1024:])==checksum,'original CRC32C')
        b[pos:pos+16] = a[pos:pos+16]
        struct.pack_into('<I',b,1028,crc32c(b[1024:]))
        result.seek(0)
        result.write(b)

def overlay(src, files, modes=None):
    modes = modes or {}
    check(set(modes)<=set(files), "unknown mode override")
    vendor = src.name in ('vendor-ufs.raw','vendor.img')
    dst = OUT/('vendor.img' if vendor else src.name)
    with src.open('rb') as f:
        f.seek(1024)
        sb = f.read(128)
    check(sb[12]==12 and sb[0:4]==bytes.fromhex('e2e1f5e0'), 'EROFS')
    epoch = struct.unpack_from('<Q',sb,24)[0]
    shutil.copyfile(src,dst)
    with dst.open('r+b') as f:
        f.truncate(struct.unpack_from('<I',sb,36)[0]*4096)
    dirs = sorted({str(p) for name in files for p in Path(name).parents})
    tar = dst.with_suffix('.tar')
    with tarfile.open(tar,'w') as out:
        for name in dirs + list(files):
            info = tarfile.TarInfo(name)
            info.mtime = epoch
            label = 'system_file'
            if name == '.' and src.name=='system.img':
                label = 'rootfs'
            if name.endswith('.cil') and src.name!='system_ext.img':
                label = 'sepolicy_file'
            if vendor and name=='fstab0':
                label = 'vendor_file'
            if vendor and name.startswith(('etc/vintf/','etc/fstab.')):
                label = 'vendor_configs_file'
            info.pax_headers = {'SCHILY.xattr.security.selinux':f'u:object_r:{label}:s0\0'}
            if name == "." or (vendor and name in dirs):
                info.pax_headers = {}
            if name in dirs:
                info.gid = 2000 if vendor else 0
                info.type,info.mode = tarfile.DIRTYPE,0o755
                out.addfile(info)
            else:
                data = files[name]
                info.mode = modes.get(name,0o644)
                info.size = len(data)
                out.addfile(info,io.BytesIO(data))
    erofs('mkfs','-zlz4','-x9999','--workers=0','--incremental=data','--tar=f','-T'+str(epoch),dst,tar)
    tar.unlink()
    if not vendor:
        restore_root(src,dst)
    erofs('fsck','--extract',dst)
    for name in dirs + list(files):
        meta = erofs('dump','--path=/'+('' if name=='.' else name),dst).decode()
        mode = '0755' if name in dirs else format(modes.get(name,0o644),'04o')
        gid = 2000 if vendor and name in dirs else 0
        check(f'Uid: 0   Gid: {gid}  Access: '+mode in meta, name+meta)
        if gid:
            check('Xattr size: 0' in meta, name+meta)
            continue
        check('Xattr size: 0' not in meta, name+meta)
        if name != '.':
            nid,size,length = map(int,re.search(r'NID: (\d+).*Inode size: (\d+)   Xattr size: (\d+)',meta,re.S).groups())
            with dst.open('rb') as f:
                f.seek(nid*32+size)
                label = 'sepolicy_file' if name.endswith('.cil') and src.name!='system_ext.img' else 'system_file'
                if vendor and name=='fstab0':
                    label = 'vendor_file'
                if vendor and name.startswith(('etc/vintf/','etc/fstab.')):
                    label = 'vendor_configs_file'
                check(('selinuxu:object_r:'+label+':s0').encode() in f.read(length),name+' label')
        if name in files:
            check(cat(dst,name)==files[name],name)
    return dst

def systems():
    images = A/'coloros17-audit/partitions'
    system = lock(images/'system.img','7828a806bfafb7f58240f465603f2c6d95a82e13123832a6bf8cb26d73b85e69')
    ext = lock(images/'system_ext.img','6dac68c867c9b0edafa009de30f99eca8184b648bf09238c1fd90ff4a900dca5')
    vendor = lock(L/'v3/vendor-ufs.raw','86c55471485775d8957a97780a1cc33ea883ab39cb21928e80771133a468222c')
    product = lock(images/'product.img','4597cad6d5b869e2ace1f88ffa48ca48237694520ec244e237d3f0dba595a3f1')
    check(sha(cat(vendor,'fstab0')).hexdigest()=='b58ff939c1823ed35f4126782ed193d4c877963eb2ce2bdf0c6efb4b5bb9f6a2','fstab0')
    apex = lock(T/'worklog/runs/0002-c15-compat/vndk30/com.android.vndk.v30.apex','f3c03c5cdfb8a1c1d92768dfc87d3526fa229fc4904a984da79ead97b3b7f6bd')
    rc = lock(K/'os/coloros17/init/init.tb371fc-ufs.rc','6d274858318dca8935f1bd4bc8f94c25d35a631d6cbd01355d72e3d4ea30d602')
    matrix = 'system/etc/vintf/compatibility_matrix.5.xml'
    xml = subprocess.check_output([H/'e2fs-build/debugfs/debugfs','-R','cat /'+matrix,L/'system_a.img'])
    inputs[matrix] = sha(xml).hexdigest()
    check(inputs[matrix]=='95305c867741ffaac656d5f08ff7f66633cc94c67ee84aac274b22957931ac8f','FCM5')
    changes = {matrix:xml,'system/etc/init/'+rc.name:rc.read_bytes(),'system/apex/'+apex.name:apex.read_bytes()}
    for name,h in [('30.0.cil','cce8ac9873128c2138b38772e0ea5ce097f98d7e1efba3ecc5a6c1b52288aa74'),
                   ('30.0.compat.cil','2b40198379e1bb65ca2af156b25562381273144d94c5ae223b5ed9905d7437cc')]:
        changes['system/etc/selinux/mapping/'+name] = lock(P/'policy'/('los-'+name),h).read_bytes()
    manifest = 'etc/vintf/manifest.xml'
    original = cat(ext,manifest)
    updated = original.replace(b'<vendor-ndk>', b'<vendor-ndk>\n        <version>30</version>\n    </vendor-ndk>\n    <vendor-ndk>',1)
    check([v.text for v in ET.fromstring(updated).findall('vendor-ndk/version')]==['30','31','32','33','34'],'VNDK')
    sources = dict(system=system,system_ext=ext,vendor=vendor,product=product)
    original_cil = {Path(path).name:changes[path] if path in changes else cat(sources[part],path)
                    for part,path in POLICY_PATHS}
    result,edits = bridge.adapt(original_cil)
    (OUT/'edits.json').write_text(json.dumps(edits,indent=2)+'\n')
    overrides = dict(system=changes,system_ext={manifest:updated},vendor={})
    for part,path in POLICY_PATHS:
        if part in overrides:
            overrides[part][path] = result[Path(path).name]
    for part in ('vendor','system','system_ext'):
        print('Building',part,flush=True)
        sources[part] = overlay(sources[part],overrides[part])
    check(cat(sources['vendor'],'fstab0')==cat(vendor,'fstab0'),'fstab drift')
    return {name:sources[name] for name in ('system','vendor','system_ext','product')}

def align(n,block):
    return (n+block-1)//block*block

def ramdisk(raw, fstab):
    offset = hits = 0
    result = bytearray()
    while True:
        hdr = bytearray(raw[offset:offset+110])
        check(hdr[:6]==b'070701','newc')
        start = offset+110
        end = start+int(hdr[94:102],16)
        name = raw[start:end-1]
        data = raw[align(end,4):align(end,4)+int(hdr[54:62],16)]
        offset = align(align(end,4)+len(data),4)
        if name==b'fstab.tb371fc':
            hits += 1
            data = fstab
            hdr[54:62] = ('%08X'%len(data)).encode()
        result.extend(hdr+raw[start:align(end,4)]+data+b'\0'*(-len(data)%4))
        if name==b'TRAILER!!!':
            break
    check(hits==1 and not any(raw[offset:]),'unexpected ramdisk')
    return bytes(result)+b'\0'*(-len(result)%512)

def boot(mount_update=None):
    base = lock(L/'v3/boot_a.img','afe7fb4c97182e870608505c50de4f235a921d1889ce349b3508594d12ae4f92').read_bytes()
    dt = lock(A/'coloros17-ufs-dtb-verified/board-ufs.dtb','ab23ab953cf3f717f6e16945d8794cc381b33d2e4b60c34bd01a33188a4cc575').read_bytes()
    fs = lock(A/'coloros17-ufs-plan-verified/fstab.tb371fc','e73ede5c0863a94c84042725ae9ac5fd5b73b8cf8c4359067216cad3f6a0c1fd').read_bytes()
    if mount_update is not None:
        dt,fs = mount_update(dt,fs)
    hdr = bytearray(base[:4096])
    def parts(blob):
        offset = 4096
        for field in (8,16,24,1632,1648):
            size = struct.unpack_from('<I',blob,field)[0]
            yield blob[offset:offset+size]
            offset += align(size,4096)
        check(offset==len(blob),'boot length')
    kernel,rd,second,recovery,_ = parts(base)
    check(not second and not recovery,'unexpected boot components')
    new = ramdisk(gzip.decompress(rd),fs)
    items = [kernel,gzip.compress(new,mtime=0),b'',b'',dt]
    h = hashlib.sha1()
    for field,data in zip((8,16,24,1632,1648),items):
        size = struct.pack('<I',len(data))
        hdr[field:field+4] = size
        h.update(data+size)
    hdr[576:596] = h.digest()
    dst = OUT/'boot_a.img'
    dst.write_bytes(hdr+b''.join(x+b'\0'*(-len(x)%4096) for x in items))
    read = list(parts(dst.read_bytes()))
    check(read==items and gzip.decompress(read[1]).count(fs)==1,'boot readback')
    return sha(kernel).hexdigest()

def stage():
    OUT.mkdir(parents=True)
    kernel = boot()
    images = systems()
    state = dict(inputs=inputs,kernel_sha256=kernel,images={k:str(v) for k,v in images.items()})
    (OUT/'stage.json').write_text(json.dumps(state,indent=2))
    return state

MIB = 1<<20
SUPER = 12288*MIB

def pack(images):
    # Retain both geometry blocks, group/device descriptors and empty slot B.
    with (L/'v3/super.img').open('rb') as f:
        prefix = f.read(MIB+40)
    inputs['v3-super-first-1048616'] = sha(prefix).hexdigest()
    check(inputs['v3-super-first-1048616']=='c3cc6948756c5a73a8ad219b1bb91a9615fa381f8f87006f787347990fc4208f','LP template')
    meta = bytearray(prefix[40:])
    hdr = meta[12288:12416]
    groups_devices = meta[12416+152:12416+312]
    offset = MIB
    partitions = extents = b''
    chunks = [(0,MIB,meta)]
    layout = {}
    for i,(name,path) in enumerate(images.items()):
        size = path.stat().st_size
        check(size>0 and size%4096==0,'alignment')
        name += '_a'
        partitions += struct.pack('<36sIIII',name.encode(),1,i,1,1)
        extents += struct.pack('<QIQI',size//512,0,offset//512,0)
        chunks.append((offset,size,path))
        layout[name] = dict(offset=offset,size=size,sha256=digest(path))
        offset = align(offset+size,MIB)
    check(offset<=SUPER and sum(p['size'] for p in layout.values())<=SUPER-4*MIB,'capacity')
    tables = partitions+extents+groups_devices
    struct.pack_into('<12I',hdr,80,0,4,52,208,4,24,304,2,48,400,1,64)
    struct.pack_into('<I',hdr,44,len(tables))
    hdr[48:80] = sha(tables).digest()
    hdr[12:44] = bytes(32)
    hdr[12:44] = sha(hdr).digest()
    for start in (12288,12288+131072):
        meta[start:start+65536] = (hdr+tables).ljust(65536,b'\0')
    with (OUT/'super.img').open('xb') as f:
        f.write(bytes(28))
        cursor = count = 0
        for start,size,data in chunks+[(SUPER,0,None)]:
            if start>cursor:
                f.write(struct.pack('<HHII',0xcac3,0,(start-cursor)//4096,12))
                count += 1
            if not size:
                break
            f.write(struct.pack('<HHII',0xcac1,0,size//4096,12+size))
            if start:
                with data.open('rb') as src:
                    shutil.copyfileobj(src,f,4*MIB)
            else:
                f.write(data)
            cursor = start+size
            count += 1
        f.seek(0)
        f.write(struct.pack('<IHHHHIIII',0xed26ff3a,1,0,28,12,4096,SUPER//4096,count,0))
    return layout

def verify(layout):
    with (OUT/'super.img').open('rb') as f:
        magic,major,minor,hs,cs,bs,blocks,count,crc = struct.unpack('<IHHHHIIII',f.read(28))
        check((magic,major,hs,cs,bs,blocks*bs)==(0xed26ff3a,1,28,12,4096,SUPER),'sparse header')
        cursor = 0
        expected = {}
        for i in range(count):
            kind,_,n,total = struct.unpack('<HHII',f.read(12))
            size = n*bs
            if kind==0xcac3:
                check(total==12,'gap')
            else:
                check(kind==0xcac1 and total==size+12,'raw')
                if i==0:
                    meta = f.read(size)
                    for j in range(4):
                        start = 12288+j*65536
                        hdr = meta[start:start+128]
                        check(sha(hdr[:12]+bytes(32)+hdr[44:]).digest()==hdr[12:44],'LP header')
                        table = meta[start+128:start+128+struct.unpack_from('<I',hdr,44)[0]]
                        check(sha(table).digest()==hdr[48:80],'LP tables')
                        part,num,stride,ext,ne,es = struct.unpack_from('<6I',hdr,80)
                        check(num==ne==(0 if j%2 else 4),'slot count')
                        for k in range(num):
                            name,attr,idx,q,g = struct.unpack_from('<36sIIII',table,part+k*stride)
                            sectors,t,lba,dev = struct.unpack_from('<QIQI',table,ext+idx*es)
                            row = layout[name.rstrip(b'\0').decode()]
                            check((attr,q,g,t,dev,lba*512,sectors*512)==(1,1,1,0,0,row['offset'],row['size']),'extent')
                            expected[lba*512] = row
                    check(len(expected)==4 and meta[12288:143360]==meta[143360:274432],'LP backup')
                else:
                    row = expected.pop(cursor)
                    h = sha()
                    for off in range(0,size,4*MIB):
                        h.update(f.read(min(size-off,4*MIB)))
                    check(row['size']==size and row['sha256']==h.hexdigest(),'payload')
            cursor += size
        check(not expected and cursor==SUPER and not f.read(1),'sparse end')

POLICY_PATHS = [
        ('system','system/etc/selinux/plat_sepolicy.cil'),
        ('system','system/etc/selinux/mapping/30.0.cil'),
        ('system','system/etc/selinux/mapping/30.0.compat.cil'),
        ('system_ext','etc/selinux/system_ext_sepolicy.cil'),
        ('product','etc/selinux/product_sepolicy.cil'),
        ('vendor','etc/selinux/plat_pub_versioned.cil'),
        ('vendor','etc/selinux/vendor_sepolicy.cil')]

def policy(images):
    from collections import Counter
    work = OUT/'policy'
    work.mkdir()
    paths = POLICY_PATHS
    names = []
    for partition,path in paths:
        name = Path(path).name
        (work/name).write_bytes(cat(images[partition],path))
        names.append(name)
    result = subprocess.run([P/'toolchain/secilc','-m','-M','true','-G','-c','33','-o','trial.bin','-f','trial.contexts',*names],
                            cwd=work,capture_output=True,text=True)
    log = result.stdout+result.stderr
    (work/'strict.log').write_text(log)
    failures = Counter(re.findall(r'^neverallow check failed at ([^:]+):',log,re.M))
    check(not result.returncode or failures,'see policy/strict.log')
    return dict(exit=result.returncode,neverallow=dict(failures))

def finish(state):
    inputs.update(state['inputs'])
    images = {k:Path(v) for k,v in state['images'].items()}
    trial = policy(images)
    check(trial['exit']==0 and (OUT/'policy/trial.bin').stat().st_size>0,'strict policy failed')
    layout = pack(images)
    verify(layout)
    files = ['boot_a.img','super.img','system.img','system_ext.img','vendor.img','edits.json','policy/trial.bin','policy/strict.log']
    hashes = {name:digest(OUT/name) for name in files}
    report = dict(device='TB371FC',slot='a',base='tb371fc-ack61865-base-v1.0.0',
                  reference='88c37b4c38a26d72a3d82f892ede8ac2bb30ba98',
                  donor='OPD2413_17.0.0.103(CN01)',status='BUILD_ONLY',flashable=False,
                  hardware_test='UNKNOWN',kernel_sha256=state['kernel_sha256'],
                  packer=digest(Path(__file__)),bridge=digest(Path(bridge.__file__)),inputs=inputs,outputs=hashes,
                  partitions=layout,strict_policy=trial)
    (OUT/'BUILD.json').write_text(json.dumps(report,indent=2)+'\n')
    (OUT/'SHA256SUMS').write_text(''.join(f'{v}  {k}\n' for k,v in hashes.items()))
    print(json.dumps(report,indent=2))

if __name__=='__main__':
    finish(stage())
