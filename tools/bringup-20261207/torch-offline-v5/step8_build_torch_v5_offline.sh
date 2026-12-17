#!/usr/bin/env bash
set -euo pipefail

SRC=/var/tmp/tb371fc-sync-full-build/src
OUT=/var/tmp/tb371fc-sync-full-build/out
LLVM_BIN=/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin
SCRATCH=/mnt/c/Users/<HOSTUSER>/.gemini/antigravity/brain/b627741f-03c8-4bcf-be59-1dbb7a492eb0/scratch
TORCH_OFF=/mnt/d/capture/TB371FC-A16-TORCH-OFFLINE
export PATH="$LLVM_BIN:$PATH"

WORK=/var/tmp/tb371fc-torch-v5-offline
rm -rf "$WORK"
mkdir -p "$WORK"

# 1. Start from v4 source (which applies cleanly to 6.18.65 baseline)
cp "$TORCH_OFF/leds-qcom-flash-v4.c" "$WORK/leds-qcom-flash-v5.c"

python3 - <<'PY'
p = '/var/tmp/tb371fc-torch-v5-offline/leds-qcom-flash-v5.c'
s = open(p).read()

# Add workqueue header
assert '#include <linux/platform_device.h>' in s
s = s.replace('#include <linux/platform_device.h>',
              '#include <linux/platform_device.h>\n#include <linux/workqueue.h>', 1)

# Add timeout constant + fields to struct qcom_flash_data
t_struct = '\tbool\t\t\ttorch_fault_latched;\n};'
r_struct = '''\tbool\t\t\ttorch_fault_latched;
\tstruct qcom_flash_led\t*leds[4];
\tstruct delayed_work\ttorch_timeout_work;
};

#define TB371FC_TORCH_MAX_MS\t\t(15U * 60U * 1000U)
#define TB371FC_TORCH_SYNC_MA\t\t50U'''
assert t_struct in s
s = s.replace(t_struct, r_struct, 1)

# Add sync sysfs + timeout + shutdown/suspend helpers right before qcom_flash_led_probe
t_probe = 'static int qcom_flash_led_probe(struct platform_device *pdev)'
r_helpers = '''static void qcom_flash_all_torch_off(struct qcom_flash_data *flash_data)
{
\tint i;

\tfor (i = 0; i < flash_data->leds_count && i < ARRAY_SIZE(flash_data->leds); i++) {
\t\tif (flash_data->leds[i])
\t\t\tqcom_flash_force_torch_off(flash_data->leds[i]);
\t}
}

static void qcom_flash_torch_timeout_work(struct work_struct *work)
{
\tstruct qcom_flash_data *flash_data =
\t\tcontainer_of(work, struct qcom_flash_data, torch_timeout_work.work);

\tqcom_flash_all_torch_off(flash_data);
}

static ssize_t tb371fc_torch_sync_show(struct device *dev,
\t\t\t\t       struct device_attribute *attr, char *buf)
{
\tstruct qcom_flash_data *data = dev_get_drvdata(dev);
\tstruct qcom_flash_led *led;
\tint rc_on, rc_off;

\tif (!data || !data->leds_count || !data->leds[0])
\t\treturn -ENODEV;
\tled = data->leds[0];

\trc_on = qcom_flash_check_torch_command(led, true);
\tif (!rc_on)
\t\treturn sysfs_emit(buf, "1\\n");
\trc_off = qcom_flash_check_torch_command(led, false);
\tif (!rc_off)
\t\treturn sysfs_emit(buf, "0\\n");
\treturn -EIO;
}

static ssize_t tb371fc_torch_sync_store(struct device *dev,
\t\t\t\t\tstruct device_attribute *attr,
\t\t\t\t\tconst char *buf, size_t count)
{
\tstruct qcom_flash_data *data = dev_get_drvdata(dev);
\tstruct qcom_flash_led *led;
\tbool enable;
\tint rc;

\tif (!data || !data->leds_count || !data->leds[0])
\t\treturn -ENODEV;
\tled = data->leds[0];

\trc = kstrtobool(buf, &enable);
\tif (rc)
\t\treturn rc;

\tif (!enable) {
\t\tcancel_delayed_work_sync(&data->torch_timeout_work);
\t\trc = qcom_flash_force_torch_off(led);
\t\treturn rc ? rc : count;
\t}

\tmutex_lock(&data->lock);
\tif (data->torch_fault_latched) {
\t\tmutex_unlock(&data->lock);
\t\treturn -EIO;
\t}
\tmutex_unlock(&data->lock);

\trc = qcom_flash_led_brightness_set(&led->flash.led_cdev,
\t\tmin_t(u32, LED_FULL,
\t\t      led->max_torch_current_ma ?
\t\t      DIV_ROUND_UP(TB371FC_TORCH_SYNC_MA * LED_FULL, led->max_torch_current_ma) : 1));
\tif (rc)
\t\treturn rc;

\tmod_delayed_work(system_wq, &data->torch_timeout_work,
\t\t\t msecs_to_jiffies(TB371FC_TORCH_MAX_MS));
\treturn count;
}

static DEVICE_ATTR_RW(tb371fc_torch_sync);

static int qcom_flash_led_suspend(struct device *dev)
{
\tstruct qcom_flash_data *flash_data = dev_get_drvdata(dev);

\tif (flash_data) {
\t\tcancel_delayed_work_sync(&flash_data->torch_timeout_work);
\t\tqcom_flash_all_torch_off(flash_data);
\t}
\treturn 0;
}

static SIMPLE_DEV_PM_OPS(qcom_flash_led_pm_ops, qcom_flash_led_suspend, NULL);

static void qcom_flash_led_shutdown(struct platform_device *pdev)
{
\tstruct qcom_flash_data *flash_data = platform_get_drvdata(pdev);

\tif (flash_data) {
\t\tcancel_delayed_work_sync(&flash_data->torch_timeout_work);
\t\tqcom_flash_all_torch_off(flash_data);
\t}
}

''' + t_probe
assert t_probe in s
s = s.replace(t_probe, r_helpers, 1)

