#!/system/bin/sh
# TB371FC test-081 · apply every verified runtime fix automatically at boot.
#
# Invoked from /vendor/etc/init/tb371fc-autoconfig.rc:
#   on post-fs-data  ->  apply   (before zygote-start, /data mounted, props live)
#   on boot          ->  verify  (assert nothing drifted)
#
# Design rules:
#   * every step is idempotent, so a re-run (or the verify pass) is harmless;
#   * every wait is a poll with a hard timeout, never a fixed sleep;
#   * a failed step is reported and the remaining steps still run, so one boot
#     yields the complete picture instead of the first failure only;
#   * nothing here is allowed to fail silently: each step prints a kmsg marker.
#
# SPDX-License-Identifier: GPL-2.0
set -u

MODE=${1:-apply}
KMSG=/dev/kmsg
TOTAL_BUDGET=90

ok_count=0
fail_count=0
failed_steps=
started=$(cat /proc/uptime | cut -d' ' -f1)

log()
{
    printf '<6>TB371FC_AUTOCONFIG: %s\n' "$*" > "$KMSG" 2>/dev/null
    echo "TB371FC_AUTOCONFIG: $*"
}

step_ok()
{
    ok_count=$((ok_count + 1))
    log "STEP $1 OK $2"
}

step_fail()
{
    fail_count=$((fail_count + 1))
    failed_steps="$failed_steps $1"
    log "STEP $1 FAIL $2"
}

# wait_for <name> <timeout-seconds> <command...>
# Succeeds when the command returns 0 within the timeout.
wait_for()
{
    name=$1
    timeout=$2
    shift 2
    waited=0
    while :; do
        if "$@" >/dev/null 2>&1; then
            if [ "$waited" -gt 0 ]; then
                log "WAIT $name ready after ${waited}s"
            fi
            return 0
        fi
        if [ "$waited" -ge "$timeout" ]; then
            log "WAIT $name TIMEOUT after ${timeout}s"
            return 1
        fi
        sleep 1
        waited=$((waited + 1))
    done
}

is_mounted()
{
    grep -q " $1 " /proc/mounts
}

# ---------------------------------------------------------------- preflight
log "START mode=$MODE cmdline=$(cat /proc/cmdline)"

if [ "$(id -u)" != 0 ]; then
    log "FATAL not running as root"
    exit 1
fi

# Zygote must not be up yet: the whole point of the post-fs-data hook.
zygote_state=$(getprop init.svc.zygote 2>/dev/null)
log "PREFLIGHT zygote=${zygote_state:-<unset>} system_server=$(getprop init.svc.system_server 2>/dev/null || echo '<unset>')"
if [ "$MODE" = apply ] && [ "$zygote_state" = running ]; then
    log "FATAL zygote already running before configuration"
    fail_count=$((fail_count + 1))
    failed_steps="$failed_steps zygote-early"
fi

# The running vendor must be the graphics image from test-077/v2.
graphics_marker=/vendor/lib64/egl/libEGL_mesa.so
if [ -r "$graphics_marker" ]; then
    log "PREFLIGHT vendor_egl_mesa=$(sha256sum "$graphics_marker" | cut -d' ' -f1)"
else
    log "PREFLIGHT vendor_egl_mesa=absent"
    fail_count=$((fail_count + 1))
    failed_steps="$failed_steps graphics-vendor-missing"
fi

if [ "$MODE" = apply ]; then
    wait_for property-service 20 getprop sys.boot_completed || step_fail property-service "unavailable"
    wait_for data-mounted 20 is_mounted /data || step_fail data-mount "not rw"
fi

# ---------------------------------------------------------------- 1. memfd
apply_memfd()
{
    setprop sys.use_memfd true
    got=$(getprop sys.use_memfd)
    [ "$got" = true ] && step_ok memfd "sys.use_memfd=true" || step_fail memfd "got=$got"
}

verify_memfd()
{
    [ "$(getprop sys.use_memfd)" = true ] && step_ok memfd "verified" || step_fail memfd "drifted=$(getprop sys.use_memfd)"
}

# ---------------------------------------------------------------- 2. dexopt
apply_dexopt()
{
    setprop pm.dexopt.first-boot skip
    got=$(getprop pm.dexopt.first-boot)
    [ "$got" = skip ] && step_ok dexopt "pm.dexopt.first-boot=skip" || step_fail dexopt "got=$got"
}

verify_dexopt()
{
    got=$(getprop pm.dexopt.first-boot)
    [ "$got" = skip ] && step_ok dexopt "verified" || step_fail dexopt "drifted=$got"
}

# ---------------------------------------------------------------- 3. audio
AUDIO_DIR=/vendor/lib/hw
AUDIO_STUB=$AUDIO_DIR/audio.primary.default.so
AUDIO_NATIVE=$AUDIO_DIR/audio.primary.kona.so

