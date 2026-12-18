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
import struct
import secrets
import sys
import time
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

def digest(path):
    need(regular(path), "일반 파일 필요 " + str(path))
    with path.open("rb") as src:
        return hashlib.file_digest(src, "sha256").hexdigest()


def boot_commands(dest, tree):
    # Keep reference addresses/paths. Do not reuse lengths, UUID or saved environment.
    template = pinned(profile / "platform/uboot-reference.txt", environment_sha)
    env = dict(s.split("=", 1) for s in template.read_text().splitlines())
    need(len(env) == 12, "U-Boot 변수 개수")
    files = {"e850_kernel": ("boot/Image-r3", 0x80000000, 0x8c000000),
             "e850_dtb": (bootdir + "/ov5647.dtb", 0x8c000000, 0x8c300000),
             "e850_initrd": (bootdir + "/trial-initramfs.cpio.gz", 0x8c300000, 0x90000000)}
    for name, (path, address, ceiling) in files.items():
        image = tree / path
        size = image.stat().st_size
        need(regular(image) and 0 < size < ceiling - address - 0x1000, "RAM 크기 " + name)
        prefix = 'ext4load mmc 0:18 %x /%s && test "${filesize}" = '
        prefix = prefix % (address, path)
        need(env[name].startswith(prefix), "U-Boot 경로 " + name)
        old = env[name][len(prefix):]
        need(re.fullmatch("[a-f0-9]+", old), "이전 길이")
        env[name] = prefix + format(size, "x")
        if name == "e850_initrd":
            env["bootcmd"] = replace_pin(env["bootcmd"], ":0x" + old + " ",
                                         ":0x%x " % size)
    # Only text for human review at the console. Never send commands or saveenv.
    need((profile / "platform/bootargs.txt").read_text().strip().endswith(" " + env["bootargs"]),
         "커널 인자")
    for mode in ("verify", "boot"):
        args = env["bootargs"].replace("e850.storage=boot", "e850.storage=" + mode)
        lines, current = [], ""
        for word in args.split():
            if len(current) + len(word) > 102:
                lines.append("setenv bootargs " + current)
                current = '"${bootargs}"'
            current = (current + " " + word).strip()
        lines.append("setenv bootargs " + current)
        for name, value in env.items():
            if name != "bootargs":
                need("'" not in value and "\n" not in value, "U-Boot 인용")
                lines.append("setenv %s '%s'" % (name, value))
        need(all(len(line) < 240 for line in lines) and args.count("e850.storage=" + mode) == 1,
             "콘솔 길이 또는 부팅 방식")
        add_bytes(dest, "u-boot-" + mode + ".txt", ("\n".join(lines) + "\n").encode(), 0o600)


def setup_tree(root, tmp, folder, inputs, ident, dest):
    tree = root / "rootfs"
    dtb = build_board(folder, tmp)
    rows = module_inputs(folder, tmp)
    ram = build_early(folder, tmp, inputs, rows, ident)
    module_chain(folder, tmp, tree, rows)
    image = folder / "build/arch/arm64/boot/Image"
    need(regular(image) and image.stat().st_size == 46926148, "Linux Image")
    data = image.read_bytes()
    need(data[56:60] == b"ARM\x64" and b"Linux version " + release.encode() + b" " in data,
         "ARM64 Linux 릴리스")
    add_bytes(tree, "boot/Image-r3", data)
    add_bytes(tree, bootdir + "/ov5647.dtb", dtb.read_bytes())
    add_bytes(tree, bootdir + "/trial-initramfs.cpio.gz", ram)
    boot_commands(dest, tree)
    add_bytes(dest, "module-build.json", (json.dumps(rows, sort_keys=True, indent=2) + "\n").encode())
    add_bytes(dest, "Open-E850.ps1", (root / "windows/Open-E850.ps1").read_bytes())
    setup = pinned(profile / "first-setup.py",
                   "e232058bfd2d6ce2ae27270dc2e45f4ecf63ad4d340d539a13b2a38e5bfb9991")
    install_pc = pinned(profile / "Connect-PC.ps1",
                        "74b798df2097f17d9a45d7c6b5476b311842439d5339d7b7eb7244580b559fdb")
    pinned(dest / "Open-E850.ps1", "5bbf2897a9e4420625ffacde8d850c9e5fd141ed175be22af3cdf8849ac26d10")
    add_bytes(tree, "usr/local/sbin/e850-setup.py", setup.read_bytes(), 0o600)
    add_bytes(dest, "Connect-PC.ps1", install_pc.read_bytes())
    api["check_entrypoints"](root)
    entries = api["catalog"](root)
    # Restore modes from the installer's catalogue, independent of the host umask.
    overlay = {}
    for name, (kind, mode, pin) in entries.items():
        if name == "rootfs" or not name.startswith("rootfs/"):
            continue
        p = root / name
        if kind != "link":
            p.chmod(mode)
        overlay[name[7:]] = [kind, mode, pin]
    add_bytes(dest, "installed-files.json",
              (json.dumps(overlay, sort_keys=True, indent=2) + "\n").encode())
    return tree


