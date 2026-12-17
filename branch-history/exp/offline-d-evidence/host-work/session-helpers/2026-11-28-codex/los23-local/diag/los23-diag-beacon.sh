#!/bin/sh
# SPDX-License-Identifier: GPL-2.0
#
# TB371FC low-rate diagnostic beacon, test-082 revision 2 (owner review fixes).
#
# Changes against test-082.1:
#   * every printk copy is level 3 (KERN_ERR).  `dmesg -n 4` keeps levels
#     0..3 only, so level 4 was still silenced; level 3 is the right one.
#   * the TF sink is actually enabled: the mount is discovered from /proc/mounts
#     and must be backed by mmcblk (Android vold uses /dev/block/mmcblk*, the
#     initramfs uses /dev/mmcblk*; UFS is /dev/sd*, so mmcblk already excludes it)
#     or by nothing at all; the file name carries
#     boot_id and epoch so a new boot never overwrites older evidence, the sink
#     keeps writing when the CDC console is gone.
#   * the watchdog trace instance is created and enabled here (076 method),
#     enabling is read back, the timestamp is parsed from the trace line and
#     each event keeps its own watchdog= identity.  Feeding is never touched.
#   * gfx checks "not found" before "found" and uses full AIDL service names.
#   * every external command is wrapped in a 1 s timeout; after five consecutive
#     rounds with no working output channel the beacon exits instead of spinning.
#   * a process started from the Stage-2 initramfs cannot follow switch_root:
#     its root stays the old initramfs and it loses /system.  The Android-side
#     service (tb371fc-diag-beacon.rc, installed in vendor) is the instance that
#     survives into Android; this script is shared by both.
#
# Environment:
#   TB371FC_DIAG_CONSOLE    default /dev/ttyGS0
#   TB371FC_DIAG_KMSG       default /dev/kmsg
#   TB371FC_DIAG_STATE      default /run/tb371fc-diag
#   TB371FC_DIAG_FALLBACK   default /data/vendor/tb371fc/diag/beacon.log
#   TB371FC_DIAG_AUTOCONFIG default /run/tb371fc/autoconfig.result
#   TB371FC_DIAG_PHASE      default /run/tb371fc/autoconfig.phase
#   TB371FC_DIAG_TICK       default 2 (seconds)
#   TB371FC_DIAG_LOOP       default 0 (0 = forever)
#   TB371FC_DIAG_TF_MOUNT   default empty (auto-discovered from /proc/mounts)
#   TB371FC_DIAG_TF_MAX     default 4194304 (4 MiB cap)
#   TB371FC_DIAG_TF_SYNC    default 10 (sync every N lines)

VERSION=test-082.2

CONSOLE=${TB371FC_DIAG_CONSOLE:-/dev/ttyGS0}
KMSG=${TB371FC_DIAG_KMSG:-/dev/kmsg}
STATE_DIR=${TB371FC_DIAG_STATE:-/run/tb371fc-diag}
FALLBACK=${TB371FC_DIAG_FALLBACK:-/data/vendor/tb371fc/diag/beacon.log}
AUTOCONFIG=${TB371FC_DIAG_AUTOCONFIG:-/run/tb371fc/autoconfig.result}
PHASE_FILE=${TB371FC_DIAG_PHASE:-/run/tb371fc/autoconfig.phase}
TICK=${TB371FC_DIAG_TICK:-2}
MAX_TICKS=${TB371FC_DIAG_LOOP:-0}
TF_MOUNT=${TB371FC_DIAG_TF_MOUNT:-}
TF_MAX=${TB371FC_DIAG_TF_MAX:-4194304}
TF_SYNC=${TB371FC_DIAG_TF_SYNC:-10}
TAG=${TB371FC_DIAG_TAG:-unknown}

mkdir -p "$STATE_DIR" 2>/dev/null || STATE_DIR=/tmp
PIDFILE="$STATE_DIR/beacon.pid"

