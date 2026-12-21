import subprocess, time
ADB = r'E:\android-sdk\platform-tools\adb.exe'
def sh(cmd):
    return subprocess.run([ADB, '-s', '<DEVICE_SERIAL>', 'shell', cmd], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=15).stdout.strip()
print('PRE_WAKE:', sh('dumpsys power | grep mWakefulness= | head -1'))
print('PRE_ROT:', sh("dumpsys input | grep -E 'Input Display 0|logicalSize|transform' | head -6"))
sh('input keyevent 224')
time.sleep(1.0)
print('FOCUS_BEFORE:', sh("dumpsys window displays | grep -E 'mCurrentFocus=|mFocusedApp=' | head -4"))
print('WIN_SIZE:', sh('wm size'))
# Swipe top-left, top-right, top-center downward (landscape or portrait depending on current size)
def test_swipe(label, x, y1=10, y2=900):
    sh('cmd statusbar collapse')
    time.sleep(0.5)
    sh(f'input touchscreen swipe {x} {y1} {x} {y2} 300')
    time.sleep(0.8)
    focus = sh("dumpsys window displays | grep -E 'mCurrentFocus=' | head -1")
    shade = sh("dumpsys activity service com.android.systemui/.SystemUIService 2>/dev/null | grep -iE 'isExpanded|currentScene|mExpandedFraction|shadeExpanded' | head -6")
    print(f'SWIPE {label} ({x},{y1}->{y2}): focus=[{focus}] shade=[{shade}]')
# inspect logical display dimensions
disp = sh("dumpsys display | grep -E 'DisplayDeviceInfo|mCurrentOrientation|mBaseDisplayInfo' | head -3")
print('DISP:', disp[:200])
test_swipe('left', 300)
test_swipe('center', 1470 if '2944' in sh('wm size') or 'r=1' in disp else 900)
test_swipe('right', 2600 if '2944' in disp or '2944' in sh("dumpsys input | grep 'logicalSize'") else 1600)
sh('cmd statusbar collapse')
sh('input keyevent 223')
time.sleep(0.5)
print('POST_WAKE:', sh('dumpsys power | grep mWakefulness= | head -1'))