# All paths in this section live under a fresh build directory. No mount or
# chroot is used. fakeroot supplies numeric uid/gid to e2fsprogs on the host.
def set_account(tree, secret):
    etc = tree / "etc"
    data = {}
    for db in ("passwd", "shadow", "group", "gshadow"):
        p = etc / db
        need(regular(p) and p.stat().st_nlink == 1, db)
        records = [s.split(":") for s in p.read_text().splitlines()]
        data[db] = {r[0]: r for r in records}
        need(len(records) == len(data[db]) and "e850" not in data[db], "계정 중복")
    for db in ("passwd", "group"):
        need(all(r[2] != "1000" for r in data[db].values()), "기본 사용자 1000 충돌")
    need(all(r[1].startswith(("!", "*")) for r in data["shadow"].values()),
         "기본 암호를 허용하지 않습니다")
    need(re.fullmatch(r"\$6\$[a-zA-Z0-9./]{1,16}\$[a-zA-Z0-9./]{86}", secret),
         "최초 암호 형식")
    data["passwd"]["e850"] = "e850:x:1000:1000:E850:/home/e850:/bin/bash".split(":")
    data["shadow"]["e850"] = ["e850", secret, "0", "0", "99999", "7", "", "", ""]
    data["group"]["e850"] = ["e850", "x", "1000", ""]
    data["gshadow"]["e850"] = ["e850", "!", "", ""]
    for group in ("sudo", "video"):
        for db in ("group", "gshadow"):
            item = data[db][group]
            need(len(item) == 4 and "e850" not in item[3].split(","), group)
            item[3] = (item[3] + ",e850").lstrip(",")
    for db, records in data.items():
        (etc / db).write_text("".join(":".join(row) + "\n" for row in records.values()))
    need(stat.S_IMODE((etc / "shadow").stat().st_mode) in (0o600, 0o640), "shadow 권한")
    home = tree / "home/e850"
    home.mkdir(mode=0o700)
    for path in (etc / "skel").iterdir():
        need(regular(path), "기본 홈 파일")
        shutil.copyfile(path, home / path.name)
        (home / path.name).chmod(0o600)
        os.chown(home / path.name, 1000, 1000)
    os.chown(home, 1000, 1000)


