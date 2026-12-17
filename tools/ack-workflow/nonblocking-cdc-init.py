#!/usr/bin/env python3
"""Move host-dependent early CDC collection off the ordinary UFS boot path."""

import argparse
from pathlib import Path
from textwrap import indent


WAIT_BEGIN = '\nremaining=35\nwhile [ "$remaining" -gt 0 ]; do\n'
NEXT_FUNCTION = '\ntb371fc_cpufreq_probe() {\n'
HOST_FAILURE = '[ "$remaining" -gt 0 ] || abort_transfer "CDC capture unavailable"'
RAW_FAILURE = "|| stop 'CDC raw mode failed'"
RELAY_LAUNCH = '/bin/tb371fc-android-guard relay &\nrelay_pid=$!\n'
RELAY_FAILURE = "[ -e /dev/tb371fc-relay-ready ] || stop 'CDC relay did not start'"
EARLY_BIND = 'write_attribute "$gadget/UDC" "${udc##*/}"\n'
BOUND_LOG = 'log "CDC ACM bound to ${udc##*/}"'


def update_init(text, bind_in_android=False):
    if text.count(WAIT_BEGIN) != 1 or text.count(NEXT_FUNCTION) != 1:
        raise ValueError("expected the host wait and CPU probe from the ordinary boot baseline")
    before, rest = text.split(WAIT_BEGIN, 1)
    cdc, after = rest.split(NEXT_FUNCTION, 1)
    cdc = WAIT_BEGIN.lstrip('\n') + cdc
    if cdc.count(RELAY_LAUNCH) != 1:
        raise ValueError("expected one diagnostic CDC relay")
    setup, ready_check = cdc.split(RELAY_LAUNCH, 1)
    if (setup.count(HOST_FAILURE) != 1 or setup.count(RAW_FAILURE) != 1 or
            ready_check.count(RELAY_FAILURE) != 1):
        raise ValueError("unexpected CDC failure handling")

    setup = setup.replace(HOST_FAILURE,
                          '[ "$remaining" -gt 0 ] || { log "CDC host absent; continuing native UFS boot"; exit 0; }')
    setup = setup.replace(RAW_FAILURE, "|| { log 'CDC raw mode failed'; exit 0; }")
    background = indent(setup + 'exec /bin/tb371fc-android-guard relay\n', '    ')
    if bind_in_android:
        if before.count(EARLY_BIND) != 1 or before.count(BOUND_LOG) != 1:
            raise ValueError("expected one early UDC binding and its log message")
        before = before.replace(EARLY_BIND, '# Leave UDC unbound until Android FunctionFS is ready.\n')
        before = before.replace(BOUND_LOG, 'log "CDC ACM staged for Android FunctionFS"')
    return (before + '\n# CDC capture is diagnostic and never gates native UFS boot.\n(\n' +
            background + ') &\n' + NEXT_FUNCTION + after)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--bind-in-android', action='store_true',
                        help='leave the gadget unbound for the Android FunctionFS configuration')
    args = parser.parse_args()
    try:
        result = update_init(args.source.read_text(encoding='ascii'), args.bind_in_android)
        with args.output.open('x', encoding='ascii', newline='\n') as stream:
            stream.write(result)
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == '__main__':
    main()
