#!/usr/bin/env bash
set -euo pipefail

export PATH="/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin:/usr/bin:/bin:/usr/sbin:/sbin"
BUILD="/var/tmp/tb371fc-sync-full-build"
KSRC="$BUILD/src"
KOUT="$BUILD/out"
SCRATCH="/mnt/c/Users/<HOSTUSER>/.gemini/antigravity/brain/b627741f-03c8-4bcf-be59-1dbb7a492eb0/scratch"
MESA_OUT="$SCRATCH/mesa-out"
WDIR="/var/tmp/tb371fc-smooth-v2"
rm -rf "$WDIR"
mkdir -p "$WDIR"

echo "=== 0. Patch panel-novatek-nt36523.c for 120Hz (preferred) + 60Hz + 144Hz & rebuild .ko ==="
PANEL_C="$KSRC/drivers/gpu/drm/panel/panel-novatek-nt36523.c"
if [ ! -f "${PANEL_C}.orig_60_144" ]; then
    cp -a "$PANEL_C" "${PANEL_C}.orig_60_144"
fi
cp -a "${PANEL_C}.orig_60_144" "$PANEL_C"

python3 - "$PANEL_C" <<'PANELPY'
import sys
p = sys.argv[1]
s = open(p).read()

old_modes = '''static const struct drm_display_mode tb371fc_modes[] = {
\t{
\t\t.clock = 858540,
\t\t.hdisplay = 2944,
\t\t.hsync_start = 3346,
\t\t.hsync_end = 3370,
\t\t.htotal = 3490,
\t\t.vdisplay = 1840,
\t\t.vsync_start = 3916,
\t\t.vsync_end = 3918,
\t\t.vtotal = 4100,
\t\t.width_mm = 274,
\t\t.height_mm = 171,
\t},
\t{
\t\t.clock = 1030248,
\t\t.hdisplay = 2944,
\t\t.hsync_start = 3346,
\t\t.hsync_end = 3370,
\t\t.htotal = 3490,
\t\t.vdisplay = 1840,
\t\t.vsync_start = 1866,
\t\t.vsync_end = 1868,
\t\t.vtotal = 2050,
\t\t.width_mm = 274,
\t\t.height_mm = 171,
\t},
};'''

new_modes = '''static const struct drm_display_mode tb371fc_modes[] = {
\t/* 144 Hz primary preferred mode (maximum smoothness for daily UI/apps) */
\t{
\t\t.clock = 1030248,
\t\t.hdisplay = 2944,
\t\t.hsync_start = 3346,
\t\t.hsync_end = 3370,
\t\t.htotal = 3490,
\t\t.vdisplay = 1840,
\t\t.vsync_start = 1866,
\t\t.vsync_end = 1868,
\t\t.vtotal = 2050,
\t\t.width_mm = 274,
\t\t.height_mm = 171,
\t},
\t/* 120 Hz compatibility tier (exact integer multiple for 30/60fps camera & 120/240Hz stylus) */
\t{
\t\t.clock = 858540,
\t\t.hdisplay = 2944,
\t\t.hsync_start = 3346,
\t\t.hsync_end = 3370,
\t\t.htotal = 3490,
\t\t.vdisplay = 1840,
\t\t.vsync_start = 1866,
\t\t.vsync_end = 1868,
\t\t.vtotal = 2050,
\t\t.width_mm = 274,
\t\t.height_mm = 171,
\t},
\t/* 60 Hz idle / ultra-low refresh power-saving tier (same 858.54 MHz pixel clock as 120 Hz) */
\t{
\t\t.clock = 858540,
\t\t.hdisplay = 2944,
\t\t.hsync_start = 3346,
\t\t.hsync_end = 3370,
\t\t.htotal = 3490,
\t\t.vdisplay = 1840,
\t\t.vsync_start = 3916,
\t\t.vsync_end = 3918,
\t\t.vtotal = 4100,
\t\t.width_mm = 274,
\t\t.height_mm = 171,
\t},
};'''

assert old_modes in s, "old_modes block not found!"
s = s.replace(old_modes, new_modes, 1)

old_boe = 'static const struct panel_desc tb371fc_boe_desc =\n\tTB371FC_DESC(tb371fc_boe_init_sequence, 2);'
new_boe = 'static const struct panel_desc tb371fc_boe_desc =\n\tTB371FC_DESC(tb371fc_boe_init_sequence, ARRAY_SIZE(tb371fc_modes));'
assert old_boe in s, "old_boe block not found!"
s = s.replace(old_boe, new_boe, 1)

