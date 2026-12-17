#!/usr/bin/env bash
# 107: port the two deliberate DPU fixes our 094 tree carries but ACK lacks.
#   A. dpu_crtc.c   - arm the frame-done watchdog BEFORE kickoff (both call sites)
#   B. dpu_encoder.c- disable every phys encoder, not just master+slave
set -euo pipefail
ACKSRC=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
ACKOUT=/var/tmp/ack-61865-build/out
LOG=/var/tmp/ack-61865-build/logs/107-dpu-fix.log
: > "$LOG"; exec >> "$LOG" 2>&1

python3 - "$ACKSRC/drivers/gpu/drm/msm/disp/dpu1/dpu_crtc.c" \
          "$ACKSRC/drivers/gpu/drm/msm/disp/dpu1/dpu_encoder.c" <<'PY'
import sys

crtc, enc = sys.argv[1], sys.argv[2]

# ---- A. dpu_crtc.c -------------------------------------------------------
p = crtc
s = open(p).read()

old_a1 = """	dpu_encoder_kickoff(wb_encoder);
	dpu_encoder_kickoff(rt_encoder);

	/* Don't start frame done timers until the kickoffs have finished */
	dpu_encoder_start_frame_done_timer(wb_encoder);
	dpu_encoder_start_frame_done_timer(rt_encoder);
"""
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

old_a2 = """			dpu_encoder_kickoff(encoder);
			dpu_encoder_start_frame_done_timer(encoder);"""
new_a2 = """			/* arm first: see dpu_crtc_kickoff_clone_mode() */
			dpu_encoder_start_frame_done_timer(encoder);
			dpu_encoder_kickoff(encoder);"""

changed = 0
if new_a1 in s:
    print("A1 already applied")
elif old_a1 in s:
    s = s.replace(old_a1, new_a1, 1); changed += 1
else:
    print("A1 ANCHOR MISSING")

if new_a2 in s:
    print("A2 already applied")
elif old_a2 in s:
    s = s.replace(old_a2, new_a2, 1); changed += 1
else:
    print("A2 ANCHOR MISSING")

if changed:
    open(p, "w").write(s)
print(f"dpu_crtc.c hunks applied: {changed}")

# ---- B. dpu_encoder.c ----------------------------------------------------
p = enc
s = open(p).read()

old_b = """	if (dpu_enc->cur_slave && dpu_enc->cur_slave->ops.disable)
		dpu_enc->cur_slave->ops.disable(dpu_enc->cur_slave);

	if (dpu_enc->cur_master && dpu_enc->cur_master->ops.disable)
		dpu_enc->cur_master->ops.disable(dpu_enc->cur_master);"""
new_b = """	for (i = 0; i < dpu_enc->num_phys_encs; i++) {
		struct dpu_encoder_phys *phys = dpu_enc->phys_encs[i];

		if (phys->ops.disable)
			phys->ops.disable(phys);
	}"""

if new_b in s:
    print("B already applied")
elif old_b in s:
    s = s.replace(old_b, new_b, 1)
    # make sure i is declared
    if "\tint i = 0;\n" not in s:
        anchor = "\tstruct drm_crtc_state *old_state = NULL;\n"
        if anchor in s:
            s = s.replace(anchor, anchor + "\tint i = 0;\n", 1)
            print("B: added int i")
    open(p, "w").write(s)
    print("dpu_encoder.c hunk applied")
else:
    print("B ANCHOR MISSING")
PY

echo
echo "== verify =="
grep -n 'arm the frame-done\|arm first: see' "$ACKSRC/drivers/gpu/drm/msm/disp/dpu1/dpu_crtc.c" | head
grep -n 'for (i = 0; i < dpu_enc->num_phys_encs' "$ACKSRC/drivers/gpu/drm/msm/disp/dpu1/dpu_encoder.c" | head

echo
echo "== rebuild Image =="
export PATH=/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin:$PATH
export ARCH=arm64 LLVM=1 LLVM_IAS=1
cd "$ACKSRC"
make O="$ACKOUT" -j16 Image 2>&1 | grep -E 'error|Error|dpu_|OBJCOPY' | tail -10
echo "rc=${PIPESTATUS[0]}"
ls -l "$ACKOUT/arch/arm64/boot/Image"
sha256sum "$ACKOUT/arch/arm64/boot/Image"
echo DONE
