PRODUCT_PACKAGES += TB371FCFramework TB371FCSettings TB371FCLauncher TB371FCWifi

PRODUCT_COPY_FILES += \
    device/lenovo/tb371fc/task_profiles.json:$(TARGET_COPY_OUT_VENDOR)/etc/task_profiles.json

# Use each service's Soong-owned init and VINTF fragments.
PRODUCT_PACKAGES += \
    android.hardware.boot-service.tb371fc \
    android.hardware.lights-service.tb371fc \
    android.hardware.power-service.tb371fc \
    android.hardware.thermal-service.tb371fc \
    android.hardware.usb-service.tb371fc \
    android.hardware.usb.gadget-service.tb371fc \
    android.hardware.wifi-service \
    wpa_supplicant

# The upper GSI product does not inherit base_vendor.mk. Select the native
# partition contracts here without bringing in its reference radio or gralloc.
PRODUCT_PACKAGES += \
    group_vendor \
    passwd_vendor \
    selinux_policy_vendor \
    vendor_compatibility_matrix.xml \
    vendor_supplemental_security_patches.xml

# ro.hardware and ro.boot.fstab_suffix both select tb371fc.
PRODUCT_COPY_FILES += \
    device/lenovo/tb371fc/rootdir/fstab.tb371fc:$(TARGET_COPY_OUT_VENDOR)/etc/fstab.tb371fc \
    device/lenovo/tb371fc/usb/gadget/android.hardware.usb.device.xml:$(TARGET_COPY_OUT_VENDOR)/etc/permissions/android.hardware.usb.device.xml \
    device/lenovo/tb371fc/rootdir/init.tb371fc.rc:$(TARGET_COPY_OUT_VENDOR)/etc/init/hw/init.tb371fc.rc \
    device/lenovo/tb371fc/rootdir/init.tb371fc.gadget.rc:$(TARGET_COPY_OUT_VENDOR)/etc/init/init.tb371fc.gadget.rc \
    device/lenovo/tb371fc/rootdir/ueventd.rc:$(TARGET_COPY_OUT_VENDOR)/etc/ueventd.rc

PRODUCT_VENDOR_PROPERTIES += \
    ro.soc.manufacturer=Qualcomm \
    ro.soc.model=SM8250-AC \
    ro.frp.pst=/dev/block/by-name/frp \
    ro.surface_flinger.primary_display_orientation=ORIENTATION_270 \
    ro.vendor.bt.bdaddr_path=/mnt/vendor/persist/bd_addr.bin

# AOSP Health uses BatteryMonitor and the same service in charger mode.
# Retain the C++ software KeyMint backend for the existing FBE keys.
PRODUCT_PACKAGES += \
    android.hardware.health-service.tb371fc \
    android.hardware.security.keymint-service \
    android.hardware.gatekeeper-service.tb371fc \
    android.hardware.bluetooth-service.default \
    android.hardware.sensors-service.multihal

$(call soong_config_set,minigbm,platform,msm)
PRODUCT_PACKAGES += \
    android.hardware.graphics.allocator-service.minigbm \
    mapper.minigbm:64 \
    android.hardware.composer.hwc3-service.drm

# Required base_vendor components for this Wi-Fi tablet.
PRODUCT_PACKAGES += \
    build_flag_vendor \
    filterPowerSupplyEvents.o \
    fs_config_dirs_nonsystem \
    fs_config_files_nonsystem \
    init_vendor \
    modprobe_vendor \
    shell_and_utilities_vendor

# Use platform feature declarations only for hardware present on this SKU.
PRODUCT_COPY_FILES += frameworks/native/data/etc/tablet_core_hardware.xml:$(TARGET_COPY_OUT_VENDOR)/etc/permissions/tablet_core_hardware.xml
tb371fc_features := \
    bluetooth_le \
    camera camera.autofocus camera.flash-autofocus camera.front \
    fingerprint \
    sensor.gyroscope sensor.light \
    sensor.stepcounter sensor.stepdetector touchscreen.multitouch.jazzhand \
    wifi
PRODUCT_COPY_FILES += $(foreach feature,$(tb371fc_features),\
    frameworks/native/data/etc/android.hardware.$(feature).xml:$(TARGET_COPY_OUT_VENDOR)/etc/permissions/android.hardware.$(feature).xml)

# Native AOSP 17 Dual-Camera AIDL V4 + Goodix Fingerprint AIDL V5 (with QSEECom).
PRODUCT_PACKAGES += \
    android.hardware.camera.provider-service.tb371fc \
    android.hardware.biometrics.fingerprint-service.tb371fc \
    qseecomd \
    fingerprint.goodix.tb371fc \
    libQSEEComAPI \
    libdrmfs \
    libgf_ca \
    libgf_hal \
    libgoodixhwfingerprint \
    libvendor.goodix.hardware.biometrics.fingerprint@2.1 \
    librpmb \
    libssd \
    libqisl \
    libspl \
    libion.tb371fc

