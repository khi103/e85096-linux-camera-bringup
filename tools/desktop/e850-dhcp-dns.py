"""Prepare a private resolver for the authenticated WLAN's VPN service."""
import ipaddress
from pathlib import Path
import re
import subprocess
import sys
import time


def resolvers(lease):
    dns = re.findall(r'(?m)^DNS=(.*)$', lease)
    if len(dns) != 1:
        raise ValueError('missing DHCP DNS')
    ips = [ipaddress.IPv4Address(x) for x in dns[0].strip('"').split()]
    if not 1 <= len(ips) <= 3 or any(ip.is_unspecified or ip.is_loopback or ip.is_multicast
                                    or ip.is_link_local or ip.is_reserved for ip in ips):
        raise ValueError('invalid DNS')
    return ''.join('nameserver ' + str(ip) + '\n' for ip in ips) + 'options timeout:3 attempts:2\n'


def prepare(folder, seconds):
    end = time.monotonic() + seconds
    while True:
        try:
            index = int(Path('/sys/class/net/wlan0/ifindex').read_text())
            lease = Path('/run/systemd/netif/leases', str(index)).read_text()
            status = subprocess.run(['/usr/sbin/wpa_cli','-i','wlan0','status'],
                                    capture_output=True, text=True, timeout=3)
            if status.returncode or 'wpa_state=COMPLETED' not in status.stdout.splitlines():
                raise ValueError('WLAN not ready')
            data = resolvers(lease)
            break
        except (FileNotFoundError, ValueError):
            if time.monotonic() >= end:
                raise RuntimeError('authenticated DHCP unavailable') from None
            time.sleep(1)
    with (folder/'resolv.conf').open('x') as f:
        f.write(data)


if __name__ == '__main__':
    prepare(Path('/run/e850-remote-dns'), 90)