apply_audio()
{
    if [ ! -r "$AUDIO_STUB" ] || [ ! -r "$AUDIO_NATIVE" ]; then
        step_fail audio "missing stub or native HAL"
        return
    fi
    if is_mounted "$AUDIO_NATIVE"; then
        step_ok audio "already bound"
        return
    fi
    stub_sha=$(sha256sum "$AUDIO_STUB" | cut -d' ' -f1)
    native_sha=$(sha256sum "$AUDIO_NATIVE" | cut -d' ' -f1)
    if ! mount --bind "$AUDIO_STUB" "$AUDIO_NATIVE"; then
        step_fail audio "bind failed"
        return
    fi
    bound_sha=$(sha256sum "$AUDIO_NATIVE" | cut -d' ' -f1)
    if [ "$bound_sha" != "$stub_sha" ]; then
        step_fail audio "post-bind hash mismatch"
        return
    fi
    step_ok audio "stub=$stub_sha replaced_native=$native_sha"
    log "AUDIO_HAL starts with the stub in this boot; no ctl.restart needed"
}

verify_audio()
{
    if is_mounted "$AUDIO_NATIVE"; then
        [ "$(sha256sum "$AUDIO_NATIVE" | cut -d' ' -f1)" = "$(sha256sum "$AUDIO_STUB" | cut -d' ' -f1)" ] \
            && step_ok audio "verified" || step_fail audio "hash mismatch"
    else
        step_fail audio "not bound"
    fi
}

# ---------------------------------------------------------------- 4. lights
BACKLIGHT=/sys/class/backlight
LIGHTS_VIEW=/data/local/tmp/tb371fc-lights

apply_lights()
{
    registered=$(readlink -f "$BACKLIGHT/5-0011" 2>/dev/null)
    case "$registered" in
        /sys/devices/*/5-0011/backlight/5-0011) ;;
        *) step_fail lights "backlight 5-0011 not registered"; return ;;
    esac
    if is_mounted "$BACKLIGHT"; then
        step_ok lights "already bound"
        return
    fi
    rm -rf "$LIGHTS_VIEW"
    mkdir -p "$LIGHTS_VIEW" || { step_fail lights "view mkdir failed"; return; }
    for entry in "$BACKLIGHT"/*; do
        [ -e "$entry" ] || continue
        ln -s "$(readlink -f "$entry")" "$LIGHTS_VIEW/${entry##*/}"
    done
    ln -s "$registered" "$LIGHTS_VIEW/panel0-backlight"
    if ! mount -o bind "$LIGHTS_VIEW" "$BACKLIGHT"; then
        step_fail lights "bind failed"
        return
    fi
    brightness=$registered/brightness
    chown 0:1000 "$brightness" || { step_fail lights "chown failed"; return; }
    chmod 0664 "$brightness" || { step_fail lights "chmod failed"; return; }
    perms=$(stat -c '%a:%u:%g' "$brightness")
    alias_id=$(stat -c '%d:%i' "$BACKLIGHT/panel0-backlight/brightness")
    real_id=$(stat -c '%d:%i' "$brightness")
    [ "$alias_id" = "$real_id" ] || { step_fail lights "alias inode mismatch"; return; }
    step_ok lights "brightness=$perms alias=$alias_id"
}

verify_lights()
{
    is_mounted "$BACKLIGHT" && step_ok lights "verified" || step_fail lights "not bound"
}

# ---------------------------------------------------------------- 5. PDB
PDB_BLOCK=/dev/block/bootdevice
PDB_TARGET=$PDB_BLOCK/by-name/frp

