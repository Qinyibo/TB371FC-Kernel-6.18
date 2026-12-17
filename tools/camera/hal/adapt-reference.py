# SPDX-License-Identifier: GPL-2.0-only
from pathlib import Path
import re
base=Path("elish-reference/src/elish618_camera_hal.cpp")
s=base.read_text()
def rep(a,b):
 global s
 if s.count(a)!=1: raise ValueError(f"replacement count {s.count(a)} for {a[:90]}")
 s=s.replace(a,b,1)
s=s.replace("persist.elish618.", "persist.tb371fc.")
rep('#define LOG_TAG "elish618_camhal"', '#define LOG_TAG "tb371fc_camera"')
rep('.chip_match = "ov13b10"', '.chip_match = "s5k4h7"')
rep('.raw_width = 2104,', '.raw_width = 3264,')
rep('.raw_height = 1560,', '.raw_height = 2448,')
rep('.chip_match = "ov8856"', '.chip_match = "TB371FC_FRONT_DISABLED"')
rep('for (int cid = 0; cid < 2; ++cid)', 'for (int cid = 0; cid < 1; ++cid)')
rep('if (!g_routes[0].valid || !g_routes[1].valid)', 'if (!g_routes[0].valid)')
rep('    ensure_probed_locked(false);\n    return 2;', '    ensure_probed_locked(true);\n    return g_routes[0].valid && g_static_meta[0] ? 1 : 0;')
rep('if (camera_id < 0 || camera_id >= 2 || !info)', 'if (camera_id != 0 || !info)')
rep("if (end == id || *end != '\\0' || cam_id < 0 || cam_id >= 2)", "if (end == id || *end != '\\0' || cam_id != 0)")
a=s.index('static std::string find_flash_led_brightness_path(')
b=s.index('\nstatic bool write_flash_torch_hw(',a)
s=s[:a]+'''static std::string find_flash_led_brightness_path(int *out_torch_val = nullptr) {
    if (out_torch_val) *out_torch_val = 0;
    return "";
}
'''+s[b:]
s=s.replace('find_subdev_by_keyword("dw9714")','find_subdev_by_keyword("TB371FC_LENS_DISABLED")')
s=s.replace('find_ent_by_name("dw9714")','find_ent_by_name("TB371FC_LENS_DISABLED")')
s=s.replace('if (!got_hw_frame && rgb_frame.empty())','if (!got_hw_frame)')
rep('                if (vbuf.timestamp.tv_sec > 0 || vbuf.timestamp.tv_usec > 0) {',
'''                if ((vbuf.flags & V4L2_BUF_FLAG_ERROR) || !planes[0].bytesused ||
                    dev->raw_stride < spec.raw_width * 5 / 4 ||
                    size_t(dev->raw_stride) * spec.raw_height > planes[0].bytesused) {
                    ioctl(dev->video_fd, VIDIOC_QBUF, &vbuf);
                    fail_pending_request(dev, req);
                    continue;
                }
                if (vbuf.timestamp.tv_sec > 0 || vbuf.timestamp.tv_usec > 0) {''')
rep('    dev->raw_stride = vfmt.fmt.pix_mp.plane_fmt[0].bytesperline;',
'''    if (vfmt.fmt.pix_mp.pixelformat != spec.v4l2_pixfmt ||
        vfmt.fmt.pix_mp.width != spec.raw_width || vfmt.fmt.pix_mp.height != spec.raw_height ||
        vfmt.fmt.pix_mp.num_planes != 1) {
        stop_v4l2_pipeline(dev);
        return false;
    }
    dev->raw_stride = vfmt.fmt.pix_mp.plane_fmt[0].bytesperline;''')
rep('    return rc == 0;\n}\n\n/*', '    return rc == 0 && fmt.format.width == width && fmt.format.height == height && fmt.format.code == code;\n}\n\n/*')
# A failed acquire fence must never be followed by a CPU write.
rep('''            wait_and_close_fence(sb.acquire_fence);
            sb.release_fence = -1;
            bool ok = fill_stream_buffer(dev->cam_id, sb, rgb_frame, rgb_w, rgb_h,
                                         jpeg_quality, jpeg_orientation);''',
'''            sb.release_fence = -1;
            if (sb.acquire_fence >= 0) {
                pollfd pfd{sb.acquire_fence, POLLIN, 0};
                if (poll(&pfd, 1, 500) <= 0 || !(pfd.revents & POLLIN)) {
                    sb.release_fence = sb.acquire_fence;
                    sb.acquire_fence = -1;
                    sb.status = CAMERA3_BUFFER_STATUS_ERROR;
                    continue;
                }
                close(sb.acquire_fence);
                sb.acquire_fence = -1;
            }
            bool ok = fill_stream_buffer(dev->cam_id, sb, rgb_frame, rgb_w, rgb_h,
                                         jpeg_quality, jpeg_orientation);''')
