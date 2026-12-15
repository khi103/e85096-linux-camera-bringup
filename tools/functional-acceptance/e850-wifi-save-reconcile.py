#!/usr/bin/env python3
"""Read WLAN destination metadata and the active shell umask after a save STOP."""

import hashlib
from pathlib import Path
import re
import sys
import types


REDRAW = 'e850-wifi-acm-redraw.py'
REDRAW_SHA = 'a6e3a60b586cb139da2d71b31c8ca470d520dc8bdee799161ebf65f9b403f348'


def load_reconcile():
    path = Path(__file__).resolve().with_name(REDRAW)
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != REDRAW_SHA:
        raise RuntimeError('ACM redraw helper SHA-256 differs')
    redraw = types.ModuleType('e850_wifi_acm_redraw')
    redraw.__file__ = str(path)
    exec(compile(data, str(path), 'exec'), redraw.__dict__)
    base = redraw.load_helper()
    previous_query = base.query
    previous_classify = base.classify

    def query(token):
        cmd, begin, end = previous_query(token)
        cmd = redraw.replace_once(cmd, 'echo IDENTITY=SAME; ',
                                  'echo IDENTITY=SAME; echo UMASK=$(umask); ')
        if len(cmd.encode('ascii')) > 1000:
            raise RuntimeError('Serial canonical-line length guard')
        return cmd, begin, end

    def classify(rc, output):
        result = previous_classify(rc, output)
        if result['status'] == 'EVIDENCE_COLLECTED':
            masks = re.findall(rb'(?m)^UMASK=([0-7]{4})\r?$', output)
            if len(masks) != 1:
                result.update(status='STOP', phase='TARGET_UMASK_INCOMPLETE')
            else:
                result['shell_umask'] = masks[0].decode('ascii')
        return result

    base.TRANSPORT = redraw.replace_once(base.TRANSPORT, 'IDENTITY=(SAME|CHANGED)|PATH=',
                                         'IDENTITY=(SAME|CHANGED)|UMASK=[0-7]{4}|PATH=')
    base.query = query
    base.classify = classify
    return base


def main():
    if sys.argv[1:] != ['--run']:
        raise SystemExit('Usage: e850-wifi-save-reconcile.py --run')
    return load_reconcile().main()


if __name__ == '__main__':
    raise SystemExit(main())
