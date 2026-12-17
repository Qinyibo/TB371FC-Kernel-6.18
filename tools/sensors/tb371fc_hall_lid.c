// SPDX-License-Identifier: Apache-2.0
/*
 * TB371FC Hall Lid Bridge (SLPI bu52053nvx -> Linux uinput SW_LID)
 *
 * Dynamically binds libandroid.so ASensorManager APIs (frozen Android NDK ABI)
 * to monitor ROHM bu52053nvx Wakeup Hall Effect Sensor (type 33171002) and
 * injects standard EV_SW / SW_LID events via /dev/uinput.
 */
#include <dlfcn.h>
#include <errno.h>
#include <fcntl.h>
#include <linux/input.h>
#include <linux/uinput.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>
#include <log/log.h>

#undef LOG_TAG
#define LOG_TAG "tb371fc-hall-lid"

#define QTI_SENSOR_TYPE_HALL_EFFECT 33171002
#define ALOOPER_PREPARE_ALLOW_NON_CALLBACKS (1 << 0)

typedef struct ASensorManager ASensorManager;
typedef struct ASensor ASensor;
typedef const ASensor *ASensorRef;
typedef const ASensorRef *ASensorList;
typedef struct ASensorEventQueue ASensorEventQueue;
typedef struct ALooper ALooper;

/* Frozen Android NDK ASensorEvent layout (104 bytes) */
typedef struct ASensorEvent {
	int32_t version;
	int32_t sensor;
	int32_t type;
	int32_t reserved0;
	int64_t timestamp;
	float data[16];
	uint32_t flags;
	int32_t reserved1[3];
} ASensorEvent;

/* Minimal Bionic ARM64 startup glue so we link directly against bionic libc.so */
struct bionic_structors {
	void (**preinit_array)(void);
	void (**init_array)(void);
	void (**fini_array)(void);
};
extern void __libc_init(void *raw_args, void (*onexit)(void),
			int (*slingshot)(int, char **, char **),
			struct bionic_structors const *const structors);
int main(int argc, char **argv);
static int _bionic_main(int argc, char **argv, char **envp)
{
	(void)envp;
	return main(argc, argv);
}
void _start_c(void *raw_args)
{
	static struct bionic_structors const structors = { 0, 0, 0 };
	__libc_init(raw_args, NULL, _bionic_main, &structors);
}
__asm__(
	".global _start\n"
	"_start:\n"
	"  mov x0, sp\n"
	"  b _start_c\n"
);

static int create_uinput_lid(void)
{
	struct uinput_setup usetup;
	int fd = open("/dev/uinput", O_WRONLY | O_NONBLOCK | O_CLOEXEC);
	if (fd < 0) {
		ALOGE("failed to open /dev/uinput: %s", strerror(errno));
		return -1;
	}

	if (ioctl(fd, UI_SET_EVBIT, EV_SW) < 0 ||
	    ioctl(fd, UI_SET_SWBIT, SW_LID) < 0 ||
	    ioctl(fd, UI_SET_EVBIT, EV_SYN) < 0) {
		ALOGE("uinput ioctl failed: %s", strerror(errno));
		close(fd);
		return -1;
	}

	memset(&usetup, 0, sizeof(usetup));
	usetup.id.bustype = BUS_VIRTUAL;
	usetup.id.vendor = 0x17ef;
	usetup.id.product = 0x371f;
	usetup.id.version = 1;
	snprintf(usetup.name, sizeof(usetup.name), "TB371FC Hall Lid Switch");

	if (ioctl(fd, UI_DEV_SETUP, &usetup) < 0 ||
	    ioctl(fd, UI_DEV_CREATE) < 0) {
		ALOGE("uinput UI_DEV_CREATE failed: %s", strerror(errno));
		close(fd);
		return -1;
	}
	return fd;
}

static void emit_lid(int fd, int closed)
{
	struct input_event ev[2];
	memset(ev, 0, sizeof(ev));
	ev[0].type = EV_SW;
	ev[0].code = SW_LID;
	ev[0].value = closed ? 1 : 0;
	ev[1].type = EV_SYN;
	ev[1].code = SYN_REPORT;
	ev[1].value = 0;
	if (write(fd, ev, sizeof(ev)) != (ssize_t)sizeof(ev))
		ALOGE("failed to write SW_LID=%d: %s", closed, strerror(errno));
}

