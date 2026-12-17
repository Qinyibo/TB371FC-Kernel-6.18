// SPDX-License-Identifier: Apache-2.0
/* TB371FC QS transport: four-QS playback + WCD938x AMIC1 capture. */
#include <dlfcn.h>
#include <errno.h>
#include <fcntl.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
extern int __android_log_print(int prio, const char *tag, const char *fmt, ...);
#define CAP_ERR(fmt, ...) __android_log_print(6, "tb_q6_cap", fmt, ##__VA_ARGS__)
#define CAP_INF(fmt, ...) __android_log_print(4, "tb_q6_cap", fmt, ##__VA_ARGS__)

struct pcm;
struct mixer;
struct mixer_ctl;
struct q6_config {
	unsigned channels, rate, period_size, period_count;
	int format;
	unsigned start_threshold, stop_threshold, silence_threshold, silence_size, avail_min;
	unsigned reserved[8];
};

struct tb_q6 {
	void *tiny;
	struct pcm *pcm;
	struct mixer *mixer;
	struct mixer_ctl *route;
	int (*close_pcm)(struct pcm *);
	int (*write_pcm)(struct pcm *, const void *, unsigned);
	void (*close_mixer)(struct mixer *);
	int (*set_value)(struct mixer_ctl *, unsigned, int);
	bool switched;
};

struct tb_q6_cap {
	void *tiny;
	struct pcm *pcm;
	struct mixer *mixer;
	struct mixer_ctl *(*get_ctl)(struct mixer *, const char *);
	int (*set_value)(struct mixer_ctl *, unsigned, int);
	int (*set_enum)(struct mixer_ctl *, const char *);
	void (*close_mixer)(struct mixer *);
	int (*close_pcm)(struct pcm *);
	int (*read_pcm)(struct pcm *, void *, unsigned);
	int16_t raw_buf[4096];
	int16_t last_sample;
};

static int equal_file(const char *name, const char *expect)
{
	char b[80] = {0};
	int fd = open(name, O_RDONLY | O_CLOEXEC);
	if (fd < 0)
		return 0;
	ssize_t n = read(fd, b, sizeof(b) - 1);
	close(fd);
	if (n <= 0)
		return 0;
	if (b[n - 1] == '\n')
		b[n - 1] = 0;
	return strcmp(b, expect) == 0;
}

static int guarded_qs(void)
{
	char p[160];
	if (!equal_file("/proc/asound/card0/id", "TB371FCFirstTFA"))
		return 0;
	for (unsigned a = 0x34; a <= 0x37; a++) {
		snprintf(p, sizeof p,
			 "/sys/firmware/devicetree/base/soc@0/geniqup@8c0000/i2c@884000/tfa98xx@%x/status", a);
		if (!equal_file(p, "okay"))
			return 0;
	}
	return 1;
}

void tb_q6_pack_s16(const int16_t *src, int16_t *dst, size_t frames)
{
	for (size_t i = 0; i < frames; i++) {
		dst[4 * i] = dst[4 * i + 2] = src[2 * i];
		dst[4 * i + 1] = dst[4 * i + 3] = src[2 * i + 1];
	}
}

void tb_q6_close(struct tb_q6 *h)
{
	if (!h)
		return;
	if (h->pcm)
		h->close_pcm(h->pcm);
	if (h->switched)
		h->set_value(h->route, 0, 0);
	if (h->mixer)
		h->close_mixer(h->mixer);
	if (h->tiny)
		dlclose(h->tiny);
	free(h);
}

int tb_q6_open_qs(struct tb_q6 **out)
{
	struct mixer *(*mo)(unsigned);
	struct mixer_ctl *(*get)(struct mixer *, const char *);
	int (*old)(struct mixer_ctl *, unsigned);
	struct pcm *(*po)(unsigned, unsigned, unsigned, const struct q6_config *);
	int (*ready)(const struct pcm *);
	const struct q6_config cfg = {
		.channels = 4, .rate = 48000, .period_size = 1440, .period_count = 4, .format = 0
	};
	if (!out)
		return -EINVAL;
	*out = NULL;
	if (!guarded_qs())
		return -EPERM;
	struct tb_q6 *h = calloc(1, sizeof(*h));
	if (!h)
		return -ENOMEM;
	h->tiny = dlopen("libtinyalsa.so", RTLD_NOW | RTLD_LOCAL);
	if (!h->tiny)
		goto fail;
	mo = dlsym(h->tiny, "mixer_open");
	get = dlsym(h->tiny, "mixer_get_ctl_by_name");
	old = dlsym(h->tiny, "mixer_ctl_get_value");
	h->set_value = dlsym(h->tiny, "mixer_ctl_set_value");
	h->close_mixer = dlsym(h->tiny, "mixer_close");
	po = dlsym(h->tiny, "pcm_open");
	ready = dlsym(h->tiny, "pcm_is_ready");
	h->close_pcm = dlsym(h->tiny, "pcm_close");
	h->write_pcm = dlsym(h->tiny, "pcm_write");
	if (!mo || !get || !old || !h->set_value || !h->close_mixer || !po || !ready ||
	    !h->close_pcm || !h->write_pcm)
		goto fail;
	h->mixer = mo(0);
	if (!h->mixer)
		goto fail;
	h->route = get(h->mixer, "PRIMARY_TDM_RX_0 Audio Mixer MultiMedia1");
	if (!h->route)
		goto fail;
	int previous = old(h->route, 0);
	if (previous != 0 && previous != 1)
		goto fail;
	if (!previous) {
		if (h->set_value(h->route, 0, 1) != 0)
			goto fail;
		h->switched = true;
	}
	h->pcm = po(0, 0, 0, &cfg);
	if (!h->pcm || !ready(h->pcm))
		goto fail;
	*out = h;
	return 0;
fail:
	tb_q6_close(h);
	return -EIO;
}

