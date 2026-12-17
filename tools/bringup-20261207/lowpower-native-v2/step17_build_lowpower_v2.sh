#!/usr/bin/env bash
set -euo pipefail

export PATH="/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin:/usr/bin:/bin:/usr/sbin:/sbin"
BUILD="/var/tmp/tb371fc-sync-full-build"
KSRC="$BUILD/src"
KOUT="$BUILD/out"
SCRATCH="/mnt/c/Users/<HOSTUSER>/.gemini/antigravity/brain/b627741f-03c8-4bcf-be59-1dbb7a492eb0/scratch"
WDIR="/var/tmp/tb371fc-lowpower-v1"
rm -rf "$WDIR"
mkdir -p "$WDIR"

echo "=== 1. Remove 2s debug TB371FC_HB timer from dpu_kms.c and incrementally rebuild Image.gz ==="
python3 - "$KSRC/drivers/gpu/drm/msm/disp/dpu1/dpu_kms.c" <<'PY'
import sys
p = sys.argv[1]
s = open(p).read()
old = '''\ttimer_setup(&tb371fc_hb_timer, tb371fc_hb_cb, 0);
\tmod_timer(&tb371fc_hb_timer, jiffies + msecs_to_jiffies(2000));'''
new = '''\t/* TB371FC_HB 2s debug timer disabled for native low-power idle */'''
if old in s:
    s = s.replace(old, new, 1)
    # Mark unused helper __maybe_unused to keep -Wall clean
    s = s.replace('static void tb371fc_hb_cb(', 'static __maybe_unused void tb371fc_hb_cb(', 1)
    s = s.replace('static struct timer_list tb371fc_hb_timer;', 'static __maybe_unused struct timer_list tb371fc_hb_timer;', 1)
    open(p, 'w').write(s)
    print("Disabled TB371FC_HB timer in dpu_kms.c")
else:
    print("TB371FC_HB timer already disabled")
PY
make -C "$KSRC" O="$KOUT" ARCH=arm64 LLVM=1 LLVM_IAS=1 -j"$(nproc)" Image.gz

echo "=== 2. Stage clean vendor-overlay-tree with SELinux file_contexts ==="
cp -a "$BUILD/vendor-overlay-tree" "$WDIR/vendor-overlay-tree"
VO="$WDIR/vendor-overlay-tree"
BM="$VO/etc/tb371fc-boot-media"

# Install AF + Torch camera HAL and GT9772 AF driver
cp -a "$SCRATCH/camera-af-torch.qcom.so" "$BM/camera.so"
chmod 0644 "$BM/camera.so"
cp -a "$SCRATCH/tb371fc_gt9772.ko" "$BM/tb371fc_gt9772.ko"
llvm-strip --strip-debug "$BM/tb371fc_gt9772.ko"
chmod 0644 "$BM/tb371fc_gt9772.ko"

# Install tb371fc-km64-hmac-init binary
cp -a "$SCRATCH/tb371fc_km64_hmac_init" "$VO/bin/tb371fc-km64-hmac-init"
chmod 0755 "$VO/bin/tb371fc-km64-hmac-init"

# Mask crash-looping time_daemon and 3s diag beacon rc
: > "$VO/etc/init/init.time_daemon.rc"
chmod 0644 "$VO/etc/init/init.time_daemon.rc"
: > "$VO/etc/init/tb371fc-diag-beacon.rc"
chmod 0644 "$VO/etc/init/tb371fc-diag-beacon.rc"

# Add native ueventd rule for tb371fc_torch_sync
if ! grep -q 'tb371fc_torch_sync' "$VO/etc/ueventd.rc"; then
    printf '\n# TB371FC torch synchronous hardware endpoint\n/sys/devices/platform/soc@0/c440000.spmi/spmi-0/0-05/c440000.spmi:pmic@5:led-controller@d300 tb371fc_torch_sync 0660 cameraserver camera\n' >> "$VO/etc/ueventd.rc"
fi

# Proper persistent init services for qseecomd, gatekeeper, and fps_hal (fixes oneshot cgroup kill!)
cat > "$VO/etc/init/android.hardware.biometrics.fingerprint@2.1-service.rc" <<'FPRC'
service tb371fc_qseecomd /vendor/bin/qseecomd
    class core
    user root
    group root system drmrpc
    disabled

service vendor.fps_hal /vendor/bin/hw/android.hardware.biometrics.fingerprint@2.1-service
    class late_start
    user system
    group system input uhid
    disabled

service vendor.gatekeeper-1-0 /vendor/bin/hw/android.hardware.gatekeeper@1.0-service-qti
    class hal
    user system
    group system
    disabled
