#include <android/hardware_buffer.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>

static int check_buffer(uint32_t width, uint32_t height, uint64_t usage)
{
    AHardwareBuffer_Desc request = {
        .width = width,
        .height = height,
        .layers = 1,
        .format = AHARDWAREBUFFER_FORMAT_R8G8B8A8_UNORM,
        .usage = usage,
    };
    AHardwareBuffer *buffer = NULL;
    int result = AHardwareBuffer_allocate(&request, &buffer);
    if (result != 0 || buffer == NULL) {
        fprintf(stderr, "%ux%u usage=0x%" PRIx64 ": allocation failed, status=%d\n",
                width, height, usage, result);
        return 1;
    }

    AHardwareBuffer_Desc actual;
    uint64_t id = 0;
    AHardwareBuffer_describe(buffer, &actual);
    result = AHardwareBuffer_getId(buffer, &id);
    printf("%ux%u usage=0x%" PRIx64 ": actual %ux%u stride=%u format=%u "
           "usage=0x%" PRIx64 " id=%" PRIu64 " id_status=%d\n",
           width, height, usage, actual.width, actual.height, actual.stride,
           actual.format, (uint64_t)actual.usage, id, result);
    AHardwareBuffer_release(buffer);
    if (result != 0 || actual.width != width || actual.height != height ||
        actual.layers != request.layers || actual.format != request.format ||
        actual.stride < width || (actual.usage & usage) != usage)
        return 1;
    return 0;
}

int main(void)
{
    uint64_t render_usage = AHARDWAREBUFFER_USAGE_GPU_SAMPLED_IMAGE |
                            AHARDWAREBUFFER_USAGE_GPU_COLOR_OUTPUT;
    /* SurfaceFlinger's 2944x1840 client target usage as captured in test-072. */
    uint64_t display_usage = UINT64_C(0x1b00);
    int result = check_buffer(128, 128, render_usage);
    result |= check_buffer(2944, 1840, display_usage);
    return result;
}
