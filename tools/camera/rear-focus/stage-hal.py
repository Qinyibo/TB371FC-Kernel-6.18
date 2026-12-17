from pathlib import Path
import re
f=Path('../tb371fc_camera_provider_rawcal.cpp')
p=f.read_bytes()
def put(a,b,n=1):
 global p
 a=a.encode();b=b.encode()
 assert p.count(a)==n,(a[:70],p.count(a),n)
 p=p.replace(a,b)
put('TB371FC_LENS_DISABLED','tb371fc-rear-gt9772',2)
put('if (cam_id == 0) {\n        add_u8(ACAMERA_CONTROL_AF_AVAILABLE_MODES,','const bool have_af = cam_id == 0 && !find_subdev_by_keyword("tb371fc-rear-gt9772").empty();\n    if (have_af) {\n        add_u8(ACAMERA_CONTROL_AF_AVAILABLE_MODES,')
put('ACAMERA_CONTROL_MAX_REGIONS, {0, 0, 0}', 'ACAMERA_CONTROL_MAX_REGIONS, {0, 0, have_af ? 1 : 0}')
put('ACAMERA_LENS_INFO_MINIMUM_FOCUS_DISTANCE, {cam_id == 0 ? 10.0f : 0.0f}', 'ACAMERA_LENS_INFO_MINIMUM_FOCUS_DISTANCE, {have_af ? 10.0f : 0.0f}')
put('uint8_t af_mode = (cam_id == 0)', 'uint8_t af_mode = (cam_id == 0 && !find_subdev_by_keyword("tb371fc-rear-gt9772").empty())')
put('        ACAMERA_CONTROL_AF_MODE,','        ACAMERA_CONTROL_AF_MODE,\n        ACAMERA_CONTROL_AF_REGIONS,')
put('    bool af_locked = false;', '    bool af_locked = false;\n    bool af_trigger_held = false;\n    bool af_confident = false;\n    bool af_fine = false;\n    bool af_failed = false;\n    unsigned af_last_frame = 0;\n    int af_drop_ticks = 0;\n    double af_worst_score = 1e20;\n    int32_t af_fine_dacs[3] = {};\n    std::array<int32_t,4> af_roi {};')
if b'#include <array>' not in p:
 put('#include <arm_neon.h>','#include <arm_neon.h>\n#include <array>')