FPRC
chmod 0644 "$VO/etc/init/android.hardware.biometrics.fingerprint@2.1-service.rc"

# Patch start.sh: GT9772 AF, torch perms, disable debug ftrace instances, start persistent tb371fc_qseecomd
python3 - "$BM/start.sh" <<'PY'
import sys
p = sys.argv[1]
s = open(p).read()

t1 = 'case "$(readlink /sys/bus/i2c/devices/20-0010/driver)" in */drivers/s5k4h7) ;; *) return 1 ;; esac'
r1 = t1 + '''
 if ! grep -q '^tb371fc_gt9772 ' /proc/modules; then
   timeout 9 insmod "$D/tb371fc_gt9772.ko" armed=1 stage=2 read_only=0 || log "GT9772_LOAD_WARN"
 fi
 for d in /sys/class/video4linux/*; do
   if [ "$(cat "$d/name" 2>/dev/null)" = "tb371fc-rear-gt9772" ]; then
     chown root:camera "/dev/$(basename "$d")"; chmod 0660 "/dev/$(basename "$d")"
   fi
 done
 if [ -e /sys/class/leds/white:torch/device/tb371fc_torch_sync ]; then
   chown cameraserver:camera /sys/class/leds/white:torch/device/tb371fc_torch_sync
   chmod 0660 /sys/class/leds/white:torch/device/tb371fc_torch_sync
 fi'''
assert t1 in s
s = s.replace(t1, r1, 1)

t2 = '[ "$(id -u)" = 0 ] || exit 1'
r2 = '''lowpower_cleanup(){
 # Disable leftover debug ftrace instances to avoid idle ring-buffer & CPU overhead
 for inst in /sys/kernel/tracing/instances/*; do
   [ -w "$inst/tracing_on" ] && echo 0 > "$inst/tracing_on" 2>/dev/null || :
 done
 [ -w /sys/kernel/tracing/tracing_on ] && echo 0 > /sys/kernel/tracing/tracing_on 2>/dev/null || :
 # Stop crash-looping time_daemon if started from init.qcom.rc
 setprop ctl.stop time_daemon 2>/dev/null || :
}

fp_gatekeeper(){
 mkdir -p /data/vendor/tzstorage
 chmod 0770 /data/vendor/tzstorage
 chown system:system /data/vendor/tzstorage
 chmod 0666 /dev/sg* 2>/dev/null || :
 setprop vendor.gatekeeper.disable_spu true
 if ! pidof qseecomd >/dev/null 2>&1; then
   if [ -d /dev/block/bootdevice ] && [ ! -L /dev/block/bootdevice ]; then
     mv /dev/block/bootdevice /dev/block/bootdevice.frp_bak 2>/dev/null || :
   fi
   ln -sfn /dev/block/platform/soc@0/1d84000.ufshc /dev/block/bootdevice
   setprop ctl.start tb371fc_qseecomd || :
   sleep 2
   if [ -d /dev/block/bootdevice.frp_bak ]; then
     rm -f /dev/block/bootdevice
     mv /dev/block/bootdevice.frp_bak /dev/block/bootdevice
   fi
 fi
 if [ "$(getprop vendor.sys.listeners.registered)" != "true" ]; then
   setprop vendor.sys.listeners.registered true
 fi
 LD_LIBRARY_PATH=/system/lib64:/vendor/lib64:/apex/com.android.vndk.v30/lib64 /vendor/bin/tb371fc-km64-hmac-init >/dev/tb371fc-hmac.log 2>&1
 log "FP_HMAC_RC=$?"
 setprop ctl.start vendor.gatekeeper-1-0 || :
 setprop ctl.start vendor.fps_hal || :
}

''' + t2
assert t2 in s
s = s.replace(t2, r2, 1)

t3 = '''if [ "$a" = 0 ] && [ "$c" = 0 ]; then
 release_boot_deadline || { log DEADLINE_NOT_RELEASED; exit 1; }
fi'''
r3 = t3 + '\n(lowpower_cleanup) || :\n(fp_gatekeeper) || log "FP_GK_WARN=$?"'
assert t3 in s
s = s.replace(t3, r3, 1)

open(p, 'w').write(s)
print("Patched start.sh cleanly")
PY
chmod 0755 "$BM/start.sh"

(cd "$BM" && sha256sum $(ls -1 | grep -v '^SHA256SUMS$' | grep -v '^start\.sh$' | sort) > SHA256SUMS)

