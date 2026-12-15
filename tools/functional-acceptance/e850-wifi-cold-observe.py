#!/usr/bin/env python3
"""Read cold-start WLAN and DHCP evidence without changing target state."""

from datetime import datetime
import hashlib
import ipaddress
import json
from pathlib import Path
import re
import secrets
import shlex
import subprocess
import sys
import types
import zipfile


POWER = 'e850-wifi-cold-power-off.py'
POWER_SHA = '6254eabace918065e61edd378f5e1e9b1361226deca88bca151be35e6e9e79ba'
UUID = r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}'
LABELS = (
    r'ID=' + UUID + r'|UNIT=[0-3]:[a-z-]+:[a-z-]+|DRIVER=READY|DRIVER_STOP=[a-zA-Z0-9 ._/-]{1,100}'
    r'|STATE=[A-Z_]+|SEC=WPA2_EAP_CCMP|FREQ=[0-9]{4}|ADDR=[0-9.]{7,15}/[0-9]{1,2}'
    r'|TIME=(?:EAP|LINK|DHCP|USB):[0-9]+\.[0-9]+|NETWORK=EXPECTED|SSH=[a-z-]+'
)


def load():
    path = Path(__file__).resolve().with_name(POWER)
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != POWER_SHA:
        raise RuntimeError('Poweroff observer identity differs')
    module = types.ModuleType(path.stem)
    module.__file__ = str(path)
    exec(compile(raw, str(path), 'exec'), module.__dict__)
    return module.context()


def shutdown_evidence(path, digest):
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise RuntimeError('Orderly poweroff result SHA-256 differs')
    with zipfile.ZipFile(path) as archive:
        if archive.testzip() is not None or sorted(archive.namelist()) != ['summary.json', 'uart.log']:
            raise RuntimeError('Orderly poweroff result entries differ')
        result = json.loads(archive.read('summary.json'))
        uart = archive.read('uart.log')
    if (result.get('status') != 'ORDERLY_POWEROFF_OBSERVED' or
            result.get('pre_poweroff', {}).get('poweroff_requested') is not True or
            len(uart) != result.get('uart_bytes') or hashlib.sha256(uart).hexdigest() != result.get('uart_sha256') or
            b'reboot: Power down' not in uart):
        raise RuntimeError('Orderly poweroff evidence incomplete')


def commands(helper, port, token):
    events = (
        ('EAP', 'wpa_supplicant@wlan0.service', 'wlan0: CTRL-EVENT-EAP-SUCCESS'),
        ('LINK', 'wpa_supplicant@wlan0.service', 'wlan0: CTRL-EVENT-CONNECTED'),
        ('DHCP', 'systemd-networkd.service', 'wlan0: DHCPv4 address'),
        ('USB', None, 'USB_STATE=CONFIGURED'),
    )
    queries = [
        f'b=$(cat /proc/sys/kernel/random/boot_id) && test "$b" != {port.BOOT} && '
        f'test "$(uname -r)" = {port.RELEASE} && test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && '
        'test "$(cat /sys/devices/system/cpu/online)" = 0-7 && '
        'test "$(findmnt -rn -o SOURCE,FSTYPE /)" = "/dev/mmcblk0p24 ext4" && '
        f'''test "$(tr -d "\\n" </proc/cmdline | sha256sum | cut -d' ' -f1)" = {helper.CMDLINE} && '''
        'echo ID="$b"',
        'i=0; for u in e850-platform e850-wifi systemd-networkd wpa_supplicant@wlan0; do '
        'a=$(systemctl show --value -p ActiveState "$u.service") && '
        's=$(systemctl show --value -p SubState "$u.service") || exit 2; '
        'echo UNIT=$i:$a:$s; i=$((i+1)); done; '
        'test "$(systemctl is-enabled e850-wifi.service)" = enabled',
        "journalctl -b -u e850-wifi.service -o cat --no-pager -n 12 | "
        "sed -n -e 's/^WLAN_DRIVER_READY channel=1$/DRIVER=READY/p' -e 's/^WLAN_BOOT_STOP /DRIVER_STOP=/p'",
        r'''a=$(timeout 4 wpa_cli -p /run/wpa_supplicant -i wlan0 status) || exit 2; '''
        r'''printf '%s\n' "$a" | sed -n -e 's/^wpa_state=/STATE=/p' -e 's/^freq=/FREQ=/p'; '''
        r'''if printf '%s\n' "$a" | grep -Exq 'key_mgmt=(WPA2/IEEE 802\.1X/EAP|WPA2-EAP)' && '''
        r'''printf '%s\n' "$a" | grep -Fxq pairwise_cipher=CCMP; then echo SEC=WPA2_EAP_CCMP; fi''',
        r'''ip -o -4 addr show dev wlan0 scope global | awk '$0 ~ /(^| )dynamic( |$)/ { print "ADDR=" $4 }'; '''
        r'''if LC_ALL=C networkctl status --no-pager wlan0 | grep -Eq '''
        r''''Network File: /etc/systemd/network/20-wlan0\.network$'; then echo NETWORK=EXPECTED; fi; '''
        r'''echo SSH=$(systemctl show --value -p ActiveState ssh.service)''',
    ]
    for name, unit, pattern in events:
        selector = '-u ' + shlex.quote(unit) if unit else '-k'
        queries.append(f'journalctl --no-pager -b {selector} -o short-monotonic -g {shlex.quote(pattern)} | '
                       r"sed -nE 's/^\[ *([0-9]+\.[0-9]+)\].*/TIME=" + name + r":\1/p' | head -n 6")
    marks = [f'WIFI_CHECK_{token}_{i}' for i in range(len(queries))]
    lines = [f"( {query} ); printf '\\n%s %s\\n' {mark} \"$?\"" for query, mark in zip(queries, marks, strict=True)]
    if max(len(line.encode('ascii')) for line in lines) > 1000:
        raise RuntimeError('Wi-Fi observation canonical-line length guard')
    return lines, marks


