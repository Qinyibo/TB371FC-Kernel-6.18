$(call inherit-product, vendor/lineage/config/common_full_tablet_wifionly.mk)

PRODUCT_NAME := tb371fc_lineage
PRODUCT_DEVICE := tb371fc
PRODUCT_BRAND := Lenovo
PRODUCT_MODEL := TB371FC
PRODUCT_MANUFACTURER := Lenovo

# Codec2 V4L2 is built from this repository and installed through its vendor APEX.
PRODUCT_PACKAGES += \
    com.android.hardware.media.c2.v4l2

# The board-specific camera, audio, fingerprint, sensor and gralloc implementations
# remain external vendor inputs. Their source or permitted redistribution must be
# supplied before this product can pass a complete Android build.