echo "=== 3. Build SELinux-labeled vendor-overlay.erofs ==="
cp "$SCRATCH/vendor_file_contexts" "$WDIR/vendor_fc"
cat >> "$WDIR/vendor_fc" <<'FCEOF'
/vendor/etc/tb371fc-boot-media(/.*)?   u:object_r:vendor_configs_file:s0
/vendor/bin/tb371fc-km64-hmac-init     u:object_r:vendor_file:s0
/vendor/bin/tb371fc-autoconfig\.sh     u:object_r:vendor_file:s0
/vendor/bin/tb371fc-hall-lid           u:object_r:vendor_file:s0
/vendor/bin/hexagonrpcd                u:object_r:vendor_file:s0
FCEOF
mkfs.erofs -zlz4hc --mount-point=/vendor --file-contexts="$WDIR/vendor_fc" "$WDIR/vendor-overlay.erofs" "$VO" >/dev/null
ls -lh "$WDIR/vendor-overlay.erofs"

echo "=== 4. Stage ramdisk-tree (disable 5s diag beacon + add icc-bwmon & qcom_stats) ==="
cp -a "$BUILD/ramdisk-tree" "$WDIR/ramdisk-tree"
R="$WDIR/ramdisk-tree"
SUB="$R/bin/tb371fc-subsys"
cp -a "$WDIR/vendor-overlay.erofs" "$R/bin/vendor-overlay.erofs"

# Disable 5s los23-diag-beacon.sh fork+exec storm in ramdisk init
python3 - "$R/init" <<'PY'
import sys
p = sys.argv[1]
s = open(p).read()
old = 'if [ -x /bin/los23-diag-beacon.sh ]; then'
new = 'if false && [ -x /bin/los23-diag-beacon.sh ]; then'
assert old in s, "beacon block not found in ramdisk init"
s = s.replace(old, new, 1)
open(p, 'w').write(s)
print("Disabled 5s los23-diag-beacon.sh in ramdisk init")
PY

# Install all verified OOT + PM modules
cp -a "$SCRATCH/i2c-hid.ko" "$SUB/i2c-hid.ko"
cp -a "$SCRATCH/i2c-hid-of.ko" "$SUB/i2c-hid-of.ko"
cp -a "$SCRATCH/qcom_pmic_tcpm.ko" "$SUB/qcom_pmic_tcpm.ko"
cp -a "$SCRATCH/tb371fc_pmic2_pd.ko" "$SUB/tb371fc_pmic2_pd.ko"
cp -a "$SCRATCH/tb371fc_torch.ko" "$SUB/tb371fc_torch.ko"
cp -a "$SCRATCH/sg.ko" "$SUB/sg.ko"
cp -a "$KOUT/drivers/soc/qcom/qcom_stats.ko" "$SUB/qcom_stats.ko"
cp -a "$KOUT/drivers/soc/qcom/icc-bwmon.ko" "$SUB/icc-bwmon.ko"
cp -a /var/tmp/tb371fc-charge-build/tb371fc_charge_report.ko "$SUB/tb371fc_charge_report.ko"
cp -a "$BUILD/oot/qseecom/tb371fc_qseecom_compat.ko" "$SUB/tb371fc_qseecom_compat.ko"
cp -a "$BUILD/oot/goodix_fp/tb371fc_goodix_fp.ko" "$SUB/tb371fc_goodix_fp.ko"

for m in i2c-hid.ko i2c-hid-of.ko qcom_pmic_tcpm.ko tb371fc_pmic2_pd.ko tb371fc_torch.ko sg.ko qcom_stats.ko icc-bwmon.ko tb371fc_charge_report.ko tb371fc_qseecom_compat.ko tb371fc_goodix_fp.ko; do
    llvm-strip --strip-debug "$SUB/$m"
    chown 0:0 "$SUB/$m"
    chmod 0644 "$SUB/$m"
    if ! grep -qx "$m" "$SUB/modules.load"; then
        echo "$m" >> "$SUB/modules.load"
    fi
done

echo "=== 5. Full vermagic + symvers CRC audit ==="
python3 - "$KOUT/Module.symvers" "$(cat "$KOUT/include/config/kernel.release")" "$R" "$VO" <<'AUDITPY'
import pathlib, struct, subprocess, sys

symvers_path, expected_rel = pathlib.Path(sys.argv[1]), sys.argv[2]
sym = {}
for line in symvers_path.read_text().splitlines():
    p = line.split()
    if len(p) >= 2:
        sym[p[1]] = int(p[0], 16)
for extra in ('/var/tmp/tb371fc-sync-full-build/oot/tfa/Module.symvers',
              '/var/tmp/tb371fc-sync-full-build/oot/i2c-hid/Module.symvers'):
    ep = pathlib.Path(extra)
    if ep.exists():
        for line in ep.read_text().splitlines():
            p = line.split()
            if len(p) >= 2:
                sym[p[1]] = int(p[0], 16)