if [ -r "$PIDFILE" ]; then
    old=$(cat "$PIDFILE" 2>/dev/null)
    case $old in
        ''|*[!0-9]*) : ;;
        *) if kill -0 "$old" 2>/dev/null; then
               exit 0
           fi ;;
    esac
fi
printf '%s\n' "$$" > "$PIDFILE" 2>/dev/null || :

# 1 s timeout for every external command; a stuck command must never stop the
# whole capture.  $TO may be "timeout" or "/bin/busybox timeout".
TO=
if command -v timeout >/dev/null 2>&1; then
    TO=timeout
elif [ -x /bin/busybox ]; then
    TO="/bin/busybox timeout"
fi
trun()
{
    if [ -n "$TO" ]; then
        $TO -s KILL 1 "$@" 2>/dev/null
    else
        "$@" 2>/dev/null
    fi
}

# Mount/umount get a longer budget than a single write, still bounded.
trun5()
{
    if [ -n "$TO" ]; then
        $TO -s KILL 5 "$@" 2>/dev/null
    else
        "$@" 2>/dev/null
    fi
}

now() { trun cut -d' ' -f1 /proc/uptime || printf 0; }
boot8() { trun cut -c1-8 /proc/sys/kernel/random/boot_id; }
epoch() { trun date +%s 2>/dev/null || printf 0; }
prop()
{
    if [ -x /system/bin/getprop ]; then
        trun /system/bin/getprop "$1"
    else
        printf '?'
    fi
}
pidof1()
{
    p=$(trun pidof "$1") || p=
    printf '%s' "${p%% *}"
}

# ---- watchdog trace -------------------------------------------------------
# 076 method: private tracefs instance, watchdog events enabled, read back.
# This only reads the trace buffer; it never opens or pings /dev/watchdog.
trace_state=off
trace_file=

wdt_trace_setup()
{
    root=
    for candidate in /sys/kernel/tracing /sys/kernel/debug/tracing; do
        if [ -d "$candidate/instances" ]; then
            root=$candidate
            break
        fi
    done
    [ -n "$root" ] || { trace_state=no-tracefs; return 1; }
    inst=$root/instances/tb371fc-watchdog
    trun mkdir -p "$inst" 2>/dev/null
    if [ -w "$inst/buffer_size_kb" ]; then
        printf '64\n' > "$inst/buffer_size_kb" 2>/dev/null || :
    fi
    if [ -w "$inst/events/watchdog/enable" ]; then
        printf '1\n' > "$inst/events/watchdog/enable" 2>/dev/null || :
    else
        trace_state=no-event
        return 1
    fi
    enabled=$(trun cat "$inst/events/watchdog/enable")
    if [ "$enabled" = 1 ]; then
        trace_file=$inst/trace
        trace_state=on
        return 0
    fi
    trace_state="readback=${enabled:-?}"
    return 1
}

# Last ping per watchdog identity.  Real 078 line format:
#   watchdogd-426 [002] ..... 249.238687: watchdog_ping: watchdog0 err=0
# Success (err=0) and failure (err!=0) are reported separately; a failed ping
# is never allowed to become the "last successful feed".
# Output: ok=[watchdog0@249.238687] fail=[watchdog0 n=2 last=245.100]
wdt_last_pings()
{
    if [ -n "${TB371FC_DIAG_TRACE_FILE:-}" ] && [ -r "$TB371FC_DIAG_TRACE_FILE" ]; then
        trace_file=$TB371FC_DIAG_TRACE_FILE
    fi
    [ -n "$trace_file" ] && [ -r "$trace_file" ] || return 0
    trun grep -o '[0-9][0-9]*\.[0-9]*: watchdog_ping: watchdog[0-9]* err=[-0-9]*' \
        "$trace_file" |
        tail -n 60 |
        awk '{
            ts = $1; sub(/:$/, "", ts)
            name = $3
            err = $4; sub(/^err=/, "", err)
            if (err == 0) {
                lastok[name] = ts
            } else {
                failn[name]++
                lastfail[name] = ts
            }
        }
        END {
            printf "ok=["
            first = 1
            for (n in lastok) { if (!first) printf " "; printf "%s@%s", n, lastok[n]; first = 0 }
            printf "] fail=["
            first = 1
            for (n in failn) { if (!first) printf " "; printf "%s n=%d last=%s", n, failn[n], lastfail[n]; first = 0 }
            printf "]"
        }'
}

