# Use the A17 upper product and build the board's vendor partition separately.
ZYGOTE_FORCE_64 := true
$(call inherit-product, $(SRC_TARGET_DIR)/product/aosp_arm64.mk)

PRODUCT_NAME := tb371fc
PRODUCT_DEVICE := tb371fc
PRODUCT_BRAND := lenovo
PRODUCT_MODEL := TB371FC
PRODUCT_CHARACTERISTICS := tablet
PRODUCT_MANUFACTURER := lenovo
PRODUCT_SHIPPING_API_LEVEL := 33

# Keep the arm64 ELF contract independent of Android 13 launch defaults.
PRODUCT_MAX_PAGE_SIZE_SUPPORTED := 16384
PRODUCT_CHECK_PREBUILT_MAX_PAGE_SIZE := true

# Preserve the tablet camera compatibility resource. Memory policy lives in memory.mk.
PRODUCT_PACKAGE_OVERLAYS += device/lenovo/tb371fc/overlay

$(call inherit-product, device/lenovo/tb371fc/audio/audio.mk)

$(call inherit-product, device/lenovo/tb371fc/memory/memory.mk)

# Window extensions are inherited once through aosp_arm64.mk and gsi_release.mk.
PRODUCT_PACKAGES += TB371FCDesktop
PRODUCT_COPY_FILES += \
    frameworks/native/data/etc/android.software.freeform_window_management.xml:$(TARGET_COPY_OUT_VENDOR)/etc/permissions/android.software.freeform_window_management.xml

PRODUCT_COPY_FILES += \
    device/lenovo/tb371fc/migration/mediaextractor.policy:$(TARGET_COPY_OUT_VENDOR)/etc/seccomp_policy/mediaextractor.policy

$(call inherit-product, device/lenovo/tb371fc/device.mk)
