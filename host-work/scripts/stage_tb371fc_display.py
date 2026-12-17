import shutil
import sys
from pathlib import Path


source, staged = map(Path, sys.argv[1:])
panel = Path("drivers/gpu/drm/panel/panel-novatek-nt36523.c")
shutil.copyfile(staged / panel, source / panel)


def replace(path, old, new):
    target = source / path
    content = target.read_text()
    if content.count(old) != 1:
        raise ValueError(f"{path}: expected exactly one match for {old!r}")
    target.write_text(content.replace(old, new))


replace(
    panel,
    "static int tb371fc_nt36532_init_sequence",
    """static void tb371fc_dsi_long_write(struct mipi_dsi_multi_context *ctx,
				   const void *data, size_t len)
{
	struct mipi_dsi_device *dsi = ctx->dsi;
	const struct mipi_dsi_host_ops *ops = dsi->host->ops;
	struct mipi_dsi_msg msg = {
		.channel = dsi->channel,
		.type = MIPI_DSI_DCS_LONG_WRITE,
		.tx_buf = data,
		.tx_len = len,
	};
	ssize_t ret;

	if (ctx->accum_err)
		return;

	if (!ops || !ops->transfer) {
		ctx->accum_err = -ENOSYS;
		return;
	}

	if (dsi->mode_flags & MIPI_DSI_MODE_LPM)
		msg.flags |= MIPI_DSI_MSG_USE_LPM;

	ret = ops->transfer(dsi->host, &msg);
	if (ret < 0) {
		ctx->accum_err = ret;
		dev_err(&dsi->dev, "failed to send panel command %#x: %zd\\n",
			*(const u8 *)data, ret);
	}
}

#define tb371fc_dsi_dual_long_write_seq(ctx, dsi0, dsi1, ...) \\
	do { \\
		static const u8 data[] = { __VA_ARGS__ }; \\
		mipi_dsi_dual(tb371fc_dsi_long_write, ctx, dsi0, dsi1, \\
			      data, ARRAY_SIZE(data)); \\
	} while (0)

static int tb371fc_nt36532_init_sequence""",
)
path = source / panel
data = path.read_text()
first = data.index("\t/*\n\t * The panel expects explicit")
last = data.index("\tdrm_dsc_pps_payload_pack", first)
table = data[first:last]
table = table[table.index("\tmipi_dsi_dual_dcs_write_seq_multi"):]
table = table.replace("mipi_dsi_dual_dcs_write_seq_multi", "tb371fc_dsi_dual_long_write_seq")
data = (data[:first] + "\t/* Even two-byte vendor commands use a long DCS packet. */\n"
        + table + data[last:])
first = data.index("#define TB371FC_MODE(")
last = data.index("static const struct drm_dsc_config tb371fc_dsc", first)
data = data[:first] + """/* Each DSI host drives half the width of the 120 Hz stock mode. */
static const struct drm_display_mode tb371fc_modes[] = {
	{
		.clock = 858540,
		.hdisplay = 2944,
		.hsync_start = 3346,
		.hsync_end = 3370,
		.htotal = 3490,
		.vdisplay = 1840,
		.vsync_start = 1866,
		.vsync_end = 1868,
		.vtotal = 2050,
		.width_mm = 274,
		.height_mm = 171,
	},
};

""" + data[last:]
first = data.index("static int tb371fc_reset(")
last = data.index("static int nt36523_reset(", first)
data = data[:first] + """static int tb371fc_reset(struct panel_info *pinfo)
{
	/* Active-low GPIO levels corresponding to stock raw HIGH, LOW, HIGH, LOW, HIGH. */
	static const u8 reset_levels[] = { 0, 1, 0, 1, 0 };
	int ret;
	int i;

	for (i = 0; i < ARRAY_SIZE(reset_levels); i++) {
		ret = gpiod_set_value_cansleep(pinfo->reset_gpio, reset_levels[i]);
		if (ret)
			return ret;

		usleep_range(10000, 11000);
	}

	return 0;
}

""" + data[last:]
data = data.replace("(void)gpiod_set_value_cansleep(", "gpiod_set_value_cansleep(")
path.write_text(data)