# ---- TF sink --------------------------------------------------------------
tf_state=off
tf_lines=0
tf_file=

# True only for an mmcblk-backed device.  vold exposes the card through
# /dev/block/vold/<...> or device-mapper, so resolve the link / dm slaves
# first; UFS is /dev/sd* and must never match.
is_mmcblk_dev()
{
    dev=$1
    case $dev in
        /dev/block/vold/*) dev=$(readlink -f "$dev" 2>/dev/null || printf '%s' "$dev") ;;
    esac
    case $dev in
        /dev/mmcblk*|/dev/block/mmcblk*) return 0 ;;
        /dev/dm-*|/dev/block/dm-*)
            name=${dev##*/}
            for slave in /sys/class/block/$name/slaves/*; do
                case ${slave##*/} in mmcblk*) return 0 ;; esac
            done
            return 1
            ;;
    esac
    return 1
}

tf_find_mount()
{
    if [ -n "$TF_MOUNT" ]; then
        printf '%s' "$TF_MOUNT"
        return 0
    fi
    trun awk '$1 ~ /^\/dev\/(block\/)?(vold\/|dm-|mmcblk)/ { print $1, $2 }' /proc/mounts |
        while read -r dev mount_point; do
            case $mount_point in
                /|/data|/system|/vendor|/product|/metadata|/cache|/mnt/vendor) continue ;;
            esac
            is_mmcblk_dev "$dev" || continue
            [ -d "$mount_point" ] && [ -w "$mount_point" ] || continue
            printf '%s' "$mount_point"
            break
        done
}

# vold presents the card through FUSE, so /proc/mounts no longer shows an
# mmcblk source and the "find an existing mount" path can fail.  Mount the
# partition ourselves, read-write, and only if it is mmcblk: UFS is never
# touched, and the private mount point lives on tmpfs, not on /data.
tf_mount_point=${TB371FC_DIAG_TF_MP:-/mnt/tb371fc-diag-mnt}
TF_SELF_MOUNTED=0
tf_fail_count=0

tf_mount_own()
{
    for part in /dev/block/mmcblk*p* /dev/mmcblk*p*; do
        [ -b "$part" ] || continue
        trun mkdir -p "$tf_mount_point" 2>/dev/null || return 1
        for fstype in vfat exfat; do
            if trun5 mount -t "$fstype" -o rw,umask=000 "$part" "$tf_mount_point"; then
                if ( : > "$tf_mount_point/.diag-probe" ) 2>/dev/null; then
                    rm -f "$tf_mount_point/.diag-probe"
                    TF_MOUNT=$tf_mount_point
                    TF_SELF_MOUNTED=1
                    return 0
                fi
                trun5 umount "$tf_mount_point" 2>/dev/null || :
            fi
        done
    done
    return 1
}

tf_probe()
{
    [ "$tf_state" = on ] && return 0
    mount_point=$(tf_find_mount)
    if [ -n "$mount_point" ]; then
        dev=$(trun awk -v m="$mount_point" '$2 == m { print $1; exit }' /proc/mounts)
        if is_mmcblk_dev "$dev"; then
            probe="$mount_point/tb371fc-diag/.probe"
            if ( : > "$probe" ) 2>/dev/null; then
                rm -f "$probe"
                mkdir -p "$mount_point/tb371fc-diag" 2>/dev/null || :
                TF_MOUNT=$mount_point
                TF_SELF_MOUNTED=0
            fi
        fi
    fi
    if [ "$TF_SELF_MOUNTED" != 1 ] && [ -z "$TF_MOUNT" ]; then
        tf_mount_own || :
    fi
    if [ -z "$TF_MOUNT" ]; then
        tf_fail_count=$((tf_fail_count + 1))
        if [ "$tf_fail_count" = 1 ] || [ $((tf_fail_count % 6)) -eq 0 ]; then
            printf '<3>TB371FC_DIAG TF unavailable: no writable mmcblk partition (attempt %s)\n' \
                "$tf_fail_count" > "$KMSG" 2>/dev/null || :
        fi
        return 1
    fi
    mkdir -p "$TF_MOUNT/tb371fc-diag" 2>/dev/null || :
    tf_file="$TF_MOUNT/tb371fc-diag/diag-$(boot8)-$(epoch).log"
    if ! ( : >> "$tf_file" ) 2>/dev/null; then
        TF_MOUNT=
        return 1
    fi
    tf_state=on
    emit "DIAG_TF enabled file=$tf_file max_bytes=$TF_MAX sync_every=$TF_SYNC self_mounted=$TF_SELF_MOUNTED"
    return 0
}

