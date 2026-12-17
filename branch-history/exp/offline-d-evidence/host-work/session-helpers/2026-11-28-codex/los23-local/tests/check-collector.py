#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
"""Static checks for los23-evidence-collect.py before anything touches hardware.

Checks: syntax, unused imports, duplicate argparse destinations, a --help text
for every option, no tab or trailing-whitespace noise, and the sha256 of the
collector and of the preserved 076 replay.  No device command is issued.

Run:  python tests/check-collector.py
"""

import argparse
import ast
import hashlib
import importlib.util
import py_compile
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOCAL = HERE.parent
SCRIPT = LOCAL / 'los23-evidence-collect.py'
REPLAY_076 = LOCAL / 'los23-evidence-076-pretimeout-replay.json'


def sha256(path):
    return hashlib.file_digest(path.open('rb'), 'sha256').hexdigest()


def load_module():
    spec = importlib.util.spec_from_file_location(
        'los23_evidence_collect_static', SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    problems = []
    source = SCRIPT.read_text(encoding='utf-8')
    tree = ast.parse(source, filename=str(SCRIPT))
    py_compile.compile(str(SCRIPT), doraise=True)
    print(f'[ok] syntax: {SCRIPT.name} parses and compiles')

    imported = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imported[(alias.asname or alias.name).split('.')[0]] = node.lineno
        elif isinstance(node, ast.ImportFrom):
            for alias in node.names:
                imported[alias.asname or alias.name] = node.lineno
    used = {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute):
            base = node
            while isinstance(base, ast.Attribute):
                base = base.value
            if isinstance(base, ast.Name):
                used.add(base.id)
    unused = sorted(name for name in imported if name not in used)
    if unused:
        problems.extend(f'unused import {name} (line {imported[name]})'
                        for name in unused)
    else:
        print(f'[ok] imports: {len(imported)} imported names, none unused')

    dirty = [index for index, line in enumerate(source.splitlines(), 1)
             if line != line.rstrip() or '\t' in line]
    if dirty:
        problems.append(f'trailing whitespace or tab on lines {dirty[:10]}')
    else:
        print('[ok] whitespace: no tabs, no trailing spaces')

    module = load_module()
    parser = module.build_parser()
    options = [action for action in parser._actions
               if action.dest not in ('help',)]
    dests = {}
    for action in options:
        dests.setdefault(action.dest, []).append(action)
        if not action.help:
            problems.append(f'argparse option {action.dest} has no help text')
    duplicates = {dest: actions for dest, actions in dests.items()
                  if len(actions) > 1}
    if duplicates:
        problems.append(f'duplicate argparse dests: {sorted(duplicates)}')
    else:
        print(f'[ok] argparse: {len(options)} options, unique dests, all documented')

    names = set()
    for action in options:
        names.update(action.option_strings)
    for required in ('--seconds', '--post-loss-seconds', '--usb-interval',
                     '--console-port', '--adb-serial', '--simulate',
                     '--self-test', '--out', '--serial', '--cdc-com',
                     '--usb-poll-ms', '--duration-sec', '--handshake',
                     '--handshake-timeout'):
        if required not in names:
            problems.append(f'missing documented option {required}')
    positional = [action for action in options if not action.option_strings]
    if len(positional) != 1:
        problems.append(f'expected exactly one positional, got {len(positional)}')
    else:
        print(f'[ok] output directory is positional: {positional[0].dest!r}')

    # The names quoted in the round-1 handoff must parse to the same behaviour.
    handoff = module.normalize(parser, parser.parse_args([
        '--adb', 'D:/TB371FC/platform-tools/adb.exe', '--serial', 'HA1W0JA3',
        '--cdc-com', 'COM7', '--usb-poll-ms', '300', '--duration-sec', '600',
        '--post-loss-seconds', '60', '--out', 'D:/capture/test-079']))
    assert handoff.usb_interval == 0.3 and handoff.seconds == 600.0
    print('[ok] legacy handoff spelling parses (--serial/--cdc-com/'
          '--usb-poll-ms/--duration-sec/--out)')

    # Round 3 guards: keep the fixed defects fixed.
    def function(name):
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef) and node.name == name:
                return node
        return None

    def sets_failure_counter_to_zero(node):
        for child in ast.walk(node or ast.Pass()):
            if isinstance(child, ast.Assign) and isinstance(child.value, ast.Constant) \
                    and child.value.value == 0:
                for target in child.targets:
                    if isinstance(target, ast.Attribute) and \
                            target.attr == 'adb_consecutive_failures':
                        return True
        return False

    if sets_failure_counter_to_zero(function('note_adb')):
        problems.append('note_adb clears adb_consecutive_failures again')
    elif not sets_failure_counter_to_zero(function('note_snapshot')):
        problems.append('note_snapshot no longer clears the failure counter')
    else:
        print('[ok] adb failure streak is reset only by a completed snapshot')

    probe = function('probe_adb_ports')
    if probe is None or any(isinstance(node, ast.Break) for node in ast.walk(probe)):
        problems.append('probe_adb_ports may stop before every port was probed')
    else:
        print('[ok] probe_adb_ports queries every port (no early break)')

    loop = function('_adb_loop')
    loop_calls = {node.func.id for node in ast.walk(loop or ast.Pass())
                  if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)}
    if not {'probe_adb_ports', 'select_adb_target'} <= loop_calls:
        problems.append('_adb_loop does not use the multi-port probe helpers')
    elif 'choose_device' in loop_calls:
        problems.append('_adb_loop still uses the single-port device picker')
    else:
        print('[ok] _adb_loop probes all ports and selects across them')

    ports_fn = function('serial_ports')
    if ports_fn is None or not ast.get_docstring(ports_fn) or \
            'None' not in ast.get_docstring(ports_fn):
        problems.append('serial_ports does not document the three-state return')
    elif not any(isinstance(node, ast.Return) and
                 isinstance(node.value, ast.Constant) and node.value.value is None
                 for node in ast.walk(ports_fn)):
        problems.append('serial_ports never returns None for a failed enumeration')
    else:
        print('[ok] serial_ports returns list / [] / None and says so')

    update_fn = function('update')
    if update_fn is None or not any(
            isinstance(node, ast.If) and isinstance(node.test, ast.Compare) and
            any(isinstance(part, ast.Constant) and part.value is None
                for part in node.test.comparators)
            for node in ast.walk(update_fn)):
        problems.append('CdcState.update has no "ports is None" guard')
    else:
        print('[ok] CdcState.update keeps the port on a failed enumeration')

    # Round 3.5: the handshake constants must match the device-side script.
    device_script = LOCAL.parents[3] / 'scripts' / 'tb371fc-r108-source-handoff.sh'
    if module.HANDSHAKE_TRIGGER != b'TB371FC-LINUX618\n':
        problems.append('HANDSHAKE_TRIGGER is not the LF terminated token')
    elif module.HANDSHAKE_READY != '6.18 handoff ready: waiting for one host trigger':
        problems.append('HANDSHAKE_READY does not match the device report line')
    elif device_script.is_file() and (
            'TB371FC-LINUX618' not in device_script.read_text(encoding='utf-8')
            or '6.18 handoff ready: waiting for one host trigger'
            not in device_script.read_text(encoding='utf-8')):
        problems.append('the handshake constants disagree with '
                        f'{device_script.name}')
    else:
        print('[ok] handshake trigger and ready marker match the device script')

    # Round 3.6: the USB inventory must have a PnP fallback and the run must
    # be able to prove that data arrived.
    if function('pnp_inventory') is None or not getattr(module, 'PNP_SENTINEL', None):
        problems.append('no Get-CimInstance fallback for the USB inventory')
    elif 'pnp_inventory' not in {node.func.id for node in ast.walk(function('usb_loop'))
                                 if isinstance(node, ast.Call) and
                                 isinstance(node.func, ast.Name)}:
        problems.append('usb_loop never uses the PnP fallback')
    elif function('progress') is None or function('channel_counters') is None:
        problems.append('no per-channel progress counters')
    else:
        print('[ok] USB backend has a PnP fallback and channels report growth')

    print(f'[sha256] {SCRIPT.name} {sha256(SCRIPT)}')
    if REPLAY_076.is_file():
        print(f'[sha256] {REPLAY_076.name} {sha256(REPLAY_076)}')
    else:
        problems.append(f'missing preserved replay {REPLAY_076.name}')

    if problems:
        print('STATIC CHECK FAILED')
        for problem in problems:
            print(f'  - {problem}')
        return 1
    print('STATIC CHECK PASSED')
    return 0


if __name__ == '__main__':
    sys.exit(main())
