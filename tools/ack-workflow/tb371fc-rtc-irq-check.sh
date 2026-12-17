#!/system/bin/sh
# Observe a one-shot RTC alarm on an awake TB371FC.
set -eu

test "$(id -u)" = 0
test "$(getprop ro.adb.secure)" = 1
test "$(getprop ro.boot.hardware)" = tb371fc
test "$(uname -r)" = 6.18.65-tb371fc-android16-firststage
timeout 3 dumpsys power | grep -q 'mWakefulness=Awake'

rtc=
for device in /sys/class/rtc/rtc*; do
	node=$(readlink -f "$device/device/of_node" 2>/dev/null || true)
	case "$node" in
		*/soc@0/spmi@c440000/pmic@0/rtc@6000) rtc=$device; break ;;
	esac
done
test -n "$rtc" || { echo "PM8150 RTC not bound" >&2; exit 2; }
alarm=$rtc/wakealarm
test -w "$alarm"
test "$(cat "$rtc/device/power/wakeup")" = enabled
test -z "$(cat "$alarm")" || { echo "An RTC alarm is already set" >&2; exit 2; }

irq_count() {
	awk '/pm8xxx_rtc_alarm/ {
		for (i = 2; i <= NF && $i ~ /^[0-9]+$/; i++) count += $i
		found = 1
	}
	END { if (!found) exit 1; print count + 0 }' /proc/interrupts
}

before=$(irq_count)
printf 'rtc=%s rtc_seconds=%s alarm_irq_before=%s\n' "$rtc" "$(cat "$rtc/since_epoch")" "$before"

# Clear just our alarm if it has not fired.
scheduled=
cleanup() {
	if [ -n "$scheduled" ] && [ "$(cat "$alarm")" = "$scheduled" ]; then
		printf '0\n' > "$alarm"
	fi
}
trap cleanup EXIT
trap 'exit 1' HUP INT TERM
printf '+8\n' > "$alarm"
scheduled=$(cat "$alarm")
case "$scheduled" in ""|*[!0-9]*) exit 3 ;; esac
printf 'armed_rtc_epoch=%s\n' "$scheduled"

for attempt in $(seq 1 15); do
	sleep 1
	after=$(irq_count)
	if [ "$after" -gt "$before" ]; then
		timeout 3 dumpsys power | grep -q 'mWakefulness=Awake'
		printf 'alarm_irq_after=%s awake_alarm=pass\n' "$after"
		exit 0
	fi
done

echo "Alarm IRQ did not increment while the tablet was awake" >&2
exit 4
