# SPDX-License-Identifier: GPL-2.0-only
"""Serialize one PABLO v8.20.0 MCSC block offline. Not a sensor setfile."""

import argparse
import hashlib
from pathlib import Path
import struct


def mcsc_v820():
    """Use the 8-bit hardware defaults for the single MCSC output."""
    # Samsung Exynos Pablo, Copyright (C) 2019 Samsung Electronics Co., Ltd.
    # is-hw-mcscaler-v3.c: is_hw_bchs_range() and is_hw_bchs_clamp().
    # is-hw-api-mcscaler-v8_20-v8_21.c: get_scaler_coef_ver1(ratio, false).
    # The active chain reports DJAG, TDNR and CAC unsupported. The fixed
    # layout still reserves bytes for DJAG, its WB thresholds and CAC.
    return struct.pack(
        '<I12I548x8I7I16x296x',
        0x14027434,
        # Y offset, Y gain, C00, C01, C10, C11 for full and narrow range.
        0, 256, 256, 0, 0, 256,
        16, 220, 224, 0, 0, 224,
        # Clamp order: Y max, Y min, C max, C min.
        255, 0, 255, 0,
        235, 16, 240, 16,
        # Hardware filter selectors from 8/8 to 2/8.
        0, 1, 2, 3, 4, 5, 6,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path, help='new .mcsc file')
    args = parser.parse_args()
    if args.output.suffix != '.mcsc':
        parser.error('expected .mcsc, not a complete setfile')
    data = mcsc_v820()
    with args.output.open('xb') as stream:
        stream.write(data)
    print('MCSC_V820', len(data), hashlib.sha256(data).hexdigest())


if __name__ == '__main__':
    main()