# Init delayed_work in probe & store led pointer + create sysfs attr
assert '\tmutex_init(&flash_data->lock);' in s
s = s.replace('\tmutex_init(&flash_data->lock);',
              '\tmutex_init(&flash_data->lock);\n\tINIT_DELAYED_WORK(&flash_data->torch_timeout_work, qcom_flash_torch_timeout_work);', 1)

t_cnt = '\t\tflash_data->leds_count++;'
r_cnt = '''\t\tif (flash_data->leds_count < ARRAY_SIZE(flash_data->leds))
\t\t\tflash_data->leds[flash_data->leds_count] = led;
\t\tflash_data->leds_count++;'''
assert t_cnt in s
s = s.replace(t_cnt, r_cnt, 1)

t_clamp = '''\trc = regmap_field_write(flash_data->r_fields[REG_TORCH_CLAMP], flash_data->torch_clamp);
\tif (rc)
\t\tgoto release;
\treturn 0;'''
r_clamp = '''\trc = regmap_field_write(flash_data->r_fields[REG_TORCH_CLAMP], flash_data->torch_clamp);
\tif (rc)
\t\tgoto release;
\trc = device_create_file(dev, &dev_attr_tb371fc_torch_sync);
\tif (rc)
\t\tgoto release;
\treturn 0;'''
assert t_clamp in s
s = s.replace(t_clamp, r_clamp, 1)

# Force off + remove sysfs in remove()
t_rem = '\tstruct qcom_flash_data *flash_data = platform_get_drvdata(pdev);\n\n\twhile (flash_data->leds_count) {'
r_rem = '''\tstruct qcom_flash_data *flash_data = platform_get_drvdata(pdev);

\tdevice_remove_file(&pdev->dev, &dev_attr_tb371fc_torch_sync);
\tcancel_delayed_work_sync(&flash_data->torch_timeout_work);
\tqcom_flash_all_torch_off(flash_data);

\twhile (flash_data->leds_count) {'''
assert t_rem in s
s = s.replace(t_rem, r_rem, 1)

# Wire pm + shutdown into platform_driver
t_drv = '''\t.driver = {
\t\t.name = "leds-qcom-flash",
\t\t.of_match_table = qcom_flash_led_match_table,
\t},
\t.probe = qcom_flash_led_probe,
\t.remove = qcom_flash_led_remove,'''
r_drv = '''\t.driver = {
\t\t.name = "leds-qcom-flash",
\t\t.of_match_table = qcom_flash_led_match_table,
\t\t.pm = &qcom_flash_led_pm_ops,
\t},
\t.probe = qcom_flash_led_probe,
\t.remove = qcom_flash_led_remove,
\t.shutdown = qcom_flash_led_shutdown,'''
assert t_drv in s
s = s.replace(t_drv, r_drv, 1)

open(p, 'w').write(s)
print('Generated leds-qcom-flash-v5.c cleanly!')
PY

# Generate standalone unified diff against clean 6.18.65 drivers/leds/flash/leds-qcom-flash.c
diff -u --label a/drivers/leds/flash/leds-qcom-flash.c --label b/drivers/leds/flash/leds-qcom-flash.c \
  "$SRC/drivers/leds/flash/leds-qcom-flash.c" "$WORK/leds-qcom-flash-v5.c" \
  > "$SCRATCH/torch-qcom-review-v5-standalone.patch" || true

# Verify patch applies cleanly to 6.18.65 source
cp "$SRC/drivers/leds/flash/leds-qcom-flash.c" "$WORK/orig.c"
patch --dry-run -p1 -i "$SCRATCH/torch-qcom-review-v5-standalone.patch" "$WORK/orig.c"

