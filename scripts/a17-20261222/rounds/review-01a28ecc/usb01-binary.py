"""Host read-path check via standard Android SDK binary command. No device file creation."""
import hashlib,subprocess as sp,sys
serial=sys.argv[1]
for client in sys.argv[2:]:
 def run(*args):return sp.check_output([client,'-s',serial,*args],timeout=12)
 expected=run('shell','sha256sum','/proc/config.gz').split()[0].decode()
 if len(expected)!=64:raise ValueError('empty digest')
 for operation in [('exec-out',),('shell','-T','-x'),('shell','-T')]:
  result=run(*operation,'cat','/proc/config.gz')
  print(operation,len(result),'sha256 match',hashlib.sha256(result).hexdigest()==expected)
