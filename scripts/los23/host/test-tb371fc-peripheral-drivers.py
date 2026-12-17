"""Sanitizer checks for the TB371FC power-supply and Goodix driver paths."""

import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def cut(text, first, last):
    start = text.index(first)
    return text[start:text.index(last, start)]

def check(name, source):
    with tempfile.TemporaryDirectory() as temp:
        c = Path(temp) / "test.c"
        out = Path(temp) / "test"
        c.write_text(HEAD + source)
        subprocess.run(["clang", "-Wall", "-Wextra", "-Werror", "-Wno-unused-parameter",
                        "-Wno-unused-variable", "-fsanitize=address,undefined", str(c),
                        "-o", str(out)], check=True)
        subprocess.run([str(out)], check=True)
        print(name, "passed", flush=True)

HEAD = """#include <assert.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdlib.h>
#include <errno.h>
#define container_of(ptr,type,field) ((type *)((char *)(ptr) - offsetof(type, field)))
"""
prefix = (ROOT / "tools/bringup-20261207/fastcharge-smb1396/tb371fc_smb1396_pps.c").read_text()
check("SMB1396 idle gate and active state routes", """
struct work_struct { int dummy; };
struct power_supply { int dummy; };
struct tb371fc_smb1396 { struct { struct work_struct work; } poll_work; int lock, state; bool pps_unsupported; };
enum { CP_IDLE, CP_STARTING, CP_ACTIVE, CP_STOPPING, CP_COOLDOWN };
enum { POWER_SUPPLY_PROP_ONLINE, POWER_SUPPLY_PROP_USB_TYPE };
enum { TCPM_PSY_OFFLINE, TCPM_PSY_FIXED_ONLINE, TCPM_PSY_PPS_ONLINE };
enum { TYPE_C, POWER_SUPPLY_USB_TYPE_PD, POWER_SUPPLY_USB_TYPE_PD_PPS };
static int source, type, online_rc, type_rc, stops, finish, reads, telemetry;
static bool enable = true;
static void mutex_lock(int *lock) {}
static struct power_supply *find_tcpm_psy(void) { static struct power_supply psy; return &psy; }
static int psy_get_int(struct power_supply *psy, int prop, int *val) {
    if (prop == POWER_SUPPLY_PROP_ONLINE) { *val = source; return online_rc; }
    ++reads; *val = type; return type_rc;
}
static void smb_finish_stop(struct tb371fc_smb1396 *chip, struct power_supply *psy) { ++finish; }
static void smb_stop_cp(struct tb371fc_smb1396 *chip, struct power_supply *psy, const char *why, int time) { ++stops; }
""" + cut(prefix, "static void smb_poll_work(", '\tbat_psy = power_supply_get_by_name("mm8013");') + """
    ++telemetry;
out_resched:
    return;
}
int main(void) {
    struct tb371fc_smb1396 chip = {0};
    source = TCPM_PSY_FIXED_ONLINE; type = TYPE_C;
    smb_poll_work(&chip.poll_work.work);
    assert(reads == 1 && !telemetry && !stops);
    type = POWER_SUPPLY_USB_TYPE_PD; type_rc = -EAGAIN;
    smb_poll_work(&chip.poll_work.work);
    assert(reads == 2 && !telemetry);
    type_rc = 0;
    smb_poll_work(&chip.poll_work.work);
    type = POWER_SUPPLY_USB_TYPE_PD_PPS;
    smb_poll_work(&chip.poll_work.work);
    assert(reads == 4 && telemetry == 2);
    chip.pps_unsupported = true;
    smb_poll_work(&chip.poll_work.work);
    assert(reads == 4 && telemetry == 2);
    source = TCPM_PSY_OFFLINE;
    smb_poll_work(&chip.poll_work.work);
    assert(!chip.pps_unsupported && telemetry == 2);
    chip.state = CP_ACTIVE;
    source = TCPM_PSY_PPS_ONLINE;
    smb_poll_work(&chip.poll_work.work);
    assert(reads == 4 && telemetry == 3);
    source = TCPM_PSY_FIXED_ONLINE;
    smb_poll_work(&chip.poll_work.work);
    assert(stops == 1 && telemetry == 3);
    chip.state = CP_STOPPING;
    smb_poll_work(&chip.poll_work.work);
    assert(finish == 1);
}
""")

