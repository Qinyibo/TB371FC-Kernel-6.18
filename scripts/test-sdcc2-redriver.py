#!/usr/bin/env python3
"""Test the MSM SDHCI bus power block with host-side mock callbacks."""

from argparse import ArgumentParser
from pathlib import Path
import subprocess
import tempfile


parser = ArgumentParser(description=__doc__)
parser.add_argument('driver', type=Path, help='patched drivers/mmc/host/sdhci-msm.c')
parser.add_argument('--cc', default='cc', help='host C compiler executable')
args = parser.parse_args()
driver = args.driver.read_text(encoding='utf-8')
handler = driver[driver.index('static void sdhci_msm_handle_pwr_irq('):]
start = handler.index('\tif (pwr_state) {')
balance, end = 0, None
for i in range(handler.index('{', start), len(handler)):
    balance += (handler[i] == '{') - (handler[i] == '}')
    if not balance:
        end = i + 1
        break
assert end is not None
power = handler[start:end]

program = r'''
#include <assert.h>
#include <stdbool.h>
#include <stdio.h>
#include <string.h>

enum { REQ_BUS_ON = 1, REQ_BUS_OFF = 2,
       CORE_PWRCTL_BUS_SUCCESS = 4, CORE_PWRCTL_BUS_FAIL = 8 };
struct test_host { void *redriver_power_gpio; };
static char trace[8];
static unsigned int used;
static char fail_action;

static int action(char label)
{
    assert(used < sizeof(trace) - 1);
    trace[used++] = label;
    return label == fail_action ? -1 : 0;
}

static int gpiod_set_value_cansleep(void *gpio, bool on)
{
    return gpio ? action(on ? '1' : '0') : 0;
}

#define sdhci_msm_set_vmmc(a, b, on) action((on) ? 'V' : 'v')
#define sdhci_msm_set_vqmmc(a, b, on) action((on) ? 'Q' : 'q')
#define sdhci_msm_set_pincfg(a, on) action((on) ? 'P' : 'p')

static int run_case(bool has_gpio, unsigned int pwr_state)
{
    struct test_host obj = { .redriver_power_gpio = has_gpio ? &obj : NULL };
    struct test_host *msm_host = &obj;
    unsigned int irq_ack = 0;
    int ret;
    %(power)s
    return irq_ack;
}

static void verify(bool has_gpio, unsigned int state, char fail,
                   const char *expected_trace, int expected_ack)
{
    memset(trace, 0, sizeof(trace));
    used = 0;
    fail_action = fail;
    assert(run_case(has_gpio, state) == expected_ack);
    assert(!strcmp(trace, expected_trace));
}

int main(void)
{
    verify(false, REQ_BUS_ON, 0, "VQP", CORE_PWRCTL_BUS_SUCCESS);
    verify(false, REQ_BUS_OFF, 0, "vqp", CORE_PWRCTL_BUS_SUCCESS);
    verify(true, REQ_BUS_ON, 0, "1VQP", CORE_PWRCTL_BUS_SUCCESS);
    verify(true, REQ_BUS_OFF, 0, "0vqp", CORE_PWRCTL_BUS_SUCCESS);
    verify(true, REQ_BUS_ON, '1', "10", CORE_PWRCTL_BUS_FAIL);
    verify(true, REQ_BUS_ON, 'V', "1V0", CORE_PWRCTL_BUS_FAIL);
    verify(true, REQ_BUS_ON, 'Q', "1VQ0", CORE_PWRCTL_BUS_FAIL);
    verify(true, REQ_BUS_ON, 'P', "1VQP0", CORE_PWRCTL_BUS_FAIL);
    verify(true, REQ_BUS_OFF, '0', "0", CORE_PWRCTL_BUS_FAIL);
    puts("PASS: 9 mock IRQ power sequences using the patched driver's source block");
}
''' % {'power': power}

with tempfile.TemporaryDirectory(prefix='tb371fc-sd-seq-') as scratch:
    src = Path(scratch) / 'sequence.c'
    exe = Path(scratch) / 'sequence'
    src.write_text(program)
    subprocess.run([args.cc, '-std=c99', '-Wall', '-Wextra', '-Werror', src, '-o', exe], check=True)
    subprocess.run([exe], check=True)
