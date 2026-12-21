#!/bin/sh
W=/var/tmp/role47-01a293b9/ubuntu/work
echo '=== TONEMAP CALLSITE OF ToneMapTargetNits ==='
grep -n -C 8 'ToneMapTargetNits' "$W/frameworks/native/libs/tonemap/tonemap.cpp"
echo '=== TONEMAP generateTonemapGainShaderSkSL HEAD ==='
grep -n -C 5 'generateShaderUniforms\|libtonemap_OETFTone\|in_libtonemap_hlgGamma' "$W/frameworks/native/libs/tonemap/tonemap.cpp" | head -n 60
echo '=== BUILD LOG PROGRESS & ERRORS ==='
tail -n 20 /var/tmp/sys-hdr10p-37487d7c/build.log
grep -n -E 'FAILED:|error:|warning:.*hdr10|surfaceflinger|libtonemap|librenderengine' /var/tmp/sys-hdr10p-37487d7c/build.log | tail -n 30
