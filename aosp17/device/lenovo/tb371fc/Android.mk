# SPDX-License-Identifier: Apache-2.0
# fs_mgr needs actual empty directories on the read-only EROFS partition.
ifeq ($(TARGET_DEVICE),tb371fc)
tb371fc_mount_points := $(addprefix $(TARGET_OUT_VENDOR)/,firmware_mnt dsp bt_firmware)
$(tb371fc_mount_points):
	$(hide) mkdir -p $@
ALL_DEFAULT_INSTALLED_MODULES += $(tb371fc_mount_points)
$(call declare-0p-target,$(tb371fc_mount_points))
endif
