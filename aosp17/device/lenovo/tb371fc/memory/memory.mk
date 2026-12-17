# Android 17 creates the apps cgroup before vendor init actions run.
PRODUCT_COPY_FILES += \
    device/lenovo/tb371fc/memory/init.tb371fc.memory.rc:$(TARGET_COPY_OUT_VENDOR)/etc/init/init.tb371fc.memory.rc

# MMD owns zram. Board init selects LZ4 before MMD sets the size.
# Do not also request swapon_all or a backing device.
PRODUCT_VENDOR_PROPERTIES += mmd.zram.enabled=true

PRODUCT_SYSTEM_PROPERTIES += \
    ro.config.per_app_memcg=true \
    ro.lmk.psi_partial_stall_ms=70 \
    ro.lmk.psi_complete_stall_ms=700 \
    ro.lmk.thrashing_limit=100 \
    ro.lmk.swap_free_low_percentage=15
