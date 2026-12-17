from pathlib import Path

p = Path('/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a/drivers/clk/clk.c')
s = p.read_text()

old_helper_anchor = "static void __init clk_unprepare_unused_subtree(struct clk_core *core)"
new_helper = """static bool clk_dev_has_clk_sync_state(struct device *dev)
{
\tstruct device_driver *drv;

\tif (!dev)
\t\treturn false;
\tdrv = READ_ONCE(dev->driver);
\treturn drv && drv->sync_state == clk_sync_state;
}

static void __init clk_unprepare_unused_subtree(struct clk_core *core)"""

assert old_helper_anchor in s, "anchor missing"
s = s.replace(old_helper_anchor, new_helper, 1)

old1 = """\tif (dev_has_sync_state(core->dev) &&
\t    !(core->flags & CLK_DONT_HOLD_STATE))"""
new1 = """\tif (clk_dev_has_clk_sync_state(core->dev) &&
\t    !(core->flags & CLK_DONT_HOLD_STATE))"""
assert s.count(old1) == 2, f"expected 2 occurrences of old1, got {s.count(old1)}"
s = s.replace(old1, new1)

old2 = """\tif (core->orphan || !dev_has_sync_state(core->dev))"""
new2 = """\tif (core->orphan || !clk_dev_has_clk_sync_state(core->dev))"""
assert s.count(old2) == 1, f"expected 1 occurrence of old2, got {s.count(old2)}"
s = s.replace(old2, new2, 1)

assert "dev_has_sync_state" not in s, "leftover dev_has_sync_state in clk.c"
p.write_text(s)
print("CLK_C_FIXED_OK")
