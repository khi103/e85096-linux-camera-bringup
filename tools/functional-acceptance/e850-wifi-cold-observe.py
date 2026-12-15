#!/usr/bin/env python3
"""Read cold-start WLAN and DHCP evidence without changing target state."""

from datetime import datetime
import base64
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
    return exchange(helper, preflight, port, token, lines, marks, LABELS, optional_index=3)


def exchange(helper, preflight, port, token, lines, marks, labels, optional_index=None):
    guard = "        if(!$rc.Success -or $rc.Groups[1].Value -ne '0'){throw [IO.InvalidDataException]::new()}"
    fields = ("        foreach($line in ($reply -split \"`n\")){\n"
              f"            if($line -cmatch '^(?:{labels})$'){{[Console]::WriteLine($line)}}\n"
              "        }\n")
    original = preflight.QUERY
    if original.count(guard) != 1:
        raise RuntimeError('Read-only PowerShell query boundary differs')
    skip = '' if optional_index is None else f"        if($i -eq {optional_index} -and $rc.Success){{continue}}\n"
    saved_commands = helper.commands
    try:
        preflight.QUERY = original.replace(guard, fields + skip + guard)
        helper.commands = lambda *args: (lines, marks)
        return helper.invoke(preflight, port, token, post=True)
    finally:
        preflight.QUERY = original
        helper.commands = saved_commands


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
    required = {'UNIT=2:active:running', 'UNIT=3:active:running', 'STATE=COMPLETED',
                'SEC=WPA2_EAP_CCMP', 'NETWORK=EXPECTED'}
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
    startup = {'UNIT=0:active:exited', 'UNIT=1:active:exited', 'DRIVER=READY', 'FREQ=2412'}
    result['boot_service_observed'] = all(fields.count(field) == 1 for field in startup)
    if boot_dhcp is None:
        result['status'] = 'WLAN_JOURNAL_TIMING_INCOMPLETE'
    elif result['boot_service_observed']:
        result['status'] = 'WLAN_DHCP_OBSERVED'
    else:
        result['status'] = 'CURRENT_WLAN_DHCP_OBSERVED'
    return result


