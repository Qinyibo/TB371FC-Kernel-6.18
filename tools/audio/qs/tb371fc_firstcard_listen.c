// SPDX-License-Identifier: GPL-2.0-only
/* TB371FC QS ASoC machine card: four-QS group playback + TX/VA mic capture. */
#include <dt-bindings/sound/qcom,q6afe.h>
#include <dt-bindings/sound/qcom,q6asm.h>
#include <dt-bindings/sound/qcom,q6dsp-lpass-ports.h>
#include <linux/module.h>
#include <linux/of.h>
#include <linux/platform_device.h>
#include <linux/soundwire/sdw.h>
#include <sound/pcm_params.h>
#include <sound/soc.h>
#include "q6afe.h"
#include "sdw.h"

#define APR_PATH "/soc@0/remoteproc@17300000/glink-edge/apr"
#define AMP_PATH "/soc@0/geniqup@8c0000/i2c@884000/"
#define VA_PATH "/soc@0/codec@3370000"
#define TX_PATH "/soc@0/txmacro@3220000"
#define SWR2_PATH "/soc@0/soundwire@3230000"
#define WCD_PATH "/audio-codec"
#define TB_SLOT_COUNT 4
#define TB_SLOT_WIDTH 32
#define TB_SAMPLE_RATE 48000
#define TB_BCLK (TB_SLOT_COUNT * TB_SLOT_WIDTH * TB_SAMPLE_RATE)

static const char * const amp_node_names[] = {
	AMP_PATH "tfa98xx@34", AMP_PATH "tfa98xx@35",
	AMP_PATH "tfa98xx@36", AMP_PATH "tfa98xx@37",
};

static unsigned int audition_addr = 0x34;
module_param(audition_addr, uint, 0400);
MODULE_PARM_DESC(audition_addr, "Select exactly one QS codec for supervised playback");

static bool qs_group;
module_param(qs_group, bool, 0400);
MODULE_PARM_DESC(qs_group, "TB371FC supervised four-QS group");

static bool android_media;
module_param(android_media, bool, 0400);
MODULE_PARM_DESC(android_media, "Enable normal Android playback in four-QS mode only");

static bool permit_test_pcm;
module_param(permit_test_pcm, bool, 0400);
MODULE_PARM_DESC(permit_test_pcm, "Permit a foreground supervised one-codec or four-QS PCM");

static struct device_node *amp_node[ARRAY_SIZE(amp_node_names)];
static struct snd_soc_dai_link_component amp[ARRAY_SIZE(amp_node_names)];
static struct platform_device *pdev;
static struct device_node *asm_node, *afe_node, *adm_node;
static struct device_node *va_node, *tx_node, *swr2_node, *wcd_node;
static struct sdw_stream_runtime *tx_sruntime;
static bool tx_stream_prepared;

