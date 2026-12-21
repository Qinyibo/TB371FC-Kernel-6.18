"""python media19.py /absolute/repair/root in an empty workspace, no source edits."""
from pathlib import Path
import sys,difflib,hashlib,xml.etree.ElementTree as ET
base=Path(sys.argv[1])
v=base/'round1/v4l2'
d=base/'TB371FC-Kernel-Evolution/aosp17/device/lenovo/tb371fc/venus'
def patch(path,name,new):
 old=path.read_text()
 print(name,'base',hashlib.sha256(path.read_bytes()).hexdigest())
 assert new!=old
 return ''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),'a/'+name,'b/'+name))
src=v/'components/EncodeComponent.cpp'
old=src.read_text()
start=old.index('void EncodeComponent::fetchOutputBlock(')
end=old.index('\n}',start)
fn=old[start:end]
before='''    if (status != C2_OK) {
        ALOGE("Failed to fetch linear block (error: %d)", status);
        reportError(status);
    }'''
after='''    if (status != C2_OK || !block) {
        buffer->reset();
        const c2_status_t error = status != C2_OK ? status : C2_CORRUPTED;
        ALOGE("Failed to fetch linear block (error: %d)", error);
        reportError(error);
        return;
    }'''
assert fn.count(before)==1
new=old[:start]+fn.replace(before,after)+old[end:]
assert new.index('return;',start)<new.index('*buffer =',start)
caller=(v/'v4l2/V4L2Encoder.cpp').read_text()
assert 'if (!bitstreamBuffer)' in caller and 'if (!prependedBitstreamBuffer)' in caller
it=v/'components/EncodeInterface.cpp'
ic=it.read_text()
for t in ('PROFILE_HEVC_MAIN','size.v.width > 3840','size.v.height > 2160','bitrate.v.value > 40000000','frameRate.v.value <= 30'):
 assert t in ic
assert 'builder.encoder(V4L2ComponentName::kHEVCEncoder' in (v/'v4l2/V4L2ComponentStore.cpp').read_text()
assert 'c2.v4l2.hevc.encoder' in (v/'v4l2/V4L2ComponentCommon.cpp').read_text()
xml=d/'media_codecs_c2.xml'
x=xml.read_text()
assert 'c2.v4l2.hevc.encoder' not in x
y=x.replace('    </Encoders>','''        <MediaCodec name="c2.v4l2.hevc.encoder" type="video/hevc">
            <Limit name="size" min="128x128" max="3840x2160" />
            <Limit name="alignment" value="2x2" />
            <Limit name="bitrate" range="1-40000000" />
            <Limit name="frame-rate" range="1-30" />
        </MediaCodec>
    </Encoders>''')
tree=ET.fromstring(y)
enc=tree.find('Encoders')
assert len(enc)==2 and enc[-1].attrib=={'name':'c2.v4l2.hevc.encoder','type':'video/hevc'}
assert x.split('    </Encoders>')[0]==y.split('        <MediaCodec name="c2.v4l2.hevc.encoder"')[0]
assert {a.get('name'):a.get('range') for a in enc[-1] if a.get('range')}=={'bitrate':'1-40000000','frame-rate':'1-30'}
Path('19-source.patch').write_bytes(patch(src,'components/EncodeComponent.cpp',new).encode())
Path('19-xml.patch').write_bytes(patch(xml,xml.name,y).encode())
print('PASS registration, XML structure, error-path source checks')
