"""Host-only OV5647 color experiment for one pinned erd850 setfile.

No installation or firmware loading. The result still contains restricted
donor data, including its metering, lens calibration and original trailer.
Use only for private analysis. It is not a calibrated sensor profile.
"""
from bisect import bisect_right
from fractions import Fraction
from hashlib import sha256
from struct import pack, unpack_from

from e850_ov5647_color import reference_color, reference_tonemap

DONOR = 'cc0a4868315151bf0f42a5501a5a4812289afe58c9ed3812357db96be980fd0a'
MCSC = 'd4b27e5fd984c93751093d65dd04809846b237bdc07b937552cd8c5781cd4a79'
SIZE = 327440
GAMMA = 166060
CCM = 180244
DAYLIGHT = 8  # outdoor, shady, six indoor slots. No guess about AWB coordinates.


def _matrix(source, kelvin, strength):
    """Blend with identity before rounding. Keep the neutral axis exact."""
    if not isinstance(kelvin, int) or kelvin not in (3000, 4700, 6500):
        raise ValueError('unreviewed illuminant')
    if strength not in (Fraction(1, 2), Fraction(1)):
        raise ValueError('unsupported comparison')
    raw = reference_color(source, kelvin).matrix
    result = []
    for i in range(3):
        row = [Fraction(raw[i*3+j], 1000000) for j in range(3)]
        if abs(sum(row)-1) > Fraction(1, 1000):
            raise ValueError('reference gray balance')
        row = [256*(strength*x + (1-strength)*int(i == j)) for j, x in enumerate(row)]
        q = [round(x) for x in row]
        q[i] += 256-sum(q)
        if any(abs(x-y) > 2 for x, y in zip(row, q)):
            raise ValueError('rounding drift')
        result.extend(q)
    return tuple(result)


def _curve(source, axis):
    """Evaluate the pinned OV5647 piecewise linear curve on the donor X grid."""
    if (len(axis) != 65 or axis[0] != 0 or axis[31:] != (16383,)*34 or
            any(a >= b for a, b in zip(axis[:31], axis[1:32]))):
        raise ValueError('unexpected gamma grid')
    points = reference_tonemap(source).xy
    xs, ys = points[::2], points[1::2]
    out = []
    for code in axis:
        x = code/16383
        i = min(len(xs)-2, bisect_right(xs, x)-1)
        y = ys[i] + (ys[i+1]-ys[i])*(x-xs[i])/(xs[i+1]-xs[i])
        out.append(round(16383*y))
    if (out[0] or out[31:] != [16383]*34 or
            any(a >= b for a, b in zip(out[:31], out[1:32]))):
        raise ValueError('gamma endpoints or order')
    return tuple(out)


def _block(block, source, matrix):
    if (len(block) != SIZE or unpack_from('<II', block) != (0x35700068, 327429)
            or block[8:30] != b'SIRC-ISP-SDK-R2.02.00\0' or block[-3:] != bytes(3)):
        raise ValueError('SIRC profile')
    if block[GAMMA] != 1 or block[CCM+16] != 1:
        raise ValueError('inactive color block')
    result = bytearray(block)
    axis = unpack_from('<65H', block, GAMMA+1056)
    lut = pack('<65H', *_curve(source, axis))
    for i in range(8):
        start = GAMMA+16+130*i
        result[start:start+130] = lut
    for i in range(DAYLIGHT):
        start = CCM+136+244*i
        result[start:start+18] = pack('<9h', *matrix)
    return bytes(result)


def compose(donor, mcsc, source, kelvin):
    """Keep both donor profiles, all scenario indices and the trailer intact
    except for the identified PreCCM, gamma Y arrays and the MCSC replacement.
    """
    if sha256(donor).hexdigest() != DONOR or sha256(mcsc).hexdigest() != MCSC:
        raise ValueError('unverified donor or scaler')
    # Half strength is an experimental choice, not a hardware limit.
    matrix = _matrix(source, kelvin, Fraction(1, 2))
    if min(matrix) < -141 or max(matrix) > 414:
        raise ValueError('beyond observed PreCCM range')
    out = bytearray(donor)
    for i in range(2):
        offset, length = unpack_from('<II', donor, 880+8*i)
        if (offset, length) != (i*SIZE, SIZE):
            raise ValueError('3AA/ISP entry')
        lo = 920+offset
        out[lo:lo+SIZE] = _block(donor[lo:lo+SIZE], source, matrix)
    offset, length = unpack_from('<II', donor, 896)
    if (offset, length) != (2*SIZE, len(mcsc)):
        raise ValueError('MCSC entry')
    out[920+offset:920+offset+length] = mcsc
    return bytes(out)