int tb_q6_write_stereo(struct tb_q6 *h, const int16_t *src, size_t frames)
{
	int16_t m[480 * 4];
	if (!h || !h->pcm || (!src && frames))
		return -EINVAL;
	while (frames) {
		unsigned n = (unsigned)(frames > 480 ? 480 : frames);
		tb_q6_pack_s16(src, m, n);
		if (h->write_pcm(h->pcm, m, n * 4 * sizeof(*m)))
			return -EIO;
		frames -= n;
		src += 2 * n;
	}
	return 0;
}

static int cap_set_int(struct tb_q6_cap *h, const char *name, int val)
{
	struct mixer_ctl *c = h->get_ctl(h->mixer, name);
	if (!c)
		return -ENOENT;
	return h->set_value(c, 0, val);
}

static int cap_set_enum(struct tb_q6_cap *h, const char *name, const char *val)
{
	struct mixer_ctl *c = h->get_ctl(h->mixer, name);
	if (!c)
		return -ENOENT;
	return h->set_enum(c, val);
}

void tb_q6_close_cap(struct tb_q6_cap *h)
{
	if (!h)
		return;
	if (h->pcm)
		h->close_pcm(h->pcm);
	if (h->mixer && h->get_ctl && h->set_value) {
		cap_set_int(h, "ADC1 Switch", 0);
		cap_set_int(h, "ADC1_MIXER Switch", 0);
		cap_set_int(h, "TX_AIF1_CAP Mixer DEC0", 0);
		cap_set_int(h, "MultiMedia2 Mixer TX_CODEC_DMA_TX_3", 0);
	}
	if (h->mixer)
		h->close_mixer(h->mixer);
	if (h->tiny)
		dlclose(h->tiny);
	free(h);
}