def configure(tree, ident, secret):
    etc = tree / "etc"
    for path in ("etc", "home", "usr", "usr/lib", "etc/systemd/system", "usr/lib/systemd/system"):
        need((tree / path).resolve(strict=True) == tree / path, path)
    need(os.readlink(tree / "lib") == "usr/lib" and os.readlink(tree / "sbin") == "usr/sbin",
         "Debian usrmerge")
    need(regular(etc / "fstab") and
         not any(line.split("#")[0].strip() for line in (etc / "fstab").read_text().splitlines()),
         "기존 마운트 설정 발견")
    (etc / "fstab").write_text("UUID=%s / ext4 defaults,noatime 0 1\n" % ident)
    for conf in ("hostname", "hosts"):
        path = etc / conf
        need(regular(path) and path.read_text().count("e850") == 1, conf)
        path.write_text(path.read_text().replace("e850", "e850-96"))
    set_account(tree, secret)
    clock = etc / "fake-hwclock.data"
    need(not os.path.lexists(clock) or regular(clock), "fake-hwclock")
    clock.write_text(time.strftime("%Y-%m-%d %H:%M:%S\n", time.gmtime()))
    clock.chmod(0o644)
    root = etc / "systemd/system"
    vendor = tree / "usr/lib/systemd/system"
    for unit in ("ssh.service", "ssh.socket", "serial-getty@ttySAC0.service"):
        for link in root.glob("*.wants/" + unit):
            need(link.is_symlink(), "기본 서비스 경로")
            link.unlink()
        (root / unit).symlink_to("/dev/null")
    # Do not hold multi-user.target pending while J1 is absent. Only the
    # local ACM login process waits for a configured controller, with PAM.
    add_bytes(root, "serial-getty@ttyGS0.service.d/connection.conf",
              b"[Service]\nExecStart=\n"
              b"ExecStart=-/bin/sh -ec 'until grep -qx configured /sys/class/udc/*/state; "
              b"do sleep 1; done; exec /sbin/agetty -L --keep-baud 115200 %I'\n")
    # A profile is private, created only after the owner enrols this board.
    add_bytes(root, "e850-wifi.service.d/clock.conf", b"[Unit]\nAfter=fake-hwclock.service\n")
    targets = {
        "multi-user.target": ["e850-" + name + ".service" for name in (
            "platform", "debug-kinfo", "wifi", "hdmi-init", "desktop@e850", "xfce@e850",
            "isp@e850")] + ["systemd-networkd.service"],
        "sockets.target": ["e850-poweroff.socket", "systemd-networkd.socket"],
        "getty.target": ["serial-getty@ttyGS0.service"],
        "e850-xfce@e850.service": ["e850-isp-icon@e850.service", "e850-power-icon@e850.service"],
    }
    fake = vendor / "fake-hwclock.service"
    wanted = re.findall(r"(?m)^WantedBy=([A-Za-z-]+\.target)$", fake.read_text())
    need(len(wanted) == 1, "시각 복원 서비스")
    targets.setdefault(wanted[0], []).append(fake.name)
    for target, units in targets.items():
        folder = root / (target + ".wants")
        folder.mkdir(exist_ok=True)
        need(folder.resolve() == folder, "서비스 경로")
        for name in units:
            base = re.sub(r"@(?:e850|ttyGS0)\.", "@.", name)
            unit = (root if base.startswith("e850-") else vendor) / base
            need(regular(unit), "유닛 누락 " + base)
            path = folder / name
            if not os.path.lexists(path):
                path.symlink_to(os.path.relpath(unit, folder))
            link = os.readlink(path)
            dest = tree / link[1:] if link.startswith("/") else folder / link
            need(dest.resolve(strict=True) == unit, "서비스 경로 " + name)
    need(not list((etc / "ssh").glob("ssh_host_*")) and not (etc / "machine-id").read_bytes()
         and not (etc / "wpa_supplicant/wpa_supplicant-wlan0.conf").exists()
         and not (tree / "var/lib/tailscale/tailscaled.state").exists(), "장치별 설정 혼입")
    need((tree / "usr/bin/sudo").stat().st_mode & stat.S_ISUID, "sudo 권한")
    need("e850" in (etc / "group").read_text().split("\nsudo:")[1].splitlines()[0], "sudo 그룹")
    print("FACTORY_ACCOUNT_AND_UNITS_OK", sum(map(len, targets.values())), flush=True)


