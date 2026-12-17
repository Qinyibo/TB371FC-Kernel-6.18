            static const int32_t kAfWide[] = {140,260,380,500,620,740,820};
            if (dev->cam_id == 0 && dev->lens_fd >= 0) {
                camera_metadata_ro_entry_t trig {}, mode {}, region {};
                find_camera_metadata_ro_entry(res_meta, ACAMERA_CONTROL_AF_TRIGGER, &trig);
                find_camera_metadata_ro_entry(res_meta, ACAMERA_CONTROL_AF_MODE, &mode);
                const uint8_t t=trig.count?trig.data.u8[0]:ACAMERA_CONTROL_AF_TRIGGER_IDLE;
                const uint8_t m=mode.count?mode.data.u8[0]:ACAMERA_CONTROL_AF_MODE_CONTINUOUS_PICTURE;
                const bool trigger=t==ACAMERA_CONTROL_AF_TRIGGER_START && !dev->af_trigger_held;
                dev->af_trigger_held=t==ACAMERA_CONTROL_AF_TRIGGER_START;
                const bool video=m==ACAMERA_CONTROL_AF_MODE_CONTINUOUS_VIDEO;
                const bool cont=video || m==ACAMERA_CONTROL_AF_MODE_CONTINUOUS_PICTURE;
                const unsigned frame=dev->isp.frame_idx;
                auto score=[&](){
                    const auto &s=kSensorSpecs[dev->cam_id];
                    return measure_center_sharpness(rgb_frame,rgb_w,rgb_h,dev->af_roi,s.raw_width,s.raw_height);
                };
                auto move=[&](int dac) {
                    dac=std::clamp(dac,dev->focus_min,dev->focus_max);
                    if(dac==dev->focus_cur)return true;
                    if(!set_vcm_focus_dac(dev,dac)){
                        dev->af_scanning=dev->af_confident=false;
                        dev->af_failed=true;
                        return false;
                    }
                    ++dev->af_moves;
                    return true;
                };
                auto queue=[&](int dac){
                    dac=std::clamp(dac,dev->focus_min,dev->focus_max);
                    if(std::find(dev->af_plan.begin(),dev->af_plan.end(),dac)==dev->af_plan.end())
                        dev->af_plan.push_back(dac);
                };
                auto next=[&](){
                    if(dev->af_index >= dev->af_plan.size())return;
                    const int dac=dev->af_plan[dev->af_index];
                    const bool different=dac!=dev->focus_cur;
                    if(move(dac))dev->af_settle=different?1:0;
                    else if(dev->af_active_trigger)dev->af_locked=true;
                };
                if(cont && !dev->af_scanning && !dev->af_locked && got_hw_frame &&
                   dev->af_last_frame && frame>dev->af_last_frame+(video?65:40) && frame%8==0){
                    if(dev->af_confident){
                        const double cur=score();
                        dev->af_drop_ticks=cur>0 && cur<dev->af_best_score*(video?.48:.62)
                            ?dev->af_drop_ticks+1:0;
                    } else if(score()>12.0) {
                        ++dev->af_drop_ticks;
                    }
                }
                const bool start=trigger || (cont && !dev->af_locked && !dev->af_scanning &&
                    ((!dev->af_last_frame && frame >= 7) || dev->af_drop_ticks >= (video?4:3)));
                if(m==ACAMERA_CONTROL_AF_MODE_OFF || t==ACAMERA_CONTROL_AF_TRIGGER_CANCEL){
                    if(dev->af_scanning) move(dev->af_anchor);
                    dev->af_scanning=dev->af_locked=dev->af_active_trigger=dev->af_failed=false;
                    dev->af_last_frame=frame;
                    dev->af_drop_ticks=0;
                } else if(start && got_hw_frame){
                    dev->af_roi={};
                    if(trigger && find_camera_metadata_ro_entry(res_meta,ACAMERA_CONTROL_AF_REGIONS,&region)==0 &&
                       region.count>=5 && region.data.i32[4]>0)std::copy_n(region.data.i32,4,dev->af_roi.begin());
                    if(dev->af_scanning) move(dev->af_anchor);
                    dev->af_prior=dev->af_confident && dev->af_roi==dev->af_prev_roi;
                    dev->af_start_score=score();
                    dev->af_anchor=dev->focus_cur;
                    dev->af_best_dac=dev->focus_cur;
                    dev->af_best_score=dev->af_worst_score=dev->af_start_score;
                    dev->af_since=monotonic_ns();
                    dev->af_last_frame=frame;
                    dev->af_moves=0;
                    dev->af_index=0;
                    dev->af_phase=0;
                    dev->af_step=video?24:44;
                    dev->af_plan.clear();
                    queue(dev->af_anchor);
                    queue(dev->af_anchor-dev->af_step);
                    queue(dev->af_anchor+dev->af_step);
                    // The current frame already scores the anchor when it was not interrupted by an older sweep.
                    dev->af_index=0;
                    dev->af_scanning=true;
                    dev->af_locked=dev->af_failed=dev->af_confident=false;
                    dev->af_active_trigger=trigger;
                    dev->af_drop_ticks=0;
                    ALOGI("TB371FC_GT9772 AF start dac=%d trigger=%d video=%d",dev->af_anchor,trigger,video);
                    next();
                } else if(dev->af_scanning && got_hw_frame){
                    if(dev->af_settle>0){
                        --dev->af_settle;
                    } else if(dev->af_phase==4){
                        const double confirm=score();
                        const bool confident=dev->af_provisional && confirm>=12.0 &&
                          confirm>=dev->af_best_score*.72;
                        dev->af_confident=confident;
                        dev->af_locked=dev->af_active_trigger;
                        dev->af_failed=!confident;
                        dev->af_scanning=false;
                        dev->af_last_frame=frame;
                        dev->af_prev_roi=dev->af_roi;
                        ALOGI("TB371FC_GT9772 AF best=%d peak=%.3f low=%.3f confident=%d confirm=%.3f ms=%llu moves=%d scope=%d",
                              dev->focus_cur,dev->af_best_score,dev->af_worst_score,confident,confirm,
                              (unsigned long long)((monotonic_ns()-dev->af_since)/1000000ULL),dev->af_moves,dev->af_scope);
                    } else {
                        const double sc=score();
                        dev->af_worst_score=std::min(sc,dev->af_worst_score);
                        // A tie stays near the previous position rather than moving the lens for noise.
                        if(sc>dev->af_best_score*1.045){
                            dev->af_best_score=sc;
                            dev->af_best_dac=dev->focus_cur;
                        }
                        if(dev->focus_cur==dev->af_anchor && dev->af_phase==0)
                            dev->af_start_score=sc;
                        ++dev->af_index;
                        if(dev->af_index==dev->af_plan.size()){
                            const size_t old=dev->af_plan.size();
                            const bool strong=dev->af_best_score>=12.0;
                            const bool slope=dev->af_best_dac!=dev->af_anchor &&
                                dev->af_best_score>dev->af_start_score*1.12;
                            const bool can_wide=!video || dev->af_active_trigger;
                            if(dev->af_phase==0 && slope && strong){
                                const int dir=dev->af_best_dac>dev->af_anchor?1:-1;
                                dev->af_phase=1;
                                queue(dev->af_anchor+dir*dev->af_step*2);
                                if(!video || trigger || dev->af_active_trigger) queue(dev->af_anchor+dir*dev->af_step*4);
                            }
                            if(dev->af_phase==0 && can_wide && (!strong || !dev->af_prior) &&
                               !(strong && dev->af_best_score>dev->af_worst_score*1.20)){
                                dev->af_phase=2;
                                for(int dac:kAfWide)queue(dac);
                            }
                            if(dev->af_phase==1 && old==dev->af_plan.size() && can_wide &&
                               dev->af_best_dac==dev->focus_cur &&
                               dev->af_best_score>dev->af_start_score*1.18){
                                const int dir=dev->af_best_dac>dev->af_anchor?1:-1;
                                queue(dev->af_anchor+dir*dev->af_step*7);
                                dev->af_phase=3;
                            }
                            if(dev->af_phase==2 && old==dev->af_plan.size()){
                                dev->af_phase=5;
                                queue(dev->af_best_dac-42);
                                queue(dev->af_best_dac+42);
                            }
                            if(old==dev->af_plan.size()){
                                dev->af_scope=dev->af_phase;
                                dev->af_provisional=strong && (dev->af_best_score>=dev->af_worst_score*1.12 ||
                                    (dev->af_prior && dev->af_best_dac==dev->af_anchor));
                                const int want=dev->af_provisional?dev->af_best_dac:dev->af_anchor;
                                const bool different=want!=dev->focus_cur;
                                if(move(want)){
                                    dev->af_phase=4;
                                    dev->af_settle=different?1:0;
                                }
                            } else next();
                        } else next();
                    }
                }
                if(m!=ACAMERA_CONTROL_AF_MODE_OFF){
                    if(dev->af_scanning) {
                        af_state=dev->af_active_trigger?ACAMERA_CONTROL_AF_STATE_ACTIVE_SCAN:ACAMERA_CONTROL_AF_STATE_PASSIVE_SCAN;
                        lens_state=ACAMERA_LENS_STATE_MOVING;
                    } else if(dev->af_locked || (dev->af_active_trigger && dev->af_failed)){
                        af_state=dev->af_confident?ACAMERA_CONTROL_AF_STATE_FOCUSED_LOCKED:ACAMERA_CONTROL_AF_STATE_NOT_FOCUSED_LOCKED;
                    } else if(dev->af_confident) af_state=ACAMERA_CONTROL_AF_STATE_PASSIVE_FOCUSED;
                    else if(cont && dev->af_failed) af_state=ACAMERA_CONTROL_AF_STATE_PASSIVE_UNFOCUSED;
                }
            }
