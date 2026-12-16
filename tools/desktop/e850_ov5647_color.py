"""Build a fixed-illuminant OV5647 frame request from a pinned upstream profile."""

import ctypes
import hashlib
import json
from pathlib import Path


SOURCE_SHA256 = '9a0026dd6159e3c3752c54f6b0613a12beab4a42b9eee16fb22f66edabd61817'


class Color(ctypes.Structure):
    _fields_ = [('matrix', ctypes.c_int32 * 9), ('gains', ctypes.c_float * 4)]


def _interpolate(rows, kelvin):
    for (lo, left), (hi, right) in zip(rows, rows[1:]):
        if lo <= kelvin <= hi:
            weight = (kelvin - lo) / (hi - lo)
            return [a + weight * (b - a) for a, b in zip(left, right)]
    raise ValueError('temperature outside the calibration table')


def reference_color(source, kelvin):
    """Run once per illuminant. No file access in the frame loop.

    Raspberry Pi libcamera 670581c2, controller/rpi/awb.cpp (manual CT)
    and ccm.cpp (linear interpolation at unit saturation). The reference
    module and lens are not a measurement of this board.
    """
    raw = Path(source).read_bytes()
    if hashlib.sha256(raw).hexdigest() != SOURCE_SHA256:
        raise ValueError('unexpected OV5647 source')
    blocks = json.loads(raw)['algorithms']
    curve = next(a['rpi.awb']['ct_curve'] for a in blocks if 'rpi.awb' in a)
    ccms = next(a['rpi.ccm']['ccms'] for a in blocks if 'rpi.ccm' in a)
    red, blue = _interpolate([(curve[i], curve[i+1:i+3])
                              for i in range(0, len(curve), 3)], kelvin)
    coeff = _interpolate([(m['ct'], m['ccm']) for m in ccms], kelvin)
    return Color(tuple(round(x * 1_000_000) for x in coeff),
                 (1.0 / red, 1.0, 1.0, 1.0 / blue))