def filesystem(tmp, ident):
    # Reject a real root invocation. fakeroot changes libc results only.
    need(os.geteuid() == 0 and os.getenv("FAKEROOTKEY") and
         int(re.search(r"(?m)^Uid:\s+(\d+)", Path("/proc/self/status").read_text())[1]) != 0,
         "일반 계정의 fakeroot만 사용합니다")
    need(tmp.is_absolute() and tmp.resolve(strict=True) == tmp and
         tmp.name.startswith(".image-") and not tmp.stat().st_mode & 0o077, "임시 폴더")
    os.umask(0o022)
    tree = tmp / "tree"
    tree.mkdir()
    archive = tmp.parent / "debian-arm64.tar"
    need(regular(archive), "Debian 경로")
    # cached_debian rejects all ACLs and all extended attributes other than
    # the exact CAP_NET_RAW on ping. fakeroot cannot synthesize POSIX ACLs.
    os.environ["FAKEROOTDONTTRYCHOWN"] = "1"
    subprocess.run(["/usr/bin/tar", "--numeric-owner", "--same-owner", "--no-acls",
                    "--no-xattrs", "-xpf", archive, "-C", tree], check=True, timeout=1200)
    ping = tree / "usr/bin/ping"
    need(regular(ping) and ping.stat().st_uid == 0, "ping 프로그램 경로")
    os.setxattr(ping, "security.capability", api["PING_CAP"])
    need(os.getxattr(ping, "security.capability") == api["PING_CAP"], "ping 권한")
    tree.chmod(0o755)
    overlay = tmp / "payload/rootfs"
    install = json.loads((tmp / "out/installed-files.json").read_text())
    for path, (kind, mode, pin) in install.items():
        source, dest = overlay / inside(path), tree / path
        need(dest.parent.resolve(strict=True) == dest.parent, "외부 경로 " + path)
        if kind == "dir":
            if os.path.lexists(dest):
                need(dest.is_dir() and not dest.is_symlink() and stat.S_IMODE(dest.stat().st_mode)
                     == mode, "기존 디렉터리 " + path)
            else:
                dest.mkdir(mode=mode)
            continue
        need(not os.path.lexists(dest), "기본 파일과 충돌 " + path)
        if kind == "link":
            need(os.readlink(source) == pin, path)
            dest.symlink_to(pin)
        else:
            need(kind == "file" and digest(source) == pin, path)
            shutil.copyfile(source, dest)
            dest.chmod(mode)
    secret = sys.stdin.readline().strip()
    configure(tree, ident, secret)
    image = tmp / "out/e850-ov5647.ext4"
    with image.open("xb") as f:
        os.fchmod(f.fileno(), 0o600)
        f.truncate(3 * 1024**3)
    subprocess.run(["/usr/sbin/mke2fs", "-q", "-t", "ext4", "-b", "4096", "-U", str(ident),
                    "-L", "rootfs", "-O", "^metadata_csum_seed,^orphan_file", "-E",
                    "lazy_itable_init=0,lazy_journal_init=0", "-d", tree, image], check=True, timeout=1200)