static const struct snd_soc_dapm_route wcd_mic_routes[] = {
	/* WCD938x analog mics */
	{ "AMIC1", NULL, "MIC BIAS1" },
	{ "AMIC2", NULL, "MIC BIAS2" },
	{ "AMIC3", NULL, "MIC BIAS3" },
	{ "AMIC4", NULL, "MIC BIAS3" },
	{ "AMIC5", NULL, "MIC BIAS3" },
	/* WCD938x -> TX macro SoundWire ADC/DMIC */
	{ "TX SWR_ADC0", NULL, "ADC1_OUTPUT" },
	{ "TX SWR_ADC1", NULL, "ADC2_OUTPUT" },
	{ "TX SWR_ADC2", NULL, "ADC3_OUTPUT" },
	{ "TX SWR_ADC3", NULL, "ADC4_OUTPUT" },
	{ "TX SWR_DMIC0", NULL, "DMIC1_OUTPUT" },
	{ "TX SWR_DMIC1", NULL, "DMIC2_OUTPUT" },
	{ "TX SWR_DMIC2", NULL, "DMIC3_OUTPUT" },
	{ "TX SWR_DMIC3", NULL, "DMIC4_OUTPUT" },
	{ "TX SWR_DMIC4", NULL, "DMIC5_OUTPUT" },
	{ "TX SWR_DMIC5", NULL, "DMIC6_OUTPUT" },
	{ "TX SWR_DMIC6", NULL, "DMIC7_OUTPUT" },
	{ "TX SWR_DMIC7", NULL, "DMIC8_OUTPUT" },
	/* TX macro direct DMICs */
	{ "TX DMIC0", NULL, "MIC BIAS3" },
	{ "TX DMIC1", NULL, "MIC BIAS3" },
	{ "TX DMIC2", NULL, "MIC BIAS1" },
	{ "TX DMIC3", NULL, "MIC BIAS1" },
	{ "TX DMIC4", NULL, "MIC BIAS4" },
	{ "TX DMIC5", NULL, "MIC BIAS4" },
	/* VA macro direct DMICs */
	{ "DMIC0 Pin", NULL, "MIC BIAS3" },
	{ "DMIC1 Pin", NULL, "MIC BIAS3" },
	{ "DMIC2 Pin", NULL, "MIC BIAS1" },
	{ "DMIC3 Pin", NULL, "MIC BIAS1" },
	{ "DMIC4 Pin", NULL, "MIC BIAS4" },
	{ "DMIC5 Pin", NULL, "MIC BIAS4" },
};

static struct snd_soc_dai_link_component fe_cpu, fe_platform, be_cpu, be_platform;
static struct snd_soc_dai_link_component cap_fe_cpu, cap_be_cpu, va_codec;
static struct snd_soc_dai_link_component tx_cap_be_cpu, tx_cap_codecs[3];

static const unsigned int tb_slot_offsets[] = { 0, 4, 8, 12 };

static int tb_fe_startup(struct snd_pcm_substream *s)
{
	if (!permit_test_pcm ||
	    (!android_media && strcmp(current->comm, "tb371fc-beep")) ||
	    s->stream != SNDRV_PCM_STREAM_PLAYBACK) {
		pr_info_ratelimited("TB371FC_PCM: FE blocked opt=%d task=%s stream=%d\n",
				    permit_test_pcm, current->comm, s->stream);
		return -EPERM;
	}
	return 0;
}

static const struct snd_soc_ops tb_fe_ops = {
	.startup = tb_fe_startup,
};

static int tb_be_fixup(struct snd_soc_pcm_runtime *rtd,
		       struct snd_pcm_hw_params *params)
{
	struct snd_interval *rate = hw_param_interval(params, SNDRV_PCM_HW_PARAM_RATE);
	struct snd_interval *ch = hw_param_interval(params, SNDRV_PCM_HW_PARAM_CHANNELS);
	struct snd_mask *fmt = hw_param_mask(params, SNDRV_PCM_HW_PARAM_FORMAT);

	rate->min = rate->max = TB_SAMPLE_RATE;
	ch->min = ch->max = TB_SLOT_COUNT;
	snd_mask_none(fmt);
	snd_mask_set_format(fmt, SNDRV_PCM_FORMAT_S16_LE);
	return 0;
}

static int tb_be_hw_params(struct snd_pcm_substream *substream,
			   struct snd_pcm_hw_params *p)
{
	struct snd_soc_pcm_runtime *rtd = snd_soc_substream_to_rtd(substream);
	struct snd_soc_dai *cpu = snd_soc_rtd_to_cpu(rtd, 0);
	int ret;

	if (!permit_test_pcm || substream->stream != SNDRV_PCM_STREAM_PLAYBACK ||
	    params_rate(p) != TB_SAMPLE_RATE || params_channels(p) != TB_SLOT_COUNT ||
	    params_format(p) != SNDRV_PCM_FORMAT_S16_LE)
		return -EINVAL;

