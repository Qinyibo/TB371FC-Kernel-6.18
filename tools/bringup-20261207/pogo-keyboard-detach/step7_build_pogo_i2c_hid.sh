#!/usr/bin/env bash
set -euo pipefail

SRC=/var/tmp/tb371fc-sync-full-build/src
OUT=/var/tmp/tb371fc-sync-full-build/out
LLVM_BIN=/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin
export PATH="$LLVM_BIN:$PATH"

HIDDIR=/var/tmp/tb371fc-sync-full-build/oot/i2c-hid
rm -rf "$HIDDIR"
mkdir -p "$HIDDIR"
cp "$SRC/drivers/hid/i2c-hid/i2c-hid-core.c" "$HIDDIR/"
cp "$SRC/drivers/hid/i2c-hid/i2c-hid-of.c" "$HIDDIR/"
cp "$SRC/drivers/hid/i2c-hid/i2c-hid.h" "$HIDDIR/"
cp "$SRC/drivers/hid/i2c-hid/i2c-hid-dmi-quirks.c" "$HIDDIR/" 2>/dev/null || true

cat <<'MF' > "$HIDDIR/Makefile"
ccflags-y += -I$(srctree)/drivers/hid/i2c-hid -I$(srctree)/drivers/hid
obj-m += i2c-hid.o i2c-hid-of.o
i2c-hid-y := i2c-hid-core.o
MF

python3 - <<'PY'
p = '/var/tmp/tb371fc-sync-full-build/oot/i2c-hid/i2c-hid-core.c'
s = open(p).read()

# 1. Add pogo_kb_work + pogo_kb_online to struct i2c_hid
t1 = '\tbool\t\t\tpanel_follower_work_finished;\n};'
r1 = '''\tbool\t\t\tpanel_follower_work_finished;
\tstruct work_struct\tpogo_kb_work;
\tatomic_t\t\tpogo_kb_online;
};

static void i2c_hid_pogo_kb_work(struct work_struct *work)
{
\tstruct i2c_hid *ihid = container_of(work, struct i2c_hid, pogo_kb_work);
\tstruct hid_device *hid = ihid->hid;
\tint online;

\tif (!hid)
\t\treturn;
\tonline = atomic_read(&ihid->pogo_kb_online);
\tif (!online && (hid->claimed & HID_CLAIMED_INPUT)) {
\t\thidinput_disconnect(hid);
\t\tdev_info(&ihid->client->dev, "tb371fc pogo KB disconnected (input unregistered)\\n");
\t} else if (online && !(hid->claimed & HID_CLAIMED_INPUT)) {
\t\tint rc = hidinput_connect(hid, 0);
\t\tdev_info(&ihid->client->dev, "tb371fc pogo KB connected (input registered rc=%d)\\n", rc);
\t}
}'''
assert t1 in s, "struct i2c_hid anchor not found"
s = s.replace(t1, r1, 1)

# 2. Intercept Lenovo 17EF:6175 / 6127 Report ID 0x06 in i2c_hid_get_input
t2 = '\tif (test_bit(I2C_HID_STARTED, &ihid->flags)) {'
r2 = '''\tif (ret_size >= 4 && ihid->hid && ihid->inbuf[2] == 0x06 &&
\t    ihid->hid->vendor == 0x17ef &&
\t    (ihid->hid->product == 0x6175 || ihid->hid->product == 0x6127)) {
\t\tu8 status = ihid->inbuf[3];
\t\tint online = !!(status & 0x01);

\t\tdev_info(&ihid->client->dev, "tb371fc pogo report id=0x06 status=0x%02x online=%d\\n",
\t\t\t status, online);
\t\tatomic_set(&ihid->pogo_kb_online, online);
\t\tschedule_work(&ihid->pogo_kb_work);
\t\treturn;
\t}

\tif (test_bit(I2C_HID_STARTED, &ihid->flags)) {'''
assert t2 in s, "hid_input_report anchor not found"
s = s.replace(t2, r2, 1)

# 3. Init work in i2c_hid_core_probe
t3 = '\tinit_waitqueue_head(&ihid->wait);'
r3 = '''\tinit_waitqueue_head(&ihid->wait);
\tINIT_WORK(&ihid->pogo_kb_work, i2c_hid_pogo_kb_work);
\tatomic_set(&ihid->pogo_kb_online, 1);'''
assert t3 in s, "init_waitqueue_head anchor not found"
s = s.replace(t3, r3, 1)

# 4. Cancel work in i2c_hid_core_remove before hid_destroy_device
t4 = '\thid = ihid->hid;\n\thid_destroy_device(hid);'
r4 = '''\tfree_irq(client->irq, ihid);
\tcancel_work_sync(&ihid->pogo_kb_work);
\thid = ihid->hid;
\thid_destroy_device(hid);'''
# Avoid double free_irq: remove the original free_irq right after hid_destroy_device
t4_full = '\thid = ihid->hid;\n\thid_destroy_device(hid);\n\n\tfree_irq(client->irq, ihid);'
assert t4_full in s, "i2c_hid_core_remove anchor not found"
s = s.replace(t4_full, r4, 1)

open(p, 'w').write(s)
print("Patched i2c-hid-core.c cleanly!")
PY

make -C "$SRC" O="$OUT" M="$HIDDIR" ARCH=arm64 LLVM=1 LLVM_IAS=1 modules
llvm-strip --strip-debug "$HIDDIR/i2c-hid.ko" "$HIDDIR/i2c-hid-of.ko"
cp "$HIDDIR/i2c-hid.ko" /mnt/c/Users/<HOSTUSER>/.gemini/antigravity/brain/b627741f-03c8-4bcf-be59-1dbb7a492eb0/scratch/i2c-hid.ko
cp "$HIDDIR/i2c-hid-of.ko" /mnt/c/Users/<HOSTUSER>/.gemini/antigravity/brain/b627741f-03c8-4bcf-be59-1dbb7a492eb0/scratch/i2c-hid-of.ko
ls -lh "$HIDDIR/i2c-hid.ko" "$HIDDIR/i2c-hid-of.ko"
