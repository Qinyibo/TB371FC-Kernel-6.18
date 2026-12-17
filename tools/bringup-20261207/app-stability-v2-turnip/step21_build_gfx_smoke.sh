#!/usr/bin/env bash
set -euo pipefail
NDK=/var/tmp/tb371fc-audio-hal32/ndk/android-ndk-r26d/toolchains/llvm/prebuilt/linux-x86_64/bin
SCRATCH=/mnt/c/Users/<HOSTUSER>/.gemini/antigravity/brain/b627741f-03c8-4bcf-be59-1dbb7a492eb0/scratch
WDIR=/var/tmp/tb371fc-gfx-smoke
rm -rf "$WDIR" && mkdir -p "$WDIR"

cat > "$WDIR/gfx_smoke.c" <<'EOF'
#include <stdio.h>
#include <dlfcn.h>
#include <stdint.h>
#include <EGL/egl.h>
#include <vulkan/vulkan.h>

int main(void) {
    printf("=== ARCH=%s ===\n", sizeof(void*) == 8 ? "arm64" : "arm32");

    /* 1. EGL test */
    EGLDisplay dpy = eglGetDisplay(EGL_DEFAULT_DISPLAY);
    EGLint maj = 0, min = 0;
    if (dpy != EGL_NO_DISPLAY && eglInitialize(dpy, &maj, &min)) {
        printf("EGL_OK ver=%d.%d vendor=%s\n", maj, min,
               eglQueryString(dpy, EGL_VENDOR) ? eglQueryString(dpy, EGL_VENDOR) : "null");
        eglTerminate(dpy);
    } else {
        printf("EGL_FAIL err=0x%x\n", eglGetError());
    }

    /* 2. Vulkan test */
    VkApplicationInfo app = {
        .sType = VK_STRUCTURE_TYPE_APPLICATION_INFO,
        .pApplicationName = "tb371fc-smoke",
        .apiVersion = VK_API_VERSION_1_1,
    };
    VkInstanceCreateInfo ci = {
        .sType = VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO,
        .pApplicationInfo = &app,
    };
    VkInstance inst = VK_NULL_HANDLE;
    VkResult vr = vkCreateInstance(&ci, NULL, &inst);
    if (vr != VK_SUCCESS) {
        printf("VK_CREATE_FAIL vr=%d\n", vr);
        return 1;
    }
    uint32_t cnt = 0;
    vr = vkEnumeratePhysicalDevices(inst, &cnt, NULL);
    printf("VK_DEVICES vr=%d count=%u\n", vr, cnt);
    if (vr == VK_SUCCESS && cnt > 0) {
        VkPhysicalDevice devs[4];
        if (cnt > 4) cnt = 4;
        vkEnumeratePhysicalDevices(inst, &cnt, devs);
        for (uint32_t i = 0; i < cnt; i++) {
            VkPhysicalDeviceProperties props;
            vkGetPhysicalDeviceProperties(devs[i], &props);
            printf("VK_DEV[%u] name=%s api=%u.%u.%u vendor=0x%x\n",
                   i, props.deviceName,
                   VK_VERSION_MAJOR(props.apiVersion),
                   VK_VERSION_MINOR(props.apiVersion),
                   VK_VERSION_PATCH(props.apiVersion),
                   props.vendorID);
        }
    }
    vkDestroyInstance(inst, NULL);
    return 0;
}
EOF

"$NDK/aarch64-linux-android30-clang" -O2 -pie "$WDIR/gfx_smoke.c" -lEGL -lvulkan -ldl -o "$SCRATCH/vk_egl_smoke_64"
"$NDK/armv7a-linux-androideabi30-clang" -O2 -pie "$WDIR/gfx_smoke.c" -lEGL -lvulkan -ldl -o "$SCRATCH/vk_egl_smoke_32"
file "$SCRATCH/vk_egl_smoke_64" "$SCRATCH/vk_egl_smoke_32"
