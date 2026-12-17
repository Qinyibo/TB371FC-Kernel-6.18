#include <dlfcn.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct {
    uint32_t tag;
    union {
        uint32_t enumerated;
        uint32_t boolean;
        uint32_t integer;
        uint64_t long_integer;
        uint64_t date_time;
        struct { const uint8_t *data; size_t data_length; } blob;
    };
} km_key_param_t;

typedef struct {
    km_key_param_t *params;
    size_t length;
} km_key_param_set_t;

struct vec_raw {
    void *begin;
    void *end;
    void *cap;
};

#define KM_TAG_OS_VERSION    ((3U << 28) | 705U)
#define KM_TAG_OS_PATCHLEVEL ((3U << 28) | 706U)

typedef void *(*create_km_fn)(void);
typedef int (*configure_fn)(void *impl, const km_key_param_set_t *params);
typedef int (*get_hmac_params_fn)(void *impl, void *params64);
typedef int (*compute_shared_hmac_fn)(void *impl, struct vec_raw *params_vec, struct vec_raw *check_vec);

int main(void) {
    void *h = dlopen("/vendor/lib64/libqtikeymaster4.so", RTLD_NOW);
    if (!h) {
        fprintf(stderr, "dlopen failed: %s\n", dlerror());
        return 1;
    }

    create_km_fn create_km = (create_km_fn)dlsym(h, "_ZN9keymaster4V4_021CreateKeymasterDeviceEv");
    configure_fn km_configure = (configure_fn)dlsym(
        h, "_ZN15keymasterdevice18KeymasterHalDevice9configureEPK25keymaster_key_param_set_t");
    get_hmac_params_fn get_params = (get_hmac_params_fn)dlsym(
        h, "_ZN15keymasterdevice18KeymasterHalDevice27get_hmac_sharing_parametersEP21hmac_sharing_params_t");
    compute_shared_hmac_fn compute_hmac = (compute_shared_hmac_fn)dlsym(
        h, "_ZN15keymasterdevice18KeymasterHalDevice19compute_shared_hmacENSt3__16vectorI21hmac_sharing_params_tNS1_9allocatorIS3_EEEERNS2_IhNS4_IhEEEE");

    void *dev = create_km();
    void *impl = *(void **)((uint8_t *)dev + 8);
    printf("dev=%p impl=%p\n", dev, impl);

    uint8_t params[64];
    memset(params, 0, sizeof(params));
    int rc = get_params(impl, params);
    printf("get_hmac_sharing_parameters rc=%d\n", rc);
    if (rc != 0)
        return 4;

    struct vec_raw in_vec = { params, params + 64, params + 64 };
    struct vec_raw out_vec = { NULL, NULL, NULL };
    rc = compute_hmac(impl, &in_vec, &out_vec);
    printf("compute_shared_hmac rc=%d check_len=%td\n",
           rc, (uint8_t *)out_vec.end - (uint8_t *)out_vec.begin);
    return rc == 0 ? 0 : 5;
}
