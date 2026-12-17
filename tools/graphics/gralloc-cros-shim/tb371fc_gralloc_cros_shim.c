/*
 * Minimal CrOS Gralloc0 perform() shim for TB371FC (SM8250 / ACK 6.18 + minigbm).
 *
 * Bridges Mesa's u_gralloc_cros_api (gralloc0 "CrOS Gralloc" perform op 4)
 * directly to minigbm's packed cros_gralloc_handle, enabling zero-copy multi-plane
 * YUV420 (NV12 / YV12 / HAL_PIXEL_FORMAT_YCbCr_420_888) DMA-BUF import in Mesa EGL
 * and SurfaceFlinger RenderEngine without legacy 4.19 ION qdgralloc.
 */

#include <errno.h>
#include <stdarg.h>
#include <stdint.h>
#include <string.h>

#include <cutils/native_handle.h>
#include <hardware/gralloc.h>
#include <hardware/hardware.h>

#define DRV_MAX_PLANES 4
#define DRV_MAX_FDS (DRV_MAX_PLANES + 1)
#define CROS_GRALLOC_MAGIC 0xABCDDCBAU

#define FOURCC_CODE(a, b, c, d) \
    ((uint32_t)(a) | ((uint32_t)(b) << 8) | ((uint32_t)(c) << 16) | ((uint32_t)(d) << 24))

#define DRM_FORMAT_YVU420         FOURCC_CODE('Y', 'V', '1', '2')
#define DRM_FORMAT_YVU420_ANDROID FOURCC_CODE('9', '9', '9', '7')

#define GRALLOC_DRM_GET_STRIDE      0
#define GRALLOC_DRM_GET_FORMAT      1
#define GRALLOC_DRM_GET_DIMENSIONS  2
#define GRALLOC_DRM_GET_BUFFER_INFO 4
#define GRALLOC_DRM_GET_USAGE       5

struct cros_gralloc_handle_c {
    native_handle_t base;
    int32_t fds[DRV_MAX_FDS];
    uint32_t strides[DRV_MAX_PLANES];
    uint32_t offsets[DRV_MAX_PLANES];
    uint32_t sizes[DRV_MAX_PLANES];
    uint32_t id;
    uint32_t width;
    uint32_t height;
    uint32_t format;
    uint32_t tiling;
    uint64_t format_modifier;
    uint64_t use_flags;
    uint32_t magic;
    uint32_t pixel_stride;
    int32_t droid_format;
    int64_t usage;
    uint32_t num_planes;
    uint64_t reserved_region_size;
    uint64_t total_size;
} __attribute__((packed));

_Static_assert(sizeof(struct cros_gralloc_handle_c) == 156,
               "cros_gralloc_handle_c size must match minigbm cros_gralloc_handle (156 bytes)");

struct cros_gralloc0_buffer_info {
    uint32_t drm_fourcc;
    int num_fds;
    int fds[4];
    uint64_t modifier;
    int offset[4];
    int stride[4];
};

static const struct cros_gralloc_handle_c *convert_handle(buffer_handle_t handle) {
    if (!handle)
        return NULL;
    if (handle->numFds < 0 || handle->numInts < 0)
        return NULL;
    if (sizeof(native_handle_t) + sizeof(int) * (size_t)(handle->numFds + handle->numInts) !=
        sizeof(struct cros_gralloc_handle_c))
        return NULL;

    const struct cros_gralloc_handle_c *hnd = (const struct cros_gralloc_handle_c *)handle;
    if (hnd->magic != CROS_GRALLOC_MAGIC)
        return NULL;
    if (hnd->num_planes == 0 || hnd->num_planes > DRV_MAX_PLANES)
        return NULL;
    uint32_t expected_fds = hnd->num_planes + (hnd->reserved_region_size > 0 ? 1U : 0U);
    if ((uint32_t)handle->numFds != expected_fds)
        return NULL;
    return hnd;
}

static uint32_t standard_fourcc(uint32_t fourcc) {
    return (fourcc == DRM_FORMAT_YVU420_ANDROID) ? DRM_FORMAT_YVU420 : fourcc;
}