	ret = snd_soc_dai_set_tdm_slot(cpu, 0, GENMASK(TB_SLOT_COUNT - 1, 0),
				       TB_SLOT_COUNT, TB_SLOT_WIDTH);
	if (ret)
		return ret;
	ret = snd_soc_dai_set_channel_map(cpu, 0, NULL, TB_SLOT_COUNT, tb_slot_offsets);
	if (ret)
		return ret;
	return snd_soc_dai_set_sysclk(cpu, Q6AFE_LPASS_CLK_ID_PRI_TDM_IBIT,
				      TB_BCLK, SNDRV_PCM_STREAM_PLAYBACK);
}

static int tb_be_hw_free(struct snd_pcm_substream *substream)
{
	struct snd_soc_pcm_runtime *rtd = snd_soc_substream_to_rtd(substream);
	struct snd_soc_dai *cpu = snd_soc_rtd_to_cpu(rtd, 0);

	if (!permit_test_pcm)
		return 0;
	return snd_soc_dai_set_sysclk(cpu, Q6AFE_LPASS_CLK_ID_PRI_TDM_IBIT,
				      0, SNDRV_PCM_STREAM_PLAYBACK);
}

static const struct snd_soc_ops tb_be_ops = {
	.hw_params = tb_be_hw_params,
	.hw_free = tb_be_hw_free,
};

static int tb_cap_be_fixup(struct snd_soc_pcm_runtime *rtd,
			   struct snd_pcm_hw_params *params)
{
	struct snd_interval *rate = hw_param_interval(params, SNDRV_PCM_HW_PARAM_RATE);
	struct snd_interval *ch = hw_param_interval(params, SNDRV_PCM_HW_PARAM_CHANNELS);
	struct snd_mask *fmt = hw_param_mask(params, SNDRV_PCM_HW_PARAM_FORMAT);

	rate->min = rate->max = TB_SAMPLE_RATE;
	ch->min = 1;
	ch->max = 2;
	snd_mask_none(fmt);
	snd_mask_set_format(fmt, SNDRV_PCM_FORMAT_S16_LE);
	return 0;
}

static int tb_tx_be_startup(struct snd_pcm_substream *substream)
{
	return qcom_snd_sdw_startup(substream);
}

static void tb_tx_be_shutdown(struct snd_pcm_substream *substream)
{
	struct sdw_stream_runtime *sruntime = qcom_snd_sdw_get_stream(substream);

	tx_sruntime = NULL;
	sdw_release_stream(sruntime);
}

static int tb_tx_be_hw_params(struct snd_pcm_substream *substream,
			      struct snd_pcm_hw_params *params)
{
	return qcom_snd_sdw_hw_params(substream, params, &tx_sruntime);
}

static int tb_tx_be_prepare(struct snd_pcm_substream *substream)
{
	return qcom_snd_sdw_prepare(substream, tx_sruntime, &tx_stream_prepared);
}

static int tb_tx_be_hw_free(struct snd_pcm_substream *substream)
{
	return qcom_snd_sdw_hw_free(substream, tx_sruntime, &tx_stream_prepared);
}

static const struct snd_soc_ops tb_tx_be_ops = {
	.startup = tb_tx_be_startup,
	.shutdown = tb_tx_be_shutdown,
	.hw_params = tb_tx_be_hw_params,
	.prepare = tb_tx_be_prepare,
	.hw_free = tb_tx_be_hw_free,
};

