import subprocess
ADB = r'E:\android-sdk\platform-tools\adb.exe'
cmds = r"""
echo '=== POWER / FOCUS / STATUSBAR ==='
dumpsys power | grep mWakefulness= | head -1
dumpsys window displays | grep -E 'mCurrentFocus=|mSystemUiVisibility=|requestedVisibleTypes|statusBars|DisplayFrames' | head -12
echo '=== LOGCAT SHADE ==='
logcat -d -t 250 | grep -iE 'PhoneStatusBarView|StatusBarRoot|SceneContainer|ShadeTouch|TouchLogger|dispatchTouch' | tail -30
""".replace('\r\n', '\n')
p = subprocess.run([ADB, '-s', '<DEVICE_SERIAL>', 'shell', 'su 0 sh'], input=cmds.encode('utf-8'), capture_output=True, timeout=15)
print(p.stdout.decode('utf-8', 'replace'))
