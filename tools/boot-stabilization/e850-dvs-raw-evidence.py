#!/usr/bin/env python3
"""Offline inspection only of S5KRC1S mode0 RAW8 capture bytes.
No device access. Packet interpretation follows pinned reference Fig.49/50
observations; counts are not proof of sensor correctness or clean streaming.
"""
import argparse
import hashlib
import json
import struct
from collections import Counter
from pathlib import Path

WIDTH = 8192
HEIGHT = 127
PAYLOAD = WIDTH * HEIGHT
MAX_PLANE = 16 * 1024 * 1024


def inspect(raw, plane, flags, used):
    if not PAYLOAD <= plane <= MAX_PLANE or plane % 4 or len(raw) != plane * 2:
        raise ValueError('Expected exact recorded 2x QUERYBUF plane allocation, with mode0 payload')
    if not 0 <= flags <= 0xffffffff or not 0 <= used <= plane * 2:
        raise ValueError('Invalid recorded DQBUF metadata')
    counts = Counter()
    columns = set()
    ends = []
    events = 0
    after_column = 0
    nonzero_lines = 0
    payload = raw[:PAYLOAD]
    marker = raw[:4096] == b'\x5a' * 4096
    for start in range(0, PAYLOAD, WIDTH):
        line = payload[start:start + WIDTH]
        if any(line):
            nonzero_lines += 1
        # Column context is a heuristic; reset per transport line. Count every
        # word as evidence, including words after zero padding (not discarded).
        column_seen = False
        for (w,) in struct.iter_unpack('>I', line):
            if w == 0:
                counts['zero'] += 1
                column_seen = False
            elif w >> 31:
                label = 'mgroup' if (w >> 26) & 31 else 'sgroup'
                counts[label] += 1
                n = (w & 0xffff).bit_count()
                events += n
                if column_seen:
                    after_column += n
            elif w >> 26 == 1:
                counts['column'] += 1
                columns.add(w & 0x7ff)
                column_seen = True
            elif w >> 26 == 2:
                counts['sub_ts' if w & (1 << 23) else 'ref_ts'] += 1
            elif w >> 26 == 3:
                if w & (1 << 24):
                    counts['frame_end_ambiguous_bit24'] += 1
                else:
                    counts['frame_end_candidate'] += 1
                    if len(ends) < 32:
                        ends.append((w >> 11) & 0xff)
            else:
                counts['unknown'] += 1
    err = bool(flags & 0x40)
    outside = sum(c >= 960 for c in columns)
    plausible = (not marker and after_column > 0 and counts['ref_ts'] > 0
                 and counts['sub_ts'] > 0 and counts['column'] > 0)
    return {
        'kind': 'OFFLINE_PACKET_EVIDENCE_NOT_RUNTIME_PASS',
        'sha256': hashlib.sha256(raw).hexdigest(),
        'payload_sha256': hashlib.sha256(payload).hexdigest(),
        'mode0_payload_bytes': PAYLOAD, 'querybuf_plane_bytes': plane,
        'allocation_bytes': len(raw), 'dqbuf_flags': hex(flags),
        'dqbuf_error': err, 'dqbuf_bytesused': used,
        'bytesused_zero': used == 0, 'first_page_marker_intact': marker,
        'nonzero_lines': nonzero_lines, 'packets': dict(sorted(counts.items())),
        'group_event_bits': events, 'group_event_bits_after_column': after_column,
        'column_count': len(columns), 'column_min': min(columns, default=None),
        'column_max': max(columns, default=None), 'columns_outside_960': outside,
        'frame_end_candidate_ids_first32': ends,
        'outside_payload_nonzero_bytes': sum(v != 0 for v in raw[PAYLOAD:]),
        'packet_pattern_candidate': plausible,
        'classification': ('DQBUF_ERROR' if err else 'MARKER_INTACT' if marker
                           else 'PACKET_PATTERN_OBSERVED' if plausible
                           else 'PACKET_PATTERN_NOT_ESTABLISHED'),
        'runtime_pass': False,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('raw', type=Path)
    ap.add_argument('--plane-length', required=True, type=int, help='Actual VC0 plane0 QUERYBUF length')
    ap.add_argument('--flags', required=True, type=lambda s: int(s, 0), help='Actual VC0 DQBUF flags')
    ap.add_argument('--bytesused', required=True, type=int, help='Actual VC0 plane0 bytesused')
    a = ap.parse_args()
    if a.raw.is_symlink() or not a.raw.is_file() or a.raw.stat().st_size > MAX_PLANE * 2:
        ap.error('Missing or unsafe capture file')
    try:
        evidence = inspect(a.raw.read_bytes(), a.plane_length, a.flags, a.bytesused)
    except ValueError as exc:
        ap.error(str(exc))
    print(json.dumps(evidence, sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
