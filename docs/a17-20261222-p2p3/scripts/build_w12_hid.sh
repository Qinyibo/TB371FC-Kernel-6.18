#!/bin/sh
set -eu
set -o pipefail
umask 077
export PATH=/usr/sbin:/usr/bin:/sbin:/bin LC_ALL=C
N=<ACK10A_BUILD_ROOT>
H=/var/tmp/w12-pogofix-37487d7c
D=<PROJECT_ROOT>/live-1221-01a2965a-w08/w12-pogofix
X=drivers/hid/i2c-hid
export N H D X

if [ "${1:-}" = "" ]; then
    mkdir -p "$H" "$D"
    exec 9>>"$N/build/.compile-lock"
    flock -n 9 || { echo "compile lock busy"; exit 22; }
    A=$(mktemp -d "$H/g.XXXXXX")
    PNS=$(readlink /proc/self/ns/mnt)
    export A PNS
    mkdir -p "$A/upper" "$A/work" "$A/mnt"
    (cd "$N/build"; sha256sum src/$X/i2c-hid-core.c out/$X/i2c-hid.ko out/Module.symvers out/.config out/arch/arm64/boot/Image.gz) > "$D/base.sha256"
    rc=0
    unshare -m --net --propagation private --pid --fork --kill-child /bin/sh "$0" private > "$D/build.log" 2>&1 || rc=$?
    tail -n 60 "$D/build.log"
    test -z "$(ls -A "$A/mnt" 2>/dev/null || true)"
    (cd "$N/build"; sha256sum -c "$D/base.sha256")
    exit "$rc"
fi

test "$PNS" != "$(readlink /proc/self/ns/mnt)"
test "$$" = 1
M=$A/mnt
mount -t overlay overlay -o "lowerdir=$N,upperdir=$A/upper,workdir=$A/work" "$M"
mount -t proc -o nosuid,nodev,noexec proc "$M/proc"
cd "$M/build"

python3 - <<'PY'
p = 'src/drivers/hid/i2c-hid/i2c-hid-core.c'
s = open(p).read()

t1 = '''\tstruct work_struct\tpogo_kb_work;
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

r1 = '''\tstruct work_struct\tpogo_kb_work;
\tatomic_t\t\tpogo_kb_online;
\tatomic_t\t\tpogo_kb_ready;
\tatomic_t\t\tpogo_kb_seen;
\tbool\t\t\tpogo_kb_registered;
};

static bool i2c_hid_is_tb371fc_pogo(const struct hid_device *hid)
{
\treturn (hid->vendor == 0x17ef && hid->product == 0x6175) ||
\t       (hid->vendor == 0x04f3 && hid->product == 0x31a8) ||
\t       (hid->vendor == 0x32cd && hid->product == 0x003a);
}

