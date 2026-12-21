#!/bin/sh
cd /var/tmp/role47-01a293b9/ubuntu/work
echo '=== nitsMap XSD ==='
grep -n -A 25 'name="nitsMap"' frameworks/base/services/core/xsd/display-device-config/display-device-config.xsd
echo '=== display-device-config.xsd brightness/ramp ==='
grep -n 'name="displayConfiguration"\|name="screenBrightness\|minOccurs=' frameworks/base/services/core/xsd/display-device-config/display-device-config.xsd | head -n 45
echo '=== file_contexts displayconfig ==='
grep -n 'displayconfig\|vendor_configs_file' out/target/product/tb371fc/vendor/etc/selinux/vendor_file_contexts system/sepolicy/private/file_contexts 2>/dev/null | head -n 20 || true
echo '=== HwcDisplay.cpp 880-910 already read; check GenericCompositionPlannerTests ==='
ls -la external/drm_hwcomposer/compositor/*Test*
echo '=== Check vendor HWC binary & lock ==='
ls -la out/target/product/tb371fc/vendor/bin/hw/android.hardware.composer.hwc3-service.drm
echo '=== Check HWC01 patch target files in work/ ==='
sha256sum external/drm_hwcomposer/drm/DrmDisplayPipeline.cpp external/drm_hwcomposer/drm/DrmAtomicStateManager.cpp external/drm_hwcomposer/compositor/CompositionPlanner.h external/drm_hwcomposer/hwc/HwcLayer.h external/drm_hwcomposer/hwc/HwcDisplay.h external/drm_hwcomposer/hwc/HwcDisplay.cpp external/drm_hwcomposer/hwc3/CommandResultWriter.h external/drm_hwcomposer/hwc3/ComposerClientUtils.cpp external/drm_hwcomposer/compositor/GenericCompositionPlanner.cpp