def inspect_ext4(tmp, ident, image):
    need(regular(image) and image.stat().st_size == 3 * 1024**3, "ext4 용량")
    with image.open("rb") as disk:
        header = disk.read(4096)
    need(header[1080:1082] == b"\x53\xef" and header[1128:1144] == ident.bytes
         and header[1144:1160].rstrip(b"\0") == b"rootfs", "ext4 식별자")
    check = subprocess.run(["/usr/sbin/e2fsck", "-fn", image], capture_output=True,
                           env=api["host_env"](), timeout=600)
    add_bytes(tmp / "out", "e2fsck.log", check.stdout + check.stderr, 0o600)
    need(check.returncode == 0 and all(b"Pass %d:" % n in check.stdout for n in range(1, 6)),
         "파일시스템 검사 실패")
    with tempfile.TemporaryDirectory(dir=tmp) as temp:
        cap = Path(temp) / "ping.cap"
        runner("debugfs", "-R", "ea_get -f ping.cap /usr/bin/ping security.capability",
               image, cwd=temp, err=subprocess.PIPE)
        need(regular(cap) and cap.read_bytes() == api["PING_CAP"], "ping 권한 재검사")
    expected = json.loads((tmp / "out/installed-files.json").read_text())
    extra = {"": ("dir", 0o755), "etc/fstab": ("file", 0o644), "etc/shadow": ("file", None),
             "etc/machine-id": ("file", 0o644), "etc/passwd": ("file", 0o644),
             "usr/bin/sudo": ("file", 0o4755), "usr/bin/ping": ("file", 0o755),
             "usr/lib/systemd/systemd": ("file", 0o755),
             "usr/sbin/init": ("link", 0o777), "home/e850": ("dir", 0o700),
             "etc/systemd/system/ssh.service": ("link", 0o777),
             "etc/systemd/system/ssh.socket": ("link", 0o777),
             "etc/systemd/system/serial-getty@ttyGS0.service.d/connection.conf": ("file", 0o644)}
    tree = tmp / "tree"
    need(not (tree / "etc/machine-id").read_bytes(), "장치 식별자가 이미 설정됨")
    for p in (tree / "etc/systemd/system").glob("*.wants/*"):
        if p.name.startswith(("e850-", "serial-getty@ttyGS0", "systemd-networkd.", "fake-hwclock.")):
            extra[str(p.relative_to(tree))] = ("link", 0o777)
    for name, (kind, mode) in extra.items():
        path = tree / name
        value = digest(path) if kind == "file" else os.readlink(path) if kind == "link" else ""
        expected[name] = [kind, mode, value]
    need(all(type(v[1]) is int or k == "etc/shadow" for k, v in expected.items()),
         "검사 권한 누락")
    paths = sorted(expected)
    commands = ["stat /" + inside(path) if path else "stat /" for path in paths]
    copied = {name: "item-%04d" % n for n, name in enumerate(paths) if expected[name][0] == "file"}
    commands += ["dump /" + name + " " + dest for name, dest in copied.items()]
    # Never put credential content or raw board data in a log.
    with tempfile.TemporaryDirectory(dir=tmp) as temp:
        dump = Path(temp)
        run = subprocess.run(["/usr/sbin/debugfs", "-f", "-", image], env=api["host_env"](),
                             cwd=dump, input=("\n".join(commands) + "\n").encode(),
                             capture_output=True, check=True, timeout=900)
        need(len(run.stderr.splitlines()) == 1 and run.stderr.startswith(b"debugfs "), "debugfs 경고")
        parts = run.stdout.decode().split("debugfs: ")[1:]
        need(len(parts) == len(commands), "debugfs 응답 개수")
        issues = []
        modes, acls = {}, set()
        for path, part in zip(paths, parts):
            kind, mode, pin = expected[path]
            need(part.startswith("stat /" + path + "\n"), "이미지 응답 " + path)
            fields = re.search(r"Type:\s+(\w+)\s+Mode:\s+([0-7]+)", part)
            uid = re.search(r"User:\s+(\d+)\s+Group:\s+(\d+)", part)
            need(fields and uid and fields[1] == {"dir": "directory", "file": "regular",
                 "link": "symlink"}[kind], "항목 종류 " + path)
            actual_mode = int(fields[2], 8)
            owner, group = int(uid[1]), int(uid[2])
            modes[path] = (kind, actual_mode)
            if "File ACL: 0\n" not in part or "system.posix_acl_" in part:
                acls.add(path)
            if path == "etc/shadow":
                need(owner == 0 and group == int((tree / "etc/group").read_text().split(
                     "\nshadow:x:")[1].split(":")[0]) and actual_mode in (0o600, 0o640),
                     "shadow 권한")
            else:
                account = 1000 if path == "home/e850" else 0
                if (owner, group, actual_mode) != (account, account, mode):
                    issues.append("%s %d:%d %04o expected %d:%d %04o" %
                                  (path, owner, group, actual_mode, account, account, mode))
            if kind == "file":
                if digest(dump / copied[path]) != pin:
                    issues.append("이미지 내용 " + path)
            elif kind == "link":
                if 'Fast link dest: "' + pin + '"' not in part:
                    issues.append("링크 불일치 " + path)
        protected = api["check_desktop_access"](modes)
        need(acls.isdisjoint(protected) and "" not in acls, "Xfce/ISP 경로의 ACL 확인 필요")
        need(not issues, "이미지 대조 %d건 오류 " % len(issues) + " | ".join(issues[:20]))
    print("DESKTOP_ACCESS_OK", len(api["DESKTOP_FILES"]), "CAPTURE_PRIVATE",
          len(api["CAPTURE_FILES"]), flush=True)
    print("EXT4_READBACK_OK", len(expected), "FILES", len(copied), flush=True)


