#!/usr/bin/env bash
set -euo pipefail

SRC=/var/tmp/tb371fc-sync-full-build/src
OUT=/var/tmp/tb371fc-sync-full-build/out
SGDIR=/var/tmp/tb371fc-sync-full-build/oot/sg
LLVM_BIN=/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin
export PATH="$LLVM_BIN:$PATH"

# Verify prototype in src/drivers/ufs/core/ufshcd.c
grep -n -A 4 '^int ufshcd_query_descriptor_retry(' "$SRC/drivers/ufs/core/ufshcd.c"

cp "$SRC/drivers/scsi/sg.c" "$SGDIR/sg.c"

python3 - <<'PY'
p = "/var/tmp/tb371fc-sync-full-build/oot/sg/sg.c"
s = open(p).read()

inc = """#include <scsi/scsi_host.h>
#include <ufs/ufshcd.h>
#include <ufs/ufs.h>

#define TB_UFS_IOCTL_QUERY 0x5388

struct tb_ufs_ioctl_query_data {
\tu32 opcode;
\tu8 idn;
\tu8 idx;
\tu16 buf_size;
\tu8 buffer[];
};

extern int ufshcd_query_descriptor_retry(struct ufs_hba *hba,
\t\t\t\t\t enum query_opcode opcode,
\t\t\t\t\t enum desc_idn idn, u8 index,
\t\t\t\t\t u8 selector,
\t\t\t\t\t u8 *desc_buf, int *buf_len);

static int tb_sg_ufs_query_ioctl(struct scsi_device *sdev, void __user *p)
{
\tstruct tb_ufs_ioctl_query_data hdr;
\tstruct ufs_hba *hba;
\tu8 *kbuf;
\tint len, err;
\tu8 index;

\tif (!sdev || !sdev->host)
\t\treturn -ENODEV;
\tif (copy_from_user(&hdr, p, sizeof(hdr)))
\t\treturn -EFAULT;
\tif (hdr.opcode != UPIU_QUERY_OPCODE_READ_DESC)
\t\treturn -EINVAL;
\tif (!hdr.buf_size || hdr.buf_size > 256)
\t\treturn -EINVAL;

\thba = shost_priv(sdev->host);
\tif (!hba)
\t\treturn -ENODEV;

\tkbuf = kzalloc(hdr.buf_size, GFP_KERNEL);
\tif (!kbuf)
\t\treturn -ENOMEM;

\tindex = hdr.idx;
\tif (hdr.idn == QUERY_DESC_IDN_UNIT && index == 0) {
\t\tu64 lun = sdev->lun;
\t\tif (lun == 0xC144 || lun == 49476)
\t\t\tindex = UFS_UPIU_RPMB_WLUN;
\t\telse
\t\t\tindex = (u8)(lun & 0xff);
\t}

\tlen = hdr.buf_size;
\terr = ufshcd_query_descriptor_retry(hba, hdr.opcode, hdr.idn,
\t\t\t\t\t    index, 0, kbuf, &len);
\tif (!err) {
\t\tif (len > hdr.buf_size)
\t\t\tlen = hdr.buf_size;
\t\tif (copy_to_user((u8 __user *)p + sizeof(hdr), kbuf, len))
\t\t\terr = -EFAULT;
\t}
\tkfree(kbuf);
\treturn err;
}
"""

target_inc = '#include "scsi_logging.h"'
assert target_inc in s
s = s.replace(target_inc, target_inc + "\n" + inc, 1)

target_case = "\tcase SCSI_IOCTL_GET_IDLUN:"
repl_case = "\tcase TB_UFS_IOCTL_QUERY:\n\t\tif (atomic_read(&sdp->detaching))\n\t\t\treturn -ENODEV;\n\t\treturn tb_sg_ufs_query_ioctl(sdp->device, p);\n\tcase SCSI_IOCTL_GET_IDLUN:"
assert target_case in s
s = s.replace(target_case, repl_case, 1)

open(p, "w").write(s)
print("Patched sg.c with UFS_IOCTL_QUERY successfully")
PY

make -C "$SRC" O="$OUT" M="$SGDIR" ARCH=arm64 LLVM=1 LLVM_IAS=1 modules
llvm-strip --strip-debug "$SGDIR/sg.ko"
cp "$SGDIR/sg.ko" "/mnt/c/Users/<HOSTUSER>/.gemini/antigravity/brain/b627741f-03c8-4bcf-be59-1dbb7a492eb0/scratch/sg.ko"
ls -lh "$SGDIR/sg.ko"
