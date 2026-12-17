from pathlib import Path

root = Path('/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a')

# 1. dsi_phy.c
p_phy = root / 'drivers/gpu/drm/msm/dsi/phy/dsi_phy.c'
s = p_phy.read_text()
old_pre = """\tpr_err("TB371FC_C116 phy_enable id=%d usecase=%d\\n", phy->id, phy->usecase);
\ttb371fc_phy_dump(0);
\ttb371fc_phy_dump(1);
\tpr_err("TB371FC_D116 phy_enable id=%d usecase=%d\\n",
\t       phy->id, phy->usecase);
"""
assert old_pre in s, 'old_pre not found in dsi_phy.c'
s = s.replace(old_pre, '', 1)

old_post = """\tret = phy->cfg->ops.enable(phy, clk_req);
\tif (ret) {
\t\tDRM_DEV_ERROR(dev, "%s: phy enable failed, %d\\n", __func__, ret);
\t\tgoto phy_en_fail;
\t}
"""
new_post = old_post + """
\tpr_err("TB371FC_118 phy_enable_done id=%d usecase=%d bitclk=%lu esc=%lu\\n",
\t       phy->id, phy->usecase, clk_req->bitclk_rate, clk_req->escclk_rate);
\ttb371fc_phy_dump(phy->id);
"""
assert old_post in s, 'old_post not found in dsi_phy.c'
s = s.replace(old_post, new_post, 1)
p_phy.write_text(s)

# 2. dsi_phy_7nm.c
p_7nm = root / 'drivers/gpu/drm/msm/dsi/phy/dsi_phy_7nm.c'
s = p_7nm.read_text()

old_vco_rate = """\tdsi_pll_enable_pll_bias(pll_7nm);
\tDBG("DSI PLL%d rate=%lu, parent's=%lu", pll_7nm->phy->id, rate,
\t    parent_rate);
"""
new_vco_rate = """\t{
\t\tstatic int n;
\t\tif (n++ < 16)
\t\t\tpr_err("TB371FC_118 vco_set_rate id=%d rate=%lu parent=%lu pll_on=%d\\n",
\t\t\t       pll_7nm->phy->id, rate, parent_rate,
\t\t\t       pll_7nm->phy->pll_on ? 1 : 0);
\t}
\tdsi_pll_enable_pll_bias(pll_7nm);
\tDBG("DSI PLL%d rate=%lu, parent's=%lu", pll_7nm->phy->id, rate,
\t    parent_rate);
"""
assert old_vco_rate in s, 'old_vco_rate not found'
s = s.replace(old_vco_rate, new_vco_rate, 1)

old_prep = """static int dsi_pll_7nm_vco_prepare(struct clk_hw *hw)
{
\tstruct dsi_pll_7nm *pll_7nm = to_pll_7nm(hw);
\tint rc;

\tdsi_pll_enable_pll_bias(pll_7nm);"""
new_prep = """static int dsi_pll_7nm_vco_prepare(struct clk_hw *hw)
{
\tstruct dsi_pll_7nm *pll_7nm = to_pll_7nm(hw);
\tint rc;

\t{
\t\tstatic int n;
\t\tif (n++ < 16)
\t\t\tpr_err("TB371FC_118 vco_prepare enter id=%d slave=%d vco=%llu\\n",
\t\t\t       pll_7nm->phy->id, pll_7nm->slave ? 1 : 0,
\t\t\t       (unsigned long long)pll_7nm->vco_current_rate);
\t}

\tdsi_pll_enable_pll_bias(pll_7nm);"""
assert old_prep in s, 'old_prep not found'
s = s.replace(old_prep, new_prep, 1)