int tb_q6_open_cap(struct tb_q6_cap **out)
{
	struct mixer *(*mo)(unsigned);
	struct pcm *(*po)(unsigned, unsigned, unsigned, const struct q6_config *);
	int (*ready)(const struct pcm *);
	const struct q6_config cfg = {
		.channels = 1, .rate = 48000, .period_size = 1024, .period_count = 4, .format = 0
	};
	if (!out)
		return -EINVAL;
	*out = NULL;
	const char *(*pcm_err)(const struct pcm *);
	/* Card identity validated directly via mixer_open(0) + TX_CODEC_DMA_TX_3 ctl */
	struct tb_q6_cap *h = calloc(1, sizeof(*h));
	if (!h)
		return -ENOMEM;
	h->tiny = dlopen("libtinyalsa.so", RTLD_NOW | RTLD_LOCAL);
	if (!h->tiny) { CAP_ERR("dlopen libtinyalsa failed: %s", dlerror()); goto fail; }
	mo = dlsym(h->tiny, "mixer_open");
	h->get_ctl = dlsym(h->tiny, "mixer_get_ctl_by_name");
	h->set_value = dlsym(h->tiny, "mixer_ctl_set_value");
	h->set_enum = dlsym(h->tiny, "mixer_ctl_set_enum_by_string");
	h->close_mixer = dlsym(h->tiny, "mixer_close");
	po = dlsym(h->tiny, "pcm_open");
	ready = dlsym(h->tiny, "pcm_is_ready");
	pcm_err = dlsym(h->tiny, "pcm_get_error");
	h->close_pcm = dlsym(h->tiny, "pcm_close");
	h->read_pcm = dlsym(h->tiny, "pcm_read");
	if (!mo || !h->get_ctl || !h->set_value || !h->set_enum || !h->close_mixer ||
	    !po || !ready || !h->close_pcm || !h->read_pcm) {
		CAP_ERR("dlsym missing in libtinyalsa");
		goto fail;
	}
	h->mixer = mo(0);
	if (!h->mixer) { CAP_ERR("mixer_open(0) failed errno=%d", errno); goto fail; }

	/* Route WCD938x AMIC1 -> ADC1 -> TX_CODEC_DMA_TX_3 -> MultiMedia2 */
	if (cap_set_int(h, "MultiMedia2 Mixer TX_CODEC_DMA_TX_3", 1) != 0) { CAP_ERR("ctl MM2 failed"); goto fail; }
	if (cap_set_int(h, "TX_AIF1_CAP Mixer DEC0", 1) != 0) { CAP_ERR("ctl DEC0 failed"); goto fail; }
	if (cap_set_int(h, "TX_DEC0 Volume", 84) != 0) { CAP_ERR("ctl TX_DEC0 Vol failed"); goto fail; }
	if (cap_set_enum(h, "TX DMIC MUX0", "ZERO") != 0) { CAP_ERR("ctl DMIC MUX0 failed"); goto fail; }
	if (cap_set_enum(h, "TX DEC0 MUX", "SWR_MIC") != 0) { CAP_ERR("ctl DEC0 MUX failed"); goto fail; }
	if (cap_set_enum(h, "TX0 MODE", "ADC_NORMAL") != 0) { CAP_ERR("ctl TX0 MODE failed"); goto fail; }
	if (cap_set_enum(h, "TX SMIC MUX0", "ADC0") != 0) { CAP_ERR("ctl SMIC MUX0 failed"); goto fail; }
	if (cap_set_int(h, "ADC1 Switch", 1) != 0) { CAP_ERR("ctl ADC1 Switch failed"); goto fail; }
	if (cap_set_int(h, "ADC1_MIXER Switch", 1) != 0) { CAP_ERR("ctl ADC1_MIXER failed"); goto fail; }
	if (cap_set_int(h, "ADC1 Volume", 12) != 0) { CAP_ERR("ctl ADC1 Vol failed"); goto fail; }

	/* PCM_IN = 0x10000000 on card 0, device 2 (MultiMedia2 capture) */
	h->pcm = po(0, 2, 0x10000000u, &cfg);
	if (!h->pcm || !ready(h->pcm)) {
		CAP_ERR("pcm_open(0,2,IN) failed: %s", (h->pcm && pcm_err) ? pcm_err(h->pcm) : "null");
		goto fail;
	}
	CAP_INF("tb_q6_open_cap OK (AMIC1 48kHz 1ch period=1024)");
	*out = h;
	return 0;
fail:
	tb_q6_close_cap(h);
	return -EIO;
}

int tb_q6_read_cap(struct tb_q6_cap *h, int16_t *dst, size_t out_frames,
		   unsigned out_rate, unsigned out_channels)
{
	if (!h || !h->pcm || (!dst && out_frames))
		return -EINVAL;
	if (out_rate == 0)
		out_rate = 48000;
	if (out_channels == 0)
		out_channels = 1;

	size_t done = 0;
	while (done < out_frames) {
		size_t chunk_out = out_frames - done;
		size_t need_in = (size_t)(((uint64_t)chunk_out * 48000ULL + out_rate - 1) / out_rate);
		if (need_in == 0)
			need_in = 1;
		if (need_in > 2048) {
			need_in = 2048;
			chunk_out = (size_t)(((uint64_t)need_in * out_rate) / 48000ULL);
			if (chunk_out == 0)
				chunk_out = 1;
			if (done + chunk_out > out_frames)
				chunk_out = out_frames - done;
		}
		if (h->read_pcm(h->pcm, h->raw_buf, (unsigned)(need_in * sizeof(int16_t))) != 0)
			return -EIO;
		for (size_t i = 0; i < chunk_out; i++) {
			int16_t s;
			if (out_rate == 48000) {
				s = h->raw_buf[i < need_in ? i : need_in - 1];
			} else {
				uint64_t pos_fp = ((uint64_t)i * need_in * 256ULL) / chunk_out;
				size_t idx = (size_t)(pos_fp >> 8);
				unsigned frac = (unsigned)(pos_fp & 0xffu);
				int32_t s0 = (idx == 0) ? h->last_sample : h->raw_buf[idx - 1];
				int32_t s1 = h->raw_buf[idx < need_in ? idx : need_in - 1];
				s = (int16_t)(((s0 * (int32_t)(256 - frac)) + (s1 * (int32_t)frac)) >> 8);
			}
			for (unsigned c = 0; c < out_channels; c++)
				dst[(done + i) * out_channels + c] = s;
		}
		h->last_sample = h->raw_buf[need_in - 1];
		done += chunk_out;
	}
	return 0;
}
