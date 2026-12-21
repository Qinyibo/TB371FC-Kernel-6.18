"""Host ADB continuous RAM stream. Args: adb usb_serial paired_tls byte_count. No device file writes."""
import hashlib,sys,subprocess as sp,threading,time,random
adb,usb,wifi,n=sys.argv[1:]
if not __debug__: raise RuntimeError('Checks require assertions')
n=int(n)
if not 0<n<=1073741824: raise ValueError('Invalid test length')
def command(route,cmd):
 return [adb,'-s',route,'shell','-T',cmd]
def read(route,cmd):
 return sp.check_output(command(route,cmd),timeout=8,text=True).strip()
finger='getprop ro.product.device; getprop ro.serialno; cat /proc/sys/kernel/random/boot_id; pidof adbd; pidof system_server'
ref=read(usb,finger)
assert ref.startswith('tb371fc\n') and len(ref.splitlines())==5 and all(ref.splitlines())
def check():
 assert ref==read(wifi,finger)==read(usb,finger)
 assert read(wifi,'cat /sys/class/udc/*/state')=='configured'
def obs():
 c="""cat /proc/uptime; grep dwc3 /proc/interrupts | awk '{print "irq="$2}'; for e in ep1out ep1in; do echo $e; awk -F, 'NR>1 && $9+0==1 {k++} END{print "hwo="k+0}' /sys/kernel/debug/usb/a600000.usb/$e/trb_ring; done; dumpsys power | grep "mWakefulness=" | sed -n 1p; cat /sys/class/udc/*/current_speed"""
 t0=time.monotonic_ns(); stamp=time.time_ns(); stats=read(wifi,c); t1=time.monotonic_ns()
 print('OBS',stamp,t0,t1,' '.join(stats.split()),flush=True)
def run(direction):
 check();obs()
 rng=random.Random(371)
 pattern=b'0123456789abcde\n'
 unit=1024**2
 chunk=pattern*(unit//len(pattern))
 cmd=f'head -c {n} | sha256sum' if direction=='OUT' else f'yes 0123456789abcde | head -c {n}'
 args=command(usb,cmd) if direction=='OUT' else [adb,'-s',usb,'exec-out',cmd]
 p=sp.Popen(args,stdin=sp.PIPE if direction=='OUT' else sp.DEVNULL,stdout=sp.PIPE,stderr=sp.PIPE)
 done=threading.Event()
 count=0
 start=last=time.monotonic()
 longest=0
 def monitor():
  while not done.wait(8):
   now=time.monotonic()
   print('progress',direction,count,'bytes',round(now-start,2),'s',flush=True)
   try:obs()
   except Exception:
    print('wireless observation unavailable, abort client',flush=True)
    p.kill();return
   if now-last>25 or now-start>240:
    print('timeout abort client',flush=True);p.kill();return
 t=threading.Thread(target=monitor,daemon=True);t.start()
 h=hashlib.sha256()
 try:
  while count<n:
   m=min(n-count,unit)
   if direction=='OUT':
    data=rng.randbytes(m).translate(bytes.maketrans(bytes([10,13,26]),b'ABC'))
    h.update(data)
    if p.stdin.write(data)!=m:raise IOError('short write')
   else:
    data=p.stdout.read(m)
    if len(data)!=m:raise IOError(f'short read at {count+len(data)} of {n}')
    h.update(data)
   count+=m
   now=time.monotonic();longest=max(longest,now-last);last=now
  if direction=='OUT':
   p.stdin.close()
   reply=p.stdout.read().split()
   if len(reply)!=2 or reply[1]!=b'-':raise IOError('missing or malformed device digest')
   expected=reply[0].decode()
  else:
   if p.stdout.read(1):raise IOError('extra payload bytes')
   expected_hash=hashlib.sha256()
   for i in range(0,n,unit):expected_hash.update(chunk[:min(unit,n-i)])
   expected=expected_hash.hexdigest()
  if p.wait(timeout=10)!=0:raise IOError('adb client error')
  assert expected==h.hexdigest(), (expected,h.hexdigest())
  print('PASS',direction,count,h.hexdigest(),round(count/unit/(last-start),2),'MiB/s, max host MiB interval',round(longest,4),'s',flush=True)
 except Exception as error:
  print('FAIL',time.time_ns(),round(time.monotonic(),3),direction,count,'complete bytes',type(error).__name__,str(error) if type(error) is OSError else '', flush=True)
  raise
 finally:
  done.set();t.join(10)
  if p.poll() is None:p.kill();p.wait()
 obs();check()
if __name__=='__main__':
 for d in ('OUT','IN'):run(d)