a=p.index(b'static void set_vcm_focus_dac(');b=p.index(b'    uint64_t grad_sum = 0;',a)
p=p[:a]+b'''static bool set_vcm_focus_dac(ElishCameraDevice *dev, int32_t dac) {
    if (dev->lens_fd < 0) return false;
    int32_t clamped = std::clamp(dac, dev->focus_min, dev->focus_max);
    struct v4l2_control ctrl { V4L2_CID_FOCUS_ABSOLUTE, clamped };
    if (ioctl(dev->lens_fd, VIDIOC_S_CTRL, &ctrl) != 0) {
        ALOGE("TB371FC_GT9772 write %d failed: %s", clamped, strerror(errno));
        return false;
    }
    dev->focus_cur = clamped;
    return true;
}

static double measure_center_sharpness(const std::vector<uint8_t> &rgb, uint32_t w, uint32_t h,
                                       const std::array<int32_t,4> &roi, int aw, int ah) {
    if (w < 32 || h < 32 || rgb.size() < (size_t)w * h * 3) return 0.0;
    uint32_t x0 = (w * 32) / 100, x1 = (w * 68) / 100;
    uint32_t y0 = (h * 32) / 100, y1 = (h * 68) / 100;
    if (aw > 0 && ah > 0 && roi[2] > roi[0] && roi[3] > roi[1]) {
        auto scale=[](int32_t v, uint32_t out, int base) {
            return (uint32_t)((uint64_t)std::clamp(v,0,base) * out / base);
        };
        uint32_t x=scale(roi[0],w,aw), X=scale(roi[2],w,aw);
        uint32_t y=scale(roi[1],h,ah), Y=scale(roi[3],h,ah);
        if (X-x >= 16 && Y-y >= 16) { x0=x; x1=X; y0=y; y1=Y; }
    }
'''+p[b:]
a=p.index(b'            int manual_dac = '); b=p.index(b'        }\n    }\n\n    ALOGI("Camera %d streaming active',a)
p=p[:a]+b'''            dev->af_locked = false;
            dev->af_scanning = false;
            if (!set_vcm_focus_dac(dev, 350)) {
                close(dev->lens_fd);
                dev->lens_fd = -1;
            } else {
                ALOGI("TB371FC_GT9772 lens ready %s (%d..%d)",
                      rt.lens_subdev.c_str(), dev->focus_min, dev->focus_max);
            }
'''+p[b:]
a=p.index(b'            uint8_t af_state = ');b=p.index(b'            uint8_t flash_state',a)
p=p[:a]+b'            uint8_t af_state = ACAMERA_CONTROL_AF_STATE_INACTIVE;\n'+p[b:]
a=p.index(b'            static const int32_t kAfSweepDacs');b=p.index(b'            upsert_metadata(res_meta, ACAMERA_SENSOR_TIMESTAMP',a)
p=p[:a]+b'''            static const int32_t kAfSweepDacs[] = {140,220,300,380,460,560,680,820};
            if (dev->cam_id == 0 && dev->lens_fd >= 0) {
                camera_metadata_ro_entry_t trig {}, mode {}, region {};
                find_camera_metadata_ro_entry(res_meta, ACAMERA_CONTROL_AF_TRIGGER, &trig);
                find_camera_metadata_ro_entry(res_meta, ACAMERA_CONTROL_AF_MODE, &mode);
                uint8_t t = trig.count ? trig.data.u8[0] : ACAMERA_CONTROL_AF_TRIGGER_IDLE;
                uint8_t m = mode.count ? mode.data.u8[0] : ACAMERA_CONTROL_AF_MODE_CONTINUOUS_PICTURE;
                const bool trigger = t == ACAMERA_CONTROL_AF_TRIGGER_START && !dev->af_trigger_held;
                dev->af_trigger_held = t == ACAMERA_CONTROL_AF_TRIGGER_START;
                const bool cont = m == ACAMERA_CONTROL_AF_MODE_CONTINUOUS_VIDEO ||
                                  m == ACAMERA_CONTROL_AF_MODE_CONTINUOUS_PICTURE;
                auto score = [&] {
                    const auto &s = kSensorSpecs[dev->cam_id];
                    return measure_center_sharpness(rgb_frame,rgb_w,rgb_h,dev->af_roi,s.raw_width,s.raw_height);
                };
                const unsigned frame = dev->isp.frame_idx;
                if (cont && dev->af_confident && !dev->af_locked && !dev->af_scanning && got_hw_frame &&
                    frame > dev->af_last_frame + 45 && (frame % 8 == 0))
                    dev->af_drop_ticks = score() < dev->af_best_score * .55 ? dev->af_drop_ticks + 1 : 0;
                auto move = [&](int dac){
                    if (set_vcm_focus_dac(dev,dac)) return true;
                    dev->af_scanning = false;
                    dev->af_confident = false;
                    dev->af_failed = true;
                    return false;
                };
                if (m == ACAMERA_CONTROL_AF_MODE_OFF || t == ACAMERA_CONTROL_AF_TRIGGER_CANCEL) {
                    dev->af_scanning = dev->af_locked = dev->af_active_trigger = dev->af_failed = false;
                    dev->af_confident = false;
                    dev->af_last_frame = 0;
                } else if (trigger || (cont && !dev->af_locked && !dev->af_scanning &&
                         ((!dev->af_last_frame && frame >= 6) || dev->af_drop_ticks >= 3))) {
                    dev->af_scanning = true;
                    dev->af_locked = dev->af_failed = dev->af_fine = dev->af_confident = false;
                    dev->af_active_trigger = trigger;
                    dev->af_roi = {};
                    if (trigger && find_camera_metadata_ro_entry(res_meta,ACAMERA_CONTROL_AF_REGIONS,&region)==0 &&
                        region.count >= 5 && region.data.i32[4]>0)
                        std::copy_n(region.data.i32,4,dev->af_roi.begin());
                    dev->af_last_frame = frame;
                    dev->af_drop_ticks = 0;
                    dev->af_step_idx = 0;
                    dev->af_settle = 1;
                    dev->af_best_score = -1.0;
                    dev->af_worst_score = 1e20;
                    dev->af_best_dac = dev->focus_cur;
                    move(kAfSweepDacs[0]);
                } else if (dev->af_scanning && got_hw_frame) {
                    if (dev->af_settle > 0) {
                        --dev->af_settle;
                    } else {
                        const double sc=score();
                        const int at=dev->focus_cur;
                        if (sc > dev->af_best_score) { dev->af_best_score=sc; dev->af_best_dac=at; }
                        dev->af_worst_score=std::min(sc,dev->af_worst_score);
                        if (!dev->af_fine && ++dev->af_step_idx < 8) {
                            move(kAfSweepDacs[dev->af_step_idx]);
                            dev->af_settle=1;
                        } else if (!dev->af_fine) {
                            dev->af_fine=true;
                            dev->af_fine_dacs[0]=dev->af_best_dac-40;
                            dev->af_fine_dacs[1]=dev->af_best_dac+40;
                            dev->af_fine_dacs[2]=dev->af_best_dac;
                            dev->af_step_idx=0;
                            move(dev->af_fine_dacs[0]);
                            dev->af_settle=1;
                        } else if (++dev->af_step_idx < 3) {
                            move(dev->af_fine_dacs[dev->af_step_idx]);
                            dev->af_settle=1;
                        } else {
                            const bool moved=move(dev->af_best_dac);
                            dev->af_confident=moved && dev->af_best_score >= 0.5 &&
                                dev->af_best_score >= dev->af_worst_score*1.12;
                            dev->af_locked=dev->af_active_trigger;
                            dev->af_failed=!dev->af_confident;
                            dev->af_scanning=false;
                            dev->af_last_frame=frame;
                            ALOGI("TB371FC_GT9772 AF best=%d peak=%.3f low=%.3f confident=%d",
                                  dev->af_best_dac,dev->af_best_score,dev->af_worst_score,dev->af_confident);
                        }
                    }
                }
                if (m != ACAMERA_CONTROL_AF_MODE_OFF) {
                    if (dev->af_scanning) {
                        af_state = dev->af_active_trigger ? ACAMERA_CONTROL_AF_STATE_ACTIVE_SCAN :
                            ACAMERA_CONTROL_AF_STATE_PASSIVE_SCAN;
                        lens_state = ACAMERA_LENS_STATE_MOVING;
                    } else if (dev->af_locked || (dev->af_active_trigger && dev->af_failed)) {
                        af_state = dev->af_confident ? ACAMERA_CONTROL_AF_STATE_FOCUSED_LOCKED :
                            ACAMERA_CONTROL_AF_STATE_NOT_FOCUSED_LOCKED;
                    } else if (dev->af_confident) {
                        af_state = ACAMERA_CONTROL_AF_STATE_PASSIVE_FOCUSED;
                    } else if (cont && dev->af_failed) {
                        af_state = ACAMERA_CONTROL_AF_STATE_PASSIVE_UNFOCUSED;
                    }
                }
            }

'''+p[b:]
p=re.sub(rb'/\* [^\n]*CN3927 \(DW9714\)[^\n]*\*/',b'/* TB371FC Ofilm rear GT9772 contrast autofocus. */',p)
Path('tb371fc_camera_provider_rear_af.cpp').write_bytes(p)
