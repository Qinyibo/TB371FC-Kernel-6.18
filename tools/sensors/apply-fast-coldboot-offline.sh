#!/bin/bash
set -euo pipefail

# TB371FC Offline Fast Cold-Boot Sensor & ADSP Sync Fixer (zero network required)
# Works in two offline modes:
#   1) Direct tree patch mode: --vendor-tree DIR [--ramdisk-tree DIR] [--hexagonrpcd BIN]
#   2) Repo build + verify mode: --hex-src DIR [--kernel-src DIR] [--work WORK]

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "$SCRIPT_DIR/../.." && pwd)"

VENDOR_TREE=""
RAMDISK_TREE=""
HEX_BIN=""
HEX_SRC=""
KERNEL_SRC="${KERNEL_SRC:-/var/tmp/tb371fc-sync-full-build/src}"
WORK="${WORK:-}"
IS_OVERLAY=0

usage() {
    cat <<'EOF'
Usage:
  1) Patch already-staged vendor (and optional ramdisk) tree offline:
     apply-fast-coldboot-offline.sh --vendor-tree DIR [--ramdisk-tree DIR] [--hexagonrpcd BIN] [--overlay]

  2) Build patched hexagonrpcd offline from local hexagonrpc source (no internet):
     apply-fast-coldboot-offline.sh --hex-src DIR [--kernel-src DIR] [--out-bin FILE]

Notes:
  - Requires either --hexagonrpcd <binary-with-0002-rw-patch> or --hex-src <local-hexagonrpc-git-dir>.
  - Eliminates the ~63s SLPI temp.json stall and removes tb371fc-sensors-coldboot soft-reboot scripts.
  - Keeps /mnt/vendor/persist strictly mounted read-only (ro); writes happen only in RAM tmpfs /dev/sns_reg_rw.
EOF
}

OUT_BIN=""
while [ $# -gt 0 ]; do
    case "$1" in
        --vendor-tree) VENDOR_TREE="$2"; shift 2 ;;
        --ramdisk-tree) RAMDISK_TREE="$2"; shift 2 ;;
        --hexagonrpcd) HEX_BIN="$2"; shift 2 ;;
        --hex-src) HEX_SRC="$2"; shift 2 ;;
        --kernel-src) KERNEL_SRC="$2"; shift 2 ;;
        --work) WORK="$2"; shift 2 ;;
        --out-bin) OUT_BIN="$2"; shift 2 ;;
        --overlay) IS_OVERLAY=1; shift ;;
        -h|--help) usage; exit 0 ;;
        *) echo "Unknown arg: $1" >&2; usage; exit 2 ;;
    esac
done

# Auto-discover nearby prebuilt hexagonrpcd-rw-fixed or local source if omitted
if [ -z "$HEX_BIN" ] && [ -f "$SCRIPT_DIR/hexagonrpcd-rw-fixed" ]; then
    HEX_BIN="$SCRIPT_DIR/hexagonrpcd-rw-fixed"
fi
if [ -z "$HEX_BIN" ] && [ -n "$WORK" ] && [ -x "$WORK/sensors/hexagonrpcd" ]; then
    HEX_BIN="$WORK/sensors/hexagonrpcd"
fi

# Build hexagonrpcd offline if --hex-src is given (or existing HEX_BIN lacks 0002 support and HEX_SRC exists)
if [ -n "$HEX_SRC" ]; then
    test -d "$HEX_SRC" || { echo "ERROR: --hex-src does not exist: $HEX_SRC" >&2; exit 2; }
    BUILD_TARGET="${OUT_BIN:-${HEX_BIN:-${WORK:+$WORK/sensors/hexagonrpcd}}}"
    if [ -z "$BUILD_TARGET" ]; then
        BUILD_TARGET="/tmp/tb371fc-hexagonrpcd-rw"
    fi
    HEXAGONRPC_SRC="$HEX_SRC" KERNEL_SRC="$KERNEL_SRC" bash "$REPO/tools/sensors/build-hexagonrpcd.sh" "$BUILD_TARGET"
    HEX_BIN="$BUILD_TARGET"
fi