ctn = (ROOT / "tools/bringup-20261207/stylus-ctn730/tb371fc_ctn730.c").read_text()
check("CTN730 I2C short read, registration error and success", """
typedef unsigned char u8;
struct device { int dummy; };
struct adapter { struct device dev; };
struct i2c_client { struct device dev; struct adapter *adapter; int addr; };
struct power_supply { int dummy; };
static const int ctn730_psy_desc = 0;
static int read_result, register_result, registrations;
static int i2c_master_recv(struct i2c_client *c, u8 *val, size_t n) {
    assert(n == 1);
    *val = 42;
    return read_result;
}
static int dev_err_probe(struct device *d, int rc, const char *msg, ...) { return rc; }
#define dev_info(d, ...) ((void)(d))
static struct power_supply *devm_power_supply_register(struct device *d, const int *desc, void *cfg) {
    assert(!cfg);
    ++registrations;
    return register_result ? (void *)-1 : NULL;
}
#define IS_ERR(ptr) ((ptr) == (void *)-1)
#define PTR_ERR(ptr) (register_result)
""" + cut(ctn, "static int tb371fc_ctn730_probe(", "static const struct of_device_id") + """
int main(void) {
    struct adapter bus = {0};
    struct i2c_client client = { .adapter = &bus, .addr = 0x28 };
    assert(tb371fc_ctn730_probe(&client) == -EIO);
    read_result = -EAGAIN;
    assert(tb371fc_ctn730_probe(&client) == -EAGAIN);
    assert(registrations == 0);
    read_result = 1; register_result = -ENOMEM;
    assert(tb371fc_ctn730_probe(&client) == -ENOMEM);
    register_result = 0;
    assert(tb371fc_ctn730_probe(&client) == 0 && registrations == 2);
}
""")

gf = (ROOT / "tools/biometrics/goodix-fp/tb371fc_goodix_fp.c").read_text()
check("Goodix file reference survives remove and hardware cleanup runs once", """
typedef unsigned char u8;
typedef unsigned int u32;
typedef int atomic_t;
struct kref { unsigned int count; };
struct mutex { int locked; };
struct miscdevice { int registered; };
struct file { void *private_data; };
struct sock { void *sk_user_data; };
struct platform_device { void *driver_data; };
struct nlmsghdr { unsigned int nlmsg_pid; };
struct sk_buff { struct sock *sk; struct nlmsghdr hdr; unsigned int len; };
struct inode;
static int freed, powered_off, irq_quiet, rcu_waited, netlink_closed;
#define kfree(p) (++freed, free(p))
#define rcu_dereference(p) (p)
#define rcu_assign_pointer(p,v) ((p)=(v))
static void rcu_read_lock(void) {}
static void rcu_read_unlock(void) {}
static void synchronize_rcu(void) { ++rcu_waited; }
static void netlink_kernel_release(struct sock *sock) {
    assert(rcu_waited && irq_quiet && !sock->sk_user_data); ++netlink_closed;
}
#define nlmsg_total_size(n) (sizeof(struct nlmsghdr)+(n))
#define nlmsg_hdr(s) (&(s)->hdr)
#define atomic_set(p,v) (*(p)=(v))
static void kref_get(struct kref *ref) { assert(ref->count); ++ref->count; }
static void kref_put(struct kref *ref, void (*f)(struct kref *)) {
    assert(ref->count); if (!--ref->count) f(ref);
}
static void mutex_lock(struct mutex *lock) { assert(!lock->locked); lock->locked = 1; }
static void mutex_unlock(struct mutex *lock) { assert(lock->locked); lock->locked = 0; }
static void misc_deregister(struct miscdevice *misc) { assert(misc->registered); misc->registered = 0; }
static void synchronize_irq(int irq) { assert(irq == 17); ++irq_quiet; }
#define platform_get_drvdata(p) ((p)->driver_data)
#define _IOC_TYPE(cmd) ((cmd) >> 8)
#define _IO(m,n) (((m) << 8) | (n))
#define _IOR(m,n,t) _IO(m,n)
#define __user
#define copy_to_user(dest,src,n) 0
""" + cut(gf, "#define GF_DEV_NAME", "static void gf_send_netlink") + """
static void gf_disable_irq_locked(struct tb_gf_dev *gf) { assert(gf->lock.locked); gf->irq_enabled = false; }
static void gf_enable_irq_locked(struct tb_gf_dev *gf) { assert(gf->lock.locked); gf->irq_enabled = true; }
static void gf_power_off(struct tb_gf_dev *gf) { assert(irq_quiet); ++powered_off; }
static int gf_power_on(struct tb_gf_dev *gf) { assert(!gf->removed); return 0; }
static void gf_hw_reset(struct tb_gf_dev *gf, int ms) { assert(!gf->removed); }
""" + cut(gf, "static void gf_nl_recv", "static irqreturn_t gf_irq_handler") +
    cut(gf, "static long gf_ioctl", "static const struct file_operations") +
    cut(gf, "static void tb_gf_remove", "static const struct of_device_id") + """
int main(void) {
    struct tb_gf_dev *gf = calloc(1, sizeof(*gf));
    struct file fd = { &gf->misc };
    struct platform_device platform = { gf };
    struct sock netlink = { gf };
    struct sk_buff receive = { &netlink, { 101 }, sizeof(struct nlmsghdr) };
    gf->refs.count = 1; gf->irq = 17; gf->misc.registered = 1; gf->nl_sk = &netlink;
    assert(!gf_open(NULL, &fd) && gf->refs.count == 2);
    gf_nl_recv(&receive);
    assert(gf->nl_pid == 101);
    assert(!gf_ioctl(&fd, GF_IOC_ENABLE_IRQ, 0));
    assert(!gf_ioctl(&fd, _IO(GF_IOC_MAGIC, 13), 0));
    tb_gf_remove(&platform);
    assert(netlink_closed == 1 && powered_off == 1 && !freed);
    assert(gf_ioctl(&fd, GF_IOC_ENABLE_IRQ, 0) == -ENODEV);
    receive.hdr.nlmsg_pid = 102;
    gf_nl_recv(&receive);
    assert(gf->nl_pid == 101);
    gf_put(gf);
    assert(!freed);
    assert(!gf_release(NULL, &fd) && freed == 1);
}
""")

