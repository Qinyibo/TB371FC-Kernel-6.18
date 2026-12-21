from pathlib import Path
import hashlib,sys
w=Path(__file__).parent
r=Path('<PROJECT_ROOT>/live-1221-01a2965a-r6')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(w/'tu03.so')=='b0cef8e80bba23e2bd97fe2d91c8acda34384876836bfea252c1c7ffbdf6d656'
if len(sys.argv)==1:
    s=(w/'vendor.sh').read_text().replace('6986613aaff476a5741c59085a67ef62176df40c6a77a2eb35a5c54f0a229850','b0cef8e80bba23e2bd97fe2d91c8acda34384876836bfea252c1c7ffbdf6d656').replace('vendor-TU02-','vendor-TU03-')
    (w/'vendor-TU03.sh').write_text(s,newline='\n')
else:
    f,=list((r/'vendor-tu03').glob('vendor-TU03-*.img'))
    assert f.stat().st_size==110546944 and (f.parent/'SHA256SUMS').read_text().split()[0]==sha(f)
    s=(w/'vendor-TU02-HWC01.sh').read_text().replace('494a990f95ada46ec6b32430a5eb18fd1851e4b4457476808a90197e0f370841',sha(f)).replace('TU02','TU03')
    (w/'vendor-TU03-HWC01.sh').write_text(s,newline='\n')
    print(f.name,sha(f))
