#!/system/bin/sh
echo "=== E2 HAL STOP + ZYGOTE START uptime=$(cat /proc/uptime) ==="
echo "=== MATCHING_SERVICES_BEFORE ==="
getprop | grep -iE '^\[init\.svc\.[^]]*(power|thermal|light|sensor|pasr|perf|qspm|dsp|cdsp|sscrp|adsprp)'

echo "=== STOPPING_TARGET_HALS ==="
getprop | grep -E '^\[init\.svc\.[^]]*(power|thermal|light|sensor|pasr|perf)[^]]*\]: \[(running|restarting)\]' | while IFS= read -r line; do
  svc=$(echo "$line" | sed -n 's/^\[init\.svc\.\([^]]*\)\]:.*/\1/p')
  case "$svc" in
    *surfaceflinger*|*hwcomposer*|*gpu*|*vold*|*lmkd*|*installd*|*keymint*|*gatekeeper*|*audio*|*adbd*|*watchdog*|*servicemanager*)
      echo "SKIP_PROTECTED $svc" ;;
    "")
      ;;
    *)
      echo "STOPPING $svc"
      setprop ctl.stop "$svc" ;;
  esac
done

sleep 2
echo "=== REMAINING_PROCS ==="
ps -A -o PID,USER,ARGS | grep -iE 'power|thermal|light|sensor|pasr|zygote|system_server' | grep -v grep

echo "=== STARTING_ZYGOTE ==="
setprop ctl.start zygote
setprop ctl.start zygote_secondary
echo "E2_ZYGOTE_STARTED uptime=$(cat /proc/uptime)"
