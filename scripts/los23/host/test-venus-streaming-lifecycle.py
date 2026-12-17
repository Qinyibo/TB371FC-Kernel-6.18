"""Check Venus start, firmware errors and teardown using the patched C functions."""

import argparse
import subprocess
import tempfile
from pathlib import Path


def between(text, start, end):
    first = text.index(start)
    return text[first:text.index(end, first)]


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("venus", type=Path, help="Patched drivers/media/platform/qcom/venus directory")
venus = parser.parse_args().venus
vdec = (venus / "vdec.c").read_text()
hfi = (venus / "hfi.c").read_text()

shim = r"""
#include <assert.h>
#include <stdbool.h>
#include <errno.h>
enum { INST_UNINIT, INST_START, HFI_ERR_NONE = 0, TIMEOUT = 1000 };
enum { VIDEO_CAPTURE = 9, VIDEO_OUTPUT = 10, VENUS_DEC_STATE_DEINIT = 0 };
enum { VB2_BUF_STATE_QUEUED };
#define V4L2_BUF_TYPE_VIDEO_CAPTURE_MPLANE VIDEO_CAPTURE
struct venus_inst;
struct hfi_ops { int (*session_abort)(struct venus_inst *); };
struct venus_core { const struct hfi_ops *ops; void *dev; unsigned long sys_error; };
struct venus_inst {
    struct venus_core *core;
    int lock, error, state, done, session_error, codec_state, registeredbufs, power;
};
struct vb2_queue { struct venus_inst *inst; int type; };
static int get_rc, acquire_rc, start_rc, stop_rc, end_rc, waits, firmware_rc;
static int returned, captures, aborts, logs;
static bool put_autosuspend;
static void mutex_lock(int *lock) { assert(!*lock); *lock = 1; }
static void mutex_unlock(int *lock) { assert(*lock); *lock = 0; }
#define vb2_get_drv_priv(q) ((q)->inst)
#define INIT_LIST_HEAD(l) ((void)(l))
#define test_bit(n,p) (*(p) & (1UL << (n)))
#define dev_err_ratelimited(dev, ...) (++logs, (void)(dev))
static int wait_for_completion_timeout(int *done, int timeout) { return waits; }
static void reinit_completion(int *done) { *done = 0; }
static int vdec_pm_get(struct venus_inst *inst) {
    if (!get_rc) ++inst->power;
    return get_rc;
}
static int vdec_pm_put(struct venus_inst *inst, bool auto_suspend) {
    assert(inst->power == 1);
    --inst->power;
    put_autosuspend = auto_suspend;
    return -EAGAIN;
}
static int venus_pm_acquire_core(struct venus_inst *inst) { assert(inst->power == 1); return acquire_rc; }
static int vdec_start_output(struct venus_inst *inst) { assert(inst->power == 1); return start_rc; }
static int vdec_start_capture(struct venus_inst *inst) { ++captures; return start_rc; }
static void venus_helper_buffers_done(struct venus_inst *inst, int type, int state) { ++returned; }
static int hfi_session_stop(struct venus_inst *inst) { return stop_rc; }
static int hfi_session_unload_res(struct venus_inst *inst) { return 0; }
static int venus_helper_unregister_bufs(struct venus_inst *inst) { return 0; }
static int venus_helper_intbufs_free(struct venus_inst *inst) { return 0; }
static int hfi_session_deinit(struct venus_inst *inst) {
    if (!end_rc) inst->state = INST_UNINIT;
    return end_rc;
}
static void venus_helper_free_dpb_bufs(struct venus_inst *inst) {}
static void venus_pm_load_scale(struct venus_inst *inst) {}
static void venus_pm_release_core(struct venus_inst *inst) { assert(inst->power == 1); }
static int send_abort(struct venus_inst *inst) { assert(inst->power == 1); ++aborts; return firmware_rc; }
"""

checks = r"""
int main(void)
{
    const struct hfi_ops ops = { .session_abort = send_abort };
    struct venus_core core = { .ops = &ops };
    struct venus_inst inst = { .core = &core, .state = INST_START };
    struct vb2_queue q = { &inst, VIDEO_OUTPUT };

    assert(vdec_start_streaming(&q, 0) == 0 && put_autosuspend && !inst.power && !returned);
    start_rc = -EIO;
    assert(vdec_start_streaming(&q, 0) == -EIO && put_autosuspend && !inst.power && returned == 1);
    acquire_rc = -EINVAL;
    assert(vdec_start_streaming(&q, 0) == -EINVAL && !put_autosuspend && !inst.power && returned == 2);
    get_rc = -EIO;
    assert(vdec_start_streaming(&q, 0) == -EIO && !inst.power && returned == 3);
    q.type = VIDEO_CAPTURE;
    start_rc = 0;
    assert(vdec_start_streaming(&q, 0) == 0 && captures == 1 && !inst.power);

    get_rc = 0;
    waits = 1;
    stop_rc = -EIO;
    end_rc = -EINVAL;
    vdec_session_release(&inst);
    assert(aborts == 1 && inst.state == INST_UNINIT && !inst.power);

    inst.state = INST_START;
    end_rc = 0;
    vdec_session_release(&inst);
    assert(aborts == 1 && inst.state == INST_UNINIT);

    inst.state = INST_START;
    end_rc = -EINVAL;
    inst.error = 123;
    vdec_session_release(&inst);
    assert(aborts == 2 && inst.state == INST_START && logs == 1);

    waits = 0;
    assert(wait_session_msg(&inst, "test") == -ETIMEDOUT && logs == 1);
}
"""

source = (
    shim
    + between(hfi, "static int wait_session_msg(", "int hfi_session_create(")
    + between(hfi, "int hfi_session_abort(", "EXPORT_SYMBOL_GPL(hfi_session_abort)")
    + between(vdec, "static int vdec_start_streaming(", "static void vdec_cancel_dst_buffers(")
    + between(vdec, "static void vdec_session_release(", "static int vdec_buf_init(")
    + checks
)
with tempfile.TemporaryDirectory(prefix="tb371fc-venus-lifecycle-") as work:
    harness = Path(work) / "test.c"
    output = Path(work) / "test"
    harness.write_text(source)
    subprocess.run(
        ["clang", "-std=c11", "-Wall", "-Wextra", "-Werror", "-Wno-unused-parameter",
         "-fsanitize=address,undefined", str(harness), "-o", str(output)],
        check=True,
    )
    subprocess.run([str(output)], check=True)
print("Venus runtime PM, firmware error and teardown checks passed")
