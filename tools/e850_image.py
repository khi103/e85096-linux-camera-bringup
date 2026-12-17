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


def install_module(tmp, row, tree, name=None):
    src = tmp / "selected" / (row["module"] + ".ko")
    pinned(src, row["new_sha"])
    need(src.stat().st_size == row["new_bytes"], "모듈 크기")
    add_bytes(tree, str(name or row["path"]), src.read_bytes())


def module_index(folder, tree, order):
    out = folder / "build"
    for name in ("modules.builtin", "modules.builtin.modinfo"):
        add_bytes(tree, str(libdir / name), (out / name).read_bytes())
    add_bytes(tree, str(libdir / "modules.order"), order)
    module_names = {str(p.relative_to(tree / libdir)) for p in (tree / libdir).rglob("*.ko")}
    need(set(order.decode().splitlines()) <= module_names, "모듈 색인에 파일 누락")
    runner("depmod", "-b", tree, "-a", release)
    deps = (tree / libdir / "modules.dep").read_text().splitlines()
    need({line.split(":")[0] for line in deps} == module_names, "depmod 목록 불일치")


def pack_early(tree):
    codec = runpy.run_path(str(pinned(tools / "debian-rootfs/e850-fix-storage-initramfs.py",
        "14c35f348390aa486be907226ea20756f0be6603ec7d66ae56dfd8389f95a6b0")))
    entries = []

    def item(name, mode, data=b"", major=0, minor=0):
        fields = [len(entries) + 1, mode, 0, 0, 2 if stat.S_ISDIR(mode) else 1, 0,
                  len(data), 0, 0, major, minor, len(name) + 1, 0]
        entries.append((name, name.encode() + b"\0", fields, data))

    for part in ("dev", "sys", "proc", "tmp"):
        (tree / part).mkdir(exist_ok=True)
    for path in sorted(tree.rglob("*")):
        name = inside(str(path.relative_to(tree)))
        need(not path.is_symlink(), name)
        if path.is_dir():
            item(name, stat.S_IFDIR | (0o1777 if name == "tmp" else 0o755))
        else:
            need(regular(path), name)
            mode = 0o755 if path.stat().st_mode & 0o111 else 0o644
            item(name, stat.S_IFREG | mode, path.read_bytes())
    for name, major, minor, mode in (("console", 5, 1, 0o600), ("null", 1, 3, 0o666),
                                     ("kmsg", 1, 11, 0o600)):
        item("dev/" + name, stat.S_IFCHR | mode, b"", major, minor)
    item("TRAILER!!!", 0)
    data = gzip.compress(codec["encode"](entries), compresslevel=9, mtime=0)
    need(codec["parse"](gzip.decompress(data)) == entries, "initramfs 읽기 대조")
    print("INITRAMFS_OK", len(entries), len(data), sha(data), flush=True)
    return data