def check_wired_route(helper, preflight, port, token, result, probe=False):
    script = r'''
$ErrorActionPreference='Stop'
$e850Routes=@(Find-NetRoute -RemoteIPAddress ([Console]::ReadLine()))
$e850Addresses=@($e850Routes | Where-Object {$_.IPAddress})
$e850Selected=@($e850Routes | Where-Object {$_.DestinationPrefix})
if($e850Addresses.Count -ne 1 -or $e850Selected.Count -ne 1){exit 4}
$e850Index=$e850Addresses[0].InterfaceIndex
if($e850Selected[0].InterfaceIndex -ne $e850Index){exit 4}
$e850Adapters=@(Get-NetAdapter -Physical | Where-Object {$_.ifIndex -eq $e850Index -and $_.Status -eq 'Up' -and $_.MediaType -eq '802.3'})
if($e850Adapters.Count -ne 1){exit 5}
[Console]::WriteLine($e850Addresses[0].IPAddress)
'''
    interface = ipaddress.IPv4Interface(result['ipv4'])
    address = interface.ip
    encoded = base64.b64encode(script.encode('utf-16-le')).decode('ascii')
    proc = subprocess.run([port.POWERSHELL, '-NoProfile', '-NonInteractive', '-EncodedCommand', encoded],
                          input=(str(address) + '\n').encode(), capture_output=True, timeout=20)
    if proc.returncode:
        return {'pc_route': {4: 'NO_UNIQUE_ROUTE', 5: 'NON_WIRED'}.get(proc.returncode, 'QUERY_FAILED')}
    peer = ipaddress.IPv4Address(proc.stdout.strip().decode('ascii'))
    if peer == address or peer.is_loopback or peer.is_link_local or peer.is_unspecified:
        return {'pc_route': 'INVALID_PEER'}
    boot = result['boot_sha256']
    marker = f'WIFI_CHECK_{token}_0'
    query = (fr"""test "$(tr -d '\n' </proc/sys/kernel/random/boot_id | sha256sum | cut -d' ' -f1)" = {boot} || exit 2; """
             f'a=$(ip -4 route get {peer} from {address} 2>/dev/null) || {{ echo RETURN_ROUTE=MISSING; '
             '''i=$(cat /sys/class/net/wlan0/ifindex) && '''
             r'''sed -nE 's/^ROUTER="?([0-9. ]+)"?$/DHCP_ROUTER=\1/p' "/run/systemd/netif/leases/$i"; exit 0; }; '''
             '''case " $a " in *" dev wlan0 "*) echo RETURN_ROUTE=WLAN;; *) echo RETURN_ROUTE=OTHER_INTERFACE;; esac''')
    wire = f"( {query} ); printf '\\n%s %s\\n' {marker} \"$?\""
    if not re.fullmatch(r'[0-9a-f]{64}', boot) or len(wire.encode('ascii')) > 1000:
        raise RuntimeError('Wired route query guard')
    route_label = r'RETURN_ROUTE=(?:MISSING|WLAN|OTHER_INTERFACE)'
    gateway_label = r'DHCP_ROUTER=[0-9. ]{7,64}'
    labels = route_label + '|' + gateway_label
    rc, out, count = exchange(helper, preflight, port, token, [wire], [marker], labels)
    hold = preflight.parse(rc, out, count)
    rows = out.decode('ascii', errors='replace').splitlines()
    routes = [line.split('=', 1)[1] for line in rows if re.fullmatch(route_label, line)]
    result = {'pc_route': 'WIRED', 'board_return': routes[0] if rc == 0 and len(routes) == 1 and
              hold['steps'] == [(0, 0)] else 'QUERY_FAILED'}
    if result['board_return'] == 'MISSING':
        gateways = [ipaddress.IPv4Address(value) for line in rows if re.fullmatch(gateway_label, line)
                    for value in line.split('=', 1)[1].split()]
        on_link = sorted({gateway for gateway in gateways if gateway in interface.network and
                          gateway not in (address, interface.network.network_address, interface.network.broadcast_address)})
        result['dhcp_router'] = 'UNIQUE_ON_LINK' if len(on_link) == 1 else 'UNAVAILABLE_OR_AMBIGUOUS'
        if probe and len(on_link) == 1:
            result.update(probe_wired_peer(helper, preflight, port, token, boot, peer, address, on_link[0]))
    return result


def probe_wired_peer(helper, preflight, port, token, boot, peer, address, gateway):
    marker = f'WIFI_CHECK_{token}_0'
    query = (fr"""test "$(tr -d '\n' </proc/sys/kernel/random/boot_id | sha256sum | cut -d' ' -f1)" = {boot} || exit 2; """
             f'p={peer}; a={address}; g={gateway}; '
             'test "$(id -u)" = 0 && command -v ping >/dev/null && ! ip -4 route get "$p" from "$a" >/dev/null 2>&1 || exit 3; '
             'cleanup() { ip -4 route del "$p/32" via "$g" dev wlan0 proto static; }; '
             'ip -4 route add "$p/32" via "$g" dev wlan0 proto static || exit 4; '
             'trap cleanup EXIT; trap "exit 7" HUP INT TERM; '
             'if timeout 5 ping -n -4 -q -I "$a" -c 2 -W 1 "$p" >/dev/null 2>&1; then echo PEER_PROBE=REPLY; '
             'else echo PEER_PROBE=NO_REPLY; fi; '
             'cleanup || exit 5; trap - EXIT; '
             'if ip -4 route get "$p" from "$a" >/dev/null 2>&1; then exit 6; fi; echo PEER_ROUTE=REMOVED')
    wire = f"( {query} ); printf '\\n%s %s\\n' {marker} \"$?\""
    if len(wire.encode('ascii')) > 1000:
        raise RuntimeError('Wired probe command length guard')
    rc, out, count = exchange(helper, preflight, port, token, [wire], [marker],
                              r'PEER_PROBE=(?:REPLY|NO_REPLY)|PEER_ROUTE=REMOVED')
    hold = preflight.parse(rc, out, count)
    rows = out.decode('ascii', errors='replace').splitlines()
    if rc == 0 and hold['steps'] == [(0, 0)] and rows.count('PEER_ROUTE=REMOVED') == 1:
        probe = [row.split('=', 1)[1] for row in rows if re.fullmatch(r'PEER_PROBE=(?:REPLY|NO_REPLY)', row)]
        if len(probe) == 1:
            return {'peer_probe': probe[0], 'temporary_route': 'REMOVED'}
    return {'peer_probe': 'STOP', 'temporary_route': 'VERIFY_STATE', 'steps': hold['steps']}


