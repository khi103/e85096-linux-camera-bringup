#!/usr/bin/env python3
"""Resume the approved, unchanged boot with the latest observed recovery cursor."""

import hashlib
from pathlib import Path
import re
import sys
import types


HELPER = 'e850-wifi-recovery-reboot.py'
HELPER_SHA = '738951a10697eb64c35201b14240136dd9f9918117aa5927dc24af33f6ac3940'
READINESS = 'e850-wifi-boot-readiness-20261215-122043-09b2936a576b.zip'
READINESS_SHA = 'b713bbf75b38c0b5f2f883c5d7bc596fe12996a76f3db9faea18c63dd82c855c'
FIRST = 23771
LAST = 25032
REASONS = {
    'kmsg record': 'RECORD',
    'kmsg gap': 'GAP',
    'recent kernel fault': 'FAULT',
    'kmsg time': 'TIMEOUT',
    'kmsg bound': 'ENDPOINT_MISSING',
}


def replace_once(source, old, new):
    if source.count(old) != 1:
        raise RuntimeError('Recovery helper source boundary differs')
    return source.replace(old, new)


def context():
    path = Path(__file__).resolve().with_name(HELPER)
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != HELPER_SHA:
        raise RuntimeError('Recovery helper SHA-256 differs')
    source = data.decode('utf-8')
    source = replace_once(source, 'e850-wifi-boot-readiness-20261215-115113-3b791d61ac26.zip', READINESS)
    source = replace_once(source, '90c11e82cf05780c47cc4ccec4961a5bac8276bedf665cdc12279479c52a2f08', READINESS_SHA)
    source = replace_once(source, "return module, preflight, port",
                          f"if 'KMSG={FIRST}:{LAST}:0' not in result['readiness']:\n"
                          "        raise RuntimeError('Latest recovery cursor differs')\n"
                          "    return module, preflight, port")
    source = replace_once(source, 'first<=23265<=last', f'first<={LAST}<=last')
    source = replace_once(source, "name = 'e850-wifi-recovery-reboot-'", "name = 'e850-wifi-recovery-reboot-resume-'")
    for reason, code in REASONS.items():
        source = replace_once(source, f"raise RuntimeError('{reason}')", f"raise SystemExit('RECOVERY_LOG={code}')")

    reboot = types.ModuleType('e850_wifi_recovery_reboot')
    reboot.__file__ = str(path)
    exec(compile(source, str(path), 'exec'), reboot.__dict__)
    load = reboot.load
    result_check = reboot.check

    def load_with_diagnostic():
        module, preflight, port = load()
        guard = "        if(!$rc.Success -or $rc.Groups[1].Value -ne '0'){throw [IO.InvalidDataException]::new()}"
        allowed = '|'.join(REASONS.values())
        diagnostic = ('        foreach($line in ($reply -split "`n")){\n'
                      f"            if($line -cmatch '^RECOVERY_LOG=({allowed})$'){{[Console]::WriteLine($line)}}\n"
                      '        }\n')
        preflight.QUERY = replace_once(preflight.QUERY, guard, diagnostic + guard)
        return module, preflight, port

    def check(preflight, rc, stdout, count, reboot_request):
        result = result_check(preflight, rc, stdout, count, reboot_request)
        labels = [s.removeprefix('RECOVERY_LOG=') for s in stdout.decode('ascii', errors='replace').splitlines()
                  if re.fullmatch(r'RECOVERY_LOG=(RECORD|GAP|FAULT|TIMEOUT|ENDPOINT_MISSING)', s)]
        if len(labels) == 1:
            result['log_stop'] = labels[0]
        return result

    reboot.load = load_with_diagnostic
    reboot.check = check
    return reboot


if __name__ == '__main__':
    if sys.argv[1:] != ['--approved-reboot']:
        raise SystemExit('Usage: e850-wifi-recovery-reboot-resume.py --approved-reboot')
    raise SystemExit(context().main())