if [ -n "$HEX_BIN" ]; then
    test -f "$HEX_BIN" || { echo "ERROR: hexagonrpcd binary not found: $HEX_BIN" >&2; exit 2; }
    grep -qa "Could not rename" "$HEX_BIN" || {
        echo "ERROR: $HEX_BIN is an old read-only build without 0002 writable-registry support!" >&2
        echo "Rebuild offline with: $0 --hex-src /path/to/hexagonrpc-src --kernel-src /path/to/kernel-src --out-bin $HEX_BIN" >&2
        exit 2
    }
fi

if [ -n "$VENDOR_TREE" ]; then
    test -d "$VENDOR_TREE" || { echo "ERROR: --vendor-tree not found: $VENDOR_TREE" >&2; exit 2; }
    test -n "$HEX_BIN" || { echo "ERROR: Need --hexagonrpcd BIN or --hex-src DIR to update vendor tree" >&2; exit 2; }

    echo "[1/3] Installing RW-enabled hexagonrpcd & removing soft-reboot coldboot workaround..."
    mkdir -p "$VENDOR_TREE/bin" "$VENDOR_TREE/etc/init" \
             "$VENDOR_TREE/etc/hexagonrpcd-root/sensors" \
             "$VENDOR_TREE/etc/hexagonrpcd-root/socinfo" \
             "$VENDOR_TREE/etc/hexagonrpcd-root/acdb" \
             "$VENDOR_TREE/etc/hexagonrpcd-root/dsp/sdsp"

    cp -a "$HEX_BIN" "$VENDOR_TREE/bin/hexagonrpcd"
    chown 0:0 "$VENDOR_TREE/bin/hexagonrpcd" 2>/dev/null || true
    chmod 0755 "$VENDOR_TREE/bin/hexagonrpcd"

    if [ "$IS_OVERLAY" = "1" ]; then
        if [ -f "$VENDOR_TREE/bin/tb371fc-sensors-coldboot.sh" ]; then
            : > "$VENDOR_TREE/bin/tb371fc-sensors-coldboot.sh"
            chmod 0644 "$VENDOR_TREE/bin/tb371fc-sensors-coldboot.sh"
        fi
    else
        rm -f "$VENDOR_TREE/bin/tb371fc-sensors-coldboot.sh"
    fi

    echo "[2/3] Linking hexagonrpcd registry -> /dev/sns_reg_rw and writing init.tb371fc.adsp.rc..."
    ln -sfn /vendor/etc/sensors/config "$VENDOR_TREE/etc/hexagonrpcd-root/sensors/config"
    ln -sfn /dev/sns_reg_rw "$VENDOR_TREE/etc/hexagonrpcd-root/sensors/registry"
    ln -sfn /vendor/etc/sensors/sns_reg_config "$VENDOR_TREE/etc/hexagonrpcd-root/sensors/sns_reg.conf"
    printf 'QRD\n' > "$VENDOR_TREE/etc/hexagonrpcd-root/socinfo/hw_platform"
    printf '0\n' > "$VENDOR_TREE/etc/hexagonrpcd-root/socinfo/platform_subtype_id"
    printf '0\n' > "$VENDOR_TREE/etc/hexagonrpcd-root/socinfo/platform_subtype"
    printf '65536\n' > "$VENDOR_TREE/etc/hexagonrpcd-root/socinfo/platform_version"
    printf '356\n' > "$VENDOR_TREE/etc/hexagonrpcd-root/socinfo/soc_id"
    printf '2.1\n' > "$VENDOR_TREE/etc/hexagonrpcd-root/socinfo/revision"
    chown -R 0:0 "$VENDOR_TREE/etc/hexagonrpcd-root" 2>/dev/null || true

    # Align config file timestamps when directory is repacked with -T 1230768000
    if [ -d "$VENDOR_TREE/etc/sensors/config" ]; then
        find "$VENDOR_TREE/etc/sensors/config" -exec touch -h -d @1230768000 {} + 2>/dev/null || true
    fi
    if [ -e "$VENDOR_TREE/etc/sensors/sns_reg_config" ]; then
        touch -h -d @1230768000 "$VENDOR_TREE/etc/sensors/sns_reg_config" 2>/dev/null || true
    fi

    cat > "$VENDOR_TREE/etc/init/init.tb371fc.adsp.rc" <<'ADSPRC'
