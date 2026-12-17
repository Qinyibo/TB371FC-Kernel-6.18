// SPDX-License-Identifier: GPL-2.0-only
/* Runtime digital enumeration only: playback and capture are denied. */
#include <dt-bindings/sound/qcom,q6asm.h>
#include <dt-bindings/sound/qcom,q6dsp-lpass-ports.h>
#include <linux/module.h>
#include <linux/of.h>
#include <linux/platform_device.h>
#include <sound/soc.h>
#include <sound/pcm_params.h>
#include "qdsp6/q6afe.h"

#define APR_PATH "/soc@0/remoteproc@17300000/glink-edge/apr"
static struct platform_device *pdev;
static struct device_node *asm_node, *afe_node, *adm_node;
static struct snd_soc_dai_link_component fe_cpu, fe_platform, be_cpu, be_platform;

static bool enable_zero_probe;
module_param(enable_zero_probe, bool, 0400);
static int guard_pcm_open(struct snd_pcm_substream *s)
{
 return enable_zero_probe && s->stream == SNDRV_PCM_STREAM_PLAYBACK ? 0 : -EPERM;
}
static int test_fixup(struct snd_soc_pcm_runtime *rtd, struct snd_pcm_hw_params *p)
{
 struct snd_interval *rate = hw_param_interval(p, SNDRV_PCM_HW_PARAM_RATE);
 struct snd_interval *ch = hw_param_interval(p, SNDRV_PCM_HW_PARAM_CHANNELS);
 struct snd_mask *fmt = hw_param_mask(p, SNDRV_PCM_HW_PARAM_FORMAT);
 rate->min = rate->max = 48000;
 ch->min = ch->max = 4;
 snd_mask_none(fmt);
 snd_mask_set_format(fmt, SNDRV_PCM_FORMAT_S16_LE);
 return 0;
}
static bool clk_on;
static int test_params(struct snd_pcm_substream *s, struct snd_pcm_hw_params *params)
{
 static const unsigned int slots[] = { 0, 4, 8, 12 };
 struct snd_soc_dai *cpu = snd_soc_rtd_to_cpu(snd_soc_substream_to_rtd(s), 0);
 int ret;
 if (!enable_zero_probe || cpu->id != PRIMARY_TDM_RX_0 ||
     params_rate(params) != 48000 || params_channels(params) != 4 ||
     params_format(params) != SNDRV_PCM_FORMAT_S16_LE)
  return -EINVAL;
 ret = snd_soc_dai_set_tdm_slot(cpu, 0, 15, 4, 32);
 if (ret)
  return ret;
 ret = snd_soc_dai_set_channel_map(cpu, 0, NULL, 4, slots);
 if (ret)
  return ret;
 ret = snd_soc_dai_set_sysclk(cpu, Q6AFE_LPASS_CLK_ID_PRI_TDM_IBIT, 6144000,
  SNDRV_PCM_STREAM_PLAYBACK);
 if (!ret)
  clk_on = true;
 return ret;
}
static int test_free(struct snd_pcm_substream *s)
{
 struct snd_soc_dai *cpu = snd_soc_rtd_to_cpu(snd_soc_substream_to_rtd(s), 0);
 if (!clk_on)
  return 0;
 clk_on = false;
 return snd_soc_dai_set_sysclk(cpu, Q6AFE_LPASS_CLK_ID_PRI_TDM_IBIT, 0,
  SNDRV_PCM_STREAM_PLAYBACK);
}
static const struct snd_soc_ops enumerate_ops = { .startup = guard_pcm_open };
static const struct snd_soc_ops loop_ops = {
 .startup = guard_pcm_open, .hw_params = test_params, .hw_free = test_free,
};

static struct snd_soc_dai_link links[] = {
 {
  .id = MSM_FRONTEND_DAI_MULTIMEDIA1, .name = "MultiMedia1",
  .stream_name = "MultiMedia1", .cpus = &fe_cpu, .num_cpus = 1,
  .platforms = &fe_platform, .num_platforms = 1,
  .codecs = &snd_soc_dummy_dlc, .num_codecs = 1,
  .dynamic = 1, .playback_only = 1, .nonatomic = 1, .ops = &enumerate_ops,
 },
 {
  .id = PRIMARY_TDM_RX_0, .name = "Primary TDM RX enumeration",
  .stream_name = "Primary TDM RX enumeration", .cpus = &be_cpu, .num_cpus = 1,
  .platforms = &be_platform, .num_platforms = 1,
  .codecs = &snd_soc_dummy_dlc, .num_codecs = 1,
  .no_pcm = 1, .playback_only = 1, .nonatomic = 1,
  .be_hw_params_fixup = test_fixup, .ops = &loop_ops,
 },
};
static struct snd_soc_card card = {
 .name = "TB371FC-Q6-Zero-Probe",
 .driver_name = "tb371fc-enum",
 .owner = THIS_MODULE,
 .dai_link = links,
 .num_links = ARRAY_SIZE(links),
};
static int named_dai(struct snd_soc_dai_link_component *cpu,
  struct device_node *node, unsigned int id)
{
 struct of_phandle_args args = {.np = node, .args_count = 1, .args = {id}};
 cpu->of_node = node;
 return snd_soc_get_dai_name(&args, &cpu->dai_name);
}
static void put_nodes(void)
{
 of_node_put(adm_node);
 of_node_put(afe_node);
 of_node_put(asm_node);
}
static int __init tb371fc_live_card_init(void)
{
 int ret = -ENODEV;
 if (!of_machine_is_compatible("lenovo,tb371fc") &&
     !of_machine_is_compatible("lenovo,spinel"))
  return -ENODEV;

 asm_node = of_find_node_by_path(APR_PATH "/service@7/dais");
 afe_node = of_find_node_by_path(APR_PATH "/service@4/dais");
 adm_node = of_find_node_by_path(APR_PATH "/service@8/routing");
 if (!asm_node || !afe_node || !adm_node)
  goto fail;
 ret = named_dai(&fe_cpu, asm_node, MSM_FRONTEND_DAI_MULTIMEDIA1);
 if (ret)
  goto fail;
 ret = named_dai(&be_cpu, afe_node, PRIMARY_TDM_RX_0);
 if (ret)
  goto fail;
 fe_platform.of_node = asm_node;
 be_platform.of_node = adm_node;

 pdev = platform_device_register_simple("tb371fc-q6-zero-probe", PLATFORM_DEVID_NONE, NULL, 0);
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
 pr_info("TB371FC_Q6_ENUM: registered digital-only test, no physical codec\n");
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
MODULE_DESCRIPTION("TB371FC volatile Q6/ALSA enumeration card with no physical codec");