# Compile-check as OOT object against exact 6.18.65 kernel headers (CONFIG_LEDS_CLASS_FLASH)
mkdir -p "$WORK/mod"
cp "$WORK/leds-qcom-flash-v5.c" "$WORK/mod/leds-qcom-flash.c"
cat <<'MF' > "$WORK/mod/Makefile"
ccflags-y += -DCONFIG_LEDS_CLASS_FLASH=1
obj-m += leds-qcom-flash.o
MF
make -C "$SRC" O="$OUT" M="$WORK/mod" ARCH=arm64 LLVM=1 LLVM_IAS=1 leds-qcom-flash.o
sha256sum "$WORK/mod/leds-qcom-flash.o" "$SCRATCH/torch-qcom-review-v5-standalone.patch"

# 2. Generate fixed HAL v2 patch (set_torch_state(false) attempts OFF write even if initial read fails!)
python3 - <<'PY'
p_in = '/mnt/d/capture/TB371FC-A16-TORCH-OFFLINE/torch-hal-conditional.patch'
p_out = '/mnt/c/Users/<HOSTUSER>/.gemini/antigravity/brain/b627741f-03c8-4bcf-be59-1dbb7a492eb0/scratch/torch-hal-conditional-v2.patch'
s = open(p_in).read()
old_fn = '''+static int read_torch_state() {
+    char node[4096];
+    if (!realpath(kTorchOfNode, node) || strcmp(node, kTorchExpectedNode) != 0)
+        return -ENODEV;
+    int fd = open(kTorchGate, O_RDWR | O_CLOEXEC | O_NOFOLLOW);
+    if (fd < 0) return -errno;
+    char value[4] {};
+    ssize_t got;
+    do { got = read(fd, value, sizeof(value)); } while (got < 0 && errno == EINTR);
+    int e = got < 0 ? -errno : -EIO;
+    close(fd);
+    if (got == 2 && value[1] == '\\n' && (value[0] == '0' || value[0] == '1'))
+        return value[0] - '0';
+    return e;
+}
+
+static int set_torch_state(bool enabled) {
+    int state = read_torch_state();
+    if (state < 0) return state;
+    if (state == (int)enabled) return 0;
+    int fd = open(kTorchGate, O_WRONLY | O_CLOEXEC | O_NOFOLLOW);
+    if (fd < 0) return -errno;
+    const char buf[] = { enabled ? '1' : '0', '\\n' };
+    ssize_t n;
+    do { n = write(fd, buf, sizeof(buf)); } while (n < 0 && errno == EINTR);
+    int ret = n < 0 ? -errno : n == sizeof(buf) ? 0 : -EIO;
+    close(fd);
+    if (ret < 0) return ret;
+    return read_torch_state() == (int)enabled ? 0 : -EIO;
 }'''
new_fn = '''+static bool verify_torch_endpoint() {
+    char node[4096];
+    return realpath(kTorchOfNode, node) && strcmp(node, kTorchExpectedNode) == 0;
+}
+
+static int read_torch_state() {
+    if (!verify_torch_endpoint())
+        return -ENODEV;
+    int fd = open(kTorchGate, O_RDONLY | O_CLOEXEC | O_NOFOLLOW);
+    if (fd < 0) return -errno;
+    char value[4] {};
+    ssize_t got;
+    do { got = read(fd, value, sizeof(value)); } while (got < 0 && errno == EINTR);
+    int e = got < 0 ? -errno : -EIO;
+    close(fd);
+    if (got == 2 && value[1] == '\\n' && (value[0] == '0' || value[0] == '1'))
+        return value[0] - '0';
+    return e;
+}
+
+static int set_torch_state(bool enabled) {
+    if (!verify_torch_endpoint())
+        return -ENODEV;
+    int state = read_torch_state();
+    if (enabled && state < 0)
+        return state;
+    if (state == (int)enabled)
+        return 0;
+    /* Even if initial read failed during OFF, still attempt hardware OFF write. */
+    int fd = open(kTorchGate, O_WRONLY | O_CLOEXEC | O_NOFOLLOW);
+    if (fd < 0) return -errno;
+    const char buf[] = { enabled ? '1' : '0', '\\n' };
+    ssize_t n;
+    do { n = write(fd, buf, sizeof(buf)); } while (n < 0 && errno == EINTR);
+    int ret = n < 0 ? -errno : n == sizeof(buf) ? 0 : -EIO;
+    close(fd);
+    if (ret < 0) return ret;
+    int after = read_torch_state();
+    return after == (int)enabled ? 0 : (after < 0 ? after : -EIO);
 }'''
assert old_fn in s
s = s.replace(old_fn, new_fn, 1)
s = s.replace('@@ -594,25 +594,52 @@', '@@ -594,25 +594,61 @@', 1)
open(p_out, 'w').write(s)
print('Generated torch-hal-conditional-v2.patch cleanly!')
PY
sha256sum "$SCRATCH/torch-hal-conditional-v2.patch"