on fs
    mkdir /mnt/vendor 0755 root root
    mkdir /mnt/vendor/persist 0771 root system
    wait /dev/block/by-name/persist 5
    mount ext4 /dev/block/by-name/persist /mnt/vendor/persist noatime nosuid nodev
    mount ext4 /dev/block/by-name/persist /mnt/vendor/persist ro noatime nosuid nodev
    mkdir /dev/sns_reg_rw 0775 root system
    mkdir /dev/sns_reg_rw/registry 0775 root system
    exec u:r:su:s0 root root -- /vendor/bin/sh -c 'if [ -x /vendor/bin/toybox_vendor ]; then /vendor/bin/toybox_vendor cp -a /mnt/vendor/persist/sensors/registry/. /dev/sns_reg_rw/; else /system/bin/cp -a /mnt/vendor/persist/sensors/registry/. /dev/sns_reg_rw/; fi'
    start vendor.tb371fc_pd_mapper
    wait /dev/fastrpc-sdsp 5
    start vendor.tb371fc_hexagonrpcd_sdsp

on post-fs-data
    copy /vendor/bin/tb371fc-hall-lid /data/misc/tb371fc-hall-lid
    chmod 0755 /data/misc/tb371fc-hall-lid

on boot
    start vendor.sensors.qti
    start vendor.sensors-hal-2-0-multihal

on property:sys.boot_completed=1
    start vendor.tb371fc_hall_lid

service vendor.tb371fc_pd_mapper /vendor/bin/pd-mapper
    user root
    group root system
    disabled

service vendor.tb371fc_hexagonrpcd_sdsp /vendor/bin/hexagonrpcd -f /dev/fastrpc-sdsp -d sdsp -s -R /vendor/etc/hexagonrpcd-root
    user root
    group root system
    seclabel u:r:su:s0
    disabled

service vendor.tb371fc_hall_lid /data/misc/tb371fc-hall-lid
    class main
    user root
    group root system input
    setenv TB371FC_HALL_INVERT 1
    disabled
ADSPRC
    chown 0:0 "$VENDOR_TREE/etc/init/init.tb371fc.adsp.rc" 2>/dev/null || true
    chmod 0644 "$VENDOR_TREE/etc/init/init.tb371fc.adsp.rc"

    echo "VENDOR_TREE_PATCHED_OK: $VENDOR_TREE"
fi

if [ -n "$RAMDISK_TREE" ]; then
    INIT_SH="$RAMDISK_TREE/init"
    test -f "$INIT_SH" || { echo "ERROR: ramdisk init not found: $INIT_SH" >&2; exit 2; }
    echo "[3/3] Checking/patching ADSP+SLPI pre-handoff ready wait in $INIT_SH..."
    python3 - "$INIT_SH" <<'INITPY'
import pathlib, sys
p = pathlib.Path(sys.argv[1])
s = p.read_text()
if "TB371FC_RPROC_READY" in s:
    print("INIT_ALREADY_HAS_RPROC_WAIT")
    sys.exit(0)
hook = "exec /bin/tb371fc-android-guard handoff"
if hook not in s:
    hook = "exec /first_stage_init"
assert hook in s, f"Could not locate switch-root exec hook in {p}"
wait_block = """rproc_ticks=0
while [ "$rproc_ticks" -lt 25 ]; do
    rproc_adsp=none
    rproc_slpi=none
    for remote in /sys/class/remoteproc/remoteproc*; do
        [ -r "$remote/name" ] && [ -r "$remote/state" ] || continue
        read -r rname < "$remote/name" || continue
        read -r rstate < "$remote/state" || continue
        case "$rname" in
            adsp) rproc_adsp="$rstate" ;;
            slpi) rproc_slpi="$rstate" ;;
        esac
    done
    if [ "$rproc_adsp" = running ] && [ "$rproc_slpi" = running ]; then
        log "TB371FC_RPROC_READY adsp=$rproc_adsp slpi=$rproc_slpi ticks=$rproc_ticks"
        break
    fi
    if ! "$bb" usleep 100000 2>/dev/null; then
        "$bb" sleep 1
    fi
    rproc_ticks=$((rproc_ticks+1))
done
""" + hook
p.write_text(s.replace(hook, wait_block, 1))
print("PATCHED_RAMDISK_INIT_OK")
INITPY
fi

echo "OFFLINE_FAST_COLDBOOT_APPLY_DONE"
