// SPDX-License-Identifier: GPL-2.0-only
/* TB371FC isolated TDM transport diagnostic. Never bind a physical codec. */
#include <dt-bindings/sound/qcom,q6afe.h>
#include <linux/module.h>
#include <linux/of.h>
#include <linux/platform_device.h>
#include <sound/pcm_params.h>
#include <sound/soc.h>
#include "common.h"
#include "qdsp6/q6afe.h"
#include "qdsp6/q6dsp-lpass-ports.h"

#define TB_SLOT_COUNT 4
#define TB_SLOT_WIDTH 32
#define TB_SAMPLE_RATE 48000
#define TB_BCLK (TB_SLOT_COUNT * TB_SLOT_WIDTH * TB_SAMPLE_RATE)

static bool allow_pcm;
module_param(allow_pcm, bool, 0400);
MODULE_PARM_DESC(allow_pcm, "Allow explicit dummy-codec PCM test (defaults to false)");

static const unsigned int tb_slot_offsets[] = { 0, 4, 8, 12 };

static int tb_fixup(struct snd_soc_pcm_runtime *rtd,
		    struct snd_pcm_hw_params *params)
{
	struct snd_interval *rate = hw_param_interval(params, SNDRV_PCM_HW_PARAM_RATE);
	struct snd_interval *ch = hw_param_interval(params, SNDRV_PCM_HW_PARAM_CHANNELS);
	struct snd_mask *fmt = hw_param_mask(params, SNDRV_PCM_HW_PARAM_FORMAT);

	rate->min = rate->max = TB_SAMPLE_RATE;
	ch->min = ch->max = TB_SLOT_COUNT;
	/* ACK q6routing's ADM path does not handle S32_LE; this is a dummy-codec test. */
	snd_mask_none(fmt);
	snd_mask_set_format(fmt, SNDRV_PCM_FORMAT_S16_LE);
	return 0;
}

static int tb_params(struct snd_pcm_substream *substream, struct snd_pcm_hw_params *p)
{
	struct snd_soc_dai *cpu = snd_soc_rtd_to_cpu(snd_soc_substream_to_rtd(substream), 0);
	int ret;

	if (!allow_pcm)
		return -EPERM;
	if (cpu->id != PRIMARY_TDM_RX_0 || substream->stream != SNDRV_PCM_STREAM_PLAYBACK ||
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

static int tb_free(struct snd_pcm_substream *substream)
{
	struct snd_soc_dai *cpu = snd_soc_rtd_to_cpu(snd_soc_substream_to_rtd(substream), 0);

	if (!allow_pcm)
		return 0;
	return snd_soc_dai_set_sysclk(cpu, Q6AFE_LPASS_CLK_ID_PRI_TDM_IBIT,
				      0, SNDRV_PCM_STREAM_PLAYBACK);
}

static const struct snd_soc_ops tb_be_ops = {
	.hw_params = tb_params,
	.hw_free = tb_free,
};

static int tb_probe(struct platform_device *pdev)
{
	struct device *dev = &pdev->dev;
	struct snd_soc_card *card;
	struct snd_soc_dai_link *link;
	int i, ret, backends = 0, frontends = 0;

	card = devm_kzalloc(dev, sizeof(*card), GFP_KERNEL);
	if (!card)
		return -ENOMEM;
	card->dev = dev;
	card->owner = THIS_MODULE;
	card->driver_name = "tb371fc-tdm-diag";
	ret = qcom_snd_parse_of(card);
	if (ret)
		return ret;

	for_each_card_prelinks(card, i, link) {
		if (!link->no_pcm) {
			frontends++;
			continue;
		}
		/* Refuse to register this test card if DT links an actual amplifier. */
		if (link->num_codecs != 1 || !link->codecs[0].of_node ||
		    !of_device_is_compatible(link->codecs[0].of_node, "linux,spdif-dit"))
			return dev_err_probe(dev, -EINVAL, "expected one dummy backend codec\n");
		backends++;
		link->be_hw_params_fixup = tb_fixup;
		link->ops = &tb_be_ops;
	}
	if (backends != 1 || frontends != 1)
		return dev_err_probe(dev, -EINVAL, "expected one diagnostic FE and BE\n");
	return devm_snd_soc_register_card(dev, card);
}

static const struct of_device_id tb_ids[] = {
	{ .compatible = "lenovo,tb371fc-tdm-diag" },
	{}
};
MODULE_DEVICE_TABLE(of, tb_ids);

static struct platform_driver tb_driver = {
	.probe = tb_probe,
	.driver = {
		.name = "tb371fc-tdm-diag",
		.of_match_table = tb_ids,
	},
};
module_platform_driver(tb_driver);
MODULE_DESCRIPTION("TB371FC QDSP6 TDM diagnostic, dummy codec only");
MODULE_LICENSE("GPL");
