#!/usr/bin/env python3
"""Exercise the patched Venus CSD handler with stub DMA-BUF operations.

Usage: python3 -B test-venus-decoder-csd.py path/to/patched/vdec.c
Requires clang with AddressSanitizer and UndefinedBehaviorSanitizer.
"""

import argparse
import subprocess
import tempfile
from pathlib import Path

SHIM = r"""
#include <assert.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef uint8_t u8;
typedef uint32_t u32;
enum { INIT = 1, OUTPUT = 1, H264 = 2, HEVC = 3, DMABUF = 4 };
struct format { u32 pixfmt; };
struct venus_inst { struct format *fmt_out; int lock, codec_state; };
struct dma_buf { u8 *data; };
struct iosys_map { bool is_iomem; void *vaddr; };
struct queue { int type, memory; };
struct plane { size_t data_offset, length; struct dma_buf *dbuf; };
struct vb2_buffer { struct queue *vb2_queue; struct plane planes[1]; size_t used; bool done; };
static int begins, maps, ends, unmaps, active_allocs, alloc_fail, map_fail;
static void *test_alloc(size_t size) {
    if (alloc_fail) return NULL;
    ++active_allocs;
    return malloc(size);
}
static void test_free(void *buf) {
    if (buf) --active_allocs;
    free(buf);
}
#define GFP_KERNEL 0
#define kmalloc(size, flags) test_alloc(size)
#define kfree test_free
#define container_of(ptr, type, member) ((type *)((char *)(ptr) - offsetof(type, member)))
#define VENUS_DEC_STATE_INIT INIT
#define V4L2_TYPE_IS_OUTPUT(type) ((type) == OUTPUT)
#define V4L2_PIX_FMT_H264 H264
#define V4L2_PIX_FMT_HEVC HEVC
#define VB2_MEMORY_DMABUF DMABUF
#define DMA_BIDIRECTIONAL 0
#define VB2_BUF_STATE_DONE 1
#define lockdep_assert_held(lock) assert(*(lock))
#define vb2_get_plane_payload(vb, n) ((vb)->used)
#define vb2_set_plane_payload(vb, n, len) ((vb)->used = (len))
#define vb2_buffer_done(vb, state) ((vb)->done = (state))
#define vb2_plane_vaddr(vb, n) ((void *)((vb)->planes[n].dbuf->data))
static int dma_buf_begin_cpu_access(struct dma_buf *dbuf, int dir) { ++begins; return 0; }
static void dma_buf_end_cpu_access(struct dma_buf *dbuf, int dir) { ++ends; }
static int dma_buf_vmap_unlocked(struct dma_buf *dbuf, struct iosys_map *map) {
    if (map_fail) return -1;
    ++maps;
    *map = (struct iosys_map){ .vaddr = dbuf->data };
    return 0;
}
static void dma_buf_vunmap_unlocked(struct dma_buf *dbuf, struct iosys_map *map) { ++unmaps; }
"""