def build_early(folder, tmp, inputs, rows, identity):
    need(isinstance(identity, uuid.UUID) and identity.version == 4, "새 루트 UUID")
    tree = tmp / "initramfs"
    tree.mkdir()
    src = {r["path"]: r for r in api["table"]("initramfs-files.tsv")}
    early = [r for r in rows.values() if r["phase"] == "initramfs"]
    need(len(early) == 48 and {r["path"] for r in early} ==
         {p for p in src if p.endswith(".ko")}, "초기 모듈 48개")
    for row in early:
        install_module(tmp, row, tree)
    for key, data in inputs.items():
        need(sha(data) == src[key]["sha256"], key)
        add_bytes(tree, key, data, int(src[key]["mode"], 8))
    for name in ["init", "bin/stage1-load", "bin/stage1-usb", "e850-r3-core/core.sh",
                 "etc/stage1/base.plan", "etc/stage1/mmc.plan", "etc/stage1/usb.plan",
                 "etc/stage1/vbus.plan"]:
        path = pinned(initdir / name, src[name]["sha256"])
        add_bytes(tree, name, path.read_bytes(), int(src[name]["mode"], 8))
    deps = core_modules + "/deps.txt"
    raw = (initdir / (deps + ".in")).read_bytes().replace(b"@SPACE@", b" ")
    need(sha(raw) == src[deps]["sha256"], "core deps")
    add_bytes(tree, deps, raw)
    hashes = []
    for line in raw.decode().splitlines():
        name, *depends = line.split()
        need(set(depends) == split_dep(rows[name]["depends"]), "core imports " + name)
        hashes.append(rows[name]["new_sha"] + "  " + name + ".ko\n")
    need(len(hashes) == 5, "core 모듈 수")
    add_bytes(tree, core_modules + "/sha256.txt", "".join(hashes).encode())
    storage = pinned(initdir / "bin/stage1-storage.in",
        "13dee64574d8561130b09be8f844365ec01a31705b5605da03922b4cf765b3db").read_text()
    # The new root installs exactly one platform. No historical trial bind mounts.
    start = storage.index("isp_match() {")
    end = storage.index('log "Handing PID1')
    need(start < end and storage.count("@ROOT_UUID_HEX@") == 1, "저장소 템플릿")
    storage = (storage[:start] + storage[end:]).replace("@ROOT_UUID_HEX@", identity.hex)
    need("mount -o bind" not in storage and "@ISP_" not in storage
         and "ro,noload" in storage and "Verify unmount failed" in storage, "초기 검증 경로")
    add_bytes(tree, "bin/stage1-storage", storage.encode(), 0o755)
    for script in ("init", "bin/stage1-load", "bin/stage1-usb", "bin/stage1-storage",
                   "e850-r3-core/core.sh"):
        runner("qemu-aarch64-static", tree / "bin/busybox", "sh", "-n", tree / script)
    for plan in (tree / "etc/stage1").glob("*.plan"):
        for line in plan.read_text().splitlines():
            if line:
                name, path = line.split()
                need(rows[name]["path"] == path.lstrip("/") and (tree / path[1:]).is_file(), name)
    order = pinned(kernel / "initramfs.order",
        "5e436568126e709555cff99a89d0dd1cdab4afa3a238b68ad420ed8c27364324")
    module_index(folder, tree, order.read_bytes())
    # The original archive includes this zero-length file.
    empty = tree / libdir / "modules.devname"
    pinned(empty, src[str(libdir / "modules.devname")]["sha256"])
    actual = {str(p.relative_to(tree)) for p in tree.rglob("*") if p.is_file()}
    need(actual == src.keys(), "초기 RAM 구성 차이 " + str(sorted(actual ^ src.keys())))
    return pack_early(tree)


def new_text(path, previous, updated):
    need(regular(path) and path.read_text() == previous and previous != updated, str(path))
    if path.suffix == ".py":
        compile(updated, str(path), "exec")
    path.write_text(updated)


def replace_pin(text, old, fresh):
    need(text.count(old) == 1, "기존 고정값을 한 곳에서만 찾아야 합니다 " + old[:10])
    return text.replace(old, fresh)


def ident(path):
    need(regular(path), str(path))
    return [path.stat().st_size, sha(path.read_bytes())]


