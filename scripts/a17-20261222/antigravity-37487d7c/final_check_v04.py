import sys, json
sys.path.insert(0, r'<HOST_HOME>\Documents\Codex\2026-12-21\tb371fc-android-17-qpr2-ack-6-2\work')
from pad import Pair, root, sh

d = Pair(); t = d.u
print('=== XML ON DEVICE ===')
print(root(t, 'ls -laZ /vendor/etc/displayconfig/; sha256sum /vendor/etc/displayconfig/display_id_0.xml'))
print('=== DDC LOG ===')
print(sh(t, 'logcat -b system -d | grep -i DisplayDeviceConfig || true'))
print('=== DISPLAY CONFIG DUMP ===')
print(sh(t, 'dumpsys display | grep -iE "mLoadedFrom|mRawNits|mNits|mRawBacklight|mBrightnessNitsForDefaultDisplay|mDisplayDeviceConfig|mBrightnessDefault|mBacklightMinimum|mBacklightMaximum" | head -n 30'))
print('=== SF MODES & BRIGHTNESS ===')
print(sh(t, 'dumpsys SurfaceFlinger | grep -iE "activeMode=|displayBrightnessNits|sdrWhitePointNits|Hdr Luminance Info|HWC Support|hdrOutputType=" | head -n 20'))
print('=== GATE & CLEANUP ===')
print('gate:', d.gate())
print('pkgs:', sh(t, 'pm list packages -u | grep -E "tucheck|tbvideo" || echo NONE'))
print('=== DMESG ERRORS ===')
print(root(t, 'dmesg | grep -iE "underflow|smmu.*fault|iova|dpu.*error|msm_dsi.*error|dsc.*error|fifo.*empty|timeout.*vblank|commit.*fail|page_flip" || true'))
print('=== REFRESH MODES ===')
print(sh(t, 'dumpsys display | grep -oE "fps=[0-9.]+" | sort -u'))
