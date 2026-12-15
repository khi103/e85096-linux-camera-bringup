#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Generate 5.10 native tables from the pinned Samsung Exynos3830 GPLv2 driver."""
import hashlib
import re
import sys
from pathlib import Path

SOURCE = "d05463c0b6501cfda7a40546fa12aeae6cf2d6d30d6672693f8d3a0f9e6f3be5"


def generate(raw):
    if hashlib.sha256(raw).hexdigest() != SOURCE:
        raise ValueError("expected Linaro 8d23dbb648c8 exynos3830-itmon.c")
    src = raw.decode()
    out = [src[:src.index("#include")].rstrip(),
           "/* Adapted to native 5.10 structures. Order defines the vector bits. */"]
    addresses = set()

    def rows(name, count):
        body = src.split(" " + name + "[] = {", 1)[1].split("};", 1)[0]
        data = re.findall(r"^\s*\{([^{}]+)\},", body, re.M)
        if len(data) != count:
            raise ValueError(name)
        return data

    for name, count in (("rpathinfo", 37), ("masterinfo", 44)):
        out.append("static const struct itmon_" + name + " erd_" + name + "[] = {")
        for row in rows(name, count):
            port, other = re.findall(r'"([^"]+)"', row)
            if len(port) >= 16 or len(other) >= (16 if name == "rpathinfo" else 24):
                raise ValueError("unterminated table name")
            if name == "rpathinfo":
                row, shift = row.rsplit(",", 1)
                if shift.strip() != "0":
                    raise ValueError("unsupported route shift")
            out.append("\t{ " + " ".join(row.split()) + " },")
        out.append("};")

    def address(value):
        num = int(value, 16)
        if num & 4095 or any(abs(num - prev) < 16384 for prev in addresses):
            raise ValueError("unaligned or overlapping ITMON mapping")
        addresses.add(num)
        return value

    for path in ("data_path", "peri_path"):
        out.append("static const struct itmon_nodeinfo erd_" + path + "[] = {")
        for row in rows(path, 22):
            kind, label, base, regs, limit, timeout, freeze, err, chk, retain = map(str.strip, row.split(","))
            if kind not in ("M_NODE", "S_NODE") or len(label.strip('"')) >= 16 or regs != "NULL":
                raise ValueError("invalid node")
            if (limit, timeout) != (("TMOUT", "true") if kind == "S_NODE" else ("0", "false")):
                raise ValueError("timeout")
            limit = "TMOUT_VAL" if limit == "TMOUT" else "0"
            out.extend([f"\t{{ .name = {label}, .type = {kind}, .phy_regs = {address(base)},",
                        f"\t  .time_val = {limit}, .tmout_enabled = {timeout}, .tmout_frz_enabled = {freeze},",
                        f"\t  .err_enabled = {err}, .prt_chk_enabled = {chk}, .retention = {retain} }},"])
        out.append("};")

    out.append("static const struct itmon_nodegroup erd_groups[] = {")
    for i, row in enumerate(rows("nodegroup", 2)):
        irq, label, base, ext, regs, name, size, bus = map(str.strip, row.split(","))
        expected = ("462", '"DATA"', "data_path", "BUS_DATA") if i == 0 else ("461", '"PERI"', "peri_path", "BUS_PERI")
        if (irq, label, name, bus) != expected or (ext, regs, size) != ("false", "NULL", f"ARRAY_SIZE({name})"):
            raise ValueError("group layout")
        # Both old buses took AXUSER from EXT_INFO_2[31:16].
        path_type = "DATA_FROM_INFO2" if i == 0 else "PERI"
        out.append(f"\t{{ .name = {label}, .phy_regs = {address(base)}, .path_type = {path_type},")
        out.append(f"\t  .nodesize = ARRAY_SIZE(erd_{name}) }},")
    out.append("};")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    source, dest = map(Path, sys.argv[1:])
    header = generate(source.read_bytes())
    with dest.open("x") as f:
        f.write(header)
