import lzma, hashlib, pathlib, subprocess, sys, re
from pathlib import Path
pkgs={}
for repo in ["main","universe"]:
    src=Path(repo+".xz")
    raw=src.read_bytes()
    assert hashlib.sha256(raw).hexdigest()+" " in Path("InRelease").read_text()
    for p in lzma.decompress(raw).decode().split("\n\n"):
        if p.split("\n")[0][9:] in sys.argv[1:]:
            obj=dict(re.findall(r'^([A-Za-z0-9-]+): (.+)$',p,re.M))
            pkgs[obj["Package"]]=obj
for name in sys.argv[1:]:
    if name not in pkgs:
        print(name,"missing")
        continue
    info=pkgs[name]
    print(name,info["Version"],info["Size"],info["Filename"],info.get("Depends",""),flush=True)
    if Path("download").exists():
        dest=Path("download",name+".deb")
        if not dest.exists():
            subprocess.run(["curl.exe","--max-time","65","-fsSL","https://archive.ubuntu.com/ubuntu/"+info["Filename"],"-o",str(dest)],check=True)
        assert hashlib.sha256(dest.read_bytes()).hexdigest()==info["SHA256"]
        print(info["SHA256"],dest,flush=True)
