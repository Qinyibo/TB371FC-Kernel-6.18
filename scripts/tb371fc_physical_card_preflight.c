// SPDX-License-Identifier: GPL-2.0-only
/* Native four-codec connectivity preflight. Playback is unconditionally denied. */
#include <dt-bindings/sound/qcom,q6asm.h>
#include <dt-bindings/sound/qcom,q6dsp-lpass-ports.h>
#include <linux/module.h>
#include <linux/of.h>
#include <linux/platform_device.h>
#include <sound/soc.h>

#define APR_PATH "/soc@0/remoteproc@17300000/glink-edge/apr"
#define AMP_PATH "/soc@0/geniqup@8c0000/i2c@884000/"
static const char * const amp_node_names[] = {
 AMP_PATH "tfa98xx@34", AMP_PATH "tfa98xx@35",
 AMP_PATH "tfa98xx@36", AMP_PATH "tfa98xx@37",
};
static struct device_node *amp_node[ARRAY_SIZE(amp_node_names)];
static struct snd_soc_dai_link_component amp[ARRAY_SIZE(amp_node_names)];
static struct platform_device *pdev;
static struct device_node *asm_node, *afe_node, *adm_node;
static struct snd_soc_dai_link_component fe_cpu, fe_platform, be_cpu, be_platform;

static int reject_pcm_open(struct snd_pcm_substream *substream)
{
 return -EPERM;
}
static const struct snd_soc_ops enumerate_ops = {
 .startup = reject_pcm_open,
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
  .codecs = amp, .num_codecs = ARRAY_SIZE(amp),
  .no_pcm = 1, .playback_only = 1, .nonatomic = 1, .ops = &enumerate_ops,
 },
};
static struct snd_soc_card card = {
 .name = "TB371FC-Four-TFA9894-Preflight",
 .driver_name = "tb371fc-physical-audit",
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
 unsigned int i;
 for (i = 0; i < ARRAY_SIZE(amp_node); i++)
  of_node_put(amp_node[i]);
 of_node_put(adm_node);
 of_node_put(afe_node);
 of_node_put(asm_node);
}
static int __init tb371fc_live_card_init(void)
{
 unsigned int i;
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
 for (i = 0; i < ARRAY_SIZE(amp_node); i++) {
  amp_node[i] = of_find_node_by_path(amp_node_names[i]);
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

 pdev = platform_device_register_simple("tb371fc-q6-enumeration", PLATFORM_DEVID_NONE, NULL, 0);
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
 pr_info("TB371FC_Q6_ENUM: registered digital-only sound card; PCM opens denied\n");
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
MODULE_DESCRIPTION("TB371FC native four-codec ASoC preflight, playback intentionally blocked");