old_prep_exit = """\twritel(0x1, pll_7nm->phy->base + REG_DSI_7nm_PHY_CMN_RBUF_CTRL);
\tif (pll_7nm->slave)
\t\twritel(0x1, pll_7nm->slave->phy->base + REG_DSI_7nm_PHY_CMN_RBUF_CTRL);

error:
\treturn rc;
}"""
new_prep_exit = """\twritel(0x1, pll_7nm->phy->base + REG_DSI_7nm_PHY_CMN_RBUF_CTRL);
\tif (pll_7nm->slave)
\t\twritel(0x1, pll_7nm->slave->phy->base + REG_DSI_7nm_PHY_CMN_RBUF_CTRL);

error:
\t{
\t\tstatic int n;
\t\tif (n++ < 16) {
\t\t\tpr_err("TB371FC_118 vco_prepare exit id=%d rc=%d\\n",
\t\t\t       pll_7nm->phy->id, rc);
\t\t\ttb371fc_phy_dump(pll_7nm->phy->id);
\t\t\tif (pll_7nm->slave)
\t\t\t\ttb371fc_phy_dump(pll_7nm->slave->phy->id);
\t\t}
\t}
\treturn rc;
}"""
assert old_prep_exit in s, 'old_prep_exit not found'
s = s.replace(old_prep_exit, new_prep_exit, 1)

old_dump = """/* TB371FC 115: 7nm PHY / PLL 现场取证 */
void tb371fc_phy_dump(int id)
{
\tstruct msm_dsi_phy *phy;
\tu32 st1, ctrl0, cfg0, cfg1, lockovr;

\tif (id < 0 || id >= DSI_MAX)
\t\treturn;
\tphy = tb371fc_phy_map[id];
\tif (!phy || !phy->pll_base) {
\t\tpr_err("TB371FC_PHY%d: no phy/pll_base\\n", id);
\t\treturn;
\t}

\tst1 = readl(phy->pll_base + REG_DSI_7nm_PHY_PLL_COMMON_STATUS_ONE);
\tctrl0 = readl(phy->pll_base + REG_DSI_7nm_PHY_CMN_CTRL_0);
\tcfg0 = readl(phy->pll_base + REG_DSI_7nm_PHY_CMN_CLK_CFG0);
\tcfg1 = readl(phy->pll_base + REG_DSI_7nm_PHY_CMN_CLK_CFG1);
\tlockovr = readl(phy->pll_base + REG_DSI_7nm_PHY_PLL_PLL_LOCK_OVERRIDE);

\tpr_err("TB371FC_C116 mux id=%d dsiclk_sel=%d bitclk_sel=%d clk_en=%d clk_en_sel=%d\\n",
\t       id, (cfg1 >> 0) & 0x3, (cfg1 >> 2) & 0x3,
\t       !!(cfg1 & 0x20), !!(cfg1 & 0x10));
\tpr_err("TB371FC_PHY%d: usecase=%d status_one=%#x pll_locked=%d cmn_ctrl0=%#x clk_cfg0=%#x clk_cfg1=%#x lock_ovr=%#x\\n",
\t       id, phy->usecase, st1, !!(st1 & BIT(0)), ctrl0, cfg0, cfg1, lockovr);
}"""
new_dump = """/* TB371FC 118: 7nm PHY / PLL 现场取证 (CMN regs on phy->base, PLL regs on phy->pll_base) */
void tb371fc_phy_dump(int id)
{
\tstruct msm_dsi_phy *phy;
\tstruct dsi_pll_7nm *pll;
\tu32 st1, ctrl0, cfg0, cfg1, pll_ctrl, rbuf, sysmux, lockovr;

\tif (id < 0 || id >= DSI_MAX)
\t\treturn;
\tphy = tb371fc_phy_map[id];
\tif (!phy || !phy->base || !phy->pll_base) {
\t\tpr_err("TB371FC_PHY%d: no phy/base/pll_base\\n", id);
\t\treturn;
\t}

\tpll = phy->vco_hw ? to_pll_7nm(phy->vco_hw) : NULL;
\tctrl0 = readl(phy->base + REG_DSI_7nm_PHY_CMN_CTRL_0);
\tpll_ctrl = readl(phy->base + REG_DSI_7nm_PHY_CMN_PLL_CNTRL);
\tcfg0 = readl(phy->base + REG_DSI_7nm_PHY_CMN_CLK_CFG0);
\tcfg1 = readl(phy->base + REG_DSI_7nm_PHY_CMN_CLK_CFG1);
\trbuf = readl(phy->base + REG_DSI_7nm_PHY_CMN_RBUF_CTRL);
\tst1 = readl(phy->pll_base + REG_DSI_7nm_PHY_PLL_COMMON_STATUS_ONE);
\tsysmux = readl(phy->pll_base + REG_DSI_7nm_PHY_PLL_SYSTEM_MUXES);
\tlockovr = readl(phy->pll_base + REG_DSI_7nm_PHY_PLL_PLL_LOCK_OVERRIDE);

\tpr_err("TB371FC_PHY%d: usecase=%d pll_on=%d en_cnt=%d slave=%d vco=%llu st1=%#x locked=%d pll_ctrl=%#x cmn_ctrl0=%#x cfg0=%#x cfg1=%#x(dsisel=%d bitsel=%d clken=%d ensel=%d) rbuf=%#x sysmux=%#x lockovr=%#x\\n",
\t       id, phy->usecase, phy->pll_on ? 1 : 0,
\t       pll ? pll->pll_enable_cnt : -1,
\t       (pll && pll->slave) ? 1 : 0,
\t       pll ? (unsigned long long)pll->vco_current_rate : 0ULL,
\t       st1, !!(st1 & BIT(0)), pll_ctrl, ctrl0, cfg0, cfg1,
\t       (cfg1 >> 0) & 0x3, (cfg1 >> 2) & 0x3,
\t       !!(cfg1 & 0x20), !!(cfg1 & 0x10),
\t       rbuf, sysmux, lockovr);
}"""
assert old_dump in s, 'old_dump not found'
s = s.replace(old_dump, new_dump, 1)
p_7nm.write_text(s)