def sparse_layout(path):
    # The same coverage contract as e850-prepare-flash-image.sh, without the
    # historical image hash. DONT_CARE would leave old eMMC data in the range.
    size = path.stat().st_size
    with path.open("rb") as src:
        header = src.read(28)
        need(len(header) == 28, "sparse 헤더 길이")
        magic, major, minor, fh, ch, bs, blocks, count, crc = struct.unpack("<I4H4I", header)
        need((magic, major, minor, fh, ch, bs, blocks) ==
             (0xed26ff3a, 1, 0, 28, 12, 4096, 786432) and 0 < count <= blocks + 1, "sparse 헤더")
        total = 0
        for _ in range(count):
            head = src.read(12)
            need(len(head) == 12, "sparse 청크 누락")
            kind, reserved, n, length = struct.unpack("<2H2I", head)
            need((kind == 0xcac1 and n and length == 12 + n*bs) or
                 (kind == 0xcac2 and n and length == 16) or
                 (kind == 0xcac4 and n == 0 and length == 16), "sparse 청크 또는 DONT_CARE")
            total += n
            need(total <= blocks and src.tell() + length - 12 <= size, "sparse 범위 초과")
            src.seek(length - 12, 1)
        need(total == blocks and src.tell() == size, "sparse 전체 범위")
    return count


def generate_filesystem(tmp, ident):
    # One independent bootstrap credential per image. Force a change during
    # the first local PAM login. Never put it in argv, the image or the log.
    password = (secrets.token_hex(16) + "\n").encode()
    secret = runner("/usr/bin/openssl", "passwd", "-6", "-stdin", data=password)
    add_bytes(tmp / "out", "first-login.txt", password, 0o600)
    subprocess.run(["/usr/bin/fakeroot", "--", sys.executable, "-I", Path(__file__).resolve(),
                    "_filesystem", tmp, ident.hex], input=secret, check=True, env=api["host_env"](),
                   timeout=2700)
    image = tmp / "out/e850-ov5647.ext4"
    inspect_ext4(tmp, ident, image)
    sparse = tmp / "out/e850-ov5647.simg"
    runner("img2simg", image, sparse, "4096", timeout=1200)
    chunks = sparse_layout(sparse)
    other = tmp / "readback.ext4"
    runner("simg2img", sparse, other, timeout=1200)
    need(regular(other) and other.stat().st_size == image.stat().st_size, "sparse 복원 길이")
    pinned(other, digest(image))
    print("SPARSE_ROUNDTRIP_OK", sparse.stat().st_size, "CHUNKS", chunks, flush=True)


def publish(tmp, work, ident, debian_sha):
    dest = tmp / "out"
    details = {"root_uuid": str(ident), "system_packages": 375, "debian_tar_sha256": debian_sha,
               "release": release, "kernel_tree": api["PLATFORM_TREE"], "module_count": 77,
               "private_mali": (tmp / "payload/rootfs/opt/e850-gpu-r38p0/libmali.so").is_file(),
               "source_revision": api["git_at"](api["BASE"], "rev-parse", "HEAD"),
               "assembler_sha256": digest(Path(__file__).resolve()),
               "installer_sha256": digest(tools / "e850-install.py"),
               "image_bytes": 3 * 1024**3, "target_written": False, "target_boot_tested": False}
    add_bytes(dest, "build.json", (json.dumps(details, sort_keys=True, indent=2) + "\n").encode(),
              0o600)
    lines = []
    for path in sorted(dest.iterdir()):
        need(regular(path), str(path))
        path.chmod(0o600)
        if path.name != "first-login.txt":
            lines.append(digest(path) + "  " + path.name + "\n")
    add_bytes(dest, "SHA256SUMS", "".join(lines).encode(), 0o600)
    final = work / "e850-ov5647"
    need(not os.path.lexists(final), "기존 이미지 보존")
    dest.rename(final)
    print("HOST_IMAGE_OK", final, "TARGET_INSTALL_NOT_RUN", flush=True)


def mali_input(path):
    package = path.expanduser().absolute()
    need(regular(package) and package.stat().st_size == 13957120, "Arm 패키지 크기")
    return pinned(package, "c41b6aec84a583d660ad84cbaad6080ea7b1ca687c5eec03e7fab874a2705186")