def read_versions(data: bytes):
    e_shoff = struct.unpack_from('<Q', data, 40)[0]
    e_shentsize, e_shnum, e_shstrndx = struct.unpack_from('<HHH', data, 58)
    shdrs = [struct.unpack_from('<IIQQQQIIQQ', data, e_shoff + i * e_shentsize) for i in range(e_shnum)]
    shstr = data[shdrs[e_shstrndx][4]:shdrs[e_shstrndx][4] + shdrs[e_shstrndx][5]]
    for sh in shdrs:
        end = shstr.index(b'\x00', sh[0])
        if shstr[sh[0]:end] == b'__versions':
            sec = data[sh[4]:sh[4] + sh[5]]
            out = []
            for off in range(0, len(sec), 64):
                crc = struct.unpack_from('<Q', sec, off)[0] & 0xffffffff
                sname = sec[off + 8:off + 64].split(b'\x00', 1)[0].decode('ascii', 'ignore')
                if sname:
                    out.append((sname, crc))
            return out
    return []

checked = 0
bad = []
for root in sys.argv[3:]:
    for ko in sorted(pathlib.Path(root).rglob('*.ko')):
        checked += 1
        vm = subprocess.check_output(['modinfo', '-F', 'vermagic', str(ko)], text=True).strip()
        if not vm.startswith(expected_rel + ' '):
            bad.append(('vermagic', str(ko), vm))
        for sname, crc in read_versions(ko.read_bytes()):
            if sname == 'module_layout':
                continue
            if sname not in sym:
                bad.append(('missing', str(ko), sname))
            elif sym[sname] != crc:
                bad.append(('crc', str(ko), sname, hex(crc), hex(sym[sname])))
print(f"TEST_MODULE_AUDIT checked={checked} issues={len(bad)}")
assert not bad, bad[:5]
AUDITPY

echo "=== 6. Pack boot_a-tb371fc-a16-lowpower-v2.img ==="
(cd "$R" && find . -mindepth 1 | sed 's|^\./||' | sort | cpio --quiet -o -H newc | gzip -n -9 > "$WDIR/ramdisk-lp2.cpio.gz")
python3 - "$KOUT/arch/arm64/boot/Image.gz" "$WDIR/ramdisk-lp2.cpio.gz" "/var/tmp/tb371fc-fp2-test/prev_unpack/dtb" "$WDIR/boot_a-tb371fc-a16-lowpower-v2.img" <<'BOOTPY'
import gzip, hashlib, pathlib, shutil, struct, sys

k_path, r_path, dt_path, out_path = map(pathlib.Path, sys.argv[1:])
orig_hdr = bytearray(pathlib.Path('/mnt/d/capture/TB371FC-20261206-UNIFIED-FULL/boot_a-unified-full.img').read_bytes()[:4096])

def bootid(k, r, dt):
    h = hashlib.sha1()
    for x in (k, r, b'', b'', dt):
        h.update(x)
        h.update(struct.pack('<I', len(x)))
    return h.digest()

k = k_path.read_bytes()
r = r_path.read_bytes()
dt = dt_path.read_bytes()
assert b'6.18.65-tb371fc-android16-firststage' in gzip.decompress(k)

struct.pack_into('<I', orig_hdr, 8, len(k))
struct.pack_into('<I', orig_hdr, 16, len(r))
struct.pack_into('<I', orig_hdr, 1648, len(dt))
orig_hdr[576:596] = bootid(k, r, dt)

pad = lambda x: x + b'\x00' * ((-len(x)) % 4096)
unpadded = bytes(orig_hdr) + pad(k) + pad(r) + pad(dt)
limit = 96 * 1024 * 1024
print(f"LP1_BOOT_A raw_bytes={len(unpadded)} ({len(unpadded)/1024/1024:.2f} MiB) limit={limit}")
assert len(unpadded) <= limit
data = unpadded + b'\x00' * (limit - len(unpadded))
out_path.write_bytes(data)

dst_dir = pathlib.Path('/mnt/d/capture/TB371FC-20261207-LOWPOWER')
dst_dir.mkdir(parents=True, exist_ok=True)
shutil.copy2(out_path, dst_dir / 'boot_a-tb371fc-a16-lowpower-v2.img')
print("COPIED_TO_WINDOWS:", dst_dir / 'boot_a-tb371fc-a16-lowpower-v2.img')
BOOTPY
sha256sum /mnt/d/capture/TB371FC-20261207-LOWPOWER/boot_a-tb371fc-a16-lowpower-v2.img