# 3. dsi_host.c
p_host = root / 'drivers/gpu/drm/msm/dsi/dsi_host.c'
s = p_host.read_text()

old_set_rate = """\tret = dev_pm_opp_set_rate(&msm_host->pdev->dev,
\t\t\t\t  msm_host->byte_clk_rate);
\tif (ret) {
\t\tpr_err("%s: dev_pm_opp_set_rate failed %d\\n", __func__, ret);
\t\treturn ret;
\t}

\tret = clk_set_rate(msm_host->pixel_clk, msm_host->pixel_clk_rate);
\tif (ret) {
\t\tpr_err("%s: Failed to set rate pixel clk, %d\\n", __func__, ret);
\t\treturn ret;
\t}

\tif (msm_host->byte_intf_clk) {
\t\tbyte_intf_clk_rate = msm_host->byte_clk_rate;
\t\tif (msm_host->byte_intf_clk_div_2)
\t\t\tbyte_intf_clk_rate /= 2;

\t\tret = clk_set_rate(msm_host->byte_intf_clk, byte_intf_clk_rate);
\t\tif (ret) {
\t\t\tpr_err("%s: Failed to set rate byte intf clk, %d\\n",
\t\t\t       __func__, ret);
\t\t\treturn ret;
\t\t}
\t}

\treturn 0;
}"""
new_set_rate = """\tret = dev_pm_opp_set_rate(&msm_host->pdev->dev,
\t\t\t\t  msm_host->byte_clk_rate);
\tif (ret) {
\t\tpr_err("%s: dev_pm_opp_set_rate failed %d\\n", __func__, ret);
\t\treturn ret;
\t}

\tret = clk_set_rate(msm_host->pixel_clk, msm_host->pixel_clk_rate);
\tif (ret) {
\t\tpr_err("%s: Failed to set rate pixel clk, %d\\n", __func__, ret);
\t\treturn ret;
\t}

\tif (msm_host->byte_intf_clk) {
\t\tbyte_intf_clk_rate = msm_host->byte_clk_rate;
\t\tif (msm_host->byte_intf_clk_div_2)
\t\t\tbyte_intf_clk_rate /= 2;

\t\tret = clk_set_rate(msm_host->byte_intf_clk, byte_intf_clk_rate);
\t\tif (ret) {
\t\t\tpr_err("%s: Failed to set rate byte intf clk, %d\\n",
\t\t\t       __func__, ret);
\t\t\treturn ret;
\t\t}
\t}

\t{
\t\tstatic int n;
\t\tif (n++ < 16)
\t\t\tpr_err("TB371FC_118 link_set_rate id=%d req_byte=%lu req_pxl=%lu got_byte=%lu got_pxl=%lu got_bintf=%lu got_esc=%lu got_src=%lu\\n",
\t\t\t       msm_host->id, msm_host->byte_clk_rate, msm_host->pixel_clk_rate,
\t\t\t       clk_get_rate(msm_host->byte_clk),
\t\t\t       clk_get_rate(msm_host->pixel_clk),
\t\t\t       clk_get_rate(msm_host->byte_intf_clk),
\t\t\t       clk_get_rate(msm_host->esc_clk),
\t\t\t       clk_get_rate(msm_host->src_clk));
\t}

\treturn 0;
}"""
assert old_set_rate in s, 'old_set_rate not found'
s = s.replace(old_set_rate, new_set_rate, 1)

