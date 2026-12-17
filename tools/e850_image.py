"""E850 host-side image composition. Called only from e850-install.py."""

import ast
import csv
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import re
import runpy
import shutil
import stat
import subprocess
import tarfile
import tempfile
import uuid
import zlib

# Use the same pinned manifests, path checks and retrieval code as the installer.
api = runpy.run_path(str(Path(__file__).resolve().with_name("e850-install.py")))
need, pinned, sha = (api[k] for k in ("need", "pinned", "sha"))
add_bytes, inside, regular = (api[k] for k in ("add_bytes", "inside", "regular"))
profile, tools, release = (api[k] for k in ("PROFILE", "TOOLS", "KREL"))
kernel = profile / "kernel"
libdir = Path("lib/modules") / release
initdir = profile / "initramfs"
core_modules = "e850-r3-core/modules"
bootdir = "boot/e850-r3-tmu-trial"
dt_sha = "fb44e1b83e6862655d867eefba67f7712e2d361f12b33c1981645cdf960859b8"
environment_sha = "af493d3fe9effba26b1bfffda2c983eb569d8fd6d5ce5d433d5a226ca5c866c8"
inventory = "74e0f7ae1d71ee24d5b2900f4e4413ec04c23ce7afa1f30690680dd8fc7d6fe9"


def runner(*cmd, cwd=None, err=None, timeout=120, data=None):
    return subprocess.run(cmd, env=api["host_env"](), cwd=cwd, input=data, check=True,
                          timeout=timeout, stdout=subprocess.PIPE, stderr=err).stdout


def build_board(folder, tmp):
    src = folder / "vendor-src"
    need(api["git_at"](src, "write-tree") == api["PLATFORM_TREE"], "DT 소스 트리")
    clang = folder / "clang-r450784e/bin/clang"
    dt = tmp / "device-tree"
    dt.mkdir()
    paths = []
    with (dt / "compiler.log").open("xb") as log:
        for target in ("s5e3830", "board/erd/s5e3830-erd3830"):
            dts = "arch/arm64/boot/dts/exynos/" + target + ".dts"
            raw = runner(clang, "-E", "-nostdinc", "-undef", "-D__DTS__", "-x",
                         "assembler-with-cpp", "-Iinclude", "-Iscripts/dtc/include-prefixes",
                         "-Iarch/arm64/boot/dts", dts, cwd=src, err=log)
            result = dt / (Path(target).name + ".dtb")
            runner("dtc", "-@", "-I", "dts", "-O", "dtb", "-o", result, data=raw, err=log)
            paths.append(result)
        runner("fdtoverlay", "-i", paths[0], "-o", dt / "soc.dtb", paths[1], err=log)
        source = dt / "board.dts"
        runner("dtc", "-I", "dtb", "-O", "dts", "-o", source, dt / "soc.dtb", err=log)
        pinned(source, "08e3623b510c5773135b2f152f98ca4be4ac8665f428af3882b08a26e8dbb7fd")
        patch = pinned(kernel / "e850-board.patch",
                       "7f6d30be58d073aa9eaf5339592f82705cac5509e2aaad8a302953b478bfeee0")
        runner("patch", "-p1", "--batch", "--forward", "--fuzz=0", "-i", patch, cwd=dt)
        pinned(source, "a9f8794ae93c6c23e710744e2cf2c7f700bedff3faae866bd73b2b864c3e67de")
        dest = dt / "ov5647.dtb"
        runner("dtc", "-I", "dts", "-O", "dtb", "-o", dest, source, err=log)
        pinned(dest, dt_sha)
        need(runner("dtc", "-I", "dtb", "-O", "dts", dest, err=log) == source.read_bytes(),
             "DTB 구조 왕복")
    print("BOARD_DTB_OK", dest.stat().st_size, dt_sha, flush=True)
    return dest


def module_specs():
    src = pinned(profile / "modules.tsv", inventory)
    rows = list(csv.DictReader(io.StringIO(src.read_text()), delimiter="\t"))
    need(len(rows) == len({r["module"] for r in rows}) == 77, "모듈 인벤토리")
    return rows


def split_dep(line):
    return set() if line in ("", "-") else set(line.replace("-", "_").split(","))


def verify_abi(path, row, symbols, prior):
    info = runner("modinfo", "-0", path).decode().split("\0")
    fields = dict(item.split("=", 1) for item in info if "=" in item)
    name = row["module"]
    need(fields["name"] == name and fields["vermagic"].split()[0] == release, "모듈 ABI " + name)
    deps = split_dep(fields.get("depends", ""))
    need(deps == split_dep(row["depends"]) and deps <= prior, "모듈 의존성 " + name)
    versions = runner("modprobe", "--show-modversions", path).decode().splitlines()
    need(versions and any(line.split()[-1] == "module_layout" for line in versions), name)
    for line in versions:
        crc, sym = line.split()
        need(symbols.get(sym) == int(crc, 16), "심벌 버전 " + name + "/" + sym)
    note = runner("aarch64-linux-gnu-objcopy", "--dump-section",
                  ".note.gnu.build-id=/dev/stdout", path, "/dev/null")
    need(len(note) > 15, "build-id " + name)
    return sha(note)


def module_inputs(folder, tmp):
    out = folder / "build"
    pinned(out / ".config", api["KCONFIG"])
    sym = gzip.decompress(pinned(kernel / "Module.symvers.gz",
        "b63841a310e5f575b502867e8ed57b61cee58746d4f0e635ffd78e071167a73c").read_bytes())
    need(sorted((out / "Module.symvers").read_bytes().splitlines()) == sorted(sym.splitlines()),
         "심벌 전체 대조")
    symbols = {line.split()[1]: int(line.split()[0], 16) for line in sym.decode().splitlines()}
    choices = {}
    for path in out.rglob("*.ko"):
        name = path.stem.replace("-", "_")
        need(name not in choices and regular(path), "중복 또는 잘못된 모듈 " + name)
        choices[name] = path
    stage = tmp / "selected"
    stage.mkdir()
    result = {}
    strip = folder / "clang-r450784e/bin/llvm-strip"
    for row in module_specs():
        n = row["module"]
        src = choices[n]
        dest = stage / (n + ".ko")
        runner(strip, "--strip-debug", "-o", dest, src)
        bid = verify_abi(dest, row, symbols, result.keys())
        result[n] = {**row, "new_bytes": dest.stat().st_size, "new_sha": sha(dest.read_bytes()),
                     "new_note": bid, "source": str(src.relative_to(out))}
    print("MODULES_VERIFIED", len(result), flush=True)
    return result
