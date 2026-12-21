"""One-off, owner-approved repair of the two rear size keys only. Requires a cold application."""
from pathlib import Path
import re,sys,shlex,json,hashlib
d=Path(__file__).resolve().parent
sys.path.insert(0,str(d.parent.parent/'build-01a291a2-r2'))
from live10 import dual,identity,check,sh
from fbguard import trusted
a=sys.argv[1:];check(a in (['check'],['refresh-rear'],['restore-old']),"mode")
u,w=dual(); sig=identity(u)
check(trusted(sig[1],json.loads((d.parent.parent/'build-01a291a2-r2'/'.local-10A.json').read_text())),"identity")
check(hashlib.sha256('|'.join(sig[:3]+sig[-1:]).encode()).hexdigest()==json.loads((d.parent.parent/'build-01a291a2-r2'/'.field.json').read_text())['token'],"unexpected boot")
caps=sh(u,'dumpsys media.camera | grep -m1 -A17 "android.scaler.availableStreamConfigurations"')
sizes=[[x,y] for fmt,x,y in re.findall(r'\[(3[35]) (\d+) (\d+) OUTPUT ',caps) if fmt=='33']
yuv=[[x,y] for fmt,x,y in re.findall(r'\[(3[35]) (\d+) (\d+) OUTPUT ',caps) if fmt=='35']
target=','.join(k for row in sizes for k in row)
old='1600,1200,1280,960,1280,720,816,612,640,480'
check(target=='3264,2448,'+old and sizes==yuv,"unexpected actual outputs")
print("Trusted A, USB+TLS, rear JPEG and YUV match:",target,flush=True)
v0,v1,s0,s1=old,target,"1600x1200","3264x2448"
if a==['restore-old']:v0,v1,s0,s1=v1,v0,s1,s0
script=r'''
set -eu
pkg=com.android.camera2
dir=/data/user/0/$pkg/shared_prefs
f=$dir/com.android.camera2_preferences.xml
cold() {
 [ ! -L "$dir" ] && [ ! -L "$f" ] && [ -f "$f" ] && [ ! -e "$f.bak" ] || exit 41
 if pidof "$pkg" >/dev/null; then echo "Camera app active, no change";exit 42;fi
}
cold
uid=$(cmd package list packages -U "$pkg" | sed -n 's/^package:com\.android\.camera2 uid:\([0-9]*\)$/\1/p')
[ -n "$uid" ] && [ "$uid" -ge 10000 ] && [ "$uid" -lt 20000 ] || exit 43
att=$(stat -c %u-%g-%a-%h "$f")
[ "$att" = "$uid-$uid-660-1" ] || exit 44
label=$(ls -Z "$f"|awk '{print $1}')
case "$label" in u:object_r:app_data_file:s0:c*) ;; *) exit 45;;esac
k='CachedSupportedPictureSizes_Sizes_Camera0'
b='pref_camera_picturesize_back_key'
checktwo(){
 [ "$(grep -cF "name=\"$k\"" "$1")" = 1 ] &&
 [ "$(grep -cF "name=\"$b\"" "$1")" = 1 ] &&
 [ "$(grep -cF "<string name=\"$k\">$2</string>" "$1")" = 1 ] &&
 [ "$(grep -cF "<string name=\"$b\">$3</string>" "$1")" = 1 ]
}
checktwo "$f" @V0@ @S0@ || exit 46
echo "Cold Camera2. Two expected entries. Matching package UID, DAC, SELinux."
if [ @DO@ = check ];then exit 0;fi
editkeys(){
 sed -e "s#<string name=\"$k\">$2</string>#<string name=\"$k\">$3</string>#" \
     -e "s#<string name=\"$b\">$4</string>#<string name=\"$b\">$5</string>#" "$1"
}
before=$(sha256sum "$f")
umask 077
tmp=$(mktemp "$dir/.rearSize.XXXXXXXX") || exit 47
trap 'if [ -n "$tmp" ];then rm -f "$tmp";fi' EXIT
editkeys "$f" @V0@ @V1@ @S0@ @S1@ > "$tmp"
checktwo "$tmp" @V1@ @S1@ || exit 48
editkeys "$tmp" @V1@ @V0@ @S1@ @S0@ | cmp -s - "$f" || exit 49
chown "$uid:$uid" "$tmp"
chmod 660 "$tmp"
if [ "$(ls -Z "$tmp"|awk '{print $1}')" != "$label" ]; then chcon "$label" "$tmp";fi
[ "$(stat -c %u-%g-%a-%h "$tmp")" = "$att" ] && [ "$(ls -Z "$tmp"|awk '{print $1}')" = "$label" ] || exit 50
cold
[ "$before" = "$(sha256sum "$f")" ] || exit 51
mv -f "$tmp" "$f"
tmp=
checktwo "$f" @V1@ @S1@ || exit 52
[ "$(stat -c %u-%g-%a-%h "$f")" = "$att" ] && [ "$(ls -Z "$f"|awk '{print $1}')" = "$label" ] || exit 53
echo "PASS rear @S0@ -> @S1@. Two entries only. Inverse cmp verified. Cold atomic update, DAC and SELinux retained."
'''.replace('@V0@',v0).replace('@V1@',v1).replace('@S0@',s0).replace('@S1@',s1).replace('@DO@',a[0])
print(sh(u,"su 0 sh -c "+shlex.quote(script)))