old_en6g = """\tret = clk_prepare_enable(msm_host->byte_intf_clk);
\tif (ret) {
\t\tpr_err("%s: Failed to enable byte intf clk\\n",
\t\t\t   __func__);
\t\tgoto byte_intf_clk_err;
\t}

\treturn 0;"""
new_en6g = """\tret = clk_prepare_enable(msm_host->byte_intf_clk);
\tif (ret) {
\t\tpr_err("%s: Failed to enable byte intf clk\\n",
\t\t\t   __func__);
\t\tgoto byte_intf_clk_err;
\t}

\t{
\t\tstatic int n;
\t\tif (n++ < 16) {
\t\t\tpr_err("TB371FC_118 link_clk_en_done id=%d byte=%lu pxl=%lu bintf=%lu esc=%lu\\n",
\t\t\t       msm_host->id,
\t\t\t       clk_get_rate(msm_host->byte_clk),
\t\t\t       clk_get_rate(msm_host->pixel_clk),
\t\t\t       clk_get_rate(msm_host->byte_intf_clk),
\t\t\t       clk_get_rate(msm_host->esc_clk));
\t\t\ttb371fc_phy_dump(0);
\t\t\ttb371fc_phy_dump(1);
\t\t}
\t}

\treturn 0;"""
assert old_en6g in s, 'old_en6g not found'
s = s.replace(old_en6g, new_en6g, 1)

old_rates = """static void tb371fc_dsi_rates(struct msm_dsi_host *h)
{
\tstatic bool done;
\tif (done)
\t\treturn;
\tdone = true;"""
new_rates = """static void tb371fc_dsi_rates(struct msm_dsi_host *h)
{
\tstatic int n;
\tif (n++ >= 4)
\t\treturn;"""
assert old_rates in s, 'old_rates not found'
s = s.replace(old_rates, new_rates, 1)

old_win = """\tif (triggered) {
\t\t{
\t\t\tint i, k;
\t\t\tfor (k = 0; k < 3; k++) {"""
new_win = """\tif (triggered) {
\t\t{
\t\t\tstatic int win_n;
\t\t\tint i, k;
\t\t\tif (win_n++ < 4)
\t\t\tfor (k = 0; k < 3; k++) {"""
assert old_win in s, 'old_win not found'
s = s.replace(old_win, new_win, 1)

p_host.write_text(s)
print('ALL_EDITS_OK')
