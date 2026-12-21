"""Compile-only verification with Android's installed secilc, on private tmpfs. Never load the output."""
from gate10 import *
import secrets
u,w=live.dual()
identity_check(u,w)
delta=(V/'gadget.cil').read_bytes()
chk(len(delta.splitlines())==6,'unexpected delta')
chk(root(u,'cat /sys/fs/selinux/policyvers')=='35','policyvers')
chk(root(u,'cat /vendor/etc/selinux/plat_sepolicy_vers.txt')=='202704','sepolicy API')
chk(root(u,'grep -m1 " /dev tmpfs " /proc/mounts').startswith('tmpfs /dev tmpfs '),'tmpfs')
a='/system/etc/selinux'
b='/system_ext/etc/selinux'
c='/product/etc/selinux'
d='/vendor/etc/selinux'
files=[a+'/plat_sepolicy.cil',a+'/mapping/202704.cil',a+'/plat_sepolicy_genfs_202704.cil',b+'/system_ext_sepolicy.cil',b+'/mapping/202704.cil',c+'/product_sepolicy.cil',c+'/mapping/202704.cil',d+'/plat_pub_versioned.cil']
td='/dev/tb35-'+secrets.token_hex(5)
root(u,'mkdir -m 700 '+td)
try:
 cmd='cd '+td+'; cat '+d+'/vendor_sepolicy.cil > orig.cil; cp orig.cil new.cil; printf "\\n" >> new.cil; cat >> new.cil <<EOF\n'+delta.decode()+'\nEOF'
 root(u,cmd)
 for name in ('orig','new'):
  cmd='cd '+td+'; /system/bin/secilc -m -M true -G -c 35 -o '+name+'.bin -f /dev/null '+ ' '.join(files)+' '+name+'.cil; sha256sum '+name+'.cil '+name+'.bin'
  r=sp.run([live.adb,'-t',u,'shell',"su 0 sh -c 'set -e; "+cmd+"'"],capture_output=True,timeout=35)
  if r.returncode:print((r.stdout+r.stderr).decode(errors='replace')[:1024]);raise SystemExit(2)
  print(r.stdout.decode().strip())
 print('PASS secilc compiled both without loading or disabling neverallow')
finally:
 root(u,'cd '+td+'; rm -f orig.cil orig.bin new.cil new.bin; cd /; rmdir '+td)