static void i2c_hid_pogo_kb_work(struct work_struct *work)
{
\tstruct i2c_hid *ihid = container_of(work, struct i2c_hid, pogo_kb_work);
\tstruct hid_device *hid = ihid->hid;
\tint online;

\tif (!hid || !atomic_read(&ihid->pogo_kb_ready))
\t\treturn;
\tonline = atomic_read(&ihid->pogo_kb_online);
\tif (!online && READ_ONCE(ihid->pogo_kb_registered)) {
\t\tdevice_release_driver(&hid->dev);
\t\tWRITE_ONCE(ihid->pogo_kb_registered, false);
\t\tdev_info(&ihid->client->dev, "tb371fc pogo KB disconnected (hid driver detached)\\n");
\t} else if (online && !READ_ONCE(ihid->pogo_kb_registered)) {
\t\tint rc = device_attach(&hid->dev);

\t\tif (rc > 0)
\t\t\tWRITE_ONCE(ihid->pogo_kb_registered, true);
\t\tdev_info(&ihid->client->dev, "tb371fc pogo KB connected (hid driver attached rc=%d)\\n", rc);
\t}
}'''

assert t1 in s, 't1 missing'
s = s.replace(t1, r1, 1)

t2 = '''\tif (ret_size >= 4 && ihid->hid && ihid->inbuf[2] == 0x06 &&
\t    ihid->hid->vendor == 0x17ef &&
\t    ihid->hid->product == 0x6127) {
\t\tu8 status = ihid->inbuf[3];
\t\tint online = !!(status & 0x01);

\t\tdev_info(&ihid->client->dev, "tb371fc pogo report id=0x06 status=0x%02x online=%d\\n",
\t\t\t status, online);
\t\tatomic_set(&ihid->pogo_kb_online, online);
\t\tschedule_work(&ihid->pogo_kb_work);
\t\treturn;
\t}'''

r2 = '''\tif (ret_size >= 4 && ihid->hid && ihid->inbuf[2] == 0x06 &&
\t    i2c_hid_is_tb371fc_pogo(ihid->hid)) {
\t\tu8 status = ihid->inbuf[3];
\t\tint online = !!(status & 0x01);
\t\tint prev = atomic_xchg(&ihid->pogo_kb_online, online);
\t\tint seen = atomic_xchg(&ihid->pogo_kb_seen, 1);

\t\tif (!seen || online != prev)
\t\t\tdev_info(&ihid->client->dev, "tb371fc pogo report id=0x06 status=0x%02x online=%d\\n",
\t\t\t\t status, online);
\t\tif (online && !prev && atomic_read(&ihid->pogo_kb_ready))
\t\t\tpm_wakeup_event(&ihid->client->dev, 0);
\t\tif (online != READ_ONCE(ihid->pogo_kb_registered))
\t\t\tschedule_work(&ihid->pogo_kb_work);
\t\treturn;
\t}'''

assert t2 in s, 't2 missing'
s = s.replace(t2, r2, 1)

t3 = '''\tINIT_WORK(&ihid->pogo_kb_work, i2c_hid_pogo_kb_work);
\tatomic_set(&ihid->pogo_kb_online, 1);'''

r3 = '''\tINIT_WORK(&ihid->pogo_kb_work, i2c_hid_pogo_kb_work);
\tatomic_set(&ihid->pogo_kb_online, 1);
\tatomic_set(&ihid->pogo_kb_ready, 0);
\tatomic_set(&ihid->pogo_kb_seen, 0);
\tWRITE_ONCE(ihid->pogo_kb_registered, true);'''

assert t3 in s, 't3 missing'
s = s.replace(t3, r3, 1)

t4 = '''\tif (ret)
\t\tgoto err_free_irq;

\treturn 0;

err_free_irq:
\tfree_irq(client->irq, ihid);'''

r4 = '''\tif (ret)
\t\tgoto err_free_irq;

\tif (!ihid->is_panel_follower) {
\t\tatomic_set(&ihid->pogo_kb_ready, 1);
\t\tsmp_mb();
\t\tif (!atomic_read(&ihid->pogo_kb_online))
\t\t\tschedule_work(&ihid->pogo_kb_work);
\t}

\treturn 0;

err_free_irq:
\tatomic_set(&ihid->pogo_kb_ready, 0);
\tfree_irq(client->irq, ihid);
\tcancel_work_sync(&ihid->pogo_kb_work);'''

assert t4 in s, 't4 missing'
s = s.replace(t4, r4, 1)

t5 = '''\tfree_irq(client->irq, ihid);
\tcancel_work_sync(&ihid->pogo_kb_work);'''

r5 = '''\tatomic_set(&ihid->pogo_kb_ready, 0);
\tfree_irq(client->irq, ihid);
\tcancel_work_sync(&ihid->pogo_kb_work);'''

assert t5 in s, 't5 missing'
s = s.replace(t5, r5, 1)

open(p, 'w').write(s)
print("PATCHED_PROD_OK")
PY

diff -u "$N/build/src/$X/i2c-hid-core.c" "src/$X/i2c-hid-core.c" > "$D/i2c-hid-w12-pogofix.patch" || true
sed '/^if \[ ! -e out\/.config/,$d' compile.sh > wo-hid.sh
cat >> wo-hid.sh <<'INSIDE'
build drivers/hid/i2c-hid/i2c-hid.ko
llvm-strip --strip-debug -o /build/i2c-hid-w12.ko out/drivers/hid/i2c-hid/i2c-hid.ko
llvm-readelf -n /build/i2c-hid-w12.ko | grep 'Build ID:'
sha256sum /build/i2c-hid-w12.ko
INSIDE

echo "=== BUILD PROD i2c-hid.ko ==="
env -i HOME=/root PATH=/bin:/usr/bin:/sbin:/usr/sbin chroot "$M" /bin/sh /build/wo-hid.sh
cp i2c-hid-w12.ko "$D/i2c-hid.ko"

# Now build throwaway selftest variant to prove 0->1->0->1->0 live round-trip
python3 - <<'PY'
p = 'src/drivers/hid/i2c-hid/i2c-hid-core.c'
s = open(p).read()
anchor = 'static bool i2c_hid_is_tb371fc_pogo'
hook = '''static struct i2c_hid *tb371fc_selftest_ihid;
static int pogo_test_online_set(const char *val, const struct kernel_param *kp)
{
\tint v = 0;
\tint ret = kstrtoint(val, 10, &v);

\tif (ret)
\t\treturn ret;
\tif (!tb371fc_selftest_ihid)
\t\treturn -ENODEV;
\tatomic_set(&tb371fc_selftest_ihid->pogo_kb_online, !!v);
\tschedule_work(&tb371fc_selftest_ihid->pogo_kb_work);
\treturn 0;
}
static const struct kernel_param_ops pogo_test_online_ops = {
\t.set = pogo_test_online_set,
};
module_param_cb(pogo_test_online, &pogo_test_online_ops, NULL, 0200);

