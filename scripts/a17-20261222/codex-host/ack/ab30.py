from pathlib import Path
import hashlib,difflib,shutil,sys,subprocess as sp,json
w=Path(__file__).resolve().parent
d='drivers/gpu/drm/msm/disp/dpu1'
name=d+'/dpu_hw_catalog.c'
base=w/'base'/name
old=base.read_text()
assert hashlib.sha256(old.encode()).hexdigest()=='890fc6cf602bbc6f493dbf2b0ebeb36ac1db21a8bd62c8852cd00eb1b59a142f'
needle='\tDRM_FORMAT_ARGB2101010,\n'
assert old.count(needle)==2 and 'DRM_FORMAT_ABGR2101010,' not in old
new=old.replace(needle,needle+'\tDRM_FORMAT_ABGR2101010,\n')
patch=''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),'a/'+name,'b/'+name))
(w/'0001-dpu-linear-ab30.patch').write_text(patch,encoding='utf8',newline='\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
sp.run(['git','-C',str(w/'base'),'apply','--check',str(w/'0001-dpu-linear-ab30.patch')],check=True)
(w/'ab30.sha256').write_text((w/'base.sha256').read_text().replace(sha(base),hashlib.sha256(new.encode()).hexdigest()),newline='\n')
r=Path('<PROJECT_ROOT>/live-1221-01a2965a-r6')
out=r/'ab30'
out.mkdir(exist_ok=True)
rec=json.loads((r/'hdr02-1797821776010659800.json').read_text())
for t in rec['runs']:
    planes=[line for line in t['lines'] if line.startswith('PLANE id=')]
    assert len(planes)==8 and all('AB24=1 AB30=0 XB30=0 AR30=1 XR30=1' in a for a in planes)
    assert 'ALLOC fmt=43 dimensions=1840x2944 stride=1856 result=0' in t['lines']
    assert 'KMS_COLOR_CAP result=-1 errno=95' in t['lines']
chain=json.loads((r/'gc/patch-check.json').read_text())['chain'][:3]
chain.append(dict(patch='0001-dpu-linear-ab30.patch',hash=sha(w/'0001-dpu-linear-ab30.patch'),before=sha(base),after=hashlib.sha256(new.encode()).hexdigest()))
(out/'patch-check.json').write_text(json.dumps(dict(chain=chain),indent=2)+'\n')
shutil.copyfile(r/'gc/live.json',out/'live.json')
s=(w/'kstart.sh').read_text().replace('/gc23-01a2965a-r6','/ab30-01a2965a-r6').replace('/live-1221-01a2965a-r6/gc','/live-1221-01a2965a-r6/ab30').replace('kgraph.sh','abgraph.sh').replace('control owner gc reverse repeat','control ab30 reverse repeat').replace('control gc;','control ab30;').replace('$A/gc/','$A/ab30/').replace('gamma.asm','catalog.txt')
(w/'abstart.sh').write_text(s,newline='\n')
s=(w/'kmake.sh').read_text().replace('control|owner|gc|reverse|repeat','control|ab30|reverse|repeat')
s=s[:s.index('llvm-objdump')]+'''llvm-objdump -s -j .rodata "out/$DPU/dpu_hw_catalog.o" > "/build/$1-catalog.txt"
echo "BUILT_$1"
'''
(w/'abmake.sh').write_text(s,newline='\n')
s=(w/'kgraph.sh').read_text().replace('cp "$W/kmake.sh"','cp "$W/abmake.sh"').replace('gamma.asm','catalog.txt')
s=s[:s.index('delta -N 0001-')]+'''delta -N 0001-dpu-linear-ab30 ab30
run_build ab30
if cmp -s "$A/control/Image.gz" "$A/ab30/Image.gz";then exit 72;fi
cmp "$A/ab30/tcpm.ko" "$A/control/tcpm.ko"
cmp "$A/ab30/dpu_crtc.o" "$A/control/dpu_crtc.o"
echo AB30_BUILT
delta -R 0001-dpu-linear-ab30 base
run_build reverse
control_check reverse
echo REVERSE_EXACT
delta -N 0001-dpu-linear-ab30 ab30
run_build repeat
for f in Image.gz Module.symvers .config dpu_crtc.o tcpm.ko build-id catalog.txt; do cmp "$A/ab30/$f" "$A/repeat/$f";done
echo REPEAT_EXACT
sync -f "$A/ab30/Image.gz"
echo KERNEL_GRAPH_DONE
'''
(w/'abgraph.sh').write_text(s,newline='\n')
print(patch)
