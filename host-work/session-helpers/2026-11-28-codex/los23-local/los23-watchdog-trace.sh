# Runs after the transition to CDC ACM and before Android inherits PID 1.
trace=/sys/kernel/tracing
instance=$trace/instances/tb371fc-watchdog

start_watchdog_trace()
{
    if [ ! -e "$trace/events/watchdog/enable" ]; then
        "$bb" mount -t tracefs tracefs "$trace" || return 1
    fi
    "$bb" mkdir "$instance" || return 1
    printf '16\n' > "$instance/buffer_size_kb" || return 1
    printf '1\n' > "$instance/events/watchdog/enable" || return 1
    (
        printf 'TB371FC_NATIVE_WATCHDOG_TRACE_BEGIN\n'
        while IFS= read -r event; do
            printf 'TB371FC_NATIVE_WATCHDOG_TRACE %s\n' "$event"
        done < "$instance/trace_pipe"
    ) > /dev/ttyGS0 &
}

if read -r boot_id < /proc/sys/kernel/random/boot_id; then
    printf '<6>TB371FC_NATIVE_BOOT_ID %s\n' "$boot_id" > /dev/kmsg
fi
printf '<6>TB371FC_NATIVE_IMAGES_VERIFIED system vendor data before CDC rebind\n' > /dev/kmsg
if ! start_watchdog_trace; then
    printf '<4>TB371FC_NATIVE_WATCHDOG_TRACE_UNAVAILABLE\n' > /dev/kmsg
fi