''' + anchor
assert anchor in s
s = s.replace(anchor, hook, 1)
s = s.replace(
    'atomic_set(&ihid->pogo_kb_ready, 1);',
    'tb371fc_selftest_ihid = ihid;\n\t\tatomic_set(&ihid->pogo_kb_ready, 1);',
    1,
)
s = s.replace(
    'atomic_set(&ihid->pogo_kb_ready, 0);\n\tfree_irq(client->irq, ihid);\n\tcancel_work_sync(&ihid->pogo_kb_work);\n\thid = ihid->hid;',
    'atomic_set(&ihid->pogo_kb_ready, 0);\n\tif (tb371fc_selftest_ihid == ihid)\n\t\ttb371fc_selftest_ihid = NULL;\n\tfree_irq(client->irq, ihid);\n\tcancel_work_sync(&ihid->pogo_kb_work);\n\thid = ihid->hid;',
    1,
)
open(p, 'w').write(s)
print("PATCHED_SELFTEST_OK")
PY

echo "=== BUILD SELFTEST i2c-hid-selftest.ko ==="
env -i HOME=/root PATH=/bin:/usr/bin:/sbin:/usr/sbin chroot "$M" /bin/sh /build/wo-hid.sh
cp i2c-hid-w12.ko "$D/i2c-hid-selftest.ko"
cmp out/.config "$N/build/out/.config"
cmp out/arch/arm64/boot/Image.gz "$N/build/out/arch/arm64/boot/Image.gz"
echo "=== CHECK __versions CRC vs W11 i2c-hid.ko ==="
python3 - <<'PY'
import subprocess
def dump_vers(path):
    out = subprocess.check_output(['/root/llvm-env/usr/lib/llvm21/bin/llvm-objdump', '-s', '-j', '__versions', path], text=True)
    # Parse modversion_info: 8-byte crc + 56-byte name
    data = bytearray()
    for line in out.splitlines():
        line = line.strip()
        if not line or line.startswith(('Contents', '/', '0')):
            if not (line and line[0] in '0123456789abcdef' and ' ' in line):
                continue
        parts = line.split()
        hexcols = parts[1:5]
        for c in hexcols:
            if len(c) == 8:
                data.extend(bytes.fromhex(c))
    res = {}
    for off in range(0, len(data) - 63, 64):
        crc = int.from_bytes(data[off:off+8], 'little')
        name = data[off+8:off+64].split(b'\x00', 1)[0].decode()
        if name:
            res[name] = crc
    return res

w11 = dump_vers('/tmp/w11_i2c_hid.ko')
w12 = dump_vers('<PROJECT_ROOT>/live-1221-01a2965a-w08/w12-pogofix/i2c-hid.ko')
print('W11 syms:', len(w11), 'W12 syms:', len(w12))
mismatch = {k: (hex(w11[k]), hex(w12[k])) for k in set(w11) & set(w12) if w11[k] != w12[k]}
only_w12 = sorted(set(w12) - set(w11))
only_w11 = sorted(set(w11) - set(w12))
print('CRC_MISMATCH:', mismatch)
print('ONLY_W12:', only_w12)
print('ONLY_W11:', only_w11)
assert not mismatch, f'CRC mismatch: {mismatch}'
PY
echo "ALL_BUILD_OK"