open(p, 'w').write(s)
print("Patched panel-novatek-nt36523.c for 120Hz/60Hz/144Hz")
PANELPY

make -C "$KSRC" O="$KOUT" ARCH=arm64 LLVM=1 LLVM_IAS=1 \
    modules -j"$(nproc)"
cp -a "$KOUT/drivers/gpu/drm/panel/panel-novatek-nt36523.ko" "$WDIR/panel-novatek-nt36523.ko"
llvm-strip --strip-debug "$WDIR/panel-novatek-nt36523.ko"
ls -lh "$WDIR/panel-novatek-nt36523.ko"

echo "=== 1. Stage vendor-overlay-tree (Smoothness v2 + 120Hz Safe Default + Devfreq + UFS boot_completed) ==="
cp -a "$BUILD/vendor-overlay-tree" "$WDIR/vendor-overlay-tree"
VO="$WDIR/vendor-overlay-tree"
BM="$VO/etc/tb371fc-boot-media"

# 64-bit & 32-bit Mesa 25.2.8 Turnip Vulkan
mkdir -p "$VO/lib64/hw" "$VO/lib/hw" "$VO/lib/egl"
cp -a "$MESA_OUT/lib64/hw/vulkan.freedreno.so" "$VO/lib64/hw/vulkan.adreno.so"
chmod 0644 "$VO/lib64/hw/vulkan.adreno.so"
ln -sf vulkan.adreno.so "$VO/lib64/hw/vulkan.freedreno.so"

cp -a "$MESA_OUT/lib/hw/vulkan.freedreno.so" "$VO/lib/hw/vulkan.adreno.so"
chmod 0644 "$VO/lib/hw/vulkan.adreno.so"
ln -sf vulkan.adreno.so "$VO/lib/hw/vulkan.freedreno.so"

# 32-bit Mesa 25.2.8 Freedreno EGL / GLESv2 / Gallium DRI
cp -a "$MESA_OUT/lib/egl/libEGL_mesa.so" "$VO/lib/egl/libEGL_mesa.so"
cp -a "$MESA_OUT/lib/egl/libGLESv2_mesa.so" "$VO/lib/egl/libGLESv2_mesa.so"
cp -a "$MESA_OUT/lib/libgallium_dri.so" "$VO/lib/egl/libgallium_dri.so"
chmod 0644 "$VO/lib/egl/libEGL_mesa.so" "$VO/lib/egl/libGLESv2_mesa.so" "$VO/lib/egl/libgallium_dri.so"
ln -sf egl/libgallium_dri.so "$VO/lib/libgallium_dri.so"

# AF + Torch camera HAL, GT9772 AF driver, and Front Hi1339 dual-camera drivers
cp -a "$SCRATCH/camera-af-torch.qcom.so" "$BM/camera.so"
chmod 0644 "$BM/camera.so"
cp -a "$SCRATCH/tb371fc_gt9772.ko" "$BM/tb371fc_gt9772.ko"
llvm-strip --strip-debug "$BM/tb371fc_gt9772.ko"
chmod 0644 "$BM/tb371fc_gt9772.ko"
cp -a "$SCRATCH/front_cam_kos/tb371fc_front_hi1339_dt.ko" "$BM/tb371fc_front_hi1339_dt.ko"
cp -a "$SCRATCH/front_cam_kos/hi1339-live-test.ko" "$BM/hi1339-live-test.ko"
chmod 0644 "$BM/tb371fc_front_hi1339_dt.ko" "$BM/hi1339-live-test.ko"

# tb371fc-km64-hmac-init binary
cp -a "$SCRATCH/tb371fc_km64_hmac-init" "$VO/bin/tb371fc-km64-hmac-init" 2>/dev/null || cp -a "$SCRATCH/tb371fc_km64_hmac_init" "$VO/bin/tb371fc-km64-hmac-init"
chmod 0755 "$VO/bin/tb371fc-km64-hmac-init"

# Remove legacy front-camera unavailable-feature mask now that real Hi1339 front camera is active
rm -f "$VO/etc/permissions/zz_tb371fc_unavailable_front.xml"

# Mask crashing/noisy legacy services
for rc in init.time_daemon.rc tb371fc-diag-beacon.rc nvram.rc; do
    : > "$VO/etc/init/$rc"
    chmod 0644 "$VO/etc/init/$rc"
done

