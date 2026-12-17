import shutil
from pathlib import Path

src_mm = Path('/var/tmp/tb371fc-los23-local-20261128/kernel-memfd-ashmem-r1/source/mm')
ack = Path('/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a')

for fname in ['memfd-ashmem-shim.c', 'memfd-ashmem-shim.h', 'memfd-ashmem-shim-internal.h']:
    shutil.copy2(src_mm / fname, ack / 'mm' / fname)

# 1. mm/Kconfig
p_kconfig = ack / 'mm/Kconfig'
sk = p_kconfig.read_text()
if 'config MEMFD_ASHMEM_SHIM' not in sk:
    anchor = """config MEMFD_CREATE
\tbool "Enable memfd_create() system call" if EXPERT"""
    add_cfg = anchor + """

config MEMFD_ASHMEM_SHIM
\tbool "Ashmem ioctl compatibility for memfd"
\tdepends on MEMFD_CREATE && TMPFS && !ASHMEM
\thelp
\t  Support Android ashmem ioctl commands on shmem-backed memfd files.
\t  This allows Android userspace to use memfd for shared memory."""
    assert anchor in sk, 'MEMFD_CREATE anchor missing in mm/Kconfig'
    p_kconfig.write_text(sk.replace(anchor, add_cfg, 1))

# 2. mm/shmem.c
p_shmem = ack / 'mm/shmem.c'
ss = p_shmem.read_text()
old_inc = """#ifdef CONFIG_ASHMEM
#include "../drivers/staging/android/ashmem.h"
#endif"""
new_inc = """#ifdef CONFIG_ASHMEM
#include "../drivers/staging/android/ashmem.h"
#elif defined(CONFIG_MEMFD_ASHMEM_SHIM)
#include "memfd-ashmem-shim.h"
#endif"""
if 'memfd-ashmem-shim.h' not in ss:
    assert old_inc in ss, 'old_inc missing in mm/shmem.c'
    ss = ss.replace(old_inc, new_inc, 1)

old_fops = """#ifdef CONFIG_ASHMEM
\t.unlocked_ioctl\t= shmem_ashmem_ioctl,
#ifdef CONFIG_COMPAT
\t.compat_ioctl\t= shmem_ashmem_ioctl,
#endif
#endif"""
new_fops = """#ifdef CONFIG_ASHMEM
\t.unlocked_ioctl\t= shmem_ashmem_ioctl,
#ifdef CONFIG_COMPAT
\t.compat_ioctl\t= shmem_ashmem_ioctl,
#endif
#elif defined(CONFIG_MEMFD_ASHMEM_SHIM)
\t.unlocked_ioctl\t= memfd_ashmem_shim_ioctl,
#ifdef CONFIG_COMPAT
\t.compat_ioctl\t= memfd_ashmem_shim_compat_ioctl,
#endif
#endif"""
if 'memfd_ashmem_shim_ioctl' not in ss:
    assert old_fops in ss, 'old_fops missing in mm/shmem.c'
    ss = ss.replace(old_fops, new_fops, 1)

p_shmem.write_text(ss)

# 3. Clean per-frame TB371FC_FB in msm_fb.c
p_fb = ack / 'drivers/gpu/drm/msm/msm_fb.c'
sfb = p_fb.read_text()
old_fb = """\t\tif (ret == 0)
\t\t\tpr_err("TB371FC_FB fb=%u plane=%d iova=%#llx end=%#llx size=%zu vm=%ps\\n",
\t\t\t       fb->base.id, i,
\t\t\t       (unsigned long long)msm_fb->iova[i],
\t\t\t       (unsigned long long)(msm_fb->iova[i] + fb->obj[i]->size - 1),
\t\t\t       fb->obj[i]->size, vm);
"""
if old_fb in sfb:
    p_fb.write_text(sfb.replace(old_fb, '', 1))

# 4. Clean TB371FC_SSPP in dpu_hw_sspp.c
p_sspp = ack / 'drivers/gpu/drm/msm/disp/dpu1/dpu_hw_sspp.c'
sspp = p_sspp.read_text()
old_sspp = """
\t{
\t\tstatic int n;
\t\tif (n++ < 40)
\t\t\tpr_err("TB371FC_SSPP rect=%d want=[%#x %#x %#x %#x] read=[%#x %#x %#x %#x] pitch=[%u %u]\\n",
\t\t\t       pipe->multirect_index,
\t\t\t       layout->plane_addr[0], layout->plane_addr[1],
\t\t\t       layout->plane_addr[2], layout->plane_addr[3],
\t\t\t       DPU_REG_READ(&ctx->hw, SSPP_SRC0_ADDR),
\t\t\t       DPU_REG_READ(&ctx->hw, SSPP_SRC1_ADDR),
\t\t\t       DPU_REG_READ(&ctx->hw, SSPP_SRC2_ADDR),
\t\t\t       DPU_REG_READ(&ctx->hw, SSPP_SRC3_ADDR),
\t\t\t       layout->plane_pitch[0], layout->plane_pitch[2]);
\t}
"""
if old_sspp in sspp:
    p_sspp.write_text(sspp.replace(old_sspp, '\n', 1))

print('EDIT_120_OK')
