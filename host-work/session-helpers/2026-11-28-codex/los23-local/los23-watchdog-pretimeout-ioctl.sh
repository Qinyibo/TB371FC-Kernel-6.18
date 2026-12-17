# Read the registered device number from sysfs, then release the fd before Android.
if IFS=: read -r watchdog_major watchdog_minor < /sys/class/watchdog/watchdog0/dev &&
    "$bb" mknod -m 0600 /dev/tb371fc-watchdog c "$watchdog_major" "$watchdog_minor" &&
    /bin/tb371fc-set-watchdog-pretimeout /dev/tb371fc-watchdog 2> /dev/kmsg &&
    read -r current_pretimeout < /sys/class/watchdog/watchdog0/pretimeout &&
    [ "$current_pretimeout" = 15 ]; then
    printf '<6>TB371FC_NATIVE_WATCHDOG_PRETIMEOUT seconds=15 via_ioctl\n' > /dev/kmsg
else
    printf '<4>TB371FC_NATIVE_WATCHDOG_PRETIMEOUT_UNAVAILABLE via_ioctl\n' > /dev/kmsg
fi