a=s.index('static bool fill_stream_buffer(')
b=s.index('\nstatic void fail_pending_request(',a)
s=s[:a]+'''extern "C" {
struct TbBuffer {
    const void *token;
    unsigned char *y, *uv;
    size_t stride, uv_stride, blob_size;
    int vu, rgba;
};
bool tb_lock(const void *, unsigned, unsigned, bool, TbBuffer *);
bool tb_unlock(TbBuffer *, int *);
}
static std::atomic<unsigned> g_preview_ok{0},g_jpeg_ok{0},g_buffer_error{0};
static bool fill_stream_buffer(int cam_id, camera3_stream_buffer_t &sb,
                               const std::vector<uint8_t> &rgb, uint32_t rw, uint32_t rh,
                               int quality, int orientation) {
    if (!sb.buffer || !*sb.buffer || !sb.stream || rgb.empty() || !rw || !rh) return false;
    const unsigned w=sb.stream->width, h=sb.stream->height;
    const bool blob=sb.stream->format==HAL_PF_BLOB;
    TbBuffer b{};
    if (!tb_lock(*sb.buffer,w,h,blob,&b)) { ++g_buffer_error; return false; }
    const int mask=get_prop_int("persist.tb371fc.cam0.flip",kSensorSpecs[cam_id].default_flip);
    const bool fh=(mask&1)!=0,fv=(mask&2)!=0;
    bool ok=true;
    if (blob) {
        if ((w|h)&1) ok=false;
        else {
            std::vector<uint8_t> y(size_t(w)*h),uv(size_t(w)*h/2);
            scale_rgb_to_nv12(rgb.data(),rw,rh,fh,fv,y.data(),w,uv.data(),w,w,h,false);
            const size_t n=encode_nv12_to_jpeg(y.data(),w,uv.data(),w,w,h,quality,orientation,
                                            b.y,b.blob_size-sizeof(camera3_jpeg_blob_t));
            if (!n) ok=false;
            else {
                camera3_jpeg_blob_t end{};
                end.jpeg_blob_id=CAMERA3_JPEG_BLOB_ID;
                end.jpeg_size=uint32_t(n);
                memcpy(b.y+b.blob_size-sizeof(end),&end,sizeof(end));
            }
        }
    } else if(b.rgba) {
        scale_rgb_to_rgba(rgb.data(),rw,rh,fh,fv,b.y,b.stride,w,h);
    } else {
        scale_rgb_to_nv12(rgb.data(),rw,rh,fh,fv,b.y,b.stride,b.uv,b.uv_stride,w,h,b.vu!=0);
    }
    const bool done=tb_unlock(&b,&sb.release_fence)&&ok;
    if(done) { if(blob) ++g_jpeg_ok; else ++g_preview_ok; } else ++g_buffer_error;
    static std::atomic<bool> first_preview{false};
    if (done && (blob || !first_preview.exchange(true)))
        ALOGI("TB371FC_CAMERA_REAL_%s %ux%u",blob?"JPEG":"PREVIEW",w,h);
    return done;
}
'''+s[b:]
s=re.sub(r'^\s*(?:add_i32|add_u8)\(ELISH_VTAG_[^;\n]+;\n','\n',s,flags=re.M)
s=re.sub(r'^.*\(int32_t\)ELISH_VTAG_[^\n]+\n','',s,flags=re.M)
s=re.sub(r'^\s*(?:int32_t|const int32_t|int) role_id\s*=[^\n]+\n','\n',s,flags=re.M)
rep('    .get_vendor_tag_ops = mod_get_vendor_tag_ops,','    .get_vendor_tag_ops = nullptr,')
s=s.replace('static void mod_get_vendor_tag_ops(', '[[maybe_unused]] static void mod_get_vendor_tag_ops(')
rep('static void hal3_dump(const camera3_device_t * /*d*/, int /*fd*/) {\n}',
    'static void hal3_dump(const camera3_device_t *, int fd) {\n'
    '    dprintf(fd, "TB371FC_FRAME_COUNTS preview=%u jpeg=%u buffer_errors=%u\\n",\n'
    '            g_preview_ok.load(),g_jpeg_ok.load(),g_buffer_error.load());\n}')
out=Path("tb371fc-work/tb371fc_camera_hal.cpp")
out.write_text(s)
