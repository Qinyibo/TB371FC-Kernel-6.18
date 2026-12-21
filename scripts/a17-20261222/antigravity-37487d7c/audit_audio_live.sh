echo "=== AUDIO EFFECTS CONFIG (live) ==="
sha256sum /vendor/etc/audio_effects_config.xml
grep -nE "jamesdsp|dynamics_processing|postprocess|deviceEffects|spatializer" /vendor/etc/audio_effects_config.xml
echo "=== SPATIALIZER PROP ==="
getprop ro.audio.spatializer_enabled
echo "=== JAMESDSP SO IN APEX ==="
ls -lh /apex/com.android.hardware.audio/lib64/soundfx/libjamesdspaidl.so /apex/com.android.hardware.audio/lib64/soundfx/libdynamicsprocessingaidl.so 2>&1
echo "=== AUDIO HAL EFFECTS LOADED ==="
dumpsys media.audio_flinger | grep -iE "Effect|Library|Standby:|HAL frame count|Sample rate|Format:|Channel|Process time|Underruns|disc=|err=|jitterMs" | head -n 45
echo "=== AUDIO POLICY / SPATIALIZER ==="
dumpsys media.audio_policy | grep -iE "spatializer|Speaker|Music|Deep|primary|HDMI|DP|A2DP" | head -n 30
echo "=== TFA98XX / SMARTPA / ALSA ==="
cat /proc/asound/cards
ls -la /sys/bus/i2c/drivers/tfa98xx/ 2>&1 || true
dmesg | grep -iE "tfa98|audio|snd|afe|lpass" | tail -n 20
echo "=== AUDIO EFFECT PACKAGES ==="
pm list packages | grep -iE "dsp|eq|audio|james|viper" || true
echo "=== CHECK DPFrequency LOGCAT ==="
logcat -d -s DPFrequency | wc -l