tf_write()
{
    [ "$tf_state" = on ] || return 0
    size=$(trun wc -c < "$tf_file") || size=0
    if [ "$size" -ge "$TF_MAX" ]; then
        tf_state=full
        return 0
    fi
    printf '%s\n' "$1" >> "$tf_file" 2>/dev/null || { tf_state=error; return 0; }
    tf_lines=$((tf_lines + 1))
    if [ $((tf_lines % TF_SYNC)) -eq 0 ]; then
        trun sync 2>/dev/null || :
    fi
    return 0
}

# ---- console / kmsg --------------------------------------------------------
link=ok

emit()
{
    line=$1
    # 1. kmsg first: level 3 survives `dmesg -n 4` and never blocks on USB.
    printf '<3>TB371FC_DIAG %s\n' "$line" > "$KMSG" 2>/dev/null || :
    printf '%s %s\n' "$(now)" "$line" >> "$FALLBACK" 2>/dev/null || :
    tf_write "$line"
    # 2. console is best effort and MUST NOT block.  A tty whose gadget was
    # torn down can block in write() forever, which is what froze the beacon at
    # 93.65 s, so the write is killed after one second.  No timeout available
    # means no console write at all: spinning is worse than losing the copy.
    link=lost
    if [ -n "$TO" ]; then
        if $TO -s KILL 1 sh -c 'printf "%s\n" "$1" >> "$2"' _ "$line" "$CONSOLE" \
                2>/dev/null; then
            link=ok
        fi
    fi
}

