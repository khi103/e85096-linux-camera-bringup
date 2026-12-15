#!/usr/bin/env python3
"""Read the saved Wi-Fi prerequisites on the confirmed fresh Debian boot."""

import hashlib
import json
from pathlib import Path
import re
import sys
import types
import zipfile


BASE = 'e850-wifi-boot-readiness.py'
BASE_SHA = 'c140e1ffc947c26f88170ffdbac9725ae20ea309bf05c2555b5f8ca91cd4963a'
FRESH = 'e850-wifi-fresh-boot-evidence-20261215-122751-2f8a96c9ff7e.zip'
FRESH_SHA = 'da26e0446fbb0161d20fe0a9b4e837c5ee5ba86923b8b011c8b1520b9bab8238'
EXTRA = (
    'c=$(systemctl show -p ActiveState --value e850-platform.service) || exit 2; '
    'r=$(systemctl show -p Result --value e850-platform.service) || exit 2; '
    'echo CORE="$c:$r"; '
    'test "$(systemctl show -p DropInPaths --value e850-wifi.service)" = "" && '
    'test "$(systemctl show -p DropInPaths --value wpa_supplicant@wlan0.service)" = "" || exit 3; '
    'u=$(systemctl show -p ExecStart --value wpa_supplicant@wlan0.service) || exit 2; '
    "case \"$u\" in *'/wpa_supplicant'*'wpa_supplicant-wlan0.conf'*'-iwlan0'*|"
    "*'/wpa_supplicant'*'wpa_supplicant-wlan0.conf'*'-i wlan0'*) echo WPA_TEMPLATE=MATCH;; "
    "*) echo WPA_TEMPLATE=REVIEW;; esac; "
    'for n in NetworkManager.service iwd.service connman.service; do '
    'if systemctl -q is-active "$n"; then echo MANAGER_CONFLICT=YES; exit 4; fi; done; '
    'echo MANAGER_CONFLICT=NO'
)


def load_review():
    path = Path(__file__).resolve().with_name(BASE)
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != BASE_SHA:
        raise RuntimeError('Wi-Fi readiness helper SHA-256 differs')
    code = data.decode('utf-8')
    for old, new in (("name = 'e850-wifi-boot-readiness-'", "name = 'e850-wifi-activation-review-'"),
                     ("return 0 if result['status'] == 'READINESS_COLLECTED' else 1",
                      "return 0 if result['status'] == 'WLAN_ACTIVATION_REVIEW_PASS' else 1")):
        if code.count(old) != 1:
            raise RuntimeError('Result archive or exit status anchor differs')
        code = code.replace(old, new)
    mod = types.ModuleType('e850_wifi_boot_readiness')
    mod.__file__ = str(path)
    exec(compile(code, str(path), 'exec'), mod.__dict__)
    base_load, base_commands, base_parse = mod.load, mod.commands, mod.parse
    base_metadata = mod.METADATA

    def load():
        preflight, port = base_load()
        evidence = port.PUBLIC / FRESH
        if hashlib.sha256(evidence.read_bytes()).hexdigest() != FRESH_SHA:
            raise RuntimeError('Fresh boot evidence SHA-256 differs')
        with zipfile.ZipFile(evidence) as archive:
            if archive.testzip() is not None or archive.namelist() != ['summary.json']:
                raise RuntimeError('Fresh boot archive differs')
            result = json.loads(archive.read('summary.json'))
        if (result.get('status'), result.get('kmsg_first'), result.get('kmsg_last')) != ('FRESH_SAVED_BOOT_PASS', 0, 1835):
            raise RuntimeError('Fresh boot recovery state differs')
        new = result.get('boot_id', '')
        if new == port.BOOT or not re.fullmatch(r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}', new):
            raise RuntimeError('Fresh boot identity differs')
        port.BOOT = new
        return preflight, port

    def commands(boot, release, token):
        lines, marks = base_commands(boot, release, token)
        marker = 'WIFI_CHECK_' + token + '_' + str(len(lines))
        extra = f"( {EXTRA} ); printf '\\n%s %s\\n' {marker} \"$?\""
        if len(extra.encode('ascii')) > 1000:
            raise RuntimeError('Activation review canonical-line length guard')
        return lines + [extra], marks + [marker]

    def parse(preflight, rc, output, count):
        result = preflight.parse(rc, output, count)
        lines = output.decode('ascii', errors='replace').splitlines()
        fields = [line for line in lines if re.fullmatch(mod.METADATA, line)]
        result['readiness'] = fields
        original = '\n'.join(line for line in lines if re.fullmatch(base_metadata, line)
                             or line == 'PHASE=COMPLETE'
                             or re.fullmatch(r'STEP=[0-4]:0', line))
        original_result = base_parse(preflight, rc, original.encode('ascii'), count - 1)
        groups = {
            'core': [s for s in fields if s.startswith('CORE=')],
            'template': [s for s in fields if s.startswith('WPA_TEMPLATE=')],
            'manager': [s for s in fields if s.startswith('MANAGER_CONFLICT=')],
            'kmsg': [s for s in fields if s.startswith('KMSG=')],
        }
        if (rc == 0 and lines.count('PHASE=COMPLETE') == 1 and len(fields) == 14 and
                original_result['status'] == 'READINESS_COLLECTED' and
                result['steps'] == [(i, 0) for i in range(count)] and
                groups['core'] == ['CORE=active:success'] and groups['template'] == ['WPA_TEMPLATE=MATCH'] and
                groups['manager'] == ['MANAGER_CONFLICT=NO'] and len(groups['kmsg']) == 1 and
                re.fullmatch(r'KMSG=0:[0-9]+:0', groups['kmsg'][0])):
            result['status'] = 'WLAN_ACTIVATION_REVIEW_PASS'
        return result

    mod.METADATA = (mod.METADATA[:-1] + r'|CORE=[a-z-]+:[a-z-]+|WPA_TEMPLATE=(?:MATCH|REVIEW)|MANAGER_CONFLICT=(?:YES|NO))')
    mod.load = load
    mod.commands = commands
    mod.parse = parse
    return mod


if __name__ == '__main__':
    if sys.argv[1:] != ['--run']:
        raise SystemExit('Usage: e850-wifi-activation-review.py --run')
    raise SystemExit(load_review().main())
