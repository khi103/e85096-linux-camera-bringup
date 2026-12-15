"""Constrain new inbound Tailscale traffic to the enrolled PC and SSH port."""
from pathlib import Path
import ipaddress
import json
import subprocess
import time

ROOT = Path('/opt/e850-remote')


def address(value):
    ip = ipaddress.IPv4Address(value)
    if ip not in ipaddress.ip_network('100.64.0.0/10'):
        raise ValueError('not a Tailscale IPv4 address')
    return str(ip)


def restrict(binary, suffix):
    # Leave existing firewall chains and local network interfaces unchanged.
    cmd = [str(ROOT/'usr/sbin'/binary), '-w', '3']
    args = ['-i', 'tailscale0', *suffix, '-j', 'DROP']
    check = cmd + ['-C', 'INPUT', *args]
    if subprocess.run(check, capture_output=True, timeout=5).returncode == 1:
        subprocess.run(cmd+['-I', 'INPUT', '1', *args], check=True, timeout=5)
    subprocess.run(check, check=True, timeout=5)


def main():
    local, peer = map(address, (ROOT/'access-pair').read_text().split())
    end = time.monotonic()+100
    while True:
        status = json.loads(subprocess.check_output([ROOT/'tailscale','status','--json'],timeout=4))
        if status.get('BackendState') == 'Running' and local in (status.get('TailscaleIPs') or []):
            break
        if time.monotonic() > end:
            raise RuntimeError('registered Tailscale IPv4 unavailable')
        time.sleep(2)
    restrict('ip6tables', [])
    restrict('iptables', ['!', '-s', peer])
    restrict('iptables', ['!', '-p', 'tcp'])
    restrict('iptables', ['-p', 'tcp', '!', '--dport', '2222'])


if __name__ == '__main__':
    main()
