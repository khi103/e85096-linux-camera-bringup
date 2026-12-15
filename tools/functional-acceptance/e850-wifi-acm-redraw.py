#!/usr/bin/env python3
"""Recover an idle Bash prompt without submitting pending serial input."""

import hashlib
from pathlib import Path
import sys
import types


HELPER = 'e850-wifi-acm-reconcile.py'
HELPER_SHA256 = '43657f8094d9af5bdd091b43846dcf45a90271a15fc584d122f39bd94b787cd0'
PROMPT = r"$prompt='(?m)^root@e850-96:[^\n\x00-\x1f]*#[ \t]*\z'"
EMPTY_PROMPT = r"$prompt='(?m)^root@e850-96:(?:~|/[^ \t\n#\x00-\x1f]*)#[ \t]*\z'"
PASSIVE_FALLBACK = '''if(!$idleConfirmed -or $script:receivedData){throw}
        $phase='CONFIRMED_IDLE_PROMPT'
        $p.Write("`r")'''
REDRAW_FALLBACK = '''if($script:receivedData){throw}
        $phase='REDRAW_PROMPT'
        $p.Write([string][char]12)'''
PROMPT_MATCH = 'if($clean -cmatch $pattern){return $clean}'
ANSI_NORMALIZATION = """-replace "`r",''"""
TERMINAL_NORMALIZATION = r"-replace '[\x00\r]',''"
SETTLED_MATCH = r'''if($clean -cmatch $pattern){
            Start-Sleep -Milliseconds 160
            $tail=$p.ReadExisting()
            if(!$tail){return $clean}
            $received+=$tail
            if($received.Length -gt 8192){throw [IO.InvalidDataException]::new()}
            $clean=$received -replace '\x1b\[[0-9;?]*[A-Za-z]','' -replace '[\x00\r]',''
            if($clean -cmatch $pattern){return $clean}
        }'''


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise RuntimeError('Reconciliation helper source boundary differs')
    return text.replace(old, new)


def load_helper():
    path = Path(__file__).resolve().with_name(HELPER)
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != HELPER_SHA256:
        raise RuntimeError('Reconciliation helper SHA-256 differs')
    source = data.decode('utf-8')
    source = replace_once(source, PROMPT, EMPTY_PROMPT)
    source = replace_once(source, PASSIVE_FALLBACK, REDRAW_FALLBACK)
    source = replace_once(source, ANSI_NORMALIZATION, TERMINAL_NORMALIZATION)
    source = replace_once(source, PROMPT_MATCH, SETTLED_MATCH)
    source = replace_once(source, 'PASSIVE_PROMPT|CONFIRMED_IDLE_PROMPT|QUERY',
                          'PASSIVE_PROMPT|REDRAW_PROMPT|QUERY')
    source = replace_once(source, "name = 'e850-wifi-acm-reconcile-'", "name = 'e850-wifi-acm-redraw-'")
    helper = types.ModuleType('e850_wifi_reconcile_redraw')
    exec(compile(source, str(path), 'exec'), helper.__dict__)
    return helper


def main():
    if sys.argv[1:] != ['--run']:
        raise SystemExit('Usage: e850-wifi-acm-redraw.py --run')
    return load_helper().main()


if __name__ == '__main__':
    raise SystemExit(main())
