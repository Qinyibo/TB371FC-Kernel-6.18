# Use the platform arm64 ABI, with kernel and boot packaged separately.
include device/generic/arm64/BoardConfig.mk

TARGET_BOARD_PLATFORM := kona
TARGET_BOOTLOADER_BOARD_NAME := spinel
# HWUI prerotates buffers with Vulkan. SM8250 scanout planes cannot
# rotate the primary display's portrait layers by 90 degrees.
TARGET_USES_VULKAN := true
# Mesa and the mapper are arm64 only. Advertise only runnable app ABIs.
TARGET_SUPPORTS_32_BIT_APPS := false
TARGET_SUPPORTS_64_BIT_APPS := true
# SPL of the retained TB371FC ZUI_16.0.474_241129_PRC vendor firmware.
# KeyMint binds existing keys to this level independently of the system SPL.
VENDOR_SECURITY_PATCH := 2024-02-05

BOARD_USES_GENERIC_AUDIO := false
USE_CAMERA_STUB := false
BUILD_EMULATOR_OPENGL := false
BOARD_USE_LEGACY_UI := false

# AOSP's emulator key selects the open nl80211 implementation for ath11k.
BOARD_WLAN_DEVICE := emulator
# This legacy-named switch selects the AIDL service's own init fragment.
WIFI_HIDL_UNIFIED_SUPPLICANT_SERVICE_RC_ENTRY := true

# Upper image filesystem: EROFS (matches RC6 system/vendor format).
BOARD_SYSTEMIMAGE_FILE_SYSTEM_TYPE := erofs

# Size must fit the actual system content (1.8 GB) and stay inside
# RC6 GOLD system_a = 9,932,111,872 bytes.
BOARD_SYSTEMIMAGE_PARTITION_SIZE := 4294967296

# NOTE: no PRODUCT/SYSTEM_EXT image sizes here. GSI (aosp_arm64) keeps
# system_ext/product inside the system image, and TARGET_COPY_OUT_PRODUCT
# must not be forced to 'product' for this layout.

# New trunk_staging vendor only. Soong supplies BOARD_SEPOLICY_VERS.
DEVICE_MANIFEST_FILE := device/lenovo/tb371fc/vintf/manifest.xml

# A17 GSI root lacks vendor mount points that RC6 fstab/init require at switch_root.
# (A16 image has them; A17 pure GSI does not.) Add them as real image root dirs.
BOARD_ROOT_EXTRA_FOLDERS += metadata persist efs bt_firmware sec_storage

# RC6 has a real vendor partition; A16's image root has a real empty /vendor
# mount point with /system/vendor -> /vendor. A GSI build instead produces a
# /vendor symlink -> /system/vendor, which init rejects as a non-canonical
# mount point (fs_mgr_create_canonical_mount_point). Moving vendor output off
# the system image reproduces the A16 layout exactly.
# This also makes board_config.mk set BOARD_USES_VENDORIMAGE=true by itself.
TARGET_COPY_OUT_VENDOR := vendor

BOARD_VENDOR_SEPOLICY_DIRS += device/lenovo/tb371fc/sepolicy/vendor
BOARD_VENDOR_SEPOLICY_DIRS += device/lenovo/tb371fc/usb/gadget/sepolicy

BOARD_VENDORIMAGE_FILE_SYSTEM_TYPE := erofs
BOARD_VENDORIMAGE_PARTITION_SIZE := 580661248
# Use AOSP's reproducible filesystem timestamps for this target.
USE_FIXED_TIMESTAMP_IMG_FILES := true

# Consume the matching unified kernel outputs. The board rc files own
# parameterized loads, so do not generate an automatic boot load list.
BOARD_VENDOR_KERNEL_MODULES := $(addprefix vendor/lenovo/tb371fc/kernel/,$(file <vendor/lenovo/tb371fc/kernel/vendor.list))
ifeq ($(strip $(BOARD_VENDOR_KERNEL_MODULES)),)
$(error Missing unified kernel modules. See vendor/lenovo/tb371fc/README.md)
endif
BOARD_VENDOR_KERNEL_MODULES_LOAD := false
BOARD_DO_NOT_STRIP_VENDOR_MODULES := true

# #MEDIA32: use native 64-bit mediaserver with the arm64-only minigbm mapper.
TARGET_DYNAMIC_64_32_MEDIASERVER := true
