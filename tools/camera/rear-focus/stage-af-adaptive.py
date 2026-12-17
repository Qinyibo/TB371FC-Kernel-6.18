from pathlib import Path
s=Path('tb371fc_camera_provider_rear_af.cpp').read_bytes()
i=s.index(b'            static const int32_t kAfSweepDacs')
j=s.index(b'            upsert_metadata(res_meta, ACAMERA_SENSOR_TIMESTAMP',i)
s=s[:i]+Path('af-adaptive-state.inc').read_bytes()+s[j:]
needle=b'    std::array<int32_t,4> af_roi {};'
assert s.count(needle)==1
s=s.replace(needle,needle+b'''
    std::array<int32_t,4> af_prev_roi {};
    std::vector<int> af_plan;
    size_t af_index=0;
    int af_phase=0, af_scope=0, af_anchor=350, af_step=44, af_moves=0;
    uint64_t af_since=0;
    double af_start_score=0;
    bool af_prior=false, af_provisional=false;''')
assert s.count(b'double mean_l = std::max(12.0, (double)lum_sum / (double)cnt);')==1
s=s.replace(b'double mean_l = std::max(12.0, (double)lum_sum / (double)cnt);',b'double mean_l = (double)lum_sum / (double)cnt;\n    if (mean_l < 18.0) return 0.0;')
Path('tb371fc_camera_provider_rear_af_adaptive.cpp').write_bytes(s)
