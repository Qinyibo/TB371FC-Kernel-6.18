from pathlib import Path
import hashlib,struct,subprocess as sp,sys,json
w=Path(__file__).parent
ff=Path('<HOST_HOME>/Documents/Codex/2026-12-21/tb371fc-android-17-qpr2-ack-6/work/HdrVideo/tools/ffmpeg.exe')
assert hashlib.sha256(ff.read_bytes()).hexdigest()=='2ce797a0f88d7f067180338fb227f7b1928ea727bd9a4d7a1d022f7c52af71a3'
dest=w/'scan/media'
width,height=2944,1840
colors=[(512,512),(688,512),(512,688),(350,512),(512,350),(640,448),(416,664),(640,640)]
results=[]
for name,transfer,top,depth,prim in [('one709','bt709',940,10,'bt709'),('onePQ','smpte2084',723,10,'bt2020'),('oneHLG','arib-std-b67',940,10,'bt2020'),('one2020','bt2020-10',940,10,'bt2020')]:
    mat='bt709' if prim=='bt709' else 'bt2020nc'
    pix='yuv420p10le' if depth==10 else 'yuv420p'
    levels=[64+(top-64)*i//63 for i in range(64)]
    val=lambda n:struct.pack('<H',n) if depth==10 else bytes([n>>2])
    frame=b''.join(val(n)*(width//64) for n in levels)*height+val(512)*(width*height//2)
    assert len(frame)==width*height*3//(1 if depth==10 else 2)
    params='pools=4:frame-threads=2:log-level=error:keyint=12:min-keyint=12:bframes=0:lossless=1:repeat-headers=1:aud=1:colorprim='+prim+':transfer='+transfer+':colormatrix='+mat+':range=limited'
    if transfer=='smpte2084':params+=':hdr10=1:master-display=G(13250,34500)B(7500,3000)R(34000,16000)WP(15635,16450)L(10000000,50):max-cll=1004,200'
    params+=':sao=0:deblock=0:strong-intra-smoothing=0'
    out=dest/(name+'gray.mp4')
    args=['-hide_banner','-loglevel','error','-f','rawvideo','-pix_fmt',pix,'-s','2944x1840','-r','24','-i','pipe:0','-vf','loop=loop=11:size=1:start=0','-frames:v','12','-an','-sn','-dn','-c:v','libx265','-preset','ultrafast','-profile:v','main10'if depth==10 else'main','-pix_fmt',pix,'-x265-params',params,'-tag:v','hvc1','-colorspace',mat,'-color_primaries',prim,'-color_trc',transfer,'-color_range','tv','-movflags','+faststart','-n']
    if not out.exists():sp.run([ff,*args,out],input=frame,check=True,timeout=50)
    probe=sp.run([ff,'-hide_banner','-i',out,'-frames:v','1','-f','rawvideo','-pix_fmt',pix,'pipe:1'],capture_output=True,timeout=25,check=True)
    assert probe.stdout==frame and b'Audio:'not in probe.stderr and b'2944x1840'in probe.stderr
    results.append(dict(name=name,args=args,hash=hashlib.sha256(out.read_bytes()).hexdigest(),raw=hashlib.sha256(frame).hexdigest(),levels=levels))
    print(name,out.stat().st_size,results[-1]['hash'])
(dest/'exact.json').write_text(json.dumps(results,indent=2)+'\n')