# Native ueventd rule for tb371fc_torch_sync
if ! grep -q 'tb371fc_torch_sync' "$VO/etc/ueventd.rc"; then
    printf '\n# TB371FC torch synchronous hardware endpoint\n/sys/devices/platform/soc@0/c440000.spmi/spmi-0/0-05/c440000.spmi:pmic@5:led-controller@d300 tb371fc_torch_sync 0660 cameraserver camera\n' >> "$VO/etc/ueventd.rc"
fi

# Persistent init services for qseecomd & fps_hal (deadlock-free cold boot)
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
FPRC
chmod 0644 "$VO/etc/init/android.hardware.biometrics.fingerprint@2.1-service.rc"

cat > "$VO/etc/vintf/manifest/android.hardware.biometrics.fingerprint@2.1-service.xml" <<'FPXML'
<manifest version="1.0" type="device">
    <hal format="hidl">
        <name>android.hardware.biometrics.fingerprint</name>
        <transport>hwbinder</transport>
        <version>2.1</version>
        <interface>
            <name>IBiometricsFingerprint</name>
            <instance>default</instance>
        </interface>
    </hal>
</manifest>
FPXML
chmod 0644 "$VO/etc/vintf/manifest/android.hardware.biometrics.fingerprint@2.1-service.xml"

# Native SM8250 smoothness v2: cpuset big.LITTLE isolation, fast GPU/UFS devfreq, post-boot UFS/dm 128KB lock, VM/ZRAM
cat > "$VO/etc/init/init.tb371fc.stability.rc" <<'STRC'
on early-init
    setprop ro.surface_flinger.use_content_detection_for_refresh_rate true

on post-fs-data
    write /proc/sys/vm/page-cluster 0
    write /proc/sys/vm/swappiness 100
    write /proc/sys/vm/vfs_cache_pressure 50
    # SM8250 big.LITTLE cpuset isolation (4x Little 0-3, 3x Big 4-6, 1x Prime 7)
    write /dev/cpuset/top-app/cpus 0-7
    write /dev/cpuset/foreground/cpus 0-6
    write /dev/cpuset/system-background/cpus 0-3
    write /dev/cpuset/background/cpus 0-2
    write /dev/cpuset/restricted/cpus 0-3
    # Fast schedutil ramp on Big & Prime clusters
    write /sys/devices/system/cpu/cpu4/cpufreq/schedutil/rate_limit_us 500
    write /sys/devices/system/cpu/cpu7/cpufreq/schedutil/rate_limit_us 500

on property:sys.boot_completed=1
    # Lock UFS 3.1 + dm-* read_ahead_kb=128 & iostats=0 after init.qcom.rc boot_completed reset
    write /sys/block/sda/queue/scheduler none
    write /sys/block/sda/queue/read_ahead_kb 128
    write /sys/block/sda/queue/iostats 0
    write /sys/block/sde/queue/scheduler none
    write /sys/block/sde/queue/read_ahead_kb 128
    write /sys/block/sde/queue/iostats 0
    write /sys/block/dm-0/queue/read_ahead_kb 128
    write /sys/block/dm-0/queue/iostats 0
    write /sys/block/dm-1/queue/read_ahead_kb 128
    write /sys/block/dm-1/queue/iostats 0
    write /sys/block/dm-2/queue/read_ahead_kb 128
    write /sys/block/dm-2/queue/iostats 0
    write /sys/block/dm-3/queue/read_ahead_kb 128
    write /sys/block/dm-3/queue/iostats 0
    write /sys/block/dm-4/queue/read_ahead_kb 128
    write /sys/block/dm-4/queue/iostats 0
    write /sys/block/dm-5/queue/read_ahead_kb 128
    write /sys/block/dm-5/queue/iostats 0
    # Fast GPU & UFS controller devfreq polling for 120Hz frame pacing & cold launches
    write /sys/class/devfreq/3d00000.gpu/polling_interval 10
    write /sys/class/devfreq/1d84000.ufshc/polling_interval 15
STRC
chmod 0644 "$VO/etc/init/init.tb371fc.stability.rc"

# Patch start.sh: GT9772 AF, torch perms, 4GB ZRAM, UFS+devfreq tuning, safe 60-120Hz default, ftrace off, persistent qseecomd
python3 - "$BM/start.sh" <<'PY'
import sys
p = sys.argv[1]
s = open(p).read()