static struct snd_soc_dai_link links[] = {
	{
		.id = MSM_FRONTEND_DAI_MULTIMEDIA1,
		.name = "MultiMedia1",
		.stream_name = "MultiMedia1",
		.cpus = &fe_cpu,
		.num_cpus = 1,
		.platforms = &fe_platform,
		.num_platforms = 1,
		.codecs = &snd_soc_dummy_dlc,
		.num_codecs = 1,
		.dynamic = 1,
		.playback_only = 1,
		.nonatomic = 1,
		.ops = &tb_fe_ops,
	},
	{
		.id = PRIMARY_TDM_RX_0,
		.name = "Primary TDM RX enumeration",
		.stream_name = "Primary TDM RX enumeration",
		.cpus = &be_cpu,
		.num_cpus = 1,
		.platforms = &be_platform,
		.num_platforms = 1,
		.codecs = amp,
		.num_codecs = 1,
		.no_pcm = 1,
		.playback_only = 1,
		.nonatomic = 1,
		.ops = &tb_be_ops,
		.be_hw_params_fixup = tb_be_fixup,
	},
	{
		.id = MSM_FRONTEND_DAI_MULTIMEDIA2,
		.name = "MultiMedia2",
		.stream_name = "MultiMedia2",
		.cpus = &cap_fe_cpu,
		.num_cpus = 1,
		.platforms = &fe_platform,
		.num_platforms = 1,
		.codecs = &snd_soc_dummy_dlc,
		.num_codecs = 1,
		.dynamic = 1,
		.capture_only = 1,
		.nonatomic = 1,
	},
	{
		.id = VA_CODEC_DMA_TX_0,
		.name = "VA Capture",
		.stream_name = "VA Capture",
		.cpus = &cap_be_cpu,
		.num_cpus = 1,
		.platforms = &be_platform,
		.num_platforms = 1,
		.codecs = &va_codec,
		.num_codecs = 1,
		.no_pcm = 1,
		.capture_only = 1,
		.nonatomic = 1,
		.be_hw_params_fixup = tb_cap_be_fixup,
	},
	{
		.id = TX_CODEC_DMA_TX_3,
		.name = "TX Capture",
		.stream_name = "TX Capture",
		.cpus = &tx_cap_be_cpu,
		.num_cpus = 1,
		.platforms = &be_platform,
		.num_platforms = 1,
		.codecs = tx_cap_codecs,
		.num_codecs = ARRAY_SIZE(tx_cap_codecs),
		.no_pcm = 1,
		.capture_only = 1,
		.nonatomic = 1,
		.ops = &tb_tx_be_ops,
		.be_hw_params_fixup = tb_cap_be_fixup,
	},
};

static struct snd_soc_card card = {
	.name = "TB371FCFirstTFA",
	.driver_name = "tb371fc-firsttfa",
	.owner = THIS_MODULE,
	.dai_link = links,
	.num_links = ARRAY_SIZE(links),
};

static int named_dai(struct snd_soc_dai_link_component *dlc,
		     struct device_node *node, unsigned int id)
{
	struct of_phandle_args args = { .np = node, .args_count = 1, .args = { id } };

	dlc->of_node = node;
	return snd_soc_get_dai_name(&args, &dlc->dai_name);
}

static void put_nodes(void)
{
	unsigned int i;

	for (i = 0; i < ARRAY_SIZE(amp_node); i++) {
		of_node_put(amp_node[i]);
		amp_node[i] = NULL;
	}
	of_node_put(adm_node);
	of_node_put(afe_node);
	of_node_put(asm_node);
	of_node_put(va_node);
	of_node_put(tx_node);
	of_node_put(swr2_node);
	of_node_put(wcd_node);
	adm_node = afe_node = asm_node = NULL;
	va_node = tx_node = swr2_node = wcd_node = NULL;
}

