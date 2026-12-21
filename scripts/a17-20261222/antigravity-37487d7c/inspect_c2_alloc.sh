#!/bin/sh
set -u
V=/var/tmp/role47-01a293b9/ubuntu/work/external/v4l2_codec2
grep -rn "GetCodec2BlockPool\|fetchLinearBlock\|C2BlockPool\|BufferAllocator\|createLinearBlock\|C2AllocatorStore" "$V/components/" "$V/plugin_store/" "$V/v4l2/" | head -n 45
echo "=== DecodeComponent.cpp 615-670 ==="
nl -ba "$V/components/DecodeComponent.cpp" | sed -n '615,670p'
echo "=== EncodeComponent.cpp block pool / linear ==="
grep -n -C 3 "GetCodec2\|C2LinearBlock\|fetchLinearBlock" "$V/components/EncodeComponent.cpp" "$V/components/VideoDecoder.h" "$V/components/include/v4l2_codec2/components/VideoDecoder.h" 2>/dev/null | head -n 30
echo "=== DecodeComponent.cpp headers 1-50 ==="
nl -ba "$V/components/DecodeComponent.cpp" | sed -n '1,50p'
echo "=== H264NalParser.h & HEVCNalParser.h ==="
grep -n "type()\|kSPSType\|locateNextNal\|class " "$V/common/include/v4l2_codec2/common/H264NalParser.h" "$V/common/include/v4l2_codec2/common/HEVCNalParser.h"
echo "=== DecodeComponent.cpp existing git/patch baseline check ==="
ls -la "$V/components/DecodeComponent.cpp" "$V/components/include/v4l2_codec2/components/DecodeComponent.h"