CHECKS = r"""
int main(void)
{
    struct format avc = { H264 }, hevc = { HEVC };
    struct venus_dec_inst dec[20] = { 0 };
    struct queue queue = { OUTPUT, DMABUF };
    u8 data[16384] = { 0 };
    struct dma_buf dbuf = { data };
    struct vb2_buffer vb = { &queue, {{ 5, sizeof(data), &dbuf }}, 5, false };
    const u8 sps[] = { 0, 0, 0, 1, 0x67, 7 };
    const u8 pps[] = { 0, 0, 1, 0x68, 8 };
    const u8 frame[] = { 0, 0, 1, 0x65, 9 };
    const u8 vps[] = { 0, 0, 1, 0x40, 1 };
    const u8 hevc_frame[] = { 0, 0, 0, 1, 0x26, 1 };

    for (size_t i = 0; i < 20; ++i) {
        dec[i].inst = (struct venus_inst){ &avc, 1, INIT };
        memcpy(data + 5, sps, sizeof(sps));
        vb.used = 5 + sizeof(sps);
        vb.done = false;
        assert(vdec_handle_separate_csd(&dec[i].inst, &vb) && vb.done);
    }
    assert(active_allocs == 20);
    memcpy(data + 5, pps, sizeof(pps));
    vb.used = 5 + sizeof(pps);
    assert(vdec_handle_separate_csd(&dec[0].inst, &vb));
    memcpy(data + 5, frame, sizeof(frame));
    vb.used = 5 + sizeof(frame);
    vb.done = false;
    assert(!vdec_handle_separate_csd(&dec[0].inst, &vb) && !vb.done);
    assert(vb.used == 5 + sizeof(sps) + sizeof(pps) + sizeof(frame));
    assert(!memcmp(data + 5, sps, sizeof(sps)));
    assert(!memcmp(data + 5 + sizeof(sps), pps, sizeof(pps)));
    assert(!memcmp(data + 5 + sizeof(sps) + sizeof(pps), frame, sizeof(frame)));
    assert(active_allocs == 19);

    memcpy(data + 5, frame, sizeof(frame));
    vb.used = vb.planes[0].length = 5 + sizeof(frame);
    assert(!vdec_handle_separate_csd(&dec[1].inst, &vb));
    assert(vb.used == 5 + sizeof(frame) && !memcmp(data + 5, frame, sizeof(frame)));
    assert(active_allocs == 18);

    int saved_begins = begins;
    assert(!vdec_handle_separate_csd(&dec[0].inst,
        &(struct vb2_buffer){ &queue, {{ 5, 3, &dbuf }}, 9000, false }));
    assert(!vdec_handle_separate_csd(&dec[0].inst,
        &(struct vb2_buffer){ &queue, {{ 5, sizeof(data), &dbuf }}, 9000, false }));
    assert(begins == saved_begins);

    map_fail = 1;
    assert(!vdec_handle_separate_csd(&dec[0].inst, &vb));
    assert(begins == ends && maps == unmaps);
    map_fail = 0;
    vb.planes[0].length = sizeof(data);
    memcpy(data + 5, sps, sizeof(sps));
    vb.used = 5 + sizeof(sps);
    alloc_fail = 1;
    assert(!vdec_handle_separate_csd(&dec[0].inst, &vb));
    assert(!dec[0].csd && active_allocs == 18);
    alloc_fail = 0;

    dec[0].inst.fmt_out = &hevc;
    queue.memory = 0; /* MMAP */
    memcpy(data + 5, vps, sizeof(vps));
    vb.used = 5 + sizeof(vps);
    assert(vdec_handle_separate_csd(&dec[0].inst, &vb));
    memcpy(data + 5, hevc_frame, sizeof(hevc_frame));
    vb.used = 5 + sizeof(hevc_frame);
    assert(!vdec_handle_separate_csd(&dec[0].inst, &vb));
    assert(vb.used == 5 + sizeof(vps) + sizeof(hevc_frame));
    assert(!memcmp(data + 5, vps, sizeof(vps)));
    assert(!memcmp(data + 5 + sizeof(vps), hevc_frame, sizeof(hevc_frame)));
    for (size_t i = 0; i < 20; ++i) vdec_csd_clear(&dec[i]);
    assert(!active_allocs && begins == ends && maps == unmaps);
    puts("CSD: 20 independent sessions, AVC/HEVC, bounds, oversized bypass, mapping/allocation failure and cleanup passed");
}
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    source = parser.parse_args().source.read_text()

    def between(start, end):
        first = source.index(start)
        return source[first:source.index(end, first)]

    state = between("struct venus_dec_inst {", "static void vdec_stop_streaming")
    queue = between("#define VENUS_MAX_CSD_SIZE", "static void vdec_vb2_buf_queue")
    with tempfile.TemporaryDirectory(prefix="tb371fc-csd-") as work:
        harness = Path(work) / "csd.c"
        program = Path(work) / "csd"
        harness.write_text(SHIM + state + queue + CHECKS)
        subprocess.run(
            ["clang", "-std=c11", "-g", "-Wall", "-Wextra", "-Werror", "-Wno-unused-parameter",
             "-fsanitize=address,undefined", str(harness), "-o", str(program)],
            check=True,
        )
        subprocess.run([str(program)], check=True)


if __name__ == "__main__":
    main()
