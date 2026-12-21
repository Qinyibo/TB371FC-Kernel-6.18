#!/system/bin/sh
set -u
echo "=== SYSUI_HASH_PID ==="
sha256sum /system/system_ext/priv-app/SystemUI/SystemUI.apk
SYSUI_PID0=$(pidof com.android.systemui)
echo "SYSUI_PID0=$SYSUI_PID0"

echo "=== WAKE + UNLOCK + HOME ==="
input keyevent KEYCODE_WAKEUP
sleep 0.5
wm dismiss-keyguard
sleep 0.5
input keyevent KEYCODE_HOME
sleep 1.0
dumpsys window | grep -E "mCurrentRotation=|mAppRotation=|DisplayFrames|init=|cur=" | head -n 6
ORIG_ACCEL=$(settings get system accelerometer_rotation)
ORIG_ROT=$(settings get system user_rotation)
echo "ORIG_ACCEL=$ORIG_ACCEL ORIG_ROT=$ORIG_ROT"

check_shade() {
    LABEL="$1"
    X="$2"
    Y0="$3"
    Y1="$4"
    input swipe "$X" "$Y0" "$X" "$Y1" 250
    sleep 0.8
    OPEN=$(dumpsys window windows | grep -E "mCurrentFocus=|mFocusedApp=" | head -n 2)
    SHADE=$(dumpsys activity service com.android.systemui/.SystemUIService 2>/dev/null | grep -E "NotificationShade|PanelView|mPanelExpanded|isShadeFullyExpanded|mExpandedFraction|mTracking=" | head -n 8 || true)
    VIS=$(dumpsys SurfaceFlinger --list | grep -i "NotificationShade" | head -n 3 || true)
    WIN=$(dumpsys window windows | grep -A 8 "NotificationShade" | grep -E "mViewVisibility|isOnScreen|mHasSurface|ty=" | head -n 6 || true)
    echo "--- $LABEL (open $X:$Y0->$Y1) ---"
    echo "$OPEN"
    echo "$WIN"
    # Collapse back up
    input swipe "$X" "$Y1" "$X" "$Y0" 200
    sleep 0.7
    CLOSE=$(dumpsys window windows | grep -E "mCurrentFocus=|mFocusedApp=" | head -n 2)
    WIN2=$(dumpsys window windows | grep -A 8 "NotificationShade" | grep -E "mViewVisibility|isOnScreen" | head -n 4 || true)
    echo "--- $LABEL (collapsed) ---"
    echo "$CLOSE"
    echo "$WIN2"
}

echo "=== TEST LANDSCAPE (2944x1840) ==="
settings put system accelerometer_rotation 0
settings put system user_rotation 1
sleep 1.0
dumpsys window displays | grep -E "cur=|mCurrentRotation=" | head -n 4
check_shade "LAND_LEFT" 400 10 900
check_shade "LAND_CENTER" 1472 10 900
check_shade "LAND_RIGHT" 2544 10 900

echo "=== TEST PORTRAIT (1840x2944) ==="
settings put system user_rotation 0
sleep 1.0
dumpsys window displays | grep -E "cur=|mCurrentRotation=" | head -n 4
check_shade "PORT_LEFT" 300 10 1100
check_shade "PORT_CENTER" 920 10 1100
check_shade "PORT_RIGHT" 1540 10 1100

echo "=== RESTORE ROTATION ==="
if [ -n "${ORIG_ROT:-}" ] && [ "$ORIG_ROT" != "null" ]; then
    settings put system user_rotation "$ORIG_ROT"
else
    settings delete system user_rotation >/dev/null 2>&1 || true
fi
if [ -n "${ORIG_ACCEL:-}" ] && [ "$ORIG_ACCEL" != "null" ]; then
    settings put system accelerometer_rotation "$ORIG_ACCEL"
else
    settings delete system accelerometer_rotation >/dev/null 2>&1 || true
fi
sleep 0.8
input keyevent KEYCODE_HOME
sleep 0.5

SYSUI_PID1=$(pidof com.android.systemui)
echo "SYSUI_PID1=$SYSUI_PID1"
echo "=== SYSUI_CRASH_ANR ==="
logcat -d -t 800 | grep -iE "AndroidRuntime|FATAL|ANR in com.android.systemui|SystemUI.*Exception" | tail -n 10 || true
echo "=== TOMBSTONES ==="
ls -lt /data/tombstones/ 2>/dev/null | head -n 6
echo "=== VOL ==="
cmd media_session volume --stream 3 --get | tail -n 1
