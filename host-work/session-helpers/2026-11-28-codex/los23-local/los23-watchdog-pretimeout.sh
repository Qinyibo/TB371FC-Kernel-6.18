# Leave the 30 s timeout under Android watchdogd control.
watchdog_pretimeout=/sys/class/watchdog/watchdog0/pretimeout
if [ -w "$watchdog_pretimeout" ] &&
    printf '15\n' > "$watchdog_pretimeout" &&
    read -r current_pretimeout < "$watchdog_pretimeout" &&
    [ "$current_pretimeout" = 15 ]; then
    printf '<6>TB371FC_NATIVE_WATCHDOG_PRETIMEOUT seconds=15\n' > /dev/kmsg
else
    printf '<4>TB371FC_NATIVE_WATCHDOG_PRETIMEOUT_UNAVAILABLE\n' > /dev/kmsg
fi
