from pad import *
import struct
ff=Path('<HOST_HOME>/Documents/Codex/2026-12-21/tb371fc-android-17-qpr2-ack-6/work/HdrVideo/tools/ffmpeg.exe')
check(hashfile(ff)=='2ce797a0f88d7f067180338fb227f7b1928ea727bd9a4d7a1d022f7c52af71a3','tool')
where=Path(__file__).parent/'probe/media'
where.mkdir(parents=True,exist_ok=True)
def pq(code):
    v=(code/876)**(32/2523)
    return 10000*(max(v-3424/4096,0)/(2413/128-2392/128*v))**(16384/2610)
results=[]
for n,tr,top in [('pq1000','smpte2084',723),('hlg1000','arib-std-b67',940),('pq4000','smpte2084',855)]:
    w,h=3840,2160
    levels=[64+(top-64)*i//63 for i in range(64)]
    frame=b''.join(struct.pack('<H',x)*60 for x in levels)*h+struct.pack('<H',512)*(w*h//2)
    flags='pools=4:frame-threads=2:log-level=error:keyint=12:min-keyint=12:bframes=0:lossless=1:repeat-headers=1:aud=1:colorprim=bt2020:transfer='+tr+':colormatrix=bt2020nc:range=limited'
    if tr=='smpte2084':
        light=[pq(i-64)for i in levels]
        cll=round(max(light));fall=round(sum(light)/len(light))
        flags+=':hdr10=1:master-display=G(13250,34500)B(7500,3000)R(34000,16000)WP(15635,16450)L('+str(int(n[2:])*10000)+',50):max-cll='+str(cll)+','+str(fall)
    asset=where/(n+'.mp4')
    args=['-hide_banner','-loglevel','error','-f','rawvideo','-pix_fmt','yuv420p10le','-s','3840x2160','-r','24','-i','pipe:0','-vf','loop=loop=11:size=1:start=0','-frames:v','12','-an','-sn','-dn','-c:v','libx265','-preset','ultrafast','-profile:v','main10','-pix_fmt','yuv420p10le','-x265-params',flags,'-tag:v','hvc1','-colorspace','bt2020nc','-color_primaries','bt2020','-color_trc',tr,'-color_range','tv','-movflags','+faststart','-n',str(asset)]
    if not asset.exists():sp.run([ff,*args],input=frame,check=True,timeout=60)
    q=sp.run([ff,'-hide_banner','-i',asset,'-frames:v','1','-f','rawvideo','-pix_fmt','yuv420p10le','pipe:1'],capture_output=True,check=True,timeout=25)
    msg=q.stderr.decode('utf8','replace')
    check(q.stdout==frame and 'Audio:' not in msg and 'yuv420p10le' in msg and tr in msg,'bad encoding')
    results.append(dict(name=n,luma=levels,transfer=tr,sha256=hashfile(asset),decodedEqualsSource=True,frameSHA=hashlib.sha256(frame).hexdigest(),args=args[:-1]))
    print(n,hashfile(asset),asset.stat().st_size,flush=True)
write(where/'levels.json',results)