static int tb371fc_cros_perform(const struct gralloc_module_t *mod, int op, ...) {
    (void)mod;
    va_list args;
    va_start(args, op);
    int ret = -EINVAL;

    if (op == GRALLOC_DRM_GET_USAGE) {
        (void)va_arg(args, uint32_t);
        (void)va_arg(args, uint32_t *);
        va_end(args);
        return -ENOTSUP;
    }

    buffer_handle_t handle = va_arg(args, buffer_handle_t);
    const struct cros_gralloc_handle_c *hnd = convert_handle(handle);
    if (!hnd) {
        va_end(args);
        return -EINVAL;
    }

    switch (op) {
    case GRALLOC_DRM_GET_BUFFER_INFO: {
        struct cros_gralloc0_buffer_info *info = va_arg(args, struct cros_gralloc0_buffer_info *);
        if (!info) {
            ret = -EINVAL;
            break;
        }
        memset(info, 0, sizeof(*info));
        info->drm_fourcc = standard_fourcc(hnd->format);
        info->num_fds = (int)hnd->num_planes;
        info->modifier = hnd->format_modifier;
        for (uint32_t i = 0; i < hnd->num_planes; i++) {
            info->fds[i] = hnd->fds[i];
            info->offset[i] = (int)hnd->offsets[i];
            info->stride[i] = (int)hnd->strides[i];
        }
        ret = 0;
        break;
    }
    case GRALLOC_DRM_GET_STRIDE: {
        uint32_t *out_stride = va_arg(args, uint32_t *);
        if (out_stride) {
            *out_stride = hnd->pixel_stride;
            ret = 0;
        }
        break;
    }
    case GRALLOC_DRM_GET_FORMAT: {
        int32_t *out_format = va_arg(args, int32_t *);
        if (out_format) {
            *out_format = hnd->droid_format;
            ret = 0;
        }
        break;
    }
    case GRALLOC_DRM_GET_DIMENSIONS: {
        uint32_t *out_w = va_arg(args, uint32_t *);
        uint32_t *out_h = va_arg(args, uint32_t *);
        if (out_w && out_h) {
            *out_w = hnd->width;
            *out_h = hnd->height;
            ret = 0;
        }
        break;
    }
    default:
        ret = -EINVAL;
        break;
    }

    va_end(args);
    return ret;
}

static int tb371fc_cros_register(const struct gralloc_module_t *mod, buffer_handle_t handle) {
    (void)mod;
    return convert_handle(handle) ? 0 : -EINVAL;
}

static int tb371fc_cros_unregister(const struct gralloc_module_t *mod, buffer_handle_t handle) {
    (void)mod;
    (void)handle;
    return 0;
}

static int tb371fc_cros_lock(const struct gralloc_module_t *mod, buffer_handle_t handle,
                             int usage, int l, int t, int w, int h, void **vaddr) {
    (void)mod; (void)handle; (void)usage; (void)l; (void)t; (void)w; (void)h; (void)vaddr;
    return -ENOSYS;
}

static int tb371fc_cros_unlock(const struct gralloc_module_t *mod, buffer_handle_t handle) {
    (void)mod; (void)handle;
    return 0;
}

static struct hw_module_methods_t tb371fc_cros_methods = {
    .open = NULL,
};

struct gralloc_module_t HAL_MODULE_INFO_SYM = {
    .common = {
        .tag = HARDWARE_MODULE_TAG,
        .module_api_version = GRALLOC_MODULE_API_VERSION_0_3,
        .hal_api_version = HARDWARE_HAL_API_VERSION,
        .id = GRALLOC_HARDWARE_MODULE_ID,
        .name = "CrOS Gralloc",
        .author = "TB371FC Mainline",
        .methods = &tb371fc_cros_methods,
    },
    .registerBuffer = tb371fc_cros_register,
    .unregisterBuffer = tb371fc_cros_unregister,
    .lock = tb371fc_cros_lock,
    .unlock = tb371fc_cros_unlock,
    .perform = tb371fc_cros_perform,
};