def gpu_runtime(tree, package, drm):
    # Use just the reviewed archive reader and constants. No reference ZIP,
    # ACM transport, ODROID scripts, board files or global ld.so path.
    reader = runpy.run_path(str(pinned(tools / "boot-stabilization/e850-stage-gpu-runtime.py",
        "7cf743dfe45f073871547538a68f6d9cbe5e6dd25c09c393b0f1dcc2ecae6913")))
    libs = {
        "libEGL.so.1.4.0": [6024, "668d2adcbb964c5d789e46d1abaf0ab5854a484cafe6408cda4d69646890c986"],
        "libGLESv1_CM.so.1.1.0": [6024, "846e547af499b5436021be83b18aad9b8a462579f541b3872bcc0f6b0c2e3648"],
        "libGLESv2.so.2.1.0": [6024, "f7637eeb3bc76401ab4553b3132aad01a3e2a2e8096d4e49240f1cd3551b1f83"],
        "libOpenCL.so.2.1.0": [6024, "9c8aa0becf6596838d86b00041c2834b05cf295b87cfad2284450f199e40184e"],
        "libmali.so.0.38.0": [49102112, "65e2a9a53c2ae23946069fad81bea2baf2f3519b5077e32ac35782fdf3e1c9f2"],
    }
    raw = mali_input(package).read_bytes()
    need(sha(raw) == reader["PACKAGE_ID"][1] and reader["FILES"] == libs.keys(), "Arm 파일 확인")
    root = tree / "opt/e850-gpu-r38p0"
    selected = reader["select"](raw, libs, reader["LINKS"])
    for name, content in selected.items():
        add_bytes(root, name, content, 0o600)
    for name, dest in reader["LINKS"].items():
        (root / inside(name)).symlink_to(inside(dest))
    for name in reader["LINKS"]:
        need((root / name).resolve(strict=True).parent == root, "Mali 외부 경로")
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:") as t:
        licence = api["read_tar_member"](t, "./END_USER_LICENCE_AGREEMENT.txt", 2*1024**2)
    add_bytes(tree, "usr/share/doc/e850-gpu/END_USER_LICENCE_AGREEMENT.txt", licence)
    deps = tree / "opt/e850-gpu-r38p0-deps"
    name = "libdrm.so.2.4.0"
    content = api["deb_file"](drm, "usr/lib/aarch64-linux-gnu/" + name)
    need(sha(content) == "2d9d3c8d24be2cabf6ff8af026928ffc6b1f7782d4b8f19f859f6a0918a40ab3",
         "Mali DRM 라이브러리")
    add_bytes(deps, name, content, 0o600)
    (deps / "libdrm.so.2").symlink_to(name)
    print("GPU_PRIVATE_RUNTIME", len(selected), "LINKS", len(reader["LINKS"]), "DRM_OK", flush=True)


def compose(work, folder, paths, debs, system, debian_sha, mali):
    need(not os.path.lexists(work / "e850-ov5647"), "기존 완성본을 보존합니다")
    need(shutil.disk_usage(work).free >= 13 * 1024**3, "조립을 위한 공간 부족")
    need(folder.resolve(strict=True) == folder and folder.stat().st_uid == os.getuid() and
         not folder.stat().st_mode & 0o077, "커널 빌드 폴더 권한")
    src = folder / "vendor-src"
    need(api["git_at"](src, "rev-parse", "HEAD") == api["VENDOR_HEAD"]
         and api["git_at"](src, "write-tree") == api["PLATFORM_TREE"], "소스 불일치")
    api["git_at"](src, "diff", "--exit-code", "--")
    need(not api["git_at"](src, "ls-files", "--others"), "추가 소스 발견")
    tmp = Path(tempfile.mkdtemp(dir=work, prefix=".image-"))
    try:
        root, dest = tmp / "payload", tmp / "out"
        root.mkdir()
        dest.mkdir()
        api["populate"](root, paths, debs, system, api["compile_camera"](paths, tmp))
        if mali:
            gpu_runtime(root / "rootfs", mali, paths[debs["libdrm2"]])
        ident = uuid.uuid4()
        setup_tree(root, tmp, folder, api["early_inputs"](paths, debs), ident, dest)
        generate_filesystem(tmp, ident)
        publish(tmp, work, ident, debian_sha)
    except BaseException:
        print("INCOMPLETE_PRIVATE_BUILD", tmp, "DO_NOT_INSTALL", file=sys.stderr)
        raise
    else:
        shutil.rmtree(tmp)


if __name__ == "__main__":
    need(len(sys.argv) == 4 and sys.argv[1] == "_filesystem", "tools/e850-install.py image 사용")
    filesystem(Path(sys.argv[2]), uuid.UUID(hex=sys.argv[3]))