def observe(helper, preflight, port, token):
    lines, marks = commands(helper, port, token)
    guard = "        if(!$rc.Success -or $rc.Groups[1].Value -ne '0'){throw [IO.InvalidDataException]::new()}"
    fields = ("        foreach($line in ($reply -split \"`n\")){\n"
              f"            if($line -cmatch '^(?:{LABELS})$'){{[Console]::WriteLine($line)}}\n"
              "        }\n")
    if preflight.QUERY.count(guard) != 1:
        raise RuntimeError('Read-only PowerShell query boundary differs')
    # Collect later read-only event evidence even when the live WLAN socket is absent.
    exceptions = "        if($i -eq 3 -and $rc.Success){continue}\n"
    preflight.QUERY = preflight.QUERY.replace(guard, fields + exceptions + guard)
    helper.commands = lambda *args: (lines, marks)
    return helper.invoke(preflight, port, token, post=True)


def parse(preflight, rc, stdout, count):
    result = preflight.parse(rc, stdout, count)
    result['status'] = 'COLD_OBSERVATION_STOP'
    lines = stdout.decode('ascii', errors='replace').splitlines()
    fields = [line for line in lines if re.fullmatch(r'(?:' + LABELS + ')', line)]
    raw_ips = [line[5:] for line in fields if line.startswith('ADDR=')]
    result['observations'] = [line for line in fields if not line.startswith(('ADDR=', 'ID='))]
    ids = [line[3:] for line in fields if line.startswith('ID=')]
    if len(ids) == 1:
        result['boot_sha256'] = hashlib.sha256(ids[0].encode()).hexdigest()
    if rc != 0 or lines.count('PHASE=COMPLETE') != 1 or len(ids) != 1:
        return result
    if result['steps'] != [(i, 0) for i in range(count)]:
        result['status'] = 'WLAN_NOT_READY'
        return result
    required = {'UNIT=0:active:exited', 'UNIT=1:active:exited', 'UNIT=2:active:running',
                'UNIT=3:active:running', 'DRIVER=READY', 'STATE=COMPLETED', 'SEC=WPA2_EAP_CCMP',
                'FREQ=2412', 'NETWORK=EXPECTED'}
    if not all(fields.count(field) == 1 for field in required) or len(raw_ips) != 1:
        result['status'] = 'WLAN_NOT_READY'
        return result
    address = ipaddress.IPv4Interface(raw_ips[0])
    if address.ip.is_link_local or address.ip.is_loopback or address.ip.is_multicast or address.ip.is_unspecified:
        return result
    result['ipv4'] = str(address)
    times = {name: sorted(float(row.split(':', 1)[1]) for row in fields if row.startswith('TIME=' + name + ':'))
             for name in ('EAP', 'LINK', 'DHCP', 'USB')}
    boot_dhcp = next((d for d in times['DHCP']
                      if any(e <= link <= d for e in times['EAP'] for link in times['LINK'])), None)
    result['dhcp_before_first_usb_configured'] = (
        None if boot_dhcp is None or not times['USB'] else boot_dhcp < times['USB'][0])
    result['status'] = 'WLAN_DHCP_OBSERVED' if boot_dhcp is not None else 'WLAN_JOURNAL_TIMING_INCOMPLETE'
    return result


def main():
    if (len(sys.argv) != 4 or sys.argv[1] != '--observe' or
            not re.fullmatch(r'e850-wifi-cold-power-off-[0-9]{8}-[0-9]{6}-[0-9a-f]{12}\.zip', sys.argv[2]) or
            not re.fullmatch(r'[0-9a-f]{64}', sys.argv[3])):
        raise SystemExit('Usage: e850-wifi-cold-observe.py --observe POWEROFF_ZIP SHA256')
    helper, preflight, port = load()
    shutdown_evidence(port.PUBLIC / sys.argv[2], sys.argv[3])
    token = secrets.token_hex(6)
    try:
        rc, out, count = observe(helper, preflight, port, token)
        result = parse(preflight, rc, out, count)
    except (OSError, subprocess.SubprocessError, ValueError) as exc:
        result = {'status': 'COLD_OBSERVATION_STOP', 'failure': type(exc).__name__}
    name = 'e850-wifi-cold-observe-' + datetime.now().strftime('%Y%m%d-%H%M%S') + '-' + token + '.zip'
    public_summary = {key: value for key, value in result.items() if key != 'ipv4'}
    with zipfile.ZipFile(port.PUBLIC / name, 'x', zipfile.ZIP_DEFLATED) as archive:
        archive.writestr('summary.json', json.dumps(result, indent=2) + '\n')
    print(json.dumps(public_summary, indent=2), flush=True)
    print('RESULT', port.PUBLIC / name)
    return 0 if result['status'] == 'WLAN_DHCP_OBSERVED' else 1


if __name__ == '__main__':
    raise SystemExit(main())