panel_binding = "Documentation/devicetree/bindings/display/panel/novatek,nt36523.yaml"
replace(
    panel_binding,
    "              - xiaomi,elish-boe-nt36523\n",
    "              - lenovo,tb371fc-boe-nt36532\n"
    "              - lenovo,tb371fc-tianma-nt36532\n"
    "              - xiaomi,elish-boe-nt36523\n",
)

phy_binding = "Documentation/devicetree/bindings/display/msm/dsi-phy-7nm.yaml"
replace(
    phy_binding,
    "    enum:\n      - qcom,dsi-phy-7nm\n",
    "    enum:\n      - lenovo,tb371fc-dsi-phy-7nm\n      - qcom,dsi-phy-7nm\n",
)

phy = "drivers/gpu/drm/msm/dsi/phy"
replace(
    f"{phy}/dsi_phy.c",
    '\t{ .compatible = "qcom,dsi-phy-7nm",\n',
    '\t{ .compatible = "lenovo,tb371fc-dsi-phy-7nm",\n'
    '\t  .data = &dsi_phy_7nm_tb371fc_cfgs },\n'
    '\t{ .compatible = "qcom,dsi-phy-7nm",\n',
)
replace(
    f"{phy}/dsi_phy.h",
    "extern const struct msm_dsi_phy_cfg dsi_phy_7nm_cfgs;\n",
    "extern const struct msm_dsi_phy_cfg dsi_phy_7nm_cfgs;\n"
    "extern const struct msm_dsi_phy_cfg dsi_phy_7nm_tb371fc_cfgs;\n",
)
phy_impl = f"{phy}/dsi_phy_7nm.c"
replace(
    phy_impl,
    "#define DSI_PHY_7NM_QUIRK_V7_0\t\tBIT(5)\n",
    "#define DSI_PHY_7NM_QUIRK_V7_0\t\tBIT(5)\n"
    "/* Use the Lenovo TB371FC clock-lane CFG0 value. */\n"
    "#define DSI_PHY_7NM_QUIRK_TB371FC_CLK_CFG0\tBIT(6)\n",
)
replace(
    phy_impl,
    "\t/* other settings */\n\tfor (i = 0; i < 5; i++) {\n"
    "\t\twritel(0x0, lane_base + REG_DSI_7nm_PHY_LN_CFG0(i));\n",
    "\t/* other settings */\n\tfor (i = 0; i < 5; i++) {\n"
    "\t\tu32 cfg0 = 0;\n\n"
    "\t\tif (i == 4 &&\n"
    "\t\t    (phy->cfg->quirks & DSI_PHY_7NM_QUIRK_TB371FC_CLK_CFG0))\n"
    "\t\t\tcfg0 = 0x20;\n\n"
    "\t\twritel(cfg0, lane_base + REG_DSI_7nm_PHY_LN_CFG0(i));\n",
)
text = (source / phy_impl).read_text()
start = text.index("const struct msm_dsi_phy_cfg dsi_phy_7nm_8150_cfgs")
end = text.index("const struct msm_dsi_phy_cfg dsi_phy_7nm_7280_cfgs", start)
cfg = text[start:end].replace("7nm_8150_cfgs", "7nm_tb371fc_cfgs")
cfg = cfg.replace(
    ".quirks = DSI_PHY_7NM_QUIRK_PRE_V4_1,",
    ".quirks = DSI_PHY_7NM_QUIRK_PRE_V4_1 |\n\t\t  DSI_PHY_7NM_QUIRK_TB371FC_CLK_CFG0,",
)
(source / phy_impl).write_text(text[:end] + cfg + text[end:])