int main(int argc, char **argv)
{
	(void)argc;
	(void)argv;
	bool invert = false;
	const char *inv_env = getenv("TB371FC_HALL_INVERT");
	if (inv_env && strcmp(inv_env, "1") == 0)
		invert = true;

	void *h = dlopen("libandroid.so", RTLD_NOW);
	if (!h) {
		ALOGE("dlopen libandroid.so failed: %s", dlerror());
		return 1;
	}

	ASensorManager *(*get_mgr)(const char *) = dlsym(h, "ASensorManager_getInstanceForPackage");
	int (*get_list)(ASensorManager *, ASensorList *) = dlsym(h, "ASensorManager_getSensorList");
	const char *(*get_name)(const ASensor *) = dlsym(h, "ASensor_getName");
	int (*get_type)(const ASensor *) = dlsym(h, "ASensor_getType");
	bool (*is_wakeup)(const ASensor *) = dlsym(h, "ASensor_isWakeUpSensor");
	ALooper *(*looper_prep)(int) = dlsym(h, "ALooper_prepare");
	int (*looper_poll)(int, int *, int *, void **) = dlsym(h, "ALooper_pollOnce");
	ASensorEventQueue *(*create_q)(ASensorManager *, ALooper *, int, void *, void *) =
		dlsym(h, "ASensorManager_createEventQueue");
	int (*enable_s)(ASensorEventQueue *, const ASensor *) = dlsym(h, "ASensorEventQueue_enableSensor");
	ssize_t (*get_ev)(ASensorEventQueue *, ASensorEvent *, size_t) = dlsym(h, "ASensorEventQueue_getEvents");

	if (!get_mgr || !get_list || !get_name || !get_type || !is_wakeup ||
	    !looper_prep || !looper_poll || !create_q || !enable_s || !get_ev) {
		ALOGE("failed to resolve libandroid sensor symbols");
		return 1;
	}

	int ufd = create_uinput_lid();
	if (ufd < 0)
		return 1;
	emit_lid(ufd, 0);

	ASensorManager *mgr = NULL;
	const ASensor *hall = NULL;
	for (int attempt = 0; attempt < 60; attempt++) {
		mgr = get_mgr("tb371fc.hall.lid");
		if (mgr) {
			ASensorList list = NULL;
			int cnt = get_list(mgr, &list);
			const ASensor *fallback = NULL;
			for (int i = 0; i < cnt; i++) {
				const ASensor *s = list[i];
				const char *nm = get_name(s);
				int tp = get_type(s);
				if (tp == QTI_SENSOR_TYPE_HALL_EFFECT || (nm && strstr(nm, "bu52053"))) {
					if (is_wakeup(s)) {
						hall = s;
						break;
					}
					if (!fallback)
						fallback = s;
				}
			}
			if (!hall)
				hall = fallback;
			if (hall)
				break;
		}
		sleep(2);
	}

	if (!mgr || !hall) {
		ALOGE("bu52053nvx hall sensor not found after retries; exiting");
		ioctl(ufd, UI_DEV_DESTROY);
		close(ufd);
		return 1;
	}

	ALOGI("bound to sensor '%s' (type=%d, wakeup=%d, invert=%d)",
	      get_name(hall), get_type(hall), is_wakeup(hall) ? 1 : 0, invert ? 1 : 0);

	ALooper *looper = looper_prep(ALOOPER_PREPARE_ALLOW_NON_CALLBACKS);
	ASensorEventQueue *queue = create_q(mgr, looper, 1, NULL, NULL);
	if (!queue || enable_s(queue, hall) < 0) {
		ALOGE("failed to create/enable hall sensor queue");
		ioctl(ufd, UI_DEV_DESTROY);
		close(ufd);
		return 1;
	}

	int last_lid = -1;
	ASensorEvent events[8];
	while (1) {
		int ident = looper_poll(-1, NULL, NULL, NULL);
		if (ident != 1)
			continue;
		ssize_t n;
		while ((n = get_ev(queue, events, 8)) > 0) {
			for (ssize_t i = 0; i < n; i++) {
				float v = events[i].data[0];
				int closed = (v > 0.5f) ? 1 : 0;
				if (invert)
					closed = !closed;
				if (closed != last_lid) {
					ALOGI("hall event raw=%.2f -> SW_LID=%d", v, closed);
					emit_lid(ufd, closed);
					last_lid = closed;
				}
			}
		}
	}
	return 0;
}
