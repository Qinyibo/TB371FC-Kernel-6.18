from pathlib import Path
import os,stat,hashlib,sys
def tree(root):
 d=Path(root);files={}
 for p in [d,*d.rglob('*')]:
  s=p.lstat()
  tags={k:os.getxattr(p,k,follow_symlinks=False) for k in os.listxattr(p,follow_symlinks=False)}
  data=hashlib.sha256(p.read_bytes()).hexdigest() if stat.S_ISREG(s.st_mode) else os.readlink(p) if p.is_symlink() else None
  files[p.relative_to(d).as_posix()]=(oct(s.st_mode),s.st_uid,s.st_gid,s.st_nlink,s.st_mtime_ns,tags,data)
 return files
if __name__=='__main__':
 a,b=map(tree,sys.argv[1:3])
 assert set(a)==set(b) and len(a)==696,'inventory'
 delta=[p for p in a if a[p]!=b[p]]
 labels=[p for p in b if not b[p][5].get('security.selinux',b'').startswith(b'u:object_r:') or b'unlabeled' in b[p][5].get('security.selinux',b'')]
 print('entries',len(b),'bad labels',len(labels),'diffs',len(delta))
 for p in delta[:9]:
  print(p,[(i,x,y) for i,(x,y) in enumerate(zip(a[p],b[p])) if x!=y][:2])
 if sys.argv[3:] and sys.argv[3]!='audit':
  assert not labels and len(delta)==len(sys.argv[3:]) and set(delta)==set(sys.argv[3:])
  assert all(a[p][:-1]==b[p][:-1] for p in delta)
  print('PASS all content outside allowlist, every label and all metadata unchanged')