apply_pdb()
{
    if [ "$(getprop ro.frp.pst)" != "$PDB_TARGET" ]; then
        step_fail pdb "ro.frp.pst=$(getprop ro.frp.pst)"
        return
    fi
    if [ -e "$PDB_BLOCK" ] && [ ! -L "$PDB_TARGET" ]; then
        step_fail pdb "$PDB_BLOCK exists and is not our symlink"
        return
    fi
    # Only reuse a symlink that already points at this-boot RAM loop fixture.
    # A pre-existing FRP symlink onto the real UFS partition must not be kept.
    if [ -L "$PDB_TARGET" ]; then
        existing=$(readlink -f "$PDB_TARGET" 2>/dev/null || true)
        backing=
        case "$existing" in
            /dev/block/loop[0-9]*)
                backing=$(cat "/sys/class/block/${existing##*/}/loop/backing_file" 2>/dev/null || true)
                case "$backing" in
                    /data/local/tmp/tb371fc-pdb.*/pdb-test.raw)
                        step_ok pdb "already attached -> $existing ($backing)"
                        return
                        ;;
                esac
                ;;
        esac
        log "PDB replacing non-fixture symlink $(readlink "$PDB_TARGET") -> ${existing:-unresolved} backing=${backing:-none}"
    fi
    dir=$(mktemp -d /data/local/tmp/tb371fc-pdb.XXXXXX) || { step_fail pdb "mktemp failed"; return; }
    scratch=$dir/pdb-test.raw
    if ! truncate -s 524288 "$scratch" 2>/dev/null; then
        dd if=/dev/zero of="$scratch" bs=1024 count=512 2>/dev/null || { step_fail pdb "scratch create failed"; return; }
    fi
    loop=$(losetup -f -s "$scratch") || { step_fail pdb "losetup failed"; return; }
    case "$loop" in
        /dev/block/loop[0-9]*) ;;
        *) step_fail pdb "unexpected loop device $loop"; return ;;
    esac
    loop_sysfs=/sys/class/block/${loop##*/}
    if [ "$(cat "$loop_sysfs/loop/backing_file")" != "$scratch" ]; then
        step_fail pdb "loop backing mismatch"
        return
    fi
    if [ "$(cat "$loop_sysfs/size")" != 1024 ]; then
        step_fail pdb "loop size $(cat "$loop_sysfs/size") != 1024"
        return
    fi
    chown 0:1000 "$loop" && chmod 0660 "$loop" || { step_fail pdb "loop perm failed"; return; }
    mkdir -p "$PDB_BLOCK/by-name" || { step_fail pdb "mkdir failed"; return; }
    ln -sfn "$loop" "$PDB_TARGET" || { step_fail pdb "symlink failed"; return; }
    step_ok pdb "$PDB_TARGET -> $loop ($(stat -c '%a:%u:%g' "$loop"))"
}

verify_pdb()
{
    if [ -L "$PDB_TARGET" ] && [ -e "$PDB_TARGET" ]; then
        existing=$(readlink -f "$PDB_TARGET" 2>/dev/null || true)
        backing=$(cat "/sys/class/block/${existing##*/}/loop/backing_file" 2>/dev/null || true)
        case "$existing" in
            /dev/block/loop[0-9]*)
                case "$backing" in
                    /data/local/tmp/tb371fc-pdb.*/pdb-test.raw)
                        step_ok pdb "verified -> $existing ($backing)"
                        return
                        ;;
                esac
                ;;
        esac
        step_fail pdb "not our RAM loop -> ${existing:-unresolved} backing=${backing:-none}"
    else
        step_fail pdb "not attached"
    fi
}

# ---------------------------------------------------------------- 6. fingerprint
FP_SRC=/vendor/etc/permissions/tb371fc-no-fingerprint.xml
FP_DST=/vendor/etc/permissions/android.hardware.fingerprint.xml

apply_fingerprint()
{
    if [ ! -r "$FP_SRC" ]; then
        step_fail fingerprint "overlay xml missing"
        return
    fi
    if is_mounted "$FP_DST"; then
        step_ok fingerprint "already bound"
        return
    fi
    if ! mount --bind "$FP_SRC" "$FP_DST"; then
        step_fail fingerprint "bind failed"
        return
    fi
    if grep -q 'unavailable-feature name="android.hardware.fingerprint"' "$FP_DST"; then
        step_ok fingerprint "feature marked unavailable"
    else
        step_fail fingerprint "overlay content not visible"
    fi
}

verify_fingerprint()
{
    grep -q 'unavailable-feature name="android.hardware.fingerprint"' "$FP_DST" 2>/dev/null \
        && step_ok fingerprint "verified" || step_fail fingerprint "not overlaid"
}

# ---------------------------------------------------------------- 7. console
apply_console()
{
    dmesg -n 4 || { step_fail console "dmesg -n failed"; return; }
    level=$(cut -d' ' -f1 /proc/sys/kernel/printk)
    [ "$level" = 4 ] && step_ok console "printk console level=4" || step_fail console "level=$level"
}

verify_console()
{
    level=$(cut -d' ' -f1 /proc/sys/kernel/printk)
    [ "$level" = 4 ] && step_ok console "verified" || step_fail console "drifted level=$level"
}

# ---------------------------------------------------------------- run
if [ "$MODE" = apply ]; then
    apply_memfd
    apply_dexopt
    apply_audio
    apply_lights
    apply_pdb
    apply_fingerprint
    apply_console
else
    verify_memfd
    verify_dexopt
    verify_audio
    verify_lights
    verify_pdb
    verify_fingerprint
    verify_console
fi

elapsed=$(awk -v s="$started" -v n="$(cat /proc/uptime | cut -d' ' -f1)" 'BEGIN { printf "%.1f", n - s }')
log "DONE mode=$MODE ok=$ok_count fail=$fail_count elapsed=${elapsed}s failed=[${failed_steps# }]"

# Fail loudly: init logs the failed exec, and the DONE marker carries the detail.
[ "$fail_count" -eq 0 ]