def main():
    if (len(sys.argv) != 4 or sys.argv[1] not in ('--observe', '--route-existing', '--probe-wired') or
            not re.fullmatch(r'e850-wifi-cold-(?:power-off|observe)-[0-9]{8}-[0-9]{6}-[0-9a-f]{12}\.zip', sys.argv[2]) or
            not re.fullmatch(r'[0-9a-f]{64}', sys.argv[3])):
        raise SystemExit('Usage: e850-wifi-cold-observe.py --observe POWEROFF_ZIP SHA256 | --route-existing OBS_ZIP SHA256 | --probe-wired OBS_ZIP SHA256')
    helper, preflight, port = load()
    evidence = port.PUBLIC / sys.argv[2]
    route_existing = sys.argv[1] in ('--route-existing', '--probe-wired')
    if route_existing:
        if hashlib.sha256(evidence.read_bytes()).hexdigest() != sys.argv[3]:
            raise RuntimeError('WLAN observation ZIP hash differs')
        with zipfile.ZipFile(evidence) as archive:
            previous = json.loads(archive.read('summary.json'))
            if archive.testzip() is not None or previous['status'] not in ('CURRENT_WLAN_DHCP_OBSERVED', 'WLAN_DHCP_OBSERVED'):
                raise RuntimeError('WLAN observation is not valid route input')
            if sys.argv[1] == '--probe-wired' and previous.get('routing') != {
                    'pc_route': 'WIRED', 'board_return': 'MISSING', 'dhcp_router': 'UNIQUE_ON_LINK'}:
                raise RuntimeError('Wired peer route evidence differs')
    else:
        shutdown_evidence(evidence, sys.argv[3])
    token = secrets.token_hex(6)
    try:
        if route_existing:
            result = previous
            result['route_evidence_source'] = evidence.name
        else:
            rc, out, count = observe(helper, preflight, port, token)
            result = parse(preflight, rc, out, count)
        if result['status'] in ('CURRENT_WLAN_DHCP_OBSERVED', 'WLAN_DHCP_OBSERVED'):
            try:
                result['routing'] = check_wired_route(helper, preflight, port, token, result,
                                                      probe=sys.argv[1] == '--probe-wired')
            except (OSError, subprocess.SubprocessError, ValueError, RuntimeError) as exc:
                result['routing'] = {'status': 'QUERY_FAILED', 'error': type(exc).__name__}
    except (OSError, subprocess.SubprocessError, ValueError) as exc:
        result = {'status': 'COLD_OBSERVATION_STOP', 'failure': type(exc).__name__}
    name = 'e850-wifi-cold-observe-' + datetime.now().strftime('%Y%m%d-%H%M%S') + '-' + token + '.zip'
    public_summary = {key: value for key, value in result.items() if key != 'ipv4'}
    with zipfile.ZipFile(port.PUBLIC / name, 'x', zipfile.ZIP_DEFLATED) as archive:
        archive.writestr('summary.json', json.dumps(result, indent=2) + '\n')
    print(json.dumps(public_summary, indent=2), flush=True)
    print('RESULT', port.PUBLIC / name)
    return 0 if result['status'] in ('CURRENT_WLAN_DHCP_OBSERVED', 'WLAN_DHCP_OBSERVED') else 1


if __name__ == '__main__':
    raise SystemExit(main())
