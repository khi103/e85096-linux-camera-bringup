#!/usr/bin/env python3
"""Synthetic evidence tests; NOT a real DVS frame or hardware trial."""
import importlib.util
from pathlib import Path
import struct
p = Path(__file__).with_name('e850-dvs-raw-evidence.py')
spec = importlib.util.spec_from_file_location('m', p)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
plane = m.PAYLOAD
words = [0x08000003, 0x088002ad, 0x04200000, 0x8403ffff, 0x80000001, 0x0c000800, 0x0d000800, 0x0000532f, 0]
raw = b''.join(struct.pack('>I', w) for w in words).ljust(plane * 2, b'\0')
r = m.inspect(raw, plane, 0x4000, 0)
assert r['group_event_bits'] == r['group_event_bits_after_column'] == 17
assert r['packets']['frame_end_candidate'] == 1 and r['packets']['frame_end_ambiguous_bit24'] == 1
assert r['packets']['unknown'] == 1 and r['frame_end_candidate_ids_first32'] == [1]
assert r['packet_pattern_candidate'] and r['bytesused_zero'] and not r['runtime_pass']
assert m.inspect(raw, plane, 0x4040, 0)['classification'] == 'DQBUF_ERROR'
assert m.inspect(bytes(plane * 2), plane, 0x4000, 0)['classification'] == 'PACKET_PATTERN_NOT_ESTABLISHED'
assert m.inspect(b'\x5a' * 4096 + raw[4096:], plane, 0x4000, 0)['classification'] == 'MARKER_INTACT'
assert m.inspect(raw[:-1] + b'\xff', plane, 0x4000, 0)['outside_payload_nonzero_bytes'] == 1
for data, size, flags, used in [(raw[:-1], plane, 0, 0), (raw, plane-4, 0, 0), (raw, plane+1, 0, 0), (raw, plane, -1, 0), (raw, plane, 0, -1), (raw, plane, 0, plane*2+1)]:
    try:
        m.inspect(data, size, flags, used)
    except ValueError:
        pass
    else:
        raise AssertionError('invalid metadata accepted')
print('LOCAL_PASS synthetic packet/DQBUF error flag/marker/zero bytesused/tail and six bad metadata cases; hardware NOT RUN')
