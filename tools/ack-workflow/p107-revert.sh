#!/usr/bin/env bash
# Revert the unverified dpu_crtc/dpu_encoder port so the tree matches the 106
# image again.
set -euo pipefail
ACKSRC=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
ACKOUT=/var/tmp/ack-61865-build/out
LOG=/var/tmp/ack-61865-build/logs/107-revert.log
: > "$LOG"; exec >> "$LOG" 2>&1

python3 - "$ACKSRC/drivers/gpu/drm/msm/disp/dpu1/dpu_crtc.c" \
          "$ACKSRC/drivers/gpu/drm/msm/disp/dpu1/dpu_encoder.c" <<'PY'
import sys
crtc, enc = sys.argv[1], sys.argv[2]

p = crtc
s = open(p).read()
new_a1 = """	/*
	 * Arm the frame-done watchdogs before kicking off.  A frame can complete
	 * as soon as CTL is started and the completion callback clears the
	 * pending flag; arming afterwards would leave the timer running with no
	 * frame outstanding, so it would fire as a spurious "frame done timeout"
	 * while a later frame is still in flight.
	 */
	dpu_encoder_start_frame_done_timer(wb_encoder);
	dpu_encoder_start_frame_done_timer(rt_encoder);

	dpu_encoder_kickoff(wb_encoder);
	dpu_encoder_kickoff(rt_encoder);
"""
old_a1 = """	dpu_encoder_kickoff(wb_encoder);
	dpu_encoder_kickoff(rt_encoder);

	/* Don't start frame done timers until the kickoffs have finished */
	dpu_encoder_start_frame_done_timer(wb_encoder);
	dpu_encoder_start_frame_done_timer(rt_encoder);
"""
new_a2 = """			/* arm first: see dpu_crtc_kickoff_clone_mode() */
			dpu_encoder_start_frame_done_timer(encoder);
			dpu_encoder_kickoff(encoder);"""
old_a2 = """			dpu_encoder_kickoff(encoder);
			dpu_encoder_start_frame_done_timer(encoder);"""

n = 0
if new_a1 in s:
    s = s.replace(new_a1, old_a1, 1); n += 1
if new_a2 in s:
    s = s.replace(new_a2, old_a2, 1); n += 1
open(p, "w").write(s)
print(f"dpu_crtc.c reverted hunks: {n}")

p = enc
s = open(p).read()
new_b = """	for (i = 0; i < dpu_enc->num_phys_encs; i++) {
		struct dpu_encoder_phys *phys = dpu_enc->phys_encs[i];

		if (phys->ops.disable)
			phys->ops.disable(phys);
	}"""
old_b = """	if (dpu_enc->cur_slave && dpu_enc->cur_slave->ops.disable)
		dpu_enc->cur_slave->ops.disable(dpu_enc->cur_slave);

	if (dpu_enc->cur_master && dpu_enc->cur_master->ops.disable)
		dpu_enc->cur_master->ops.disable(dpu_enc->cur_master);"""
if new_b in s:
    s = s.replace(new_b, old_b, 1)
    s = s.replace("\tstruct drm_crtc_state *old_state = NULL;\n\tint i = 0;\n",
                  "\tstruct drm_crtc_state *old_state = NULL;\n", 1)
    open(p, "w").write(s)
    print("dpu_encoder.c reverted")
else:
    print("dpu_encoder.c already clean")
PY

echo
echo "== rebuild to confirm the tree is clean again =="
export PATH=/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin:$PATH
export ARCH=arm64 LLVM=1 LLVM_IAS=1
cd "$ACKSRC"
make O="$ACKOUT" -j16 Image 2>&1 | grep -E 'error|Error|OBJCOPY' | tail -6
echo "rc=${PIPESTATUS[0]}"
sha256sum "$ACKOUT/arch/arm64/boot/Image"
echo DONE
