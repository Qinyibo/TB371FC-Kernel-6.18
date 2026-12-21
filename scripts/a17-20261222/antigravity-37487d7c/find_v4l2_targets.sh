#!/bin/sh
set -eu
W=/var/tmp/role47-01a293b9/ubuntu/work
grep -oE 'out/soong/\.intermediates/external/v4l2_codec2/[^ :]*libv4l2_codec2_(common|components|v4l2)\.so' "$W/out/soong/build.tb371fc.ninja" | grep 'android_vendor' | grep -v 'unstripped\|toc\|sym' | sort -u | head -n 12
