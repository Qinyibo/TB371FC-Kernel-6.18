#!/bin/sh
set -eu
W=/var/tmp/role47-01a293b9/ubuntu/work
V4=$W/external/v4l2_codec2
OUT=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/v20-codec2
mkdir -p "$OUT"

echo "=== AUDIT V4L2Encoder.cpp CLEANUP / ASSERT / STREAMOFF ==="
grep -n -E 'ALOG_ASSERT|streamoff|deallocateBuffers|destroyInput|destroyOutput|mInputQueue|mOutputQueue|stopDevicePoll' "$V4/v4l2/V4L2Encoder.cpp" | head -n 55
echo "--- lines 1020-1080 ---"
sed -n '1020,1080p' "$V4/v4l2/V4L2Encoder.cpp"
echo "--- generate minimal v20 safe-teardown patch ---"
cp "$V4/v4l2/V4L2Encoder.cpp" /tmp/V4L2Encoder.cpp.orig
python3 - /tmp/V4L2Encoder.cpp.orig /tmp/V4L2Encoder.cpp.new <<'PY'
import sys
txt = open(sys.argv[1], 'r', encoding='utf-8').read()

# 1. destroyInputBuffers: null-check mInputQueue BEFORE dereferencing isStreaming()
old1 = """void V4L2Encoder::destroyInputBuffers() {
    ALOGV("%s()", __func__);
    ALOG_ASSERT(mTaskRunner->RunsTasksInCurrentSequence());
    ALOG_ASSERT(!mInputQueue->isStreaming());

    if (!mInputQueue || mInputQueue->allocatedBuffersCount() == 0) return;
    mInputQueue->deallocateBuffers();
    mInputBuffers.clear();
}"""
new1 = """void V4L2Encoder::destroyInputBuffers() {
    ALOGV("%s()", __func__);
    ALOG_ASSERT(mTaskRunner->RunsTasksInCurrentSequence());

    if (!mInputQueue || mInputQueue->allocatedBuffersCount() == 0) {
        mInputBuffers.clear();
        return;
    }
    if (mInputQueue->isStreaming()) {
        ALOGW("Input queue still streaming during teardown; stopping before deallocate");
        mInputQueue->streamoff();
    }
    mInputQueue->deallocateBuffers();
    mInputBuffers.clear();
}"""

# 2. destroyOutputBuffers: same null-check-before-deref + safe streamoff guard
old2 = """void V4L2Encoder::destroyOutputBuffers() {
    ALOGV("%s()", __func__);
    ALOG_ASSERT(mTaskRunner->RunsTasksInCurrentSequence());
    ALOG_ASSERT(!mOutputQueue->isStreaming());

    if (!mOutputQueue || mOutputQueue->allocatedBuffersCount() == 0) return;
    mOutputQueue->deallocateBuffers();
    mOutputBuffers.clear();
}"""
new2 = """void V4L2Encoder::destroyOutputBuffers() {
    ALOGV("%s()", __func__);
    ALOG_ASSERT(mTaskRunner->RunsTasksInCurrentSequence());

    if (!mOutputQueue || mOutputQueue->allocatedBuffersCount() == 0) {
        mOutputBuffers.clear();
        return;
    }
    if (mOutputQueue->isStreaming()) {
        ALOGW("Output queue still streaming during teardown; stopping before deallocate");
        mOutputQueue->streamoff();
    }
    mOutputQueue->deallocateBuffers();
    mOutputBuffers.clear();
}"""

assert txt.count(old1) == 1, 'old1 mismatch'
assert txt.count(old2) == 1, 'old2 mismatch'
txt = txt.replace(old1, new1, 1).replace(old2, new2, 1)
open(sys.argv[2], 'w', encoding='utf-8').write(txt)
print('V20_PATCH_GENERATED_OK')
PY
diff -u -L a/v4l2/V4L2Encoder.cpp -L b/v4l2/V4L2Encoder.cpp /tmp/V4L2Encoder.cpp.orig /tmp/V4L2Encoder.cpp.new > "$OUT/v20-v4l2encoder-safe-teardown.patch" || true
cat "$OUT/v20-v4l2encoder-safe-teardown.patch"
rm -f /tmp/V4L2Encoder.cpp.orig /tmp/V4L2Encoder.cpp.new

# Verify dry-run apply cleanly both alone AND after hdr10p-v4l2-codec2.patch!
cp "$OUT/v20-v4l2encoder-safe-teardown.patch" /var/tmp/role47-01a293b9/ubuntu/tmp/v20.patch
chmod 644 /var/tmp/role47-01a293b9/ubuntu/tmp/v20.patch
chroot /var/tmp/role47-01a293b9/ubuntu /bin/bash -c '
set -e
git -C /work/external/v4l2_codec2 apply --check /tmp/v20.patch && echo "V20_STANDALONE_CLEAN_APPLY"
'
rm -f /var/tmp/role47-01a293b9/ubuntu/tmp/v20.patch
