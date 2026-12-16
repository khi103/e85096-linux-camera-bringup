def raw_pair(records, previous, expected):
    """SS1-only, one pending pair, skip_shots=1. Caller requires both good DQBUFs."""
    import re
    warn = '[@][0][G:SS1][WRN]'
    selected = hold = on = off = None
    for msg in records:
        if re.search(r'overlapped|interrupt lost|no Shot|CSIS.*(?:overflow|CRC|ECC)|NDONE|DMA.*delayed|ownership mismatch|late shot|DTP detected|Lost (?:start|end)', msg, re.I):
            raise RuntimeError('CSI or DMA error')
        if 'shot mismatch' in msg:
            match = re.fullmatch(re.escape(warn) + r'shot mismatch\((\d+) != (\d+)\)', msg)
            if not match or not previous or selected or on:
                raise RuntimeError('unexpected group or shot order')
            selected, want = map(int, match.groups())
            if want != expected or selected <= want or not 2 <= selected - previous <= 10:
                raise RuntimeError('stale or unbounded shot')
        elif 'frame count is bigger' in msg:
            match = re.fullmatch(re.escape(warn) + r'frame count is bigger than current \((\d+) > (\d+)\)\[0/1/0\]', msg)
            if not match or not selected or hold or on:
                raise RuntimeError('unmatched FEND deferral')
            hold, earlier = map(int, match.groups())
            if hold != selected or earlier != selected - 1:
                raise RuntimeError('FEND deferral outside one frame')
        elif ' DMA on ' in msg or ' DMA off ' in msg:
            match = re.fullmatch(r'\[@\]\[0\]\[CSI1\]\[VC0\]\[F(\d+)\] DMA (on|off) \[(\d+)/(\d+)/(\d+)\]', msg)
            if not match:
                raise RuntimeError('unexpected DMA source')
            index = int(match[1])
            counts = tuple(map(int, match.groups()[2:]))
            if match[2] == 'on':
                if on or off or counts != (0, 1, 0):
                    raise RuntimeError('DMA pair ownership')
                # FEND only defers when the previous sensor frame ends after
                # submission. If it ended earlier there is no deferral record.
                # The selected shot, actual DMA slot and both returns still match.
                if previous and index != selected:
                    raise RuntimeError('unconfirmed sensor slot')
                if not previous and index not in (2, 3):
                    raise RuntimeError('first DMA slot')
                on = index
            elif not previous and not on and index == 1 and counts == (1, 0, 0):
                continue
            elif not on or off or index != on + 1 or counts not in ((0, 0, 0), (1, 0, 0), (0, 0, 1)):
                raise RuntimeError('unexpected DMA off')
            else:
                off = index
    if not off:
        return None
    return on, (selected or 1) + 1
