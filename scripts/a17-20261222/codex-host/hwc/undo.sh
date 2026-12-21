#!/bin/bash
set -euo pipefail
cd /work/external/drm_hwcomposer
echo "109ceab252f27ccfa46bc0ad939ac03538603f6f45b40d8ac509caa456e310ca  drm/DrmAtomicStateManager.cpp
1f460b66b2aca5c185dfe71e424b20f3b67d4af14112a42f3395e28f76df5a8a  drm/DrmDisplayPipeline.cpp
012fb4b8fd23c24733c144e1847c35c341b42de4d34e90dc228ef51294e1a331  compositor/CompositionPlanner.h
52b31dd5638cee1e29c881d988fa1750211c0eb34cc37be10ae098c4a423a0a4  /input/hwc-original.patch" |sha256sum -c -
git apply -R --check /input/hwc-original.patch
git apply -R /input/hwc-original.patch
echo "7df71696a9dd01dad60fe9ca9f621b32e56b7fb68bc2c7b46e0f31188ddef648  drm/DrmAtomicStateManager.cpp
220ae86713115e2139f379b717dfae7c7e70ab2532f9745cdfd3993c2f1cb1d8  drm/DrmDisplayPipeline.cpp
0a87689cb7024824ad10a9074c29516d8b3e4cd6a48dd55570d2f81c947b344f  compositor/CompositionPlanner.h" |sha256sum -c -
echo "Verified untouched upstream sources"
