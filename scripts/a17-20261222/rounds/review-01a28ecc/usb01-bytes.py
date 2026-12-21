"""Safe 64-KiB in-memory test. argv: authorized wired serial, current adb.exe, comparison adb.exe."""
import hashlib,subprocess as sp,sys,random
serial=sys.argv[1]
data=random.Random(371).randbytes(65536)
alphabet=bytes(range(256))*256
for client in sys.argv[2:]:
 version=sp.check_output([client,'version']).splitlines()
 assert b'1.0.41' in version[0]
 print(version[1].decode())
 for payload in (data,alphabet):
  expected=hashlib.sha256(payload).hexdigest()
  args=[client,'-s',serial,'shell','-T','-e','none']
  def remote(cmd):
   s=sp.run(args+[cmd],input=payload,capture_output=True,timeout=15)
   if s.returncode or s.stderr:raise RuntimeError('transport or device error')
   return s.stdout
  digest=remote('sha256sum').split()[0].decode()
  echo=remote('head -c 65536')
  prefix=payload.split(b'\x1a')[0]
  print('out',digest==expected,'echo',echo==payload,'host_bytes',len(payload),'echo_bytes',len(echo),'first_control_z',len(prefix),'matches_prefix_hash',digest==hashlib.sha256(prefix).hexdigest(),'matches_CRLF_prefix',echo==prefix.replace(b'\n',b'\r\n'))
  print('first mismatch',next((i for i,(a,b) in enumerate(zip(payload,echo)) if a!=b),None))
