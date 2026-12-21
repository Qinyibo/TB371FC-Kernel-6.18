#!/bin/sh
W=/var/tmp/role47-01a293b9/ubuntu/work
echo '=== TONEMAP.CPP 265-390 ==='
sed -n '265,390p' "$W/frameworks/native/libs/tonemap/tonemap.cpp"
echo '=== TONEMAP.CPP 391-490 ==='
sed -n '391,490p' "$W/frameworks/native/libs/tonemap/tonemap.cpp"
echo '=== SKIARENDERENGINE createLinearEffectShader ==='
grep -n -C 12 'createLinearEffectShader' "$W/frameworks/native/libs/renderengine/skia/SkiaRenderEngine.cpp"
echo '=== BUILD PROGRESS ==='
tail -n 10 /var/tmp/sys-hdr10p-37487d7c/build.log