af = (ROOT / "tools/camera/rear-focus/stock-ldoc7/tb371fc_gt9772_static.c").read_text()
check("GT9772 late close and control lifetime", """
struct v4l2_subdev { int dummy; };
struct v4l2_subdev_fh;
struct v4l2_device { int refs; };
struct v4l2_ctrl_handler { int dummy; };
struct v4l2_ctrl { struct v4l2_ctrl_handler *handler; unsigned int val; };
struct regulator { bool powered; };
struct mutex { int held; };
static int dac_moves, power_puts, controls_freed, freed, unregistered;
#define kfree(p) (++freed, free(p))
static void mutex_lock(struct mutex *lock) { assert(!lock->held); lock->held = 1; }
static void mutex_unlock(struct mutex *lock) { assert(lock->held); lock->held = 0; }
static void usleep_range(int min, int max) {}
static void regulator_disable(struct regulator *vaf) { assert(vaf->powered); vaf->powered = false; ++power_puts; }
static void v4l2_ctrl_handler_free(struct v4l2_ctrl_handler *controls) { ++controls_freed; }
static void v4l2_device_unregister_subdev(struct v4l2_subdev *sd) { ++unregistered; }
static void v4l2_device_unregister(struct v4l2_device *vdev) { assert(unregistered); }
static void v4l2_device_put(struct v4l2_device *vdev);
""" + cut(af, "struct rear_af {", "static const char af_bus") + """
static int set_dac(struct rear_af *a, unsigned int val) {
    assert(a->vaf->powered && a->power.held);
    ++dac_moves;
    return 0;
}
""" + cut(af, "static void motor_park(", "static const struct v4l2_subdev_ops") +
    cut(af, "static void motor_free(", "static int motor_probe(") + """
static void v4l2_device_put(struct v4l2_device *vdev) {
    assert(vdev->refs);
    if (!--vdev->refs) motor_free(vdev);
}
int main(void) {
    struct rear_af *a = calloc(1, sizeof(*a));
    struct regulator rail = { true };
    struct v4l2_ctrl ctrl = { &a->controls, 390 };
    a->vaf = &rail;
    a->opens = 2;
    a->vdev.refs = 2;
    assert(!focus(&ctrl) && dac_moves == 1);
    assert(!motor_close(&a->sd, NULL) && dac_moves == 1 && !power_puts);
    motor_unregister(a);
    assert(a->removed && !rail.powered && dac_moves == 2 && power_puts == 1);
    assert(!freed && !controls_freed);
    assert(focus(&ctrl) == -ENODEV);
    assert(!motor_close(&a->sd, NULL) && dac_moves == 2 && power_puts == 1);
    v4l2_device_put(&a->vdev);
    assert(freed == 1 && controls_freed == 1);
}
""")