static int __init tb371fc_live_card_init(void)
{
	unsigned int i;
	int ret = -ENODEV;

	if (!of_machine_is_compatible("lenovo,tb371fc") &&
	    !of_machine_is_compatible("lenovo,spinel"))
		return -ENODEV;

	if (audition_addr < 0x34 || audition_addr > 0x37 ||
	    (android_media && (!qs_group || !permit_test_pcm)))
		return -EINVAL;

	links[1].num_codecs = qs_group ? ARRAY_SIZE(amp) : 1;

	asm_node = of_find_node_by_path(APR_PATH "/service@7/dais");
	afe_node = of_find_node_by_path(APR_PATH "/service@4/dais");
	adm_node = of_find_node_by_path(APR_PATH "/service@8/routing");
	if (!asm_node || !afe_node || !adm_node)
		goto fail;

	fe_cpu.of_node = asm_node;
	fe_cpu.dai_name = "MultiMedia1";
	ret = named_dai(&be_cpu, afe_node, PRIMARY_TDM_RX_0);
	if (ret)
		goto fail;

	for (i = 0; i < links[1].num_codecs; i++) {
		unsigned int n = qs_group ? i : audition_addr - 0x34;

		amp_node[i] = of_find_node_by_path(amp_node_names[n]);
		if (!amp_node[i] || !of_device_is_available(amp_node[i]) ||
		    !of_device_is_compatible(amp_node[i], "nxp,tfa9894")) {
			ret = -ENODEV;
			goto fail;
		}
		ret = named_dai(&amp[i], amp_node[i], 0);
		if (ret)
			goto fail;
	}

	fe_platform.of_node = asm_node;
	be_platform.of_node = adm_node;

	card.num_links = 2;
	va_node = of_find_node_by_path(VA_PATH);
	if (va_node && of_device_is_available(va_node) &&
	    (cap_fe_cpu.of_node = asm_node, cap_fe_cpu.dai_name = "MultiMedia2", 1) &&
	    !named_dai(&cap_be_cpu, afe_node, VA_CODEC_DMA_TX_0) &&
	    !named_dai(&va_codec, va_node, 0)) {
		card.num_links = 4;
		pr_info("TB371FC_QS_CARD: enabled VA_CODEC_DMA_TX_0 capture (MultiMedia2)\n");

		tx_node = of_find_node_by_path(TX_PATH);
		swr2_node = of_find_node_by_path(SWR2_PATH);
		wcd_node = of_find_node_by_path(WCD_PATH);
		if (tx_node && swr2_node && wcd_node &&
		    of_device_is_available(tx_node) &&
		    of_device_is_available(swr2_node) &&
		    of_device_is_available(wcd_node) &&
		    !named_dai(&tx_cap_be_cpu, afe_node, TX_CODEC_DMA_TX_3) &&
		    !named_dai(&tx_cap_codecs[0], wcd_node, 1) &&
		    !named_dai(&tx_cap_codecs[1], swr2_node, 0) &&
		    !named_dai(&tx_cap_codecs[2], tx_node, 0)) {
			card.num_links = 5;
			card.dapm_routes = wcd_mic_routes;
			card.num_dapm_routes = ARRAY_SIZE(wcd_mic_routes);
			pr_info("TB371FC_QS_CARD: enabled TX_CODEC_DMA_TX_3 capture (wcd938x+swr2+txmacro)\n");
		} else {
			pr_warn("TB371FC_QS_CARD: TX_CODEC_DMA_TX_3 unavailable (tx=%d swr2=%d wcd=%d)\n",
				!!tx_node, !!swr2_node, !!wcd_node);
		}
	} else {
		pr_info("TB371FC_QS_CARD: capture unavailable, playback-only mode\n");
	}

	pdev = platform_device_register_simple("tb371fc-firstcard", PLATFORM_DEVID_NONE, NULL, 0);
	if (IS_ERR(pdev)) {
		ret = PTR_ERR(pdev);
		goto fail;
	}
	card.dev = &pdev->dev;
	ret = snd_soc_register_card(&card);
	if (ret) {
		platform_device_unregister(pdev);
		goto fail;
	}
	pr_info("TB371FC_QS_CARD: registered %s links=%u codecs=%u qs_group=%d android_media=%d\n",
		card.name, card.num_links, links[1].num_codecs, qs_group, android_media);
	return 0;
fail:
	put_nodes();
	return ret;
}

static void __exit tb371fc_live_card_exit(void)
{
	snd_soc_unregister_card(&card);
	platform_device_unregister(pdev);
	put_nodes();
}

module_init(tb371fc_live_card_init);
module_exit(tb371fc_live_card_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("TB371FC QS ASoC, audio requires boot-scoped opt-in");
