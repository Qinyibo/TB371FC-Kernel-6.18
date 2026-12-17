// SPDX-License-Identifier: GPL-2.0-only
/*
 * TB371FC PM8150B (SID2) runtime DT overlay + SPMI 0-02 registration loader.
 * Brings up pmic@2 (usb-vbus-regulator@1100 + typec@1500) cleanly for live PD qualification.
 */
#include <linux/device.h>
#include <linux/module.h>
#include <linux/of.h>
#include <linux/of_platform.h>
#include <linux/platform_device.h>
#include <linux/spmi.h>

#include "tb371fc_pmic2_pd_dtbo.h"

static int tb371fc_pd_ovcs_id = -1;
static struct spmi_device *tb371fc_pmic2_sdev;

static int __init tb371fc_pmic2_pd_init(void)
{
	struct device_node *spmi_np, *pmic2_np, *existing_typec;
	struct platform_device *spmi_pdev;
	struct device *ctrl_dev, *existing_sdev;
	struct spmi_controller *ctrl;
	struct spmi_device *sdev;
	int rc;

	if (!of_machine_is_compatible("lenovo,tb371fc"))
		return -ENODEV;

	existing_typec = of_find_node_by_path("/soc@0/spmi@c440000/pmic@2/typec@1500");
	if (existing_typec) {
		of_node_put(existing_typec);
	} else {
		rc = of_overlay_fdt_apply(tb371fc_pmic2_pd_dtbo, tb371fc_pmic2_pd_dtbo_len,
					  &tb371fc_pd_ovcs_id, NULL);
		if (rc) {
			pr_err("tb371fc_pmic2_pd: of_overlay_fdt_apply failed: %d\n", rc);
			return rc;
		}
		pr_info("tb371fc_pmic2_pd: applied pmic@2 overlay id=%d\n", tb371fc_pd_ovcs_id);
	}

	pmic2_np = of_find_node_by_path("/soc@0/spmi@c440000/pmic@2");
	if (!pmic2_np) {
		rc = -ENODEV;
		goto err_ov;
	}

	spmi_np = of_find_node_by_path("/soc@0/spmi@c440000");
	if (!spmi_np) {
		of_node_put(pmic2_np);
		rc = -ENODEV;
		goto err_ov;
	}
	spmi_pdev = of_find_device_by_node(spmi_np);
	of_node_put(spmi_np);
	if (!spmi_pdev) {
		of_node_put(pmic2_np);
		rc = -ENODEV;
		goto err_ov;
	}

	ctrl_dev = device_find_child_by_name(&spmi_pdev->dev, "spmi-0");
	put_device(&spmi_pdev->dev);
	if (!ctrl_dev) {
		of_node_put(pmic2_np);
		rc = -ENODEV;
		goto err_ov;
	}

	existing_sdev = device_find_child_by_name(ctrl_dev, "0-02");
	if (existing_sdev) {
		put_device(existing_sdev);
		put_device(ctrl_dev);
		of_node_put(pmic2_np);
		return 0;
	}

	ctrl = to_spmi_controller(ctrl_dev);
	sdev = spmi_device_alloc(ctrl);
	put_device(ctrl_dev);
	if (IS_ERR(sdev)) {
		of_node_put(pmic2_np);
		rc = PTR_ERR(sdev);
		goto err_ov;
	}

	sdev->usid = 2;
	sdev->dev.of_node = pmic2_np;
	device_set_node(&sdev->dev, of_fwnode_handle(pmic2_np));
	rc = spmi_device_add(sdev);
	if (rc) {
		spmi_device_put(sdev);
		of_node_put(pmic2_np);
		goto err_ov;
	}

	tb371fc_pmic2_sdev = sdev;
	pr_info("tb371fc_pmic2_pd: registered SPMI device 0-02 for pmic@2\n");
	return 0;

err_ov:
	if (tb371fc_pd_ovcs_id >= 0) {
		of_overlay_remove(&tb371fc_pd_ovcs_id);
		tb371fc_pd_ovcs_id = -1;
	}
	return rc;
}

static void __exit tb371fc_pmic2_pd_exit(void)
{
	if (tb371fc_pmic2_sdev) {
		struct device_node *np = tb371fc_pmic2_sdev->dev.of_node;

		spmi_device_remove(tb371fc_pmic2_sdev);
		spmi_device_put(tb371fc_pmic2_sdev);
		tb371fc_pmic2_sdev = NULL;
		if (np)
			of_node_put(np);
	}
	if (tb371fc_pd_ovcs_id >= 0) {
		of_overlay_remove(&tb371fc_pd_ovcs_id);
		tb371fc_pd_ovcs_id = -1;
	}
}

module_init(tb371fc_pmic2_pd_init);
module_exit(tb371fc_pmic2_pd_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("TB371FC PM8150B pmic@2 PD overlay + SPMI 0-02 loader");