# Only immutable data from the verified extraction. ELFs are Soong modules.
tb371fc_inputs := $(filter vendor/firmware/% vendor/etc/sensors/%,$(file <device/lenovo/tb371fc/proprietary-files.txt))
tb371fc_data := $(patsubst vendor/%,%,$(foreach pin,$(tb371fc_inputs),$(firstword $(subst |, ,$(pin)))))
# MHI resume and Venus subsystem recovery can request firmware again
# after switch_root. Use the same pinned files as the first-stage loader.
tb371fc_data += $(patsubst lib/%,%,$(filter lib/firmware/ath11k/QCA6390/hw2.0/% \
    lib/firmware/qcom/tb371fc/venus.%,$(file <device/lenovo/tb371fc/migration/first-stage/firmware.sha256)))
PRODUCT_COPY_FILES += $(foreach item,$(tb371fc_data),\
    vendor/lenovo/tb371fc/proprietary/$(item):$(TARGET_COPY_OUT_VENDOR)/$(item))

# SSC is a private sub-HAL. Only the AIDL multi-HAL registers ISensors.
PRODUCT_PACKAGES += \
    hexagonrpcd \
    sensors.qti \
    sensors.ssc \
    tb371fc.sensors.low_lat.skel

PRODUCT_VENDOR_PROPERTIES += \
    ro.sf.lcd_density=340 \
    persist.vendor.sensors.sync_request=true \
    persist.vendor.sensors.allow_non_default_discovery=true

PRODUCT_SOONG_NAMESPACES += external/v4l2_codec2
PRODUCT_PACKAGES += tb371fc_codec2_venus
# Select the AIDL store before the first media codec list is cached.
# Use DMA-BUF heaps, leaving ION to QSEE. Enable the same pool IDs
# (16 through 19) for the client and vendor store, including BLOB input.
PRODUCT_VENDOR_PROPERTIES += \
    media.c2.hal.selection=aidl \
    debug.c2.use_dmabufheaps=1 \
    debug.stagefright.c2-poolmask=983040 \
    debug.stagefright.c2inputsurface=-1
PRODUCT_COPY_FILES += \
    device/lenovo/tb371fc/venus/media_codecs_c2.xml:$(TARGET_COPY_OUT_VENDOR)/etc/media_codecs_c2.xml \
    device/lenovo/tb371fc/camera/media_profiles_V1_0.xml:$(TARGET_COPY_OUT_VENDOR)/etc/media_profiles_V1_0.xml

# Mesa uses the native CrOS buffer metadata entry point of the same MSM
# minigbm provider as IAllocator and the stable-C mapper.
PRODUCT_PACKAGES += \
    gralloc.minigbm:64 \
    libEGL_mesa \
    libGLESv2_mesa \
    vulkan.freedreno:64 \
    libc2plugin_store.vendor:64

# Advertise the verified Turnip feature set independently of dEQP certification.
PRODUCT_COPY_FILES += \
    frameworks/native/data/etc/android.hardware.vulkan.version-1_3.xml:$(TARGET_COPY_OUT_VENDOR)/etc/permissions/android.hardware.vulkan.version.xml \
    frameworks/native/data/etc/android.hardware.vulkan.level-1.xml:$(TARGET_COPY_OUT_VENDOR)/etc/permissions/android.hardware.vulkan.level.xml \
    frameworks/native/data/etc/android.hardware.vulkan.compute-0.xml:$(TARGET_COPY_OUT_VENDOR)/etc/permissions/android.hardware.vulkan.compute.xml

# At 2944x1840@144 the DPU may split a wide layer across two pipes.
# Multirect cannot scale. Let DRM HWC put scaled layers in the client
# target so unscaled layers still qualify for hardware composition.
PRODUCT_VENDOR_PROPERTIES += \
    ro.hardware.egl=mesa \
    ro.hardware.gralloc=minigbm \
    ro.hardware.vulkan=freedreno \
    ro.opengles.version=196610 \
    vendor.hwc.drm.scale_with_gpu=1

# Keep all three scheduler configurations explicit on this QPR.
PRODUCT_VENDOR_PROPERTIES += \
    debug.sf.use_phase_offsets_as_durations=true \
    debug.sf.late.sf.duration=8500000 \
    debug.sf.late.app.duration=12888888 \
    debug.sf.early.sf.duration=8500000 \
    debug.sf.early.app.duration=12888888 \
    debug.sf.earlyGl.sf.duration=8500000 \
    debug.sf.earlyGl.app.duration=12888888
