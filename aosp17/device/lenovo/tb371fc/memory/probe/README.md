# Shared memory check on the native Android 17 build

Run this diagnostic separately from the product. The first argument to
build.sh is NDK r30 (30.0.16248370), the second the AOSP source root and
the third its product output. Both libcutils.so files must match /system.
Use a fresh output directory. The host script expects a root test build
of <DEVICE-SERIAL> and uses only temporary executables under /dev.

```sh
bash build.sh "$NDK" "$ANDROID_BUILD_TOP" "$ANDROID_PRODUCT_OUT" "$WORK"
python3 run.py "$ADB" "$WORK"
```

The probe tests the actual libcutils entry used by ASharedMemory_create.
The child discards the inherited shared view and maps the fd again. It
changes all 262144 words. The parent checks the new shared values and
unaltered private anonymous pages after waitpid. No system properties,
library paths or product files are modified. This exercises native clients
directly. It does not test an APK sandbox or Binder fd transfer.

## RTC01 + SVC03, 2026-12-13

Both zygotes running, sys.use_memfd=true, zygote64 and system_server map
the memfd JIT cache. The system libcutils.so hashes matched the build.

```text
64-bit /memfd:tb371fc-probe (deleted) ASHMEM_GET_SIZE=1048576 shared-rw=ok anonymous-cow=ok
32-bit /memfd:tb371fc-probe (deleted) ASHMEM_GET_SIZE=1048576 shared-rw=ok anonymous-cow=ok
```

These results do not test total RAM capacity or a new kernel configuration.

## Physical memory, independent of memfd

On a root test build save /sys/firmware/fdt, /proc/iomem and /proc/meminfo
with adb exec-out cat in binary mode from one boot. Keep these files local.
Run on Linux with fdtget installed.

```sh
python3 ram_map.py live.dtb iomem meminfo
```

For a full check on the 4 KiB A17 build, also capture `/proc/zoneinfo`
and the kernel boot log on the same boot. The log needs the early
`Memory:` line and both `Freeing initrd memory` and `Freeing unused kernel
memory` lines. Keep the raw files local.

```sh
python3 ram_map.py live.dtb iomem meminfo --accounting zoneinfo boot.log
```

The live bootloader FDT can have different banks from the build-time DTB.
The board check requires the high guard, the 35 MiB display reservation
and the mapped 1 MiB ramoops reservation. The latter is nested inside
System RAM. The extended check compares present and managed page counts,
then subtracts reusable CMA and released pages from the nested boot claims.
The early free page count excludes pages already in use. In the tested
Boot20 / Vendor21 snapshot those pages accounted for 7,156 KiB.

On 2026-12-14 the early report gave 8,317,952 KiB physical and 692,924
KiB reserved excluding CMA. Adding back 9,952 KiB of initrd and 2,880 KiB
of freed kernel initialization data gives 7,637,860 KiB. Independently,
the nested claims totaled 347,212 KiB. After subtracting 32,768 KiB of
CMA and both released areas, 301,612 KiB were unavailable inside System RAM.
The measured 64 MiB SWIOTLB is already included in these reservations.

The RTC01 + SVC03 live FDT has three tuples (two contiguous). The nominal
8 GiB span excludes 69 MiB at [0xbbb00000,0xc0000000) before Linux.
20 no-map ranges include the 80 MiB guard above 4 GiB. The eight top-level
System RAM ranges plus no-map exactly cover the advertised banks without
overlap. Nested reserved lines must not be subtracted again. Kernel and
other reservations within System RAM account for the remaining difference
to MemTotal. CMA is a reusable pool, not an additional deduction.

```text
TLMM=1c 4 PDC=0x76 no-map regions=20
KiB outside-FDT=70656 banks=8317952 no-map=378480 System-RAM=7939472
KiB MemTotal=7637860 kernel-and-reserved=301612 CmaTotal=32768
```

The running kernel has NET_KEY, XFRM, NETFILTER_XT_TARGET_MASQUERADE,
NETFILTER_XT_MATCH_OWNER and MEMFD_ASHMEM_SHIM built in. CPUs 0-7 are
online. The cgroup v2 root exposes memory, hugetlb and pids. CPU scheduling
is still on v1. Both apps memory.high and memory.swap.high read max.