starting = prefix.index("/* Verify VBUS settled in 2*VBAT window")
check("SMB1396 voltage readback, bounded retries and confirmed requests", """
#define min(a,b) ((a) < (b) ? (a) : (b))
#define dev_info(...)
enum { CP_STARTING, CP_ACTIVE, CP_STOPPING };
enum { POWER_SUPPLY_PROP_VOLTAGE_NOW, POWER_SUPPLY_PROP_VOLTAGE_MAX };
struct tb371fc_smb1396 { int state, vbus_low_ticks, req_vbus_mv; void *cp_psy; };
static int updates, vbus_set_rc, max_rc, source_max = 8100000, switcher_on, last_request;
static void smb_stop_cp(struct tb371fc_smb1396 *chip, void *psy, const char *reason, int ticks) {
    chip->state = CP_STOPPING;
}
static int psy_get_int(void *psy, int prop, int *out) {
    assert(prop == POWER_SUPPLY_PROP_VOLTAGE_MAX);
    *out = source_max;
    return max_rc;
}
static int psy_set_int(void *psy, int prop, int value) {
    assert(prop == POWER_SUPPLY_PROP_VOLTAGE_NOW);
    ++updates;
    last_request = value;
    return vbus_set_rc;
}
static int smb_set_switcher(struct tb371fc_smb1396 *chip, bool on) { switcher_on = on; return 0; }
static void power_supply_changed(void *psy) {}
""" + cut(prefix, "#define SAFE_VBUS_MAX_MV", "static bool enable") + """
static void tick(struct tb371fc_smb1396 *chip, int vbus_mv, int vbat_mv) {
    int rc, vmax_mv, new_vbus, src_vmax_uv = 0;
    void *tcpm_psy = NULL;
""" + prefix[prefix.rfind("if (chip->state == CP_STARTING)", 0, starting):
             prefix.index("\n\tpsy_get_int(tcpm_psy, POWER_SUPPLY_PROP_VOLTAGE_MAX,", starting)] + """
out_resched:
    return;
}
int main(void) {
    struct tb371fc_smb1396 chip = { CP_STARTING, 0, 8000, NULL };
    tick(&chip, 0, 4100);
    assert(chip.state == CP_STARTING && chip.vbus_low_ticks == 1 && !switcher_on && !updates);
    max_rc = -EIO;
    tick(&chip, 8000, 4100);
    assert(!updates && !switcher_on);
    max_rc = 0;
    vbus_set_rc = -EIO;
    tick(&chip, 8000, 4100);
    assert(updates == 1 && last_request == 8100000 && chip.req_vbus_mv == 8000);
    vbus_set_rc = 0;
    tick(&chip, 8000, 4100);
    assert(updates == 2 && chip.req_vbus_mv == 8100);
    tick(&chip, 8000, 4100);
    assert(updates == 2 && !switcher_on);
    tick(&chip, 8000, 4100);
    assert(chip.state == CP_STOPPING && !switcher_on);

    chip.state = CP_STARTING;
    tick(&chip, 8200, 4100);
    assert(chip.state == CP_ACTIVE && chip.vbus_low_ticks == 0 && switcher_on);
    tick(&chip, 0, 4100);
    assert(chip.state == CP_ACTIVE && chip.vbus_low_ticks == 1);
    tick(&chip, 8200, 4100);
    assert(chip.state == CP_ACTIVE && chip.vbus_low_ticks == 0);
    tick(&chip, 0, 4100);
    tick(&chip, 5900, 4100);
    assert(chip.state == CP_STOPPING);
}
""")
