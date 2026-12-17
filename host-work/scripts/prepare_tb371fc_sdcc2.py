from pathlib import Path
import sys


src = Path(sys.argv[1])


def update(path, replacements):
    file = src / path
    data = file.read_text()
    for old, new in replacements:
        if data.count(old) != 1:
            raise ValueError(f'{file.name}: expected exactly one context for {old!r}')
        data = data.replace(old, new)
    file.write_text(data)


update('Documentation/devicetree/bindings/mmc/sdhci-msm.yaml', [
    ('  iommus:\n', '''  redriver-power-gpios:
    maxItems: 1
    description:
      Enable GPIO for an external SD signal redriver. Assert it before card
      power-on and deassert it before card power-off.

  iommus:
'''),
])

original_power = '''	if (pwr_state) {
		ret = sdhci_msm_set_vmmc(msm_host, mmc,
					 pwr_state & REQ_BUS_ON);
		if (!ret)
			ret = sdhci_msm_set_vqmmc(msm_host, mmc,
					pwr_state & REQ_BUS_ON);
		if (!ret)
			ret = sdhci_msm_set_pincfg(msm_host,
					pwr_state & REQ_BUS_ON);
		if (!ret)
			irq_ack |= CORE_PWRCTL_BUS_SUCCESS;
		else
			irq_ack |= CORE_PWRCTL_BUS_FAIL;
	}'''

update('drivers/mmc/host/sdhci-msm.c', [
    ('#include <linux/delay.h>\n', '#include <linux/delay.h>\n#include <linux/gpio/consumer.h>\n'),
    ('\tint pwr_irq;\t\t/* power irq */\n',
     '\tint pwr_irq;\t\t/* power irq */\n\tstruct gpio_desc *redriver_power_gpio;\n'),
    (original_power, '''	if (pwr_state) {
		bool bus_on = pwr_state & REQ_BUS_ON;

		ret = gpiod_set_value_cansleep(msm_host->redriver_power_gpio, bus_on);
		if (!ret)
			ret = sdhci_msm_set_vmmc(msm_host, mmc, bus_on);
		if (!ret)
			ret = sdhci_msm_set_vqmmc(msm_host, mmc, bus_on);
		if (!ret)
			ret = sdhci_msm_set_pincfg(msm_host, bus_on);
		if (!ret) {
			irq_ack |= CORE_PWRCTL_BUS_SUCCESS;
		} else {
			irq_ack |= CORE_PWRCTL_BUS_FAIL;
			if (bus_on)
				gpiod_set_value_cansleep(msm_host->redriver_power_gpio, 0);
		}
	}'''),
    ('static int sdhci_msm_probe(struct platform_device *pdev)\n', '''static void sdhci_msm_redriver_power_off(void *data)
{
	gpiod_set_value_cansleep(data, 0);
}

static int sdhci_msm_probe(struct platform_device *pdev)
'''),
    ('''\tmsm_host->pdev = pdev;

	ret = mmc_of_parse(host->mmc);''', '''\tmsm_host->pdev = pdev;

	msm_host->redriver_power_gpio = devm_gpiod_get_optional(&pdev->dev,
							     "redriver-power",
							     GPIOD_OUT_LOW);
	if (IS_ERR(msm_host->redriver_power_gpio))
		return dev_err_probe(&pdev->dev, PTR_ERR(msm_host->redriver_power_gpio),
				     "failed to get redriver power GPIO\\n");
	if (msm_host->redriver_power_gpio) {
		ret = devm_add_action_or_reset(&pdev->dev, sdhci_msm_redriver_power_off,
					       msm_host->redriver_power_gpio);
		if (ret)
			return ret;
	}

	ret = mmc_of_parse(host->mmc);'''),
])

update('arch/arm64/boot/dts/qcom/sm8250-lenovo-tb371fc.dts', [
    ('\t\tvdd-bob-supply = <&vph_pwr>;\n', '''\t\tvdd-bob-supply = <&vph_pwr>;
		vdd-l4-l5-l6-supply = <&vreg_bob>;
		vdd-l9-l10-supply = <&vreg_bob>;
'''),
    ('\t\tvreg_bob: bob {\n', '''\t\tvreg_l6c: ldo6 {
			regulator-name = "vreg_l6c";
			regulator-min-microvolt = <1800000>;
			regulator-max-microvolt = <2960000>;
			regulator-initial-mode = <RPMH_REGULATOR_MODE_HPM>;
		};

		vreg_l9c: ldo9 {
			regulator-name = "vreg_l9c";
			regulator-min-microvolt = <2704000>;
			regulator-max-microvolt = <2960000>;
			regulator-initial-mode = <RPMH_REGULATOR_MODE_HPM>;
		};

		vreg_bob: bob {
'''),
    ('&uart2 {\n', '''&sdhc_2 {
	bus-width = <4>;
	cd-gpios = <&tlmm 14 GPIO_ACTIVE_HIGH>;
	redriver-power-gpios = <&tlmm 75 GPIO_ACTIVE_HIGH>;
	vmmc-supply = <&vreg_l9c>;
	vqmmc-supply = <&vreg_l6c>;
	pinctrl-names = "default", "sleep";
	pinctrl-0 = <&sdcc2_active &sdcc2_cd>;
	pinctrl-1 = <&sdcc2_sleep &sdcc2_cd>;
};

&tlmm {
	sdcc2_active: sdcc2-active-state {
		clk-pins {
			pins = "sdc2_clk";
			bias-disable;
			drive-strength = <16>;
		};

		cmd-data-pins {
			pins = "sdc2_cmd", "sdc2_data";
			bias-pull-up;
			drive-strength = <16>;
		};
	};

	sdcc2_cd: sdcc2-cd-state {
		pins = "gpio14";
		function = "gpio";
		bias-pull-up;
		drive-strength = <2>;
	};

	sdcc2_sleep: sdcc2-sleep-state {
		clk-pins {
			pins = "sdc2_clk";
			bias-disable;
			drive-strength = <2>;
		};

		cmd-data-pins {
			pins = "sdc2_cmd", "sdc2_data";
			bias-pull-up;
			drive-strength = <2>;
		};
	};
};

&uart2 {
'''),
])
