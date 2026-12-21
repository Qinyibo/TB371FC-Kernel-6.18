#!/bin/sh
set -eu
WORK_ROOT=/var/tmp/role47-01a293b9/ubuntu/work
SCRATCH=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch
OUT=$SCRATCH/inspect_apex_2094.txt
APEX=$SCRATCH/live_audio_apex/com.android.hardware.audio.apex
TMP=/tmp/apex_inspect_37487d7c
rm -rf "$TMP"
mkdir -p "$TMP"

{
  echo "=== V08 BUILD LOG TAIL ==="
  tail -n 30 /var/tmp/v08-jdsp-37487d7c/build.log 2>&1 || true

  echo "=== APEX ZIP INFO ==="
  python3 - "$APEX" "$TMP" <<'PY'
import sys, zipfile, os, hashlib
apex, work = sys.argv[1], sys.argv[2]
with zipfile.ZipFile(apex, 'r') as z:
    for info in z.infolist():
        data = z.read(info.filename)
        print(f"{info.filename} size={info.file_size} comp={info.compress_type} hdr_off={info.header_offset} extra={info.extra.hex()} ext_attr={hex(info.external_attr)} date={info.date_time} sha256={hashlib.sha256(data).hexdigest()}")
        if info.filename in ('apex_payload.img', 'apex_manifest.pb', 'apex_pubkey', 'AndroidManifest.xml'):
            with open(os.path.join(work, os.path.basename(info.filename)), 'wb') as f:
                f.write(data)
PY

  echo "=== AVBTOOL INFO ==="
  AVB="$WORK_ROOT/external/avb/avbtool.py"
  ls -la "$AVB" 2>&1 || true
  python3 "$AVB" info_image --image "$TMP/apex_payload.img" 2>&1 || true

  echo "=== EROFS DUMP ==="
  DUMP_EROFS=$(which dump.erofs 2>/dev/null || ls /root/erofs-utils-1.8.3/dump/dump.erofs 2>/dev/null || true)
  MKFS_EROFS=$(which mkfs.erofs 2>/dev/null || ls /root/erofs-utils-1.8.3/mkfs/mkfs.erofs 2>/dev/null || true)
  echo "DUMP_EROFS=$DUMP_EROFS MKFS_EROFS=$MKFS_EROFS"
  if [ -n "$DUMP_EROFS" ]; then
    "$DUMP_EROFS" "$TMP/apex_payload.img" 2>&1 || true
  fi

  echo "=== APEX CONTENTS ==="
  MNT="$TMP/mnt"
  mkdir -p "$MNT"
  if mount -t erofs -o ro,loop "$TMP/apex_payload.img" "$MNT" 2>/dev/null; then
    echo "--- soundfx ---"
    ls -laZn "$MNT/lib64/soundfx" 2>&1 || true
    echo "--- lib64 ---"
    ls -laZn "$MNT/lib64" 2>&1 || true
    echo "--- etc ---"
    find "$MNT/etc" -maxdepth 3 2>&1 || true
    umount "$MNT"
  else
    echo "mount failed"
  fi

  echo "=== KEYS & SIGNAPK ==="
  ls -la "$WORK_ROOT/hardware/interfaces/apexkey/com.android.hardware"* 2>&1 || true
  ls -la "$WORK_ROOT/out/host/linux-x86/framework/signapk.jar" 2>&1 || true

  echo "=== MINIGBM / GRALLOC 2094_40 ==="
  grep -rn -E 'Smpte2094_40|SMPTE2094_40|SMPTE_2094_40|HDR10_PLUS|2094' "$WORK_ROOT/external/minigbm" 2>/dev/null | head -n 60 || true
  echo "--- hardware/interfaces/graphics/composer/mapper ---"
  ls -la "$WORK_ROOT/hardware/interfaces/graphics/mapper" 2>&1 || true

  echo "=== LIVE SYSTEM_A BASELINE ARTIFACTS ==="
  ls -la "$WORK_ROOT/out/target/product/tb371fc/system/bin/surfaceflinger" \
         "$WORK_ROOT/out/target/product/tb371fc/system/lib64/librenderengine.so" \
         "$WORK_ROOT/out/target/product/tb371fc/system/lib64/libui.so" 2>&1 || true
  ls -la "$WORK_ROOT/frameworks/native/libs/tonemap" "$WORK_ROOT/frameworks/native/libs/tonemap/tests" 2>&1 || true
  echo "--- device/lenovo/tb371fc minigbm/gralloc refs ---"
  grep -rn -E 'minigbm|gralloc|mapper|tonemap|hdr10' "$WORK_ROOT/device/lenovo/tb371fc" 2>/dev/null | head -n 60 || true
} > "$OUT" 2>&1
rm -rf "$TMP"
echo "OK"
