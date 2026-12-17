# TB371FC 8 GiB configuration and Power HAL design

The 12/7 arm64 .config (SHA-256
39f5f63f31fc7793f939e05a8863ffd6e18ac2073d5f17b3d9ea9cd847faa76b)
has MEMCG, CGROUP_FREEZER, ZRAM, ZSMALLOC and PM_DEVFREQ built in.
MEMCG_V1 is off. PSI, SWAP, ARM_QCOM_CPUFREQ_HW, CPU_FREQ_GOV_SCHEDUTIL,
DRM_MSM, SCSI_UFS_QCOM and DEVFREQ_GOV_SIMPLE_ONDEMAND are built in.
LRU_GEN, UCLAMP_TASK, ZRAM_MULTI_COMP, ZRAM_TRACK_ENTRY_ACTIME,
ZRAM_WRITEBACK, ZRAM_BACKEND_LZ4 and ZRAM_BACKEND_ZSTD are off.

QPR2 CgroupSetup creates apps and system before init. Limit the apps
aggregate to a reclaim threshold of 5.5 GiB RAM and a swap throttle
threshold of 3 GiB. Leave memory.max alone. The system group holds
SurfaceFlinger and system_server. mmd_enabled is set in this product's
aconfig cache. mmd owns one lzo-rle zram device sized at half MemTotal,
with no UFS backing. Start with normal RAM PSI windows of 70/700 ms
and treat 15% swap free as low. Compare PSI, swap use, memory.events
high/oom_kill, LMKD kills, frame misses and app relaunches on the same
workload before changing these initial values. Recheck the controller
hierarchy, mmd properties and framework flags when rebasing to Android 18.

## Native power service

The B2 service replaces the initial proposal. See INTEGRATION.md and
powerhint.json for the actual nodes, benchmark-only exceptions and open
dependencies. These notes below describe the intended follow-up work.

* Discover cpufreq by related_cpus and the GPU devfreq by its MSM GPU
  parent and driver. Require actual available frequencies, current
  limits and writable policy nodes. Report unsupported for missing
  controls. Select the first supported OPP at or above the configured
  percentage within thermal limits. Exclude UFS and the prime CPU.
* Give a single worker ownership of boost requests. Use CLOCK_MONOTONIC
  timerfd and a maximum expiry for overlapping input bursts. A zero
  duration requests the default, negative cancels. Save original minima,
  change only minima, undo any partial update and release on expiry,
  screen off, binder death, shutdown or moderate thermal status.
  Never raise thermal maxima. Prefer dedicated freq_qos and dev_pm_qos
  request handles with close-time release to shared sysfs writes.
* Add ADPF hint sessions separately. Validate thread ownership, track
  target and actual frame durations, release votes on pause/close and
  advertise only implemented capabilities. Task clamps require a kernel
  enabling UCLAMP_TASK first. Measure touch-to-present p50/p95, actual
  CPU and GPU frequencies, temperature and idle power, including service
  death and overlapping input. The supplied numbers are starting values.