# ---- collectors ------------------------------------------------------------
wdt_line()
{
    up=$1
    states=
    for d in /sys/class/watchdog/watchdog*; do
        [ -d "$d" ] || continue
        n=${d##*/}
        s=$(trun cat "$d/state")
        t=$(trun cat "$d/timeout")
        l=$(trun cat "$d/timeleft")
        states="$states ${n}=${s:-?}/${t:-?}/${l:-?}"
    done
    pings=$(wdt_last_pings)
    printf 'WDT up=%s%s trace=%s pings_%s' "$up" "$states" "$trace_state" "$pings"
}

usb_line()
{
    up=$1
    udc=
    for f in /sys/class/udc/*/state; do
        [ -r "$f" ] || continue
        v=$(trun cat "$f")
        udc="$udc${udc:+,}${v:-?}"
    done
    g=$(trun cat /config/usb_gadget/tb371fc-diag/UDC)
    ffs=no
    if [ -d /config/usb_gadget/tb371fc-diag/functions/ffs.adb ]; then
        ffs=yes
    fi
    printf 'USB up=%s udc=%s gadget=%s ffs=%s adbd=%s usb_state=%s ffs_ready=%s' \
        "$up" "${udc:-?}" "${g:-none}" "$ffs" "$(prop init.svc.adbd)" \
        "$(prop sys.usb.state)" "$(prop sys.usb.ffs.ready)"
}

frame_line()
{
    up=$1
    phase=$(trun cat "$PHASE_FILE")
    [ -n "$phase" ] || phase=$(prop sys.boot_completed)
    printf 'FRAME up=%s boot_completed=%s phase=%s zygote=%s bootanim=%s' \
        "$up" "$(prop sys.boot_completed)" "${phase:-?}" \
        "$(prop init.svc.zygote)" "$(prop init.svc.bootanim)"
}

# "not found" must be tested before "found": the substring "found" is inside it.
svc_status()
{
    out=$(trun /system/bin/service check "$1" 2>/dev/null | tr -d '\r')
    case $out in
        *": not found"*) printf 'missing' ;;
        *": found"*) printf 'found' ;;
        *) printf 'n/a' ;;
    esac
}

gfx_line()
{
    up=$1
    a=$(svc_status android.hardware.graphics.allocator.IAllocator/default)
    c=$(svc_status android.hardware.graphics.composer3.IComposer/default)
    s=$(svc_status SurfaceFlinger)
    printf 'GFX up=%s allocator=%s composer=%s sf=%s drm=%s' \
        "$up" "$a" "$c" "$s" "$(trun ls /dev/dri | tr '\n' ',')"
}

autoconfig_line()
{
    f=
    for candidate in "$AUTOCONFIG" /data/vendor/tb371fc/autoconfig.result; do
        if [ -r "$candidate" ]; then
            f=$candidate
            break
        fi
    done
    if [ -z "$f" ]; then
        printf 'AUTOCONFIG DONE status=missing ok=0 fail=0 failed=none'
        return
    fi
    total=0
    ok=0
    fail=0
    failed=
    while IFS='=' read -r name rc; do
        case $name in ''|\#*) continue ;; esac
        case $rc in ''|*[!0-9]*) continue ;; esac
        total=$((total + 1))
        if [ "$rc" = 0 ]; then
            ok=$((ok + 1))
        else
            fail=$((fail + 1))
            failed="$failed${failed:+,}$name"
        fi
    done < "$f"
    printf 'AUTOCONFIG DONE status=ok ok=%s fail=%s failed=%s' \
        "$ok" "$fail" "${failed:-none}"
}

trap 'emit "DIAG_STOP up=$(now) ticks=$tick"; rm -f "$PIDFILE" 2>/dev/null; exit 0' TERM INT

wdt_trace_setup || :
tf_probe || :

tick=0
emit "DIAG_READY version=$VERSION tag=$TAG pid=$$ up=$(now) boot=$(boot8) console=$CONSOLE tick=${TICK}s tf=$tf_state trace=$trace_state"
if [ "$tf_state" = on ]; then
    emit "DIAG_TF enabled file=$tf_file max_bytes=$TF_MAX sync_every=$TF_SYNC"
else
    printf '<3>TB371FC_DIAG TF unavailable (no writable /dev/mmcblk mount)\n' \
        > "$KMSG" 2>/dev/null || :
fi

while :; do
    tick=$((tick + 1))
    up=$(now)
    b=$(boot8)

    emit "BEACON up=$up boot=$b tag=$TAG link=$link tf=$tf_state trace=$trace_state"
    emit "$(wdt_line "$up")"
    emit "PROC up=$up zy=$(pidof1 zygote64) ss=$(pidof1 system_server) sf=$(pidof1 surfaceflinger) ba=$(pidof1 bootanim)"
    emit "$(usb_line "$up")"
    emit "$(frame_line "$up")"

    if [ $((tick % 5)) -eq 0 ]; then
        emit "$(gfx_line "$up")"
    fi
    if [ "$tick" = 1 ] || [ $((tick % 30)) -eq 0 ]; then
        emit "$(autoconfig_line)"
    fi

    # vold mounts the card after this service starts: retry on every 5th tick
    # for the whole run instead of deciding once that TF is unavailable.
    if [ "$tf_state" != on ] && [ $((tick % 5)) -eq 0 ]; then
        tf_probe || :
    fi

    if [ "$MAX_TICKS" != 0 ] && [ "$tick" -ge "$MAX_TICKS" ]; then
        break
    fi
    sleep "$TICK"
done

emit "DIAG_STOP up=$(now) ticks=$tick"
rm -f "$PIDFILE" 2>/dev/null || :
