$(call soong_config_set,tb371fc_audio,board_routes,true)
$(call inherit-product, hardware/interfaces/audio/aidl/default/audio_effects.mk)
PRODUCT_PACKAGES += com.android.hardware.audio
PRODUCT_VENDOR_PROPERTIES += ro.audio.monitorRotation=true

tb371fc_audio_files := \
    audio_policy_configuration.xml \
    primary_audio_policy_configuration.xml \
    bluetooth_audio_policy_configuration_7_0.xml \
    usb_audio_policy_configuration.xml \
    r_submix_audio_policy_configuration.xml \
    audio_policy_volumes.xml \
    default_volume_tables.xml \
    surround_sound_configuration_5_0.xml \
    mixer_paths_tb371fc.xml \
    init/init.tb371fc.audio.rc

PRODUCT_COPY_FILES += $(foreach f,$(tb371fc_audio_files),\
    device/lenovo/tb371fc/audio/$(notdir $(f)):$(TARGET_COPY_OUT_VENDOR)/etc/$(f))
PRODUCT_PACKAGES += tb371fc.audio.usb.manifest
