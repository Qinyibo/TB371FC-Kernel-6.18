from pathlib import Path
import hashlib,json
w=Path(__file__).parent.parent
r=Path('<PROJECT_ROOT>/live-1221-01a2965a-r6')
info=json.loads((r/'hwc-abi.json').read_text())
assert info['matchingControl'] and not info['newImports'] and not info['missing']
sha=hashlib.sha256((w/'composer.hdr').read_bytes()).hexdigest()
assert sha==info['candidate']['sha256']=='881e1a607f4d5876ac57d7b5b7074690e19aa0c45c0a53e100a20144180fd330'
assert sha in (r/'hwcrepeat01.log').read_text()
before=info['installed']['sha256']
for old,label in [('PHOTO25','HWC01'),('TU02','TU02-HWC01')]:
    s=(w/'vendor.sh').read_text()
    s=s.replace('vendor-TU02-','vendor-'+label+'-')
    s=s.replace('lib=lib64/hw/vulkan.freedreno.so','lib=bin/hw/android.hardware.composer.hwc3-service.drm')
    s=s.replace('cmp old/bin/hw/android.hardware.composer.hwc3-service.drm new/bin/hw/android.hardware.composer.hwc3-service.drm','cmp old/lib64/hw/vulkan.freedreno.so new/lib64/hw/vulkan.freedreno.so')
    s=s.replace('6d0f659073ab85599a95b020cb4e1a49d889373ce348f2bd40485fe2b57cb850',before)
    s=s.replace('6986613aaff476a5741c59085a67ef62176df40c6a77a2eb35a5c54f0a229850',sha)
    if old=='TU02':
        s=s.replace('af1fdf659224e64e629b74c7c00233f29e1a9e31fdccccd307c10d9c639a6515','494a990f95ada46ec6b32430a5eb18fd1851e4b4457476808a90197e0f370841')
        s=s.replace("PHOTO25_ROUNDTRIP_EXACT","TU02_ROUNDTRIP_EXACT")
    (w/('vendor-'+label+'.sh')).write_text(s,newline='\n')
