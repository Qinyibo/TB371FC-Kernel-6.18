from pathlib import Path
import subprocess,time,hashlib
run=Path(__file__).parent
fastboot=Path('/Users/<HOSTUSER>/Documents/Codex/TB371FC-ColorOS14-Port/tools/fastboot');adb=fastboot.with_name('adb')
backup=Path('artifacts/2026-11-25/inputs/recovery-a-full-rollback.img')
expected_hash='2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7'
assert backup.stat().st_size==104857600 and hashlib.sha256(backup.read_bytes()).hexdigest()==expected_hash
while True:
 p=subprocess.run([fastboot,'devices'],capture_output=True,timeout=5)
 if b'HA1YBASN' in p.stdout:break
 time.sleep(1)
checks={'product':'spinel','serialno':'HA1YBASN','current-slot':'a','is-userspace':'no','unlocked':'yes','partition-size:recovery_a':'0x6400000'}
record=''
for k,v in checks.items():
 p=subprocess.run([fastboot,'-s','HA1YBASN','getvar',k],capture_output=True,text=True,timeout=5);out=p.stdout+p.stderr
 assert p.returncode==0 and any(x.replace(' ','')==f'{k}:{v}' for x in out.splitlines()),out
 record+=out
(run/'preflight.txt').write_text(record)
for args,name in [(['flash','recovery_a',str(backup)],'flash.txt'),(['reboot','recovery'],'reboot-recovery.txt')]:
 p=subprocess.run([fastboot,'-s','HA1YBASN',*args],capture_output=True,timeout=30);(run/name).write_bytes(p.stdout+p.stderr);p.check_returncode();print((p.stdout+p.stderr).decode(),flush=True)
start=time.monotonic()
while time.monotonic()-start<65:
 p=subprocess.run([adb,'-s','HA1YBASN','shell','getprop ro.twrp.version; uname -r; getprop ro.boot.slot_suffix; sha256sum /dev/block/by-name/recovery_a'],capture_output=True,timeout=8)
 if p.returncode==0 and expected_hash.encode() in p.stdout:
  (run/'recovery-readback.txt').write_bytes(p.stdout+p.stderr);print(p.stdout.decode(),flush=True);break
 time.sleep(1)
else:raise RuntimeError('recovery readback not confirmed')
p=subprocess.run([adb,'-s','HA1YBASN','reboot'],capture_output=True,timeout=8);(run/'reboot-system.txt').write_bytes(p.stdout+p.stderr);p.check_returncode()
start=time.monotonic()
while time.monotonic()-start<100:
 p=subprocess.run([adb,'-s','HA1YBASN','shell','getprop sys.boot_completed; getprop ro.boot.slot_suffix; getprop ro.build.display.id'],capture_output=True,timeout=8)
 if p.returncode==0 and p.stdout.splitlines()[:1]==[b'1']:
  (run/'android-status.txt').write_bytes(p.stdout+p.stderr);print(p.stdout.decode(),flush=True);break
 time.sleep(2)
else:raise RuntimeError('Android boot completion not confirmed')