def module_chain(folder, tmp, tree, rows):
    # The two camera modules and the TMU observer have private, explicit loaders.
    boot = tree / "opt/e850-platform"
    used = set()
    local = {"e850_tmu_init_read": "snapshot.ko", "fimc_is": "fimc-is.ko",
             "is_cis_ov5647": "is-cis-ov5647.ko"}
    for name, dest in local.items():
        install_module(tmp, rows[name], tree, "opt/e850-platform/" + dest)
        used.add(name)
    # Use the name/path selected by modinfo, with one copy of each module.
    module_tree = tmp / "module-root"
    order = []
    for n, row in rows.items():
        if n in local:
            continue
        if row["phase"] == "initramfs" and not row["path"].startswith("lib/"):
            dest = "kernel/" + row["source"]
        else:
            dest = str(Path(row["path"]).relative_to(libdir))
        install_module(tmp, row, module_tree, libdir / dest)
        order.append(dest)
        used.add(n)
    need(used == set(rows) and len(order) == 74, "선택 모듈 수")
    module_index(folder, module_tree, ("\n".join(order) + "\n").encode())
    for n, row in rows.items():
        if n in local:
            continue
        found = runner("modinfo", "-b", module_tree, "-k", release, "-n", n).decode().strip()
        need(Path(found).resolve(strict=True).is_relative_to(module_tree), "modinfo " + n)
        pinned(Path(found).absolute(), row["new_sha"])
    dest = tree / "usr/lib/modules" / release
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(module_tree / libdir, dest)
    for file in dest.rglob("*"):
        file.chmod(0o755 if file.is_dir() else 0o644)
    # Alias requests from udev must not bypass the explicit loading order.
    policy = "".join("blacklist " + n + "\n" for n in sorted(rows))
    add_bytes(tree, "etc/modprobe.d/e850-validation.conf", policy.encode())
    add_bytes(tree, "opt/e850-platform/authorized", b"E850-APPROVED-COLD-TRIAL\n", 0o600)
    plan = boot / "startup-plan.json"
    source = boot / "startup.py"
    old_plan = ident(plan)[1]
    old_code = ident(source)[1]
    spec = json.loads(plan.read_text())
    need(spec["release"] == release and spec["bootargs"] ==
         (profile / "platform/bootargs.txt").read_text().strip(), "시작 계획")
    snap = rows["e850_tmu_init_read"]
    need(spec["snapshot_sha"] == snap["file_sha256"], "TMU 입력 확인")
    spec["snapshot_sha"] = snap["new_sha"]
    enforce = "identity(HERE/'snapshot.ko',17224,PLAN['snapshot_sha'])"
    src = source.read_text()
    need(enforce in src, "TMU 확인 코드")
    if snap["new_bytes"] != 17224:
        new_text(source, src, replace_pin(src, enforce,
                 enforce.replace("17224", str(snap["new_bytes"]))))
    for item in spec["modules"]:
        n = item["name"]
        r = rows[n]
        path = (boot if item["local"] else dest) / inside(item["path"])
        need(item["sha256"] == r["file_sha256"] and item["bytes"] == int(r["file_bytes"]),
             "기본 계획 " + n)
        item["bytes"], item["sha256"] = ident(path)
        need(item["sha256"] == r["new_sha"] and set(item["depends"]) == split_dep(r["depends"]),
             "모듈 경로와 의존성 " + n)
        for field in ("vermagic", "softdep"):
            value = runner("modinfo", "-F", field, path).decode().strip()
            need(" ".join(value.split()) == " ".join(item[field].split()), field + " " + n)
    need(len(spec["modules"]) == 21, "기동 모듈 수")
    new_text(plan, plan.read_text(), json.dumps(spec, sort_keys=True, indent=2) + "\n")

    def patch_code(p, pairs):
        original = text = p.read_text()
        for old, new in pairs:
            text = replace_pin(text, old, new)
        if text != original:
            new_text(p, original, text)

    # The GPIO, thermal and IRQ checks stay active. Only new identifiers change.
    kinfo = rows["debug_snapshot_debug_kinfo"]
    patch_code(tree / "usr/local/libexec/e850-debug-kinfo.py", [
        (old_code, ident(source)[1]), (old_plan, ident(plan)[1]),
        (str(kinfo["file_bytes"]), str(kinfo["new_bytes"])),
        (kinfo["file_sha256"], kinfo["new_sha"])])
    patch_code(tree / "usr/local/libexec/e850-wlan-boot.py",
               [(r["file_sha256"], r["new_sha"]) for r in rows.values() if r["phase"] == "wifi"])
    patch_code(tree / "opt/e850-isp/e850_isp_stream.py",
               [(rows[n]["note_sha256"], rows[n]["new_note"]) for n in ("fimc_is", "is_cis_ov5647")])
    patch_code(tree / "opt/e850-isp/e850_ov5647_color.py",
               [(rows["samsung_dma_heap"]["note_sha256"], rows["samsung_dma_heap"]["new_note"])])
    runtime = (tree / "opt/e850-isp/e850-isp.py").read_text()
    need("cam.NOTES = wire.ScalerEvents.MODULES.copy()" in runtime, "카메라 검사 대상")
    hdmi = tree / "opt/e850-hdmi-init/startup.py"
    previous = hdmi.read_text()
    line = next(s for s in previous.splitlines() if s.startswith("MANIFEST="))
    manifest = ast.literal_eval(line.partition("=")[2])
    unit = tree / "etc/systemd/system/e850-platform.service"
    need(set(manifest) == {p.name for p in boot.iterdir()} | {unit.name}, "HDMI 검사 대상")
    for name in manifest:
        manifest[name] = ident(unit if name == unit.name else boot / name)
    new_text(hdmi, previous, replace_pin(previous, line, "MANIFEST=" + repr(manifest)))
    print("DRIVER_PATHS_OK", len(used), "WLAN", sum(r["phase"] == "wifi" for r in rows.values()),
          flush=True)
