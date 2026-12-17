#!/usr/bin/env python3
"""Insert TB371FC_MK pr_err markers at the entry of the display bring-up
functions so the last entered function can be identified from the console."""
import re
import sys
from pathlib import Path

ACK = Path("/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a")

TARGETS = [
    ("drivers/gpu/drm/msm/msm_drv.c", "msm_drm_init(", "msm_drm_init"),
    ("drivers/gpu/drm/msm/disp/dpu1/dpu_kms.c", "dpu_kms_hw_init(", "dpu_kms_hw_init"),
    ("drivers/gpu/drm/msm/dsi/phy/dsi_phy.c", "dsi_phy_driver_probe(", "dsi_phy_probe"),
    ("drivers/gpu/drm/msm/dsi/dsi.c", "msm_dsi_dev_probe(", "msm_dsi_dev_probe"),
    ("drivers/gpu/drm/msm/dsi/dsi_host.c", "msm_dsi_host_register(", "msm_dsi_host_register"),
    ("drivers/gpu/drm/msm/adreno/a6xx_gpu.c", "a6xx_gpu_init(", "a6xx_gpu_init"),
    ("drivers/gpu/drm/msm/adreno/a6xx_gmu.c", "a6xx_gmu_init(", "a6xx_gmu_init"),
    ("drivers/gpu/drm/msm/adreno/a6xx_gmu.c", "a6xx_gmu_resume(", "a6xx_gmu_resume"),
]

for rel, sig, tag in TARGETS:
    path = ACK / rel
    text = path.read_text()
    if f'TB371FC_MK:{tag}' in text:
        print(f"skip {tag} (already marked)")
        continue
    idx = text.find(sig)
    if idx < 0:
        print(f"ANCHOR MISSING: {tag} in {rel}")
        continue
    # if this is a definition, the line must not end with ';'
    line_end = text.find("\n", idx)
    sig_line = text[idx:line_end]
    if sig_line.rstrip().endswith(";"):
        # declaration - find the next occurrence
        idx = text.find(sig, line_end)
        if idx < 0:
            print(f"DEFINITION MISSING: {tag}")
            continue
        line_end = text.find("\n", idx)
        sig_line = text[idx:line_end]
    # walk forward to the opening brace line
    brace = text.find("{", line_end)
    if brace < 0:
        print(f"NO BRACE: {tag}")
        continue
    insert_at = text.find("\n", brace) + 1
    marker = f'\tpr_err("TB371FC_MK:{tag} enter\\n");\n'
    text = text[:insert_at] + marker + text[insert_at:]
    path.write_text(text)
    print(f"marked {tag} in {rel} (line ~{text[:insert_at].count(chr(10))})")

print("done")
