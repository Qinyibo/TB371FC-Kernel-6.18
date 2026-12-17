#!/bin/busybox sh

bb=/bin/busybox
# The diagnostic initramfs has no device manager. Verify the singleton
# kernel render node and create its character device if needed.
render_node()
{
    render=
    for entry in /sys/class/drm/renderD*; do
        [ -r "$entry/dev" ] || continue
        [ -z "$render" ] || return 1
        render=$entry
    done
    [ -n "$render" ] || return 1
    read -r number < "$render/dev" || return 1
    major=${number%:*}
    minor=${number#*:}
    case "$major" in ''|*[!0-9]*) return 1 ;; esac
    case "$minor" in ''|*[!0-9]*) return 1 ;; esac
    "$bb" mkdir -p /dev/dri || return 1
    node=/dev/dri/${render##*/}
    [ -c "$node" ] || "$bb" mknod -m 0600 "$node" c "$major" "$minor"
}

report_gpu()
{
    for device in 3d00000.gpu 3d6a000.gmu; do
        path=/sys/bus/platform/devices/$device
        driver=$("$bb" readlink -f "$path/driver")
        [ -L "$path/driver" ] || driver=unbound
        printf '%s driver=%s\n' "$device" "${driver##*/}"
    done
    if render_node; then
        printf 'DRM render node=%s dev=%s\n' "$node" "$number"
        "$bb" readlink -f "$render/device/driver"
        if "$bb" timeout -s KILL 15 "$bb" sh -c 'exec 3<>"$1"' sh "$node"; then
            printf 'DRM render open passed\n'
        else
            printf 'DRM render open failed\n'
            return 1
        fi
    else
        printf 'No unique DRM render node\n'
        return 1
    fi
    "$bb" dmesg | "$bb" grep -Ei 'adreno|(^|[^[:alnum:]])gmu([^[:alnum:]]|$)|a650|zap' | "$bb" tail -n 40
}

run_gles()
{
    archive=/test/adreno-runtime.tar.gz
    runtime=/dev/tb371fc-adreno
    [ -r "$archive" ] || { printf 'The Adreno userspace runtime was omitted\n'; return 1; }
    render_node || return 1
    if [ ! -f "$runtime/ready" ]; then
        "$bb" mkdir -p "$runtime" &&
            "$bb" tar -xzf "$archive" -C "$runtime" &&
            "$bb" touch "$runtime/ready" || return 1
    fi
    export LD_LIBRARY_PATH="$runtime/lib"
    export GBM_BACKENDS_PATH="$runtime/lib/gbm"
    "$bb" timeout -s KILL 25 "$runtime/lib/ld-linux-aarch64.so.1" \
        --library-path "$runtime/lib" "$runtime/bin/check-adreno650" "$node" 2>&1
    status=$?
    printf 'GLES process exit=%s\n' "$status"
    return "$status"
}

case "$1" in
    probe) report_gpu ;;
    render) run_gles ;;
    *) exit 2 ;;
esac
