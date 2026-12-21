import live
from live import *
def run_window(name,codes):
    live.VIDEO=INST
    d=Pair();t=d.u;a=W/'apk'/name
    meta=json.loads((a/'checked.json').read_text())
    rec=dict(meta=meta,runs=[],start=utc())
    log=OUT/(name+'-'+str(time.time_ns())+'.json')
    try:
        with screen(d,rec),installed(d,INST,a/'instrument.apk',meta['apk'],rec) as path:
            for code in codes:
                sample(d,code[-2:],path,meta,rec,'builtin' if code.startswith('b') else 'test')
                r=rec['runs'][-1]
                if code[-2]=='3':
                    r['syntheticLayer']=sh(t,"dumpsys SurfaceFlinger |grep -F HdrPlaneCheck |grep -oE 'HdrPlaneCheck|[0-9]+x[0-9]+|RGBA_1010102|RGBA_8888|RGB_1010102|YCbCr_420_888|P010|0x[0-9a-fA-F]+|BT2020[A-Za-z0-9_]*|BT709|HLG|CLIENT|DEVICE|UNKNOWN'|sort |uniq -c|head -24").splitlines()
                    print('LAYER',r['syntheticLayer'][:16],flush=True)
                r['scanout']=root(t,"grep -E '^plane\\[|^crtc\\[|^connector\\[|^[[:space:]]*(format=|crtc=|crtc-pos=|active=|mode: |color-encoding=|color-range=|bpc=|colorspace=|HDR_OUTPUT_METADATA=|dspp\\[|lm\\[)' /sys/kernel/debug/dri/0/state|cut -c1-112").splitlines()
                r['sf']=sh(t,"dumpsys SurfaceFlinger | grep -E 'org[.]example[.]tucheck[.]r6|HWC Support:|activeMode=|displayBrightnessNits=|^GLES:|Current color mode:' |grep -Eo '3840x[0-9]+|2944x[0-9]+|RGBA_1010102|RGBA_8888|P010|0x11c60000|0x12060000|BT2020[A-Za-z0-9_]*|SMPTE_2084|HLG|CLIENT|DEVICE|HWC Support:.*|hdrOutputType=[a-zA-Z0-9]+|displayBrightnessNits=.{1,128}|GLES:.*|Current color mode:.*'|sort -u").splitlines()
                r['restoredOnlyInternal']=until(lambda:d.gate()['displayCount']==1,4,'private display remains')
                print('KMS',code,[s.strip()for s in r['scanout'] if 'format='in s],r['sf'][:12],flush=True)
                print(*[s.split(' values=')[0]for s in r['lines']if s.startswith(('COMPOSED','PANEL','SINK','RECEIVED','SOURCE_FORMAT','PLAIN','DIRECT'))],sep='\n',flush=True)
    finally:
        rec.update(end=utc());write(log,rec);print(log.name,flush=True)
if __name__=='__main__':run_window(sys.argv[1],sys.argv[2:])
