from pathlib import Path
import re
import subprocess
import sys
import tempfile


source = Path(sys.argv[1]).read_text()
functions = []
for name in ("tb371fc_blank", "tb371fc_update_status", "tb371fc_power_off", "tb371fc_power_on"):
    pattern = rf"^static (?:void|int) {name}\([^\n]+\n\{{\n.*?^\}}"
    functions.append(re.search(pattern, source, re.MULTILINE | re.DOTALL)[0])

prefix = r"""
#include <assert.h>
#include <stdbool.h>
#include <stddef.h>
#define ARRAY_SIZE(a) (sizeof(a) / sizeof(*(a)))
struct regmap { unsigned int regs[32]; };
struct reg_sequence { unsigned int reg, def, delay_us; };
struct backlight_device { void *data; unsigned int level; };
struct gpio_descs { unsigned int ndescs; int *desc[4]; };
struct tb371fc_backlight {
    struct regmap *primary, *secondary;
    struct gpio_descs *enable;
    bool powered;
};
static struct regmap *fail_map;
static int *fail_gpio;
static int regmap_write(struct regmap *map, unsigned int reg, unsigned int value)
{
    if (fail_map == map) {
        fail_map = NULL;
        return -5;
    }
    map->regs[reg] = value;
    return 0;
}
static int regmap_multi_reg_write(struct regmap *map, const struct reg_sequence *seq,
                                  unsigned int count)
{
    unsigned int i;
    for (i = 0; i < count; i++) {
        int ret = regmap_write(map, seq[i].reg, seq[i].def);
        if (ret)
            return ret;
    }
    return 0;
}
static int gpiod_set_value_cansleep(int *gpio, int value)
{
    if (value && gpio == fail_gpio)
        return -5;
    *gpio = value;
    return 0;
}
static void usleep_range(unsigned int min, unsigned int max)
{
    assert(min <= max);
}
static void *bl_get_data(struct backlight_device *dev) { return dev->data; }
static unsigned int backlight_get_brightness(struct backlight_device *dev)
{
    return dev->level;
}
"""
suffix = r"""
int main(void)
{
    struct regmap primary = {0}, secondary = {0};
    int pins[4] = {0};
    struct gpio_descs enables = {4, {pins, pins + 1, pins + 2, pins + 3}};
    struct tb371fc_backlight bl = {&primary, &secondary, &enables, false};
    struct backlight_device backlight = {&bl, 129};

    assert(tb371fc_power_on(&bl, 0xda) == 0);
    assert(pins[0] && pins[1] && pins[2] && pins[3]);
    assert(primary.regs[0x02] == 0xda && secondary.regs[0x02] == 0xda);
    assert(primary.regs[0x09] == 0 && secondary.regs[0x09] == 0x9e);
    assert(primary.regs[0x08] == 0 && secondary.regs[0x08] == 0);
    assert(tb371fc_update_status(&backlight) == 0);
    assert(primary.regs[0x04] == 1 && secondary.regs[0x04] == 1);
    assert(primary.regs[0x05] == 16 && secondary.regs[0x05] == 16);
    assert(primary.regs[0x08] == 0x4f && secondary.regs[0x08] == 0x4f);

    fail_map = &secondary;
    assert(tb371fc_update_status(&backlight) == -5);
    assert(primary.regs[0x08] == 0 && secondary.regs[0x08] == 0);
    tb371fc_power_off(&bl);
    assert(secondary.regs[0x09] == 0x98);
    assert(!pins[0] && !pins[1] && !pins[2] && !pins[3]);

    bl.powered = false;
    fail_gpio = pins + 1;
    assert(tb371fc_power_on(&bl, 0xdb) == -5);
    assert(pins[0] && !pins[1] && !pins[2] && !pins[3]);
    tb371fc_power_off(&bl);
    assert(!pins[0] && !pins[1] && !pins[2] && !pins[3]);

    fail_gpio = NULL;
    fail_map = &primary;
    assert(tb371fc_power_on(&bl, 0xdb) == -5);
    tb371fc_power_off(&bl);
    assert(!pins[0] && !pins[1] && !pins[2] && !pins[3]);
    return 0;
}
"""
with tempfile.TemporaryDirectory(prefix="tb371fc-ktz-test-") as stage:
    src = Path(stage) / "test.c"
    target = Path(stage) / "test"
    constants = "\n".join(line for line in source.splitlines() if line.startswith("#define "))
    src.write_text(prefix + constants + "\n" + "\n\n".join(functions) + suffix)
    subprocess.run(["cc", "-std=c11", "-Werror", str(src), "-o", str(target)], check=True)
    subprocess.run([target], check=True)

print("PASS: board bias, mirrored four-sink brightness, second-chip failure, partial GPIO and register cleanup")