t0 = "camera_ready(){ timeout 3 dumpsys media.camera | grep -q '^Number of camera devices: 1'; }"
r0 = "camera_ready(){ timeout 3 dumpsys media.camera | grep -qE '^Number of camera devices: [12]'; }"
assert t0 in s
s = s.replace(t0, r0, 1)

t1 = 'case "$(readlink /sys/bus/i2c/devices/20-0010/driver)" in */drivers/s5k4h7) ;; *) return 1 ;; esac'
r1 = t1 + '''
 if ! grep -q '^tb371fc_gt9772 ' /proc/modules; then
   timeout 9 insmod "$D/tb371fc_gt9772.ko" armed=1 stage=2 read_only=0 || log "GT9772_LOAD_WARN"
 fi
 if ! grep -q '^tb371fc_front_hi1339_dt ' /proc/modules; then
   timeout 9 insmod "$D/tb371fc_front_hi1339_dt.ko" || log "FRONT_DT_LOAD_WARN"
 fi
 waitfor test -L /sys/bus/platform/devices/ac50000.cci/driver || log "FRONT_CCI1_WAIT_WARN"
 sleep 1
 if ! grep -q '^hi1339_live_test ' /proc/modules; then
   timeout 9 insmod "$D/hi1339-live-test.ko" || log "FRONT_HI1339_LOAD_WARN"
 fi
 for _try in 1 2 3; do
   [ -L /sys/bus/i2c/devices/22-0020/driver ] && break
   sleep 1
   echo 22-0020 > /sys/bus/i2c/drivers/hi1339/bind 2>/dev/null || :
 done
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

t1b = 'chown root:camera /dev/media0; chmod 0660 /dev/media0'
r1b = t1b + '''
 for d in /sys/class/video4linux/*; do
   n=$(cat "$d/name" 2>/dev/null)
   case "$n" in hi1339*|msm_csiphy*|msm_csid*|msm_vfe*)
     f=/dev/$(basename "$d")
     [ -c "$f" ] && chown root:camera "$f" && chmod 0660 "$f"
   esac
 done'''
assert t1b in s
s = s.replace(t1b, r1b, 1)

t2 = '[ "$(id -u)" = 0 ] || exit 1'
r2 = '''lowpower_stability_smooth(){
 for inst in /sys/kernel/tracing/instances/*; do
   [ -w "$inst/tracing_on" ] && echo 0 > "$inst/tracing_on" 2>/dev/null || :
 done
 [ -w /sys/kernel/tracing/tracing_on ] && echo 0 > /sys/kernel/tracing/tracing_on 2>/dev/null || :
 setprop ctl.stop time_daemon 2>/dev/null || :
 setprop ctl.stop tb371fc-diag-beacon 2>/dev/null || :
 # Re-assert SM8250 cpuset isolation & fast Big/Prime schedutil ramp
 echo 0-7 > /dev/cpuset/top-app/cpus 2>/dev/null || :
 echo 0-6 > /dev/cpuset/foreground/cpus 2>/dev/null || :
 echo 0-3 > /dev/cpuset/system-background/cpus 2>/dev/null || :
 echo 0-2 > /dev/cpuset/background/cpus 2>/dev/null || :
 echo 500 > /sys/devices/system/cpu/cpu4/cpufreq/schedutil/rate_limit_us 2>/dev/null || :
 echo 500 > /sys/devices/system/cpu/cpu7/cpufreq/schedutil/rate_limit_us 2>/dev/null || :
 echo 10 > /sys/class/devfreq/3d00000.gpu/polling_interval 2>/dev/null || :
 echo 15 > /sys/class/devfreq/1d84000.ufshc/polling_interval 2>/dev/null || :
 echo 50 > /proc/sys/vm/vfs_cache_pressure 2>/dev/null || :
 # Native UFS 3.1 I/O tuning
 for b in sda sdb sdc sdd sde sdf dm-0 dm-1 dm-2 dm-3 dm-4 dm-5; do
   if [ -d "/sys/block/$b/queue" ]; then
     [ -w "/sys/block/$b/queue/scheduler" ] && echo none > "/sys/block/$b/queue/scheduler" 2>/dev/null || :
     echo 128 > "/sys/block/$b/queue/read_ahead_kb" 2>/dev/null || :
     echo 0 > "/sys/block/$b/queue/iostats" 2>/dev/null || :
   fi
 done
 log "SMOOTH_V2_ACTIVE"
 # 4GB ZRAM (lzo-rle)
 if [ -b /dev/block/zram0 ] && [ "$(cat /sys/block/zram0/disksize 2>/dev/null)" = "0" ]; then
   echo 4294967296 > /sys/block/zram0/disksize 2>/dev/null && \
   mkswap /dev/block/zram0 >/dev/null 2>&1 && \
   swapon /dev/block/zram0 >/dev/null 2>&1 && \
   log "ZRAM_4G_ACTIVE"
 fi
 # Primary 144Hz peak, 120Hz compatibility tier (content detection / stylus), 60Hz app-requested / camera / battery-saver tier
 if [ "$(getprop persist.tb371fc.rr_safe_init)" != "4" ]; then
   settings put secure match_content_frame_rate 2 2>/dev/null || :
   settings put system min_refresh_rate 120.0 2>/dev/null || :
   settings put system peak_refresh_rate 144.0 2>/dev/null || :
   setprop persist.tb371fc.rr_safe_init 4
   log "RR_144_120_60_POLICY_APPLIED"
 fi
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
 setprop ctl.start vendor.fps_hal || :
}

''' + t2
assert t2 in s
s = s.replace(t2, r2, 1)

t3 = '''if [ "$a" = 0 ] && [ "$c" = 0 ]; then
 release_boot_deadline || { log DEADLINE_NOT_RELEASED; exit 1; }
fi'''
r3 = t3 + '\n(lowpower_stability_smooth) || :\n(fp_gatekeeper) || log "FP_GK_WARN=$?"'
assert t3 in s
s = s.replace(t3, r3, 1)

open(p, 'w').write(s)
print("Patched start.sh cleanly for smooth-v2")
PY
chmod 0755 "$BM/start.sh"

(cd "$BM" && sha256sum $(ls -1 | grep -v '^SHA256SUMS$' | grep -v '^start\.sh$' | sort) > SHA256SUMS)

echo "=== 2. Build SELinux-labeled vendor-overlay.erofs ==="
cp "$SCRATCH/vendor_file_contexts" "$WDIR/vendor_fc"
cat >> "$WDIR/vendor_fc" <<'FCEOF'
/vendor/etc/tb371fc-boot-media(/.*)?          u:object_r:vendor_configs_file:s0
/vendor/bin/tb371fc-km64-hmac-init            u:object_r:vendor_file:s0
/vendor/bin/tb371fc-autoconfig\.sh            u:object_r:vendor_file:s0
/vendor/bin/tb371fc-hall-lid                  u:object_r:vendor_file:s0
/vendor/bin/hexagonrpcd                       u:object_r:vendor_file:s0
/vendor/lib(64)?/hw/vulkan\.adreno\.so        u:object_r:same_process_hal_file:s0
/vendor/lib(64)?/hw/vulkan\.freedreno\.so     u:object_r:same_process_hal_file:s0
/vendor/lib(64)?/egl/libEGL_mesa\.so          u:object_r:same_process_hal_file:s0
/vendor/lib(64)?/egl/libGLESv2_mesa\.so       u:object_r:same_process_hal_file:s0
/vendor/lib(64)?/egl/libgallium_dri\.so       u:object_r:same_process_hal_file:s0
/vendor/lib(64)?/libgallium_dri\.so           u:object_r:same_process_hal_file:s0
FCEOF
mkfs.erofs -zlz4hc --mount-point=/vendor --file-contexts="$WDIR/vendor_fc" "$WDIR/vendor-overlay.erofs" "$VO" >/dev/null
ls -lh "$WDIR/vendor-overlay.erofs"

echo "=== 3. Stage ramdisk-tree (including new 120Hz panel-novatek-nt36523.ko) ==="
cp -a "$BUILD/ramdisk-tree" "$WDIR/ramdisk-tree"
R="$WDIR/ramdisk-tree"
SUB="$R/bin/tb371fc-subsys"
cp -a "$WDIR/vendor-overlay.erofs" "$R/bin/vendor-overlay.erofs"
cp -a "$WDIR/panel-novatek-nt36523.ko" "$R/bin/panel-novatek-nt36523.ko"
chown 0:0 "$R/bin/panel-novatek-nt36523.ko"
chmod 0644 "$R/bin/panel-novatek-nt36523.ko"

python3 - "$R/init" <<'PY'
import sys
p = sys.argv[1]
s = open(p).read()
old = 'if [ -x /bin/los23-diag-beacon.sh ]; then'
new = 'if false && [ -x /bin/los23-diag-beacon.sh ]; then'
assert old in s
s = s.replace(old, new, 1)
open(p, 'w').write(s)
PY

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

echo "=== 4. Full vermagic + symvers CRC audit ==="
python3 - "$KOUT/Module.symvers" "$(cat "$KOUT/include/config/kernel.release")" "$R" "$VO" <<'AUDITPY'
import pathlib, struct, subprocess, sys
symvers_path, expected_rel = pathlib.Path(sys.argv[1]), sys.argv[2]
sym = {}
for line in symvers_path.read_text().splitlines():
    p = line.split()
    if len(p) >= 2: sym[p[1]] = int(p[0], 16)
for extra in ('/var/tmp/tb371fc-sync-full-build/oot/tfa/Module.symvers',
              '/var/tmp/tb371fc-sync-full-build/oot/i2c-hid/Module.symvers'):
    ep = pathlib.Path(extra)
    if ep.exists():
        for line in ep.read_text().splitlines():
            p = line.split()
            if len(p) >= 2: sym[p[1]] = int(p[0], 16)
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
                if sname: out.append((sname, crc))
            return out
    return []
checked = 0; bad = []
for root in sys.argv[3:]:
    for ko in sorted(pathlib.Path(root).rglob('*.ko')):
        checked += 1
        vm = subprocess.check_output(['modinfo', '-F', 'vermagic', str(ko)], text=True).strip()
        if not vm.startswith(expected_rel + ' '): bad.append(('vermagic', str(ko), vm))
        for sname, crc in read_versions(ko.read_bytes()):
            if sname == 'module_layout': continue
            if sname not in sym: bad.append(('missing', str(ko), sname))
            elif sym[sname] != crc: bad.append(('crc', str(ko), sname, hex(crc), hex(sym[sname])))
print(f"TEST_MODULE_AUDIT checked={checked} issues={len(bad)}")
assert not bad, bad[:5]
AUDITPY

echo "=== 5. Pack boot_a-tb371fc-a16-smooth-v2.img ==="
(cd "$R" && find . -mindepth 1 | sed 's|^\./||' | sort | cpio --quiet -o -H newc | gzip -n -9 > "$WDIR/ramdisk-sm2.cpio.gz")
python3 - "$KOUT/arch/arm64/boot/Image.gz" "$WDIR/ramdisk-sm2.cpio.gz" "/var/tmp/tb371fc-fp2-test/prev_unpack/dtb" "$WDIR/boot_a-tb371fc-a16-smooth-v2.img" <<'BOOTPY'
import gzip, hashlib, pathlib, shutil, struct, sys
k_path, r_path, dt_path, out_path = map(pathlib.Path, sys.argv[1:])
orig_hdr = bytearray(pathlib.Path('/mnt/d/capture/TB371FC-20261206-UNIFIED-FULL/boot_a-unified-full.img').read_bytes()[:4096])
def bootid(k, r, dt):
    h = hashlib.sha1()
    for x in (k, r, b'', b'', dt): h.update(x); h.update(struct.pack('<I', len(x)))
    return h.digest()
k, r, dt = k_path.read_bytes(), r_path.read_bytes(), dt_path.read_bytes()
assert b'6.18.65-tb371fc-android16-firststage' in gzip.decompress(k)
struct.pack_into('<I', orig_hdr, 8, len(k))
struct.pack_into('<I', orig_hdr, 16, len(r))
struct.pack_into('<I', orig_hdr, 1648, len(dt))
orig_hdr[576:596] = bootid(k, r, dt)
pad = lambda x: x + b'\x00' * ((-len(x)) % 4096)
unpadded = bytes(orig_hdr) + pad(k) + pad(r) + pad(dt)
limit = 96 * 1024 * 1024
print(f"SMOOTH2_BOOT_A raw_bytes={len(unpadded)} ({len(unpadded)/1024/1024:.2f} MiB) limit={limit}")
assert len(unpadded) <= limit
out_path.write_bytes(unpadded + b'\x00' * (limit - len(unpadded)))
dst_dir = pathlib.Path('/mnt/d/capture/TB371FC-20261207-SMOOTH')
dst_dir.mkdir(parents=True, exist_ok=True)
shutil.copy2(out_path, dst_dir / 'boot_a-tb371fc-a16-smooth-v2.img')
print("COPIED_TO_WINDOWS:", dst_dir / 'boot_a-tb371fc-a16-smooth-v2.img')
BOOTPY
sha256sum /mnt/d/capture/TB371FC-20261207-SMOOTH/boot_a-tb371fc-a16-smooth-v2.img
