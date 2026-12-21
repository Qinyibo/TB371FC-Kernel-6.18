#!/bin/sh
set -eu
APK=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/sysui-joint/SystemUI-joint.apk
REF=/mnt/e/TB371FC-Repair-1219/live-1221-fc-r5/shade47/apk-aligned.json
python3 - "$APK" "$REF" <<'PY'
import hashlib, json, sys, zipfile
apk, ref = sys.argv[1], json.load(open(sys.argv[2]))['actual']
def h(b): return hashlib.sha256(b).hexdigest()
with zipfile.ZipFile(apk) as z:
    man = h(z.read('AndroidManifest.xml'))
    res = h(z.read('resources.arsc'))
    dex = {i.filename: h(z.read(i.filename)) for i in z.infolist() if i.filename.endswith('.dex')}
    res_tbl = h('\n'.join(f'{i.filename}:{i.file_size}:{i.CRC:08x}' for i in sorted(z.infolist(), key=lambda x: x.filename) if i.filename.startswith('res/')).encode())
    print('length:', len(open(apk, 'rb').read()), 'ref:', ref['length'])
    print('sha256:', h(open(apk, 'rb').read()))
    print('manifest_match:', man == ref['manifest'], man)
    print('resources_match:', res == ref['resources'], res)
    print('dex_diff_expected:', dex != ref['dex'], dex)
    print('resFileTable_ref:', ref['resFileTable'], 'mine_fmt_note: checking raw hashes')
    # Check native libs
    nat = [i.filename for i in z.infolist() if i.filename.startswith('lib/')]
    print('native:', nat)
PY
# Also check exact V3 cert and resourceCount inside chroot (read-only mount)
U=/var/tmp/role47-01a293b9/ubuntu
tmp=$(mktemp -d)
trap 'umount "$tmp/in" 2>/dev/null || true; umount "$U/tmp/sysui_chk_$$" 2>/dev/null || true; rmdir "$U/tmp/sysui_chk_$$" 2>/dev/null || true; rm -rf "$tmp"' EXIT
cp "$APK" "$tmp/SystemUI-joint.apk"
mkdir -p "$U/tmp/sysui_chk_$$"
mount --bind "$tmp" "$U/tmp/sysui_chk_$$"
chroot "$U" /bin/sh -eu -c "
  A=/tmp/sysui_chk_$$/SystemUI-joint.apk
  /work/out/host/linux-x86/bin/aapt2 dump badging \"\$A\" | grep -E '^(package:|uses-library)'
  echo \"RES_COUNT=\$(/work/out/host/linux-x86/bin/aapt2 dump resources \"\$A\" | grep -c '^    resource 0x' || true)\"
  echo \"V3_CHECK:\"
  JAVA=/work/prebuilts/jdk/jdk21/linux-x86/bin/java
  export LD_LIBRARY_PATH=/work/prebuilts/jdk/jdk21/linux-x86/lib:/work/prebuilts/jdk/jdk21/linux-x86/lib/jli
  APKSIGNER=\$(find /work/prebuilts/sdk/tools /work/out/host/linux-x86 -name apksigner.jar 2>/dev/null | head -n 1 || true)
  if [ -n \"\$APKSIGNER\" ]; then
    \"\$JAVA\" -jar \"\$APKSIGNER\" verify --print-certs --verbose \"\$A\" | grep -iE 'Verified using v|certificate SHA-256'
  fi
  /work/out/host/linux-x86/bin/aapt2 dump xmltree \"\$A\" --file AndroidManifest.xml | grep -E 'sharedUserId|persistent' | head -n 6
"
