#!/usr/bin/env python3
"""Use a scoped file creation mask after reconciling the failed WLAN save."""

import hashlib
import io
import json
from pathlib import Path
import re
import sys
import types
import zipfile


ORIGINAL = 'e850-wifi-profile-save.py'
ORIGINAL_SHA = '76ad233747601d5c0805651e21ecc7c70960f3b733f7a2e2c612cbdc9a51f008'
RECONCILE = 'e850-wifi-acm-redraw-20261215-113807-1445a03eacad.zip'
RECONCILE_SHA = '8ba7989d1b27a2a7a8d6eba9a83f30e5574292e3a93dbbeec15f0c767e71cad2'
TARGET_DIAGNOSTIC = r'''
function Report-SaveResult([string]$reply){
    $exitLine = [regex]::Match($reply,'(?m)^'+$marker+' ([0-9]+)\n')
    if($exitLine.Success){[Console]::WriteLine('TARGET_RC='+$exitLine.Groups[1].Value)}
    if($reply -cmatch '(?m)^WIFI_STOP File readback failed (scsc_mx\.ko|scsc_wlan\.ko|20-wlan0\.network|wpa_supplicant-wlan0\.conf)\n'){
        [Console]::WriteLine('TARGET_FAILURE=FILE_READBACK')
    }elseif($reply -cmatch '(?m)^WIFI_STOP (?:Credential schema|Credential format|Credential control character|Private receipt timeout|Private receipt format|Wrong private terminal)\n'){
        [Console]::WriteLine('TARGET_FAILURE=PRIVATE_INPUT_GUARD')
    }elseif($reply -cmatch '(?m)^WIFI_STOP Destination already exists; no overwrite\n'){
        [Console]::WriteLine('TARGET_FAILURE=DESTINATION_EXISTS')
    }elseif($reply -cmatch '(?m)^WIFI_STOP [^\n]+\n'){
        [Console]::WriteLine('TARGET_FAILURE=TARGET_GUARD_OR_IO')
    }
}
'''


def replace_once(source, old, new):
    if source.count(old) != 1:
        raise RuntimeError('Original save source boundary differs')
    return source.replace(old, new)


def load_save():
    path = Path(__file__).resolve().with_name(ORIGINAL)
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != ORIGINAL_SHA:
        raise RuntimeError('Original save SHA-256 differs')
    code = data.decode('utf-8')
    code = replace_once(code, "f'python3 -I {stage}/provision.py --save );",
                        "f'umask 022 && python3 -I {stage}/provision.py --save );")
    code = replace_once(code, "    $phase='SAVE_READY'\n", TARGET_DIAGNOSTIC + "    $phase='SAVE_READY'\n")
    for anchor in (r"$reply=ReadUntil ('(?m)^WIFI_SECRET_READY\n|'+$done) 35000",
                   '$reply=ReadUntil $done 60000'):
        code = replace_once(code, anchor + '\n', anchor + '\n    Report-SaveResult $reply\n')
    code = replace_once(code, "name = 'e850-wifi-profile-save-'", "name = 'e850-wifi-profile-save-resume-'")
    mod = types.ModuleType('e850_wifi_profile_save')
    mod.__file__ = str(path)
    exec(compile(code, str(path), 'exec'), mod.__dict__)
    original_context = mod.context
    original_parse = mod.parse

    def context():
        transport = original_context()
        raw = mod.checked(transport.PUBLIC / RECONCILE, RECONCILE_SHA)
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            if z.testzip() is not None or z.namelist() != ['summary.json']:
                raise RuntimeError('Reconciliation archive integrity differs')
            result = json.loads(z.read('summary.json'))
        paths = result.get('paths', {})
        if (result.get('status'), result.get('target_rc'), result.get('shell_umask')) != ('EVIDENCE_COLLECTED', 0, '0077'):
            raise RuntimeError('Prior reconciliation state differs')
        if any(paths.get(key) != 'ABSENT' for key in ('modules', 'profile', 'network')):
            raise RuntimeError('Persistent destinations require reconciliation')
        return transport

    def parse(rc, output):
        result = original_parse(rc, output)
        lines = output.decode('ascii', errors='replace').splitlines()
        codes = [int(match[1]) for line in lines if (match := re.fullmatch(r'TARGET_RC=(\d{1,3})', line))]
        failures = [match[1] for line in lines if (match := re.fullmatch(
            r'TARGET_FAILURE=(FILE_READBACK|PRIVATE_INPUT_GUARD|DESTINATION_EXISTS|TARGET_GUARD_OR_IO)', line))]
        if len(codes) == 1:
            result['target_rc'] = codes[0]
        if len(failures) == 1:
            result['target_failure'] = failures[0]
        if result['status'] == 'PROFILE_AND_MODULES_SAVED' and (codes != [0] or failures):
            result.update(status='STOP', phase='TARGET_RESULT_INCONSISTENT')
        return result

    mod.context = context
    mod.parse = parse
    return mod


if __name__ == '__main__':
    if len(sys.argv) != 2 or sys.argv[1] != '--run':
        raise SystemExit('Usage: e850-wifi-profile-save-resume.py --run')
    raise SystemExit(load_save().main())
