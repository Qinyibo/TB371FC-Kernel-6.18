from pathlib import Path
import hashlib,difflib,shutil
w=Path(__file__).parent
a=Path('drivers/net/wireless/ath/ath11k')
def dep(path,old,new,name):
    dst=w/'new'/path;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(new.encode())
    f=w/name
    f.write_bytes(''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),'a/'+path.as_posix(),'b/'+path.as_posix())).encode())
    print(f.name,hashlib.sha256(new.encode()).hexdigest())
def replace(s,a,b,n=1):
    assert s.count(a)==n,a
    return s.replace(a,b)
p=a/'core.c'
old=(w/'base/src'/p).read_text()
assert hashlib.sha256(old.encode()).hexdigest()=='4b2a4b3ea20ee488654467295c564302ebce9c841079c610f5e2178f86a569a7'
s=old
for mark,fn in [('err_thermal_unregister:', 'ath11k_thermal_unregister'),('err_mac_unregister:', 'ath11k_mac_unregister'),('err_pdev_debug:', 'ath11k_debugfs_pdev_destroy'),('err_mac_destroy:', 'ath11k_mac_destroy'),('err_core_stop:\n\tath11k_core_stop(ab);','ath11k_mac_destroy')]:
    c='\n\t'+fn+'(ab);'
    s=replace(s,mark+c,mark+'\n\tif (!test_bit(ATH11K_FLAG_REGISTERED, &ab->dev_flags))\n\t'+c[1:])
s=replace(s,'\tath11k_hif_ce_irq_disable(ab);\n\tath11k_thermal_unregister(ab);\n\tath11k_dp_pdev_free(ab);','\tath11k_hif_ce_irq_disable(ab);\n\tath11k_dp_pdev_free(ab);')
dep(p,old,s,'0000-retain-wr01.patch')
