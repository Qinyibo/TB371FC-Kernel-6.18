from pathlib import Path
import sys


ack, linux = map(Path, sys.argv[1:])
path = Path("drivers/gpu/drm/panel/panel-novatek-nt36523.c")
target = (ack / path).read_text()
reference = (linux / path).read_text()


def replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"expected exactly one match: {old!r}")
    return text.replace(old, new)


def between(text, start, end):
    first = text.index(start)
    return text[first:text.index(end, first)]


target = replace(target, "#include <drm/drm_connector.h>",
                 "#include <drm/display/drm_dsc.h>\n"
                 "#include <drm/display/drm_dsc_helper.h>\n"
                 "#include <drm/drm_connector.h>")
target = replace(target, "\tstruct regulator *vddio;\n",
                 "\tstruct regulator *vddio;\n\tstruct drm_dsc_config dsc;\n")
target = replace(target, "\tbool is_dual_dsi;",
                 "\tconst struct drm_dsc_config *dsc;\n\tbool is_dual_dsi;")

dual = """#define tb371fc_dsi_dual(func, ctx, dsi0, dsi1, ...) \\
	do { \\
		(ctx)->dsi = (dsi0); \\
		func(ctx, ##__VA_ARGS__); \\
		(ctx)->dsi = (dsi1); \\
		func(ctx, ##__VA_ARGS__); \\
	} while (0)

"""
sequence = between(reference, "static void tb371fc_dsi_long_write(",
                   "static int j606f_boe_init_sequence(")
sequence = sequence.replace("mipi_dsi_dual(", "tb371fc_dsi_dual(")
sequence = replace(sequence,
                   "\tmipi_dsi_dual_dcs_write_seq_multi(&dsi_ctx, dsi0, dsi1,\n"
                   "\t\t\t\t\t  MIPI_DCS_EXIT_SLEEP_MODE);",
                   "\ttb371fc_dsi_dual(mipi_dsi_dcs_exit_sleep_mode_multi, &dsi_ctx, dsi0, dsi1);")
sequence = replace(sequence,
                   "\tmipi_dsi_dual_dcs_write_seq_multi(&dsi_ctx, dsi0, dsi1,\n"
                   "\t\t\t\t\t  MIPI_DCS_SET_DISPLAY_ON);",
                   "\ttb371fc_dsi_dual(mipi_dsi_dcs_set_display_on_multi, &dsi_ctx, dsi0, dsi1);")
target = replace(target, "static int j606f_boe_init_sequence(",
                 dual + sequence + "static int j606f_boe_init_sequence(")

mode = between(reference, "/* Each DSI host drives half", "static int tb371fc_reset(")
target = replace(target, "static void nt36523_reset(struct panel_info *pinfo)\n{",
                 mode + """static void nt36523_reset(struct panel_info *pinfo)
{
	static const u8 reset_levels[] = { 0, 1, 0, 1, 0 };
	unsigned int i;

	if (pinfo->desc == &tb371fc_boe_desc ||
	    pinfo->desc == &tb371fc_tianma_desc) {
		for (i = 0; i < ARRAY_SIZE(reset_levels); i++) {
			gpiod_set_value_cansleep(pinfo->reset_gpio, reset_levels[i]);
			usleep_range(10000, 11000);
		}
		return;
	}
""".rstrip())
old_remove = between(target, "static void nt36523_remove(", "static int nt36523_get_modes(")
target = replace(target, old_remove, "")
target = replace(target, "static int nt36523_probe(",
                 "static void nt36523_remove_panel(void *data)\n{\n\tdrm_panel_remove(data);\n}\n\n"
                 "static int nt36523_probe(")
target = replace(target, "\tif (!pinfo->desc)\n\t\treturn -ENODEV;",
                 "\tif (!pinfo->desc)\n\t\treturn -ENODEV;\n"
                 "\tif (pinfo->desc->dsc)\n\t\tpinfo->dsc = *pinfo->desc->dsc;")
target = replace(target, "mipi_dsi_device_register_full(dsi1_host, info)",
                 "devm_mipi_dsi_device_register_full(dev, dsi1_host, info)")
target = replace(target, "\tdrm_panel_add(&pinfo->panel);",
                 "\tdrm_panel_add(&pinfo->panel);\n"
                 "\tret = devm_add_action_or_reset(dev, nt36523_remove_panel, &pinfo->panel);\n"
                 "\tif (ret)\n\t\treturn ret;")
target = replace(target, "\t\tret = mipi_dsi_attach(pinfo->dsi[i]);",
                 "\t\tpinfo->dsi[i]->dsc = pinfo->desc->dsc ? &pinfo->dsc : NULL;\n\n"
                 "\t\tret = devm_mipi_dsi_attach(dev, pinfo->dsi[i]);")
target = replace(target, "\t.remove = nt36523_remove,\n", "")
target = replace(target, "static const struct of_device_id nt36523_of_match[] = {",
                 """static const struct of_device_id nt36523_of_match[] = {
	{
		.compatible = "lenovo,tb371fc-boe-nt36532",
		.data = &tb371fc_boe_desc,
	},
	{
		.compatible = "lenovo,tb371fc-tianma-nt36532",
		.data = &tb371fc_tianma_desc,
	},""")
(ack / path).write_text(target)

path = Path("drivers/gpu/drm/msm/dsi/phy/dsi_phy_7nm.c")
target = (ack / path).read_text()
target = replace(target, "#define DSI_PHY_7NM_QUIRK_V5_2\t\tBIT(4)\n",
                 "#define DSI_PHY_7NM_QUIRK_V5_2\t\tBIT(4)\n"
                 "/* Use the Lenovo TB371FC clock-lane CFG0 value. */\n"
                 "#define DSI_PHY_7NM_QUIRK_TB371FC_CLK_CFG0\tBIT(6)\n")
target = replace(target, "\t\twritel(0x0, lane_base + REG_DSI_7nm_PHY_LN_CFG0(i));",
                 """		u32 cfg0 = 0;

		if (i == 4 &&
		    (phy->cfg->quirks & DSI_PHY_7NM_QUIRK_TB371FC_CLK_CFG0))
			cfg0 = 0x20;

		writel(cfg0, lane_base + REG_DSI_7nm_PHY_LN_CFG0(i));""")
cfg = between(target, "const struct msm_dsi_phy_cfg dsi_phy_7nm_8150_cfgs",
              "const struct msm_dsi_phy_cfg dsi_phy_7nm_7280_cfgs")
cfg = replace(cfg, "7nm_8150_cfgs", "7nm_tb371fc_cfgs")
cfg = replace(cfg, ".quirks = DSI_PHY_7NM_QUIRK_PRE_V4_1,",
              ".quirks = DSI_PHY_7NM_QUIRK_PRE_V4_1 |\n\t\t  DSI_PHY_7NM_QUIRK_TB371FC_CLK_CFG0,")
target = replace(target, "const struct msm_dsi_phy_cfg dsi_phy_7nm_7280_cfgs",
                 cfg + "const struct msm_dsi_phy_cfg dsi_phy_7nm_7280_cfgs")
(ack / path).write_text(target)

path = Path("drivers/video/backlight/tb371fc-ktz8866.c")
target = (ack / path).read_text()
target = replace(target, "ret = gpiod_set_value_cansleep(bl->enable->desc[index], 1);",
                 "ret = gpiod_direction_output(bl->enable->desc[index], 1);")
(ack / path).write_text(target)
